#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoW1Test
{
    static int32 CheckViews(UWorld& World,APryorsCharacter& Player,const FRotator& Look)
    {
        int32 Errors=0;
        const FVector Eye=Player.GetActorLocation()+FVector(0,0,68);
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player.GetMesh());
        FCollisionQueryParams Query(SCENE_QUERY_STAT(W1Camera),false,&Player);
        for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,&Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || !Actual.Equals(Look) || Offset.Y*Side<-.1 || Offset.X>.1 ||
                (Offset.X>-55. && FVector2D(Offset.Y,Offset.Z).Size()<20.) ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Errors;
        }
        return Errors;
    }

    // Observe the autonomous proxy only. Never place or steer it on the client.
    void Observe(UWorld& World,const FTransform& Site)
    {
        FTimerHandle Timer;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Site,Previous=FVector::ZeroVector]() mutable
        {
            auto* PC=World.GetFirstPlayerController();
            if (!PC) return;
            auto* Player=Cast<APryorsCharacter>(PC->GetPawn());
            if (!Player || Player->GetLocalRole()!=ROLE_AutonomousProxy) return;
            const FVector At=Player->GetActorLocation();
            const FVector Local=Site.InverseTransformPosition(At);
            const FVector Delta=At-Previous;
            Previous=At;
            if (FMath::Abs(Local.X)>1050 || Local.Y<-1250 || Local.Y>1000) return;
            FFindFloorResult Floor;
            Player->GetCharacterMovement()->FindFloor(At,Floor,false);
            const auto* Surface=Floor.HitResult.GetComponent();
            const double Height=Floor.HitResult.ImpactPoint.Z-Site.GetLocation().Z;
            const double Grade=FMath::Max(0.,-1000.-Local.Y)*.051;
            const bool bSupported=Floor.IsWalkableFloor() && Surface && Surface->GetMobility()==EComponentMobility::Static &&
                FMath::Abs(Height-Grade)<3. && FMath::Abs(Local.Z-Height-Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())<10.;
            const bool bMoving=Delta.Size2D()>1. && Delta.Size2D()<180.;
            const int32 Errors=bMoving ? CheckViews(World,*Player,Delta.GetSafeNormal2D().Rotation()) : 0;
            UE_LOG(LogTemp,Display,TEXT("W1_CLIENT x=%.1f y=%.1f z=%.1f floor=%d surface=%s base=%s views=%d clipped=%d"),
                Local.X,Local.Y,Local.Z,int32(bSupported),*GetNameSafe(Surface),*GetNameSafe(Player->GetMovementBaseObject()),bMoving ? 4 : 0,Errors);
        }),.025f,Params);
    }

    struct FRun : TSharedFromThis<FRun>
    {
        FTimerHandle Timer;
        int32 Leg=0,Frames=0,Failures=0,Views=0;
        double Along=0,LastTime=0,HoldUntil=0;
        bool bPlaced=false;
        FTransform Shop;
        struct FPath { double Lane,Middle,Half; bool Across; };
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            if (!Players[0]->IsLocallyControlled()) Players.Swap(0,1);
            static constexpr FPath Paths[]={
                {0,-720,490,false}, {-205,0,732,true}, {-680,0,732,true},
                {504,0,190,false}, {-504,0,190,false}, {430,465,270,false}, {-430,465,270,false},
                {736,615,180,true}, {736,-615,180,true}
            };
            constexpr int32 Count=UE_ARRAY_COUNT(Paths);
            const FPath Path=Paths[Leg%Count];
            const double Speed=Leg<2*Count ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            if (Now<HoldUntil) return;
            if (Along>=2*Path.Half)
            {
                UE_LOG(LogTemp,Display,TEXT("W1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
                Along=0;
                bPlaced=false;
                if (++Leg==4*Count)
                {
                    UE_LOG(LogTemp,Display,TEXT("W1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
                    World.GetTimerManager().ClearTimer(Timer);
                }
                return;
            }
            const double Travel=FMath::Min(2*Path.Half,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*((Leg/Count)%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double U=Path.Lane+(I ? 50 : -50),V=Path.Middle+Sign*(D-Path.Half);
                    const double Z=94.+(!Path.Across && V<-1000 ? (-1000.-V)*.051 : 0.);
                    return Shop.TransformPosition(Path.Across ? FVector(V,U,Z) : FVector(U,V,Z));
                };
                const FRotator Look=(Point(1)-Point(0)).GetSafeNormal2D().Rotation();
                auto* Movement=Player->GetCharacterMovement();
                if (!bPlaced)
                {
                    Movement->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Point(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                    Movement->SetMovementMode(MOVE_Walking);
                    Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                    continue;
                }
                Movement->SetMovementMode(MOVE_Walking);
                Movement->MoveSmooth(Look.Vector()*Speed,float((Travel-Along)/Speed));
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Point(Travel).Z)>10)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("W1_TEST blocked leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                Failures+=CheckViews(World,*Player,Look);
                Views+=4;
            }
            if (!bPlaced)
            {
                bPlaced=true;
                HoldUntil=Now+.4;
                return;
            }
            ++Frames;
            Along=Travel;
            if (Along>=2*Path.Half) HoldUntil=Now+.4;
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        const auto Run=MakeShared<FRun>();
        Run->Shop=Site;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,
            Params);
    }
}
#endif
