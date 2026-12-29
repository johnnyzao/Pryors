#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoD1Test
{
    static double Surface(double Y)
    {
        return -FMath::Clamp((Y-300.)*.093,0.,23.)-FMath::Max(0.,Y-550.)*.02;
    }

    static int32 CheckViews(UWorld& World,APryorsCharacter& Player,const FRotator& Look)
    {
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player.GetMesh());
        const FVector Eye=Player.GetActorLocation()+FVector(0,0,68);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(D1Camera),false,&Player);
        int32 Clipped=0;
        for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,&Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || !Actual.Equals(Look) || Offset.Y*Side<-.1 || Offset.X>.1 ||
                (Offset.X>-55. && FVector2D(Offset.Y,Offset.Z).Size()<20.) ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Clipped;
        }
        return Clipped;
    }

    // Observe the owning client's actual positions. Never move or set its base here.
    void Observe(UWorld& World,const FTransform& Site)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Site,Previous=FVector::ZeroVector]() mutable
        {
            APlayerController* PC=World.GetFirstPlayerController();
            APryorsCharacter* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || !Pawn->IsLocallyControlled() || Pawn->GetLocalRole()!=ROLE_AutonomousProxy) return;
            const FVector At=Pawn->GetActorLocation();
            const FVector Local=Site.InverseTransformPosition(At);
            const FVector Delta=Local-Previous;
            Previous=Local;
            if (FMath::Abs(Local.X)>500. || Local.Y<-440. || Local.Y>730. ||
                FMath::Abs(Delta.X)>5. || FMath::Abs(Delta.Y)<.1 || FMath::Abs(Delta.Y)>180.) return;
            FFindFloorResult Floor;
            Pawn->GetCharacterMovement()->FindFloor(At,Floor,false);
            const auto* Ground=Floor.HitResult.GetComponent();
            const auto* Base=Pawn->GetMovementBaseObject();
            const bool Hall=Ground && Ground->GetOwner() && Ground->GetOwner()->ActorHasTag(TEXT("PortoD1")) &&
                Ground->GetMobility()==EComponentMobility::Static && Ground->IsNameStableForNetworking();
            const double Expected=Surface(Local.Y);
            const double Height=Floor.HitResult.ImpactPoint.Z-Site.GetLocation().Z;
            const bool Supported=Floor.IsWalkableFloor() && FMath::Abs(Height-Expected)<5. &&
                FMath::Abs(Local.Z-Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-Expected)<10. &&
                (Local.Y>=500. || Hall);
            const FRotator Look=Site.TransformVectorNoScale(FVector(0,FMath::Sign(Delta.Y),0)).Rotation();
            const int32 Clipped=CheckViews(World,*Pawn,Look);
            UE_LOG(LogTemp,Display,TEXT("D1_CLIENT x=%.1f y=%.1f z=%.1f ground=%.1f floor=%d hall=%d bound=%d views=4 clipped=%d"),
                Local.X,Local.Y,Local.Z,Height,int32(Supported),int32(Hall),int32(Base && Base==Ground),Clipped);
        }),.03f,true);
    }

    struct FCheck
    {
        FTimerHandle Timer;
        FTransform Site;
        int32 Leg=0,Frames=0,Failures=0,Views=0;
        double Distance=0,LastTime=0,Closest=1.e6,HoldUntil=0;
        bool Placed=false;

        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2 || Players[0]->IsLocallyControlled()==Players[1]->IsLocallyControlled()) return;
            if (!Players[0]->IsLocallyControlled()) Players.Swap(0,1);
            struct FLane { double X,Start,End; };
            static constexpr FLane Lanes[]={{0,710,-180},{-413,280,-125},{413,280,-125},{-330,-180,-420},{330,-180,-420}};
            const FLane Lane=Lanes[Leg%5];
            const double Speed=Leg<10 ? 250. : 600.;
            const double Length=Lane.Start-Lane.End;
            const double Now=World.GetTimeSeconds();
            const double Dt=Distance==0. ? .01 : FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            if (Now<HoldUntil) return;
            if (Distance>=Length)
            {
                if (Closest<80. || Closest>125.) ++Failures;
                UE_LOG(LogTemp,Display,TEXT("D1_TEST leg=%d speed=%.0f failures=%d closest=%.1f"),Leg,Speed,Failures,Closest);
                Closest=1.e6;
                Distance=0;
                Placed=false;
                if (++Leg<20) return;
                UE_LOG(LogTemp,Display,TEXT("D1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
                World.GetTimerManager().ClearTimer(Timer);
                return;
            }
            const double Travel=FMath::Min(Length,Distance+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const bool Inbound=((Leg/5)%2)==I;
                auto Point=[&](double D)
                {
                    const double Y=Inbound ? Lane.Start-D : Lane.End+D;
                    return Site.TransformPosition(FVector(Lane.X+(I ? 53. : -53.),Y,94.+Surface(Y)));
                };
                const FRotator Look=(Point(1)-Point(0)).GetSafeNormal2D().Rotation();
                auto* Movement=Player->GetCharacterMovement();
                if (!Placed)
                {
                    Movement->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Point(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                    Movement->SetMovementMode(MOVE_Walking);
                    Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                    continue;
                }
                Movement->SetMovementMode(MOVE_Walking);
                Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                Movement->MoveSmooth(Look.Vector()*Speed,float((Travel-Distance)/Speed));
                Movement->StopMovementImmediately();
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Point(Travel).Z)>10)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("D1 obstruction leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                Failures+=CheckViews(World,*Player,Look);
                Views+=4;
            }
            // Let the client receive the fixture teleport independently of the first walking step.
            if (!Placed)
            {
                Placed=true;
                HoldUntil=Now+(Leg==0 ? 1.2 : .45);
                return;
            }
            Closest=FMath::Min(Closest,FVector::Dist2D(Players[0]->GetActorLocation(),Players[1]->GetActorLocation()));
            ++Frames;
            Distance=Travel;
            if (Distance>=Length) HoldUntil=Now+.45;
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        const auto Run=MakeShared<FCheck>();
        Run->Site=Site;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,Params);
    }
}
#endif

