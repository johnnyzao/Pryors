#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoHotelT3Test
{
    static int32 CameraFailures(UWorld& World,APryorsCharacter* Pawn,const FRotator& Look)
    {
        int32 Errors=0;
        const auto* Body=CastChecked<UPryorsBodyMesh>(Pawn->GetMesh());
        const FVector Eye=Pawn->GetActorLocation()+FVector(0,0,68);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(T3Camera),false,Pawn);
        for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,Pawn,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || Offset.Y*Side<-1 || Offset.X>.1 ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Errors;
        }
        return Errors;
    }

    void Observe(UWorld& World,const FTransform& Site)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Site,Previous=FVector::ZeroVector]() mutable
        {
            auto* PC=World.GetFirstPlayerController();
            if (!PC) return;
            auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn());
            if (!Pawn) return;
            const FVector Local=Site.InverseTransformPosition(Pawn->GetActorLocation());
            const FVector Delta=Local-Previous;
            Previous=Local;
            if (FMath::Abs(Local.X)>=1600 || Local.Y<=-300 || Local.Y>=3000) return;
            const bool bMoving=Delta.Size2D()>1 && Delta.Size2D()<180;
            const int32 Errors=bMoving ? CameraFailures(World,Pawn,Site.TransformVectorNoScale(Delta.GetSafeNormal2D()).Rotation()) : 0;
            UE_LOG(LogTemp,Display,TEXT("T3_CLIENT %.1f %.1f %.1f views=%d clipped=%d"),Local.X,Local.Y,Local.Z,bMoving ? 4 : 0,Errors);
        }),.05f,true);
    }

    struct FLane
    {
        double X, Start, End, FloorA, FloorB;
    };

    // Each run starts with an assisted placement. Only character movement advances a leg.
    struct FTrial
    {
        FTimerHandle Timer;
        FTransform Site;
        int32 Leg=0, Views=0, Failures=0;
        double Travel=0, LastTime=0, HoldUntil=0;
        bool bPlaced=false;
        void Tick(UWorld& World)
        {
            TArray<APryorsCharacter*> Pawns;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Pawns.Add(Pawn);
            if (Pawns.Num()!=2) return;
            static constexpr FLane Routes[]={
                {0,-150,1150,-177,0},{-1050,2310,2810,0,2},{1050,2310,2810,0,-8},
                {-1000,1510,2300,0,335},{1000,1510,2300,0,335},
                {-375,1240,450,335,335},{350,1240,2160,335,335},
                {1000,1510,2300,335,670},{-1000,1510,2300,670,1005},
                {1125,1240,450,1005,1005}};
            constexpr int32 Count=UE_ARRAY_COUNT(Routes);
            const FLane& Lane=Routes[Leg%Count];
            const double Speed=Leg<2*Count ? 250. : 600.;
            const double Length=FMath::Abs(Lane.End-Lane.Start);
            const double Now=World.GetTimeSeconds();
            const double Dt=FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            if (Now<HoldUntil) return;
            if (Travel>=Length)
            {
                Travel=0;
                bPlaced=false;
                UE_LOG(LogTemp,Display,TEXT("T3 leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
                if (++Leg==4*Count)
                {
                    UE_LOG(LogTemp,Display,TEXT("T3_RESULT legs=%d views=%d failures=%d"),Leg,Views,Failures);
                    World.GetTimerManager().ClearTimer(Timer);
                }
                return;
            }
            const double Next=FMath::Min(Length,Travel+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                APryorsCharacter* Pawn=Pawns[I];
                const bool Reverse=(I==1)!=bool((Leg/Count)%2);
                const double Start=Reverse ? Lane.End : Lane.Start, End=Reverse ? Lane.Start : Lane.End;
                const double X=Lane.X+(I ? 58. : -58.);
                const FVector Direction=Site.TransformVectorNoScale(FVector(0,End>Start ? 1 : -1,0));
                const FRotator Look=Direction.Rotation();
                auto* Move=Pawn->GetCharacterMovement();
                if (!bPlaced)
                {
                    Move->StopMovementImmediately();
                    const double Ground=Reverse ? Lane.FloorB : Lane.FloorA;
                    Pawn->SetActorLocationAndRotation(Site.TransformPosition(FVector(X,Start,Ground+95)),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Pawn->GetController()->SetControlRotation(Look);
                    Move->SetMovementMode(MOVE_Walking);
                    Move->FindFloor(Pawn->GetActorLocation(),Move->CurrentFloor,false);
                    continue;
                }
                Move->SetMovementMode(MOVE_Walking);
                Move->MoveSmooth(Direction*Speed,float((Next-Travel)/Speed));
                Move->StopMovementImmediately();
                const FVector At=Pawn->GetActorLocation();
                const FVector Local=Site.InverseTransformPosition(At);
                const double Expected=FMath::Lerp(Start,End,Next/Length);
                if (FMath::Abs(Local.Y-Expected)>18 || FMath::Abs(Local.X-X)>12 ||
                    (Next==Length && FMath::Abs(Local.Z-94-(Reverse ? Lane.FloorA : Lane.FloorB))>14))
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("T3 blocked leg=%d pawn=%d at=%s"),Leg,I,*Local.ToString());
                    ++Failures;
                }
                Failures+=CameraFailures(World,Pawn,Look);
                Views+=4;
            }
            if (!bPlaced)
            {
                bPlaced=true;
                HoldUntil=Now+.5;
                return;
            }
            Travel=Next;
            if (Travel>=Length) HoldUntil=Now+.5;
        }
    };
    void Start(UWorld& World,const FTransform& Site)
    {
        auto Trial=MakeShared<FTrial>();
        Trial->Site=Site;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Trial->Timer,FTimerDelegate::CreateLambda([Trial,&World](){Trial->Tick(World);}),.01f,Params);
    }
}
#endif
