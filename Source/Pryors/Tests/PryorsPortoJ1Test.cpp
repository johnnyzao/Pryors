#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPortoJ1.h"
#include "PryorsPerspective.h"
#include "PryorsConnection.h"
#include "PryorsLegendaryEntrance.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoJ1Test
{
    struct FRun : TSharedFromThis<FRun>
    {
        FTimerHandle Timer;
        int32 Leg=0,Frames=0,Failures=0,Views=0;
        double Along=0,MinimumDepth=195.,LastTime=0;
        int32 Retracted=0;
        double Opened=-1.;
        struct FPath { double Lane,Half; bool Across; };
        int32 Clipped=0,Short=0,Blocked=0,FloorErrors=0;
        double MinimumClearance=MAX_dbl;
        void CheckView(UWorld& World,APryorsCharacter* Player,const FRotator& Look)
        {
            const FVector Eye=Player->GetActorLocation()+FVector(0,0,68);
            const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
            for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
            {
                FRotator Actual;
                const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                const FVector Local=Look.UnrotateVector(Lens-Eye);
                const double Depth=-Local.X;
                const double Clearance=FVector2D(Local.Y,Local.Z).Size();
                if (Depth<(Aim>0 ? 89. : 194.)) ++Retracted;
                MinimumDepth=FMath::Min(MinimumDepth,Depth);
                if (Depth<1.) ++Short;
                if (Depth<55.) MinimumClearance=FMath::Min(MinimumClearance,Clearance);
                FCollisionQueryParams Query(SCENE_QUERY_STAT(J1Camera),false,Player);
                FHitResult Hit;
                // PryorsWalkthrough wall-angle check: the short boom can clear the head vertically or sideways.
                if (Lens.ContainsNaN() || !Actual.Equals(Look) || Local.Y*Side<-.1 || Depth<-.1 ||
                    (Depth<55. && Clearance<20.) || World.LineTraceSingleByChannel(Hit,Eye,Lens,ECC_Camera,Query))
                {
                    if (Clipped++<10) UE_LOG(LogTemp,Warning,TEXT("J1_CAMERA at=%s offset=%s side=%.0f aim=%.0f hit=%s"),
                        *Eye.ToString(),*Local.ToString(),Side,Aim,*GetNameSafe(Hit.GetActor()));
                    ++Failures;
                }
                ++Views;
            }
        }

        void Guest(UWorld& World)
        {
            auto* PC=World.GetFirstPlayerController();
            if (!PC) return;
            auto* Player=Cast<APryorsCharacter>(PC->GetPawn());
            if (!Player) return;
            const FTransform Shop=PortoJ1::Pose(&World);
            const FVector P=Shop.InverseTransformPosition(Player->GetActorLocation());
            if (FMath::Abs(P.X)>100 || FMath::Abs(P.Y)>1650 || FMath::Abs(P.Z-98)>20) return;
            FHitResult Hit;
            const FVector At=Player->GetActorLocation();
            FCollisionQueryParams Query(SCENE_QUERY_STAT(J1GuestFloor),false,Player);
            if (!World.LineTraceSingleByChannel(Hit,At,At-FVector(0,0,120),ECC_Pawn,Query) ||
                FMath::Abs(Hit.ImpactPoint.Z-Shop.GetLocation().Z-4)>2.)
            {
                ++FloorErrors;
                ++Failures;
            }
            // Evaluate both directions at actual replicated positions, independent of client input.
            for (double Sign : {-1.,1.}) CheckView(World,Player,Shop.TransformVectorNoScale(FVector(0,Sign,0)).Rotation());
            int32 Doors=0;
            for (TActorIterator<APryorsLegendaryEntrance> It(&World);It;++It)
            {
                const FVector Local=Shop.InverseTransformPosition(It->GetActorLocation());
                if (FMath::Abs(Local.X)>5 || FMath::Abs(FMath::Abs(Local.Y)-1238)>2) continue;
                const auto* Box=It->FindComponentByClass<UBoxComponent>();
                if (Box && Box->IsCollisionEnabled() && FMath::Abs(FVector::DotProduct(Box->GetForwardVector(),It->GetActorForwardVector()))<.01)
                    Doors|=Local.Y>0 ? 1 : 2;
            }
            UE_LOG(LogTemp,Display,TEXT("J1_CLIENT y=%.1f doors=%d views=%d failures=%d floorErrors=%d short=%d minimumClearance=%.2f"),
                P.Y,Doors,Views,Failures,FloorErrors,Short,MinimumClearance==MAX_dbl ? -1. : MinimumClearance);
        }

        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            const FTransform Shop=PortoJ1::Pose(&World);
            if (Opened<0)
            {
                auto* PC=CastChecked<APryorsPlayerController>(Players[0]->GetController());
                APryorsLegendaryEntrance* Targets[3]={};
                for (TActorIterator<APryorsLegendaryEntrance> It(&World);It;++It)
                {
                    const FVector P=Shop.InverseTransformPosition(It->GetActorLocation());
                    if (P.Size2D()<1500) Targets[P.X<-100 ? 0 : P.Y>0 ? 1 : 2]=*It;
                }
                const FVector Spots[]={{-159,1400,98},{2,1350,98},{-2,-1100,98}};
                for (int32 Index=0;Index<3;++Index)
                {
                    Players[0]->SetActorLocation(Shop.TransformPosition(Spots[Index]),false,nullptr,ETeleportType::TeleportPhysics);
                    if (Targets[Index]) Targets[Index]->Use(*PC);
                    else ++Failures;
                }
                Opened=World.GetTimeSeconds();
                UE_LOG(LogTemp,Display,TEXT("J1_TEST players=2 ready=%d key=%d"),int32(PC->FieldReady()),int32(PC->FieldCarries(PryorsFieldGrid::LegendaryHouseKey)));
                if (!PC->FieldCarries(PryorsFieldGrid::LegendaryHouseKey)) ++Failures;
            }
            if (World.GetTimeSeconds()-Opened<1.5) return;
            static constexpr FPath Paths[]={{0,1520,false},{150,1500,true}};
            const FPath Path=Paths[Leg%2];
            const double Speed=Leg<4 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            if (Along==0) LastTime=Now;
            const double Dt=FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            const double Travel=FMath::Min(2*Path.Half,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*((Leg/2)%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double U=Path.Lane+(I ? 46.5 : -46.5),V=Sign*(D-Path.Half);
                    return Shop.TransformPosition(Path.Across ? FVector(V,U,98) : FVector(U,V,98));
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
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Shop.GetLocation().Z-98)>10)
                {
                    if (Blocked++<5) UE_LOG(LogTemp,Warning,TEXT("J1_TEST blocked leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                CheckView(World,Player,Look);
            }
            ++Frames;
            Along=Travel;
            if (Along<2*Path.Half) return;
            UE_LOG(LogTemp,Display,TEXT("J1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Along=0;
            if (++Leg<8) return;
            UE_LOG(LogTemp,Display,TEXT("J1_RESULT frames=%d views=%d failures=%d retracted=%d minimumDepth=%.2f blocked=%d clipped=%d short=%d minimumClearance=%.2f"),
                Frames,Views,Failures,Retracted,MinimumDepth,Blocked,Clipped,Short,MinimumClearance==MAX_dbl ? -1. : MinimumClearance);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void ObserveGuest(UWorld& World)
    {
        const auto Run=MakeShared<FRun>();
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Guest(World); }),.1f,true);
    }

    void Start(UWorld& World)
    {
        const auto Run=MakeShared<FRun>();
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,
            Params);
    }
}
#endif
