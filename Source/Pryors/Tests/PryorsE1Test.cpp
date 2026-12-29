#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "Heists/PryorsE1.h"
#include "PryorsPerspective.h"
#include "PryorsFieldCache.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PryorsE1Test
{
    // Apply the wall-angle test from PryorsWalkthrough on both peers. A short boom
    // can remain safely out to the side when another player crosses the shoulder.
    static int32 CheckViews(UWorld& World,APryorsCharacter& Player,const FRotator& Look,double& MinClearance)
    {
        int32 Errors=0;
        const FVector Eye=Player.GetActorLocation()+FVector(0,0,68);
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player.GetMesh());
        for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,&Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            const FVector Local=Look.UnrotateVector(Lens-Eye);
            const double Clearance=FVector2D(Local.Y,Local.Z).Size();
            if (Local.X>-55.) MinClearance=FMath::Min(MinClearance,Clearance);
            const FCollisionQueryParams Query(SCENE_QUERY_STAT(E1Camera),false,&Player);
            FHitResult Hit;
            const bool Occluded=World.LineTraceSingleByChannel(Hit,Eye,Lens,ECC_Camera,Query);
            if (Lens.ContainsNaN() || !Actual.Equals(Look) || Local.Y*Side<-.1 || Local.X>.1 ||
                (Local.X>-55. && Clearance<20.) || Occluded)
            {
                UE_LOG(LogTemp,Warning,TEXT("E1_CAMERA eye=%s side=%.0f aim=%.0f local=%s hit=%s"),
                    *Eye.ToString(),Side,Aim,*Local.ToString(),*GetNameSafe(Hit.GetActor()));
                ++Errors;
            }
        }
        return Errors;
    }

    struct FRun : TSharedFromThis<FRun>
    {
        FTimerHandle Timer;
        int32 Leg=0,Frames=0,Failures=0,Views=0,Blocked=0,Clipped=0;
        double Along=0,LastTime=0,MinClearance=MAX_dbl;
        bool Started=false;
        struct FPath { double Lane,Half; bool Across; };
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) { LastTime=0; return; }
            const FTransform Shop=PryorsE1::Floor(&World);
            if (!Started)
            {
                Started=true;
                int32 Displays=0;
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                    if (It->ElectronicsDisplay && FVector::Dist(It->GetActorLocation(),Shop.GetLocation())<2000) ++Displays;
                UE_LOG(LogTemp,Display,TEXT("E1_TEST players=2 displays=%d"),Displays);
                if (Displays!=92) ++Failures;
            }
            static constexpr FPath Paths[]={{0,1750,false},{-1100,800,false},{1100,800,false},{310,1100,true},{-310,1100,true}};
            const FPath Path=Paths[Leg%5];
            const double Speed=Leg<10 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=LastTime>0 ? FMath::Clamp(Now-LastTime,0.,.04) : .01;
            LastTime=Now;
            if (Dt<=0) return;
            const double Travel=FMath::Min(2*Path.Half,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*((Leg/5)%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double U=Path.Lane+(I ? 50 : -50),V=Sign*(D-Path.Half)-(Leg%5==0 ? 500. : 0.);
                    const FVector Target=Shop.TransformPosition(Path.Across ? FVector(V,U,98) : FVector(U,V,98));
                    FHitResult FloorHit;
                    FCollisionQueryParams Trace(SCENE_QUERY_STAT(E1Floor),false,Player);
                    for (auto* Other:Players) Trace.AddIgnoredActor(Other);
                    if (World.LineTraceSingleByChannel(FloorHit,Target+FVector(0,0,50),Target-FVector(0,0,300),ECC_Visibility,Trace))
                        return FloorHit.ImpactPoint+FVector(0,0,98);
                    ++Failures;
                    return Target;
                };
                FRotator Look=(Point(1)-Point(0)).Rotation();
                Look.Pitch=0;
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
                const FVector Expected=Point(Travel);
                if (FVector::Dist2D(At,Expected)>12 || FMath::Abs(At.Z-Expected.Z)>12)
                {
                    if (Blocked++<12) UE_LOG(LogTemp,Warning,TEXT("E1_TEST blocked leg=%d player=%d at=%s expected=%s"),Leg,I,*At.ToString(),*Expected.ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                const int32 Errors=CheckViews(World,*Player,Look,MinClearance);
                Clipped+=Errors;
                Failures+=Errors;
                Views+=4;
            }
            ++Frames;
            Along=Travel;
            if (Along<2*Path.Half) return;
            UE_LOG(LogTemp,Display,TEXT("E1_TEST leg=%d speed=%.0f failures=%d blocked=%d camera=%d"),Leg,Speed,Failures,Blocked,Clipped);
            Along=0;
            if (++Leg<20) return;
            UE_LOG(LogTemp,Display,TEXT("E1_RESULT frames=%d views=%d failures=%d nearClearance=%.2f"),
                Frames,Views,Failures,MinClearance==MAX_dbl ? -1. : MinClearance);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World)
    {
        if (World.GetNetMode()==NM_Client)
        {
            FTimerHandle Observer;
            World.GetTimerManager().SetTimer(Observer,FTimerDelegate::CreateLambda([&World]()
            {
                const FTransform Site=PryorsE1::Floor(&World);
                for (TActorIterator<APryorsCharacter> It(&World);It;++It)
                {
                    if (!It->GetPlayerState()) continue;
                    const FVector At=It->GetActorLocation();
                    const FVector P=Site.InverseTransformPosition(At);
                    if (FMath::Abs(P.X)>1250 || P.Y < -2300 || P.Y>1300 || FMath::Abs(P.Z-98)>150) continue;
                    const FRotator Look(0,It->GetActorRotation().Yaw,0);
                    double MinClearance=MAX_dbl;
                    const int32 Blocked=CheckViews(World,**It,Look,MinClearance);
                    FHitResult Floor;
                    FCollisionQueryParams Ground(SCENE_QUERY_STAT(E1GuestFloor),false,*It);
                    const double Height=World.LineTraceSingleByChannel(Floor,At,At-FVector(0,0,180),ECC_Visibility,Ground)
                        ? At.Z-Floor.ImpactPoint.Z : -1.;
                    UE_LOG(LogTemp,Display,TEXT("E1_GUEST local=%d x=%.1f y=%.1f z=%.1f views=4 blocked=%d height=%.1f nearClearance=%.2f"),
                        int32(It->IsLocallyControlled()),P.X,P.Y,P.Z,Blocked,Height,MinClearance==MAX_dbl ? -1. : MinClearance);
                }
            }),.1f,true);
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
