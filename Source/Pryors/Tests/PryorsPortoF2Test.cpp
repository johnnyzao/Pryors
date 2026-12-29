#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "Components/CapsuleComponent.h"
#include "PryorsPerspective.h"
#include "PryorsFieldCache.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoF2Test
{
    // Sample all four camera states on both peers without changing the saved shoulder.
    static int32 CheckViews(UWorld& World,APryorsCharacter& Player,const FRotator& Look)
    {
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player.GetMesh());
        const FVector Eye=Player.GetActorLocation()+FVector(0,0,68);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(F2Camera),false,&Player);
        int32 Failures=0;
        for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,&Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || !Actual.Equals(Look) || Offset.Y*Side<-.1 || Offset.X>.1 ||
                (Offset.X>-55. && FVector2D(Offset.Y,Offset.Z).Size()<20.) ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Failures;
        }
        return Failures;
    }

    void Observe(UWorld& World,const FTransform& Shop)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Shop,Previous=FVector::ZeroVector]() mutable
        {
            auto* PC=World.GetFirstPlayerController();
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn) return;
            const FVector At=Pawn->GetActorLocation();
            const FVector Delta=At-Previous;
            Previous=At;
            const FVector Local=Shop.InverseTransformPosition(At);
            if (FMath::Abs(Local.X)>=180 || FMath::Abs(Local.Y)>=1650 || Delta.Size2D()<1. || Delta.Size2D()>180.) return;
            FFindFloorResult Floor;
            Pawn->GetCharacterMovement()->FindFloor(At,Floor,false);
            const double Expected=2.4*FMath::Clamp((Local.Y+1345.35)/180.35,0.,1.);
            const bool Supported=Floor.IsWalkableFloor() && FMath::Abs(Floor.HitResult.ImpactPoint.Z-Shop.GetLocation().Z-Expected)<4. &&
                FMath::Abs(Local.Z-Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-Expected)<10.;
            const int32 Clipped=CheckViews(World,*Pawn,Delta.GetSafeNormal2D().Rotation());
            UE_LOG(LogTemp,Display,TEXT("F2_CLIENT y=%.1f floor=%d views=4 clipped=%d"),Local.Y,int32(Supported),Clipped);
        }),.1f,true);
    }

    struct FRun : TSharedFromThis<FRun>
    {
        FTimerHandle Timer;
        int32 Leg=0,Frames=0,Failures=0,Views=0;
        double Along=0,LastTime=0;
        bool Started=false;
        FTransform Shop;
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            if (!Started)
            {
                Started=true;
                int32 Fixtures=0,Entries=0;
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                {
                    const FVector P=Shop.InverseTransformPosition(It->GetActorLocation());
                    if (It->HeistSite<=-2 && FMath::Abs(P.X)<1500 && P.Y>-1147 && P.Y<1307 && FMath::Abs(P.Z)<160)
                    {
                        ++Fixtures;
                        Entries+=It->Stock.Num();
                    }
                }
                UE_LOG(LogTemp,Display,TEXT("F2_TEST players=2 fixtures=%d entries=%d"),Fixtures,Entries);
                if (Fixtures!=88 || Entries!=788) ++Failures;
            }
            constexpr double Length=2780.;
            const double Speed=Leg<2 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            const double Travel=FMath::Min(Length,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*(Leg%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double Y=Sign>0 ? -1600.+D : 1180.-D;
                    const double Ground=2.4*FMath::Clamp((Y+1345.35)/180.35,0.,1.);
                    return Shop.TransformPosition(FVector(I ? 65 : -65,Y,
                        Ground+Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.));
                };
                const FRotator Look=(Point(1)-Point(0)).Rotation();
                if (Along==0)
                {
                    Player->GetCharacterMovement()->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Point(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                auto* Movement=Player->GetCharacterMovement();
                Movement->SetMovementMode(MOVE_Walking);
                Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                Movement->MoveSmooth(Look.Vector()*Speed,float((Travel-Along)/Speed));
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Point(Travel).Z)>10)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("F2_TEST blocked leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                Failures+=CheckViews(World,*Player,Look);
                Views+=4;
            }
            ++Frames;
            Along=Travel;
            if (Along<Length) return;
            UE_LOG(LogTemp,Display,TEXT("F2_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Along=0;
            if (++Leg<4) return;
            UE_LOG(LogTemp,Display,TEXT("F2_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World,const FTransform& Shop)
    {
        const auto Run=MakeShared<FRun>();
        Run->Shop=Shop;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,
            Params);
    }
}
#endif
