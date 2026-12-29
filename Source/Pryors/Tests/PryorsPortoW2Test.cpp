#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoW2Test
{
    struct FLane { double X, Start, End; };
    static constexpr FLane Lanes[]={{0,-175,2375},{-1300,1450,2010},{1300,1450,2010}};

    // Survey in cm, within the two centre lanes of the 6 m ramp.
    static double Grade(const FVector& Local)
    {
        const double Lip=-100.98+.0228*Local.X;
        if (Local.Y<0) return Lip+.8+.039*Local.Y;
        return Lip*FMath::Clamp(1.-Local.Y/600.,0.,1.);
    }

    static bool Supported(APryorsCharacter& Player,const FTransform& Frame)
    {
        const FVector At=Player.GetActorLocation();
        const FVector Local=Frame.InverseTransformPosition(At);
        FFindFloorResult Floor;
        Player.GetCharacterMovement()->FindFloor(At,Floor,false);
        auto* Base=Floor.HitResult.GetComponent();
        if (!Floor.IsWalkableFloor() || !Base || Base->GetMobility()!=EComponentMobility::Static) return false;
        const FVector Contact=Frame.InverseTransformPosition(Floor.HitResult.ImpactPoint);
        const double Feet=Local.Z-Player.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
        if (FMath::Abs(Contact.Z-Grade(Contact))>4. || FMath::Abs(Feet-Grade(Local))>8.) return false;
        if (Local.Y>55.)
        {
            if (!Base->GetOwner() || !Base->GetOwner()->ActorHasTag(TEXT("PortoW2")) ||
                !Base->IsNameStableForNetworking() || Player.GetMovementBaseObject()!=Base) return false;
        }
        return true;
    }

    static int32 CheckViews(UWorld& World,APryorsCharacter& Player,const FRotator& Look)
    {
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player.GetMesh());
        const FVector Eye=Player.GetActorLocation()+FVector(0,0,68);
        FCollisionQueryParams Q(SCENE_QUERY_STAT(W2Camera),false,&Player);
        int32 Errors=0;
        for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
        {
            FRotator View;
            const FVector Lens=PryorsPerspective::Place(World,&Player,Eye,Look,Aim,View,Body->ShoulderHeight()-160.f,Side);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || !View.Equals(Look) || Offset.Y*Side<-.1 || Offset.X>.1 ||
                (Offset.X>-55. && FVector2D(Offset.Y,Offset.Z).Size()<20.) ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Q)) ++Errors;
        }
        return Errors;
    }

    // Observe the client's autonomous pawn. Only the server drives the test.
    static void Observe(UWorld& World,const FTransform& Frame)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Frame,Last=TOptional<FVector>()]() mutable
        {
            auto* PC=World.GetFirstPlayerController();
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || !Pawn->IsLocallyControlled() || Pawn->GetLocalRole()!=ROLE_AutonomousProxy) return;
            const FVector Local=Frame.InverseTransformPosition(Pawn->GetActorLocation());
            // An initial spawn position is not a movement delta from the shop origin.
            if (!Last.IsSet())
            {
                Last=Local;
                UE_LOG(LogTemp,Display,TEXT("W2 autonomous client ready at %s"),*Local.ToString());
                return;
            }
            const FVector Delta=Local-Last.GetValue();
            Last=Local;
            for (int32 I=0;I<3;++I)
            {
                const FLane& Lane=Lanes[I];
                if (FMath::Abs(Local.X-Lane.X)>100. || Local.Y<Lane.Start-20 || Local.Y>Lane.End+20) continue;
                // Long jumps are the scheduled transfers between different aisles.
                if (FMath::Abs(Delta.X)>300. || FMath::Abs(Delta.Y)<.1) return;
                const FRotator Look=Frame.TransformVectorNoScale(FVector(0,Delta.Y,0)).Rotation();
                const int32 Clipped=CheckViews(World,*Pawn,Look);
                UE_LOG(LogTemp,Display,TEXT("W2_CLIENT lane=%d y=%.1f z=%.1f floor=%d views=4 clipped=%d base=%s"),
                    I,Local.Y,Local.Z,int32(Supported(*Pawn,Frame)),Clipped,*GetNameSafe(Pawn->GetMovementBaseObject()));
                break;
            }
        }),.05f,true);
    }

    struct FRun
    {
        FTimerHandle Timer;
        FTransform Frame;
        int32 Leg=0,Errors=0,Views=0;
        double Distance=0,ReadyAt=-1;
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn()))
                    {
                        if (!PC->IsLocalController() && PC->AcknowledgedPawn.Get()!=P) return;
                        Players.Add(P);
                    }
            if (Players.Num()!=2) return;
            // Possession can precede the client's first character movement update.
            if (ReadyAt<0)
            {
                ReadyAt=World.GetTimeSeconds()+1.;
                UE_LOG(LogTemp,Display,TEXT("W2 remote possession acknowledged"));
                return;
            }
            if (World.GetTimeSeconds()<ReadyAt) return;
            const FLane Lane=Lanes[Leg%3];
            const double Speed=Leg<6 ? 250. : 600.;
            const double Length=Lane.End-Lane.Start;
            const double Next=FMath::Min(Length,Distance+Speed*FMath::Min(.04,double(World.GetDeltaSeconds())));
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const bool Forward=(I==0)!=((Leg/3)%2==1);
                const double X=Lane.X+(I==0 ? -52 : 52);
                auto At=[&](double D){ return Frame.TransformPosition(FVector(X,Forward ? Lane.Start+D : Lane.End-D,0)); };
                const FRotator Look=(At(1)-At(0)).Rotation();
                auto* Movement=Player->GetCharacterMovement();
                if (Distance==0)
                {
                    Movement->StopMovementImmediately();
                    FHitResult Hit;
                    FCollisionQueryParams FloorQuery(SCENE_QUERY_STAT(W2Floor),false,Player);
                    for (auto* Other:Players) FloorQuery.AddIgnoredActor(Other);
                    if (!World.LineTraceSingleByChannel(Hit,At(0)+FVector(0,0,85),At(0)-FVector(0,0,220),ECC_Visibility,FloorQuery))
                    {
                        UE_LOG(LogTemp,Error,TEXT("W2_RESULT no floor leg=%d"),Leg);
                        World.GetTimerManager().ClearTimer(Timer);
                        return;
                    }
                    Player->SetActorLocationAndRotation(Hit.ImpactPoint+FVector(0,0,95),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                Movement->SetMovementMode(MOVE_Walking);
                Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                // MoveSmooth skips the base update that PhysWalking normally performs.
                Movement->SetBaseFromFloor(Movement->CurrentFloor);
                Movement->MoveSmooth(Look.Vector()*Speed,float((Next-Distance)/Speed));
                Movement->StopMovementImmediately();
                const FVector Actual=Player->GetActorLocation();
                if (FVector::Dist2D(At(Next),Actual)>20 || !Supported(*Player,Frame))
                {
                    if (Errors<4) UE_LOG(LogTemp,Warning,TEXT("W2 blocked leg=%d at=%s"),Leg,*Actual.ToString());
                    ++Errors;
                }
                Errors+=CheckViews(World,*Player,Look);
                Views+=4;
            }
            Distance=Next;
            if (Next<Length) return;
            UE_LOG(LogTemp,Display,TEXT("W2 leg=%d speed=%.0f errors=%d"),Leg,Speed,Errors);
            Distance=0;
            if (++Leg==12)
            {
                UE_LOG(LogTemp,Display,TEXT("W2_RESULT legs=12 views=%d errors=%d"),Views,Errors);
                World.GetTimerManager().ClearTimer(Timer);
            }
        }
    };
    void Start(UWorld& World,const FTransform& Frame)
    {
        if (World.GetNetMode()==NM_Client) { Observe(World,Frame); return; }
        if (World.GetNetMode()!=NM_ListenServer) return;
        auto Run=MakeShared<FRun>();
        Run->Frame=Frame;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,Params);
    }
}
#endif
