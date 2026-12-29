#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoGalleryTest
{
    void Observe(UWorld& World,const FTransform& Frame)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Frame]()
        {
            const auto* PC=World.GetFirstPlayerController();
            const APawn* Pawn=PC ? PC->GetPawn() : nullptr;
            if (!Pawn) return;
            const FVector Local=Frame.InverseTransformPosition(Pawn->GetActorLocation());
            if (FMath::Abs(Local.Y)<150 && Local.X>-610 && Local.X<1400 && FMath::Abs(Local.Z)<125)
                UE_LOG(LogTemp,Display,TEXT("A1_CLIENT x=%.1f z=%.1f"),Local.X,Local.Z);
        }),.1f,true);
    }

    struct FRun : TSharedFromThis<FRun>
    {
        FTimerHandle Timer;
        int32 Leg=0,Frames=0,Failures=0,Views=0;
        double Along=0;
        FTransform Shop;
        struct FPath { double Lane,Half; bool Across; };
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            static constexpr FPath Paths[]={{0,925,false},{450,770,true},{-240,770,true}};
            const FPath Path=Paths[Leg%3];
            const double Speed=Leg<6 ? 250. : 600.;
            // Advance the movement probe by one fixed simulation step per callback.
            constexpr double Dt=1./30.;
            const double Travel=FMath::Min(2*Path.Half,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*((Leg/3)%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double U=Path.Lane+(I ? 55 : -55),V=Sign*(D-Path.Half);
                    const double X=Path.Across ? U : 375.+V;
                    const double Y=Path.Across ? V : U;
                    const double Rise=FMath::Clamp((X-565.)/585.,0.,1.);
                    const double Floor=(-93.43-.04*Y)*Rise-.022*FMath::Max(0.,X-1150.);
                    return Shop.TransformPosition(FVector(X,Y,Floor+95));
                };
                const FRotator Look=(Point(1)-Point(0)).GetSafeNormal2D().Rotation();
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
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("A1_TEST blocked leg=%d player=%d at=%s expected=%s"),Leg,I,*At.ToString(),*Point(Travel).ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                const FVector Eye=At+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(A1Camera),false,Player);
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1 ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Failures;
                    ++Views;
                }
            }
            ++Frames;
            Along=Travel;
            if (Along<2*Path.Half) return;
            UE_LOG(LogTemp,Display,TEXT("A1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Along=0;
            if (++Leg<12) return;
            UE_LOG(LogTemp,Display,TEXT("A1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World,const FTransform& Frame)
    {
        const auto Run=MakeShared<FRun>();
        Run->Shop=Frame;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,
            Params);
    }
}
#endif
