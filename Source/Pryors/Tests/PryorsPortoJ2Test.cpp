#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "Components/CapsuleComponent.h"
#include "PryorsPerspective.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoJ2Test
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
            if (FMath::Abs(Local.X)<1400 && FMath::Abs(Local.Y)<1600 && FMath::Abs(Local.Z-96)<55)
                UE_LOG(LogTemp,Display,TEXT("J2_CLIENT x=%.1f y=%.1f z=%.1f"),Local.X,Local.Y,Local.Z);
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
                int32 Pieces=0, Shops=0;
                for (TActorIterator<AActor> It(&World);It;++It)
                {
                    if (!It->ActorHasTag(TEXT("PortoJ2"))) continue;
                    ++Shops;
                    TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Groups(*It);
                    for (auto* Group:Groups) Pieces+=Group->GetInstanceCount();
                }
                UE_LOG(LogTemp,Display,TEXT("J2_TEST players=2 shops=%d pieces=%d"),Shops,Pieces);
                if (Shops!=1 || Pieces!=846) ++Failures;
            }
            const int32 Path=(Leg/2)%3;
            const double Centre=Path==0 ? 0. : (Path==1 ? -1050. : 1050.);
            const double End=Path==0 ? 1530. : -260.;
            const double Length=End+980.;
            const double Speed=Leg<6 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=Along==0 ? .01 : FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            const double Travel=FMath::Min(Length,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*(Leg%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double Y=Sign>0 ? -980.+D : End-D;
                    const double Ground=4.-FMath::Clamp(Y-1250.,0.,155.)*.2613-FMath::Max(0.,Y-1405.)*.022;
                    return Shop.TransformPosition(FVector(Centre+(I ? 50 : -50),Y,
                        Ground+Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.));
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
                    if (Failures<12) UE_LOG(LogTemp,Warning,TEXT("J2_TEST blocked leg=%d player=%d at=%s expected=%s"),Leg,I,*At.ToString(),*Point(Travel).ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                const FVector Eye=At+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(J2Camera),false,Player);
                    FHitResult Hit;
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1 ||
                        World.LineTraceSingleByChannel(Hit,Eye,Lens,ECC_Camera,Query))
                    {
                        if (Failures<12) UE_LOG(LogTemp,Warning,TEXT("J2_CAMERA leg=%d side=%.1f aim=%.1f actor=%s"),Leg,Side,Aim,*GetNameSafe(Hit.GetActor()));
                        ++Failures;
                    }
                    ++Views;
                }
            }
            ++Frames;
            Along=Travel;
            if (Along<Length) return;
            UE_LOG(LogTemp,Display,TEXT("J2_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Along=0;
            if (++Leg<12) return;
            UE_LOG(LogTemp,Display,TEXT("J2_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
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
