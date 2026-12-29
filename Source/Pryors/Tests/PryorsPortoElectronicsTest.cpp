#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsElectronics.h"
#include "PryorsPerspective.h"
#include "PryorsFieldCache.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoElectronicsTest
{
    static int32 CountDisplays(UWorld& World,const FTransform& Shop)
    {
        int32 Count=0;
        for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
            if (It->ElectronicsDisplay && FVector::Dist(It->GetActorLocation(),Shop.GetLocation())<2000) ++Count;
        return Count;
    }

    struct FViews
    {
        double MinimumDepth=195.,MinimumClearance=MAX_dbl;
        int32 Retracted=0,Clipped=0,Views=0,Short=0;

        void Check(APryorsCharacter& Player,const FRotator& Look)
        {
            const FVector Eye=Player.GetActorLocation()+FVector(0,0,68);
            const auto* Body=CastChecked<UPryorsBodyMesh>(Player.GetMesh());
            UWorld& World=*Player.GetWorld();
            for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
            {
                FRotator Actual;
                const FVector Lens=PryorsPerspective::Place(World,&Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                const FVector Local=Look.UnrotateVector(Lens-Eye);
                const double Depth=-Local.X;
                const double Clearance=FVector2D(Local.Y,Local.Z).Size();
                if (Depth<(Aim>0 ? 89. : 194.)) ++Retracted;
                MinimumDepth=FMath::Min(MinimumDepth,Depth);
                if (Depth<55.) MinimumClearance=FMath::Min(MinimumClearance,Clearance);
                if (Depth<1.) ++Short;
                // Same near-head clearance and fixed side as the wall-angle test in PryorsWalkthrough.
                FCollisionQueryParams Query(SCENE_QUERY_STAT(E2Camera),false,&Player);
                FHitResult Hit;
                if (Lens.ContainsNaN() || !Actual.Equals(Look) || Local.Y*Side<-.1 || Depth<-.1 ||
                    (Depth<55. && Clearance<20.) || World.LineTraceSingleByChannel(Hit,Eye,Lens,ECC_Camera,Query))
                {
                    if (Clipped++<20) UE_LOG(LogTemp,Warning,TEXT("E2_CAMERA eye=%s aim=%.0f side=%.0f depth=%.1f offset=%s hit=%s"),
                        *Eye.ToString(),Aim,Side,Depth,*Local.ToString(),*GetNameSafe(Hit.GetActor()));
                }
                ++Views;
            }
        }
    };

    // Measure the local pawn as it arrives over the network. The guest never moves it here.
    struct FGuest
    {
        FViews Camera;
        FVector Previous=FVector::ZeroVector;
        int32 Displays=0,Samples=0,FloorErrors=0;
        void Observe(UWorld& World)
        {
            auto* PC=World.GetFirstPlayerController();
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player) return;
            const FTransform Shop=PryorsElectronics::ShopTransform(&World);
            const FVector Here=Player->GetActorLocation();
            const FVector Local=Shop.InverseTransformPosition(Here);
            const FVector Delta=Here-Previous;
            Previous=Here;
            if (FMath::Abs(Local.X)>1200 || FMath::Abs(Local.Y)>1600 || FMath::Abs(Local.Z-98)>10) return;
            if (Displays!=92 && Samples%10==0) Displays=CountDisplays(World,Shop);
            ++Samples;
            FHitResult Floor;
            const FVector Base=Here-FVector(0,0,Local.Z);
            if (!World.LineTraceSingleByChannel(Floor,Base+FVector(0,0,25),Base-FVector(0,0,25),
                ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(E2GuestFloor),false,Player)) ||
                FMath::Abs(Floor.ImpactPoint.Z-Base.Z-(FMath::Abs(Local.Y)<=1250 ? 4. : 0.))>1.)
                ++FloorErrors;
            // Do not infer a view direction from the teleport between routes.
            if (Delta.Size2D()>1. && Delta.Size2D()<180.) Camera.Check(*Player,Delta.GetSafeNormal2D().Rotation());
            UE_LOG(LogTemp,Display,TEXT("E2_CLIENT x=%.1f y=%.1f z=%.1f displays=%d views=%d clipped=%d floorErrors=%d"),
                Local.X,Local.Y,Local.Z,Displays,Camera.Views,Camera.Clipped,FloorErrors);
        }
    };

    struct FRun
    {
        FTimerHandle Timer;
        FViews Camera;
        int32 Leg=0,Frames=0,Failures=0,Blocked=0;
        double Along=0,LastTime=0;
        bool Started=false;
        struct FPath { double Lane,Half; bool Across; };
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            const FTransform Shop=PryorsElectronics::ShopTransform(&World);
            if (!Started)
            {
                Started=true;
                const int32 Displays=CountDisplays(World,Shop);
                UE_LOG(LogTemp,Display,TEXT("E2_TEST players=2 displays=%d"),Displays);
                if (Displays!=92) ++Failures;
                LastTime=World.GetTimeSeconds();
                return;
            }
            static constexpr FPath Paths[]={{0,1550,false},{-940,970,false},{940,970,false},{370,940,true},{-370,940,true}};
            const FPath Path=Paths[Leg%5];
            const double Speed=Leg<10 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=FMath::Min(Now-LastTime,.05);
            LastTime=Now;
            if (Dt<=0.) return;
            const double Travel=FMath::Min(2*Path.Half,Along+Speed*Dt);
            FRotator Looks[2];
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*((Leg/5)%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double U=Path.Lane+(I ? 50 : -50),V=Sign*(D-Path.Half);
                    return Shop.TransformPosition(Path.Across ? FVector(V,U,98) : FVector(U,V,98));
                };
                const FRotator Look=(Point(1)-Point(0)).Rotation();
                Looks[I]=Look;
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
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-4598)>10)
                {
                    if (Blocked++<12) UE_LOG(LogTemp,Warning,TEXT("E2_TEST blocked leg=%d player=%d at=%s expected=%s"),Leg,I,*At.ToString(),*Point(Travel).ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
            }
            // Both actors must be in the same step before tracing their views.
            for (int32 I=0;I<2;++I) Camera.Check(*Players[I],Looks[I]);
            ++Frames;
            Along=Travel;
            if (Along<2*Path.Half) return;
            UE_LOG(LogTemp,Display,TEXT("E2_TEST leg=%d speed=%.0f failures=%d blocked=%d camera=%d"),Leg,Speed,Failures+Camera.Clipped,Blocked,Camera.Clipped);
            Along=0;
            if (++Leg<20) return;
            UE_LOG(LogTemp,Display,TEXT("E2_RESULT frames=%d views=%d failures=%d retracted=%d minimumDepth=%.2f short=%d minimumClearance=%.2f"),
                Frames,Camera.Views,Failures+Camera.Clipped,Camera.Retracted,Camera.MinimumDepth,Camera.Short,Camera.MinimumClearance);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World)
    {
        if (World.GetNetMode()==NM_Client)
        {
            FTimerHandle Observer;
            const auto Guest=MakeShared<FGuest>();
            World.GetTimerManager().SetTimer(Observer,FTimerDelegate::CreateLambda([Guest,&World](){ Guest->Observe(World); }),.05f,true);
            return;
        }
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
