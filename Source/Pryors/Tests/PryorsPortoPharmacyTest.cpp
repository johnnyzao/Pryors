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

namespace PortoPharmacyTest
{
    void Observe(UWorld& World,const FTransform& Shop)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Shop]()
        {
            const auto* PC=World.GetFirstPlayerController();
            const APawn* Pawn=PC ? PC->GetPawn() : nullptr;
            if (!Pawn) return;
            const FVector Local=Shop.InverseTransformPosition(Pawn->GetActorLocation());
            if (FMath::Abs(Local.X)<180 && FMath::Abs(Local.Y)<1650 && Local.Z>20 && Local.Z<135)
                UE_LOG(LogTemp,Display,TEXT("F1_CLIENT y=%.1f"),Local.Y);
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
                    if (It->HeistSite<=-2 && FMath::Abs(P.X)<1480 && P.Y>-1240 && P.Y<1330 && FMath::Abs(P.Z)<160)
                    {
                        ++Fixtures;
                        Entries+=It->Stock.Num();
                    }
                }
                UE_LOG(LogTemp,Display,TEXT("F1_TEST players=2 fixtures=%d entries=%d"),Fixtures,Entries);
                if (Fixtures!=88 || Entries!=788) ++Failures;
            }
            constexpr double Length=2780.;
            const double Speed=Leg<2 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=FMath::Clamp(Along==0 ? double(World.GetDeltaSeconds()) : Now-LastTime,.001,.04);
            LastTime=Now;
            const double Travel=FMath::Min(Length,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*(Leg%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double Y=Sign>0 ? -1600.+D : 1180.-D;
                    const double Ground=2.4+FMath::Min(0.,Y+1350.)*.198;
                    return Shop.TransformPosition(FVector(I ? 65 : -65,Y,
                        Ground+Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.));
                };
                const FVector Direction=(Point(Length)-Point(0)).GetSafeNormal2D();
                const FRotator Look=Direction.Rotation();
                if (Along==0)
                {
                    Player->GetCharacterMovement()->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Point(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                auto* Movement=Player->GetCharacterMovement();
                Movement->SetMovementMode(MOVE_Walking);
                Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                Movement->MoveSmooth(Direction*Speed,float((Travel-Along)/Speed));
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Point(Travel).Z)>10)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("F1_TEST blocked leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                const FVector Eye=At+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(F1Camera),false,Player);
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1 ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Failures;
                    ++Views;
                }
            }
            ++Frames;
            Along=Travel;
            if (Along<Length) return;
            UE_LOG(LogTemp,Display,TEXT("F1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Along=0;
            if (++Leg<4) return;
            UE_LOG(LogTemp,Display,TEXT("F1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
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
