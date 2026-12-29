#include "PryorsFunicular.h"
#if !UE_BUILD_SHIPPING
#include "PryorsCharacter.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace GuindaisTest
{
    // Board at opposite ends, leave, reboard and ride back. Only placement on the
    // initial platform uses teleportation. The character movement base carries the ride.
    struct FPassenger
    {
        TWeakObjectPtr<APryorsCharacter> Pawn;
        TWeakObjectPtr<UBoxComponent> Deck;
        int32 Stage=0;
        int32 Rides=0;
        double StartX=0;
        bool Step(APryorsFunicular& Line,int32 Index)
        {
            auto* P=Pawn.Get();
            if(!P) return false;
            const auto Frame=Line.GetActorTransform();
            auto* Move=P->GetCharacterMovement();
            auto Local=Frame.InverseTransformPosition(P->GetActorLocation());
            if(Stage==0)
            {
                StartX=Index*2400.;
                const double Z=Index*600.+P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+3.;
                Move->StopMovementImmediately();
                P->SetActorLocation(Frame.TransformPosition(FVector(StartX,285,Z)),false,nullptr,ETeleportType::TeleportPhysics);
                Move->SetMovementMode(MOVE_Walking);
                Stage=1;
                return true;
            }
            if(Stage==5) return true;
            if(Stage==2)
            {
                if(!Deck.IsValid() || P->GetMovementBaseObject()!=Deck.Get()) return false;
                const auto Relative=Deck->GetComponentTransform().InverseTransformPosition(P->GetActorLocation());
                if(FMath::Abs(Relative.X)>55. || FMath::Abs(Relative.Y)>100.) return false;
                if(FMath::Abs(Local.X-StartX)<2350.) return true;
                Stage=3;
            }
            if(Stage==3 && Local.Y>258.)
            {
                if(P->GetMovementBaseObject()==Deck.Get() || !Move->IsMovingOnGround()) return false;
                StartX=2400.-StartX;
                if(FMath::Abs(StartX-Local.X)>45.) return false;
                ++Rides;
                Stage=Rides==2?5:1;
                return true;
            }
            if(Stage==1 && Local.Y<60.)
            {
                Deck=Cast<UBoxComponent>(P->GetMovementBaseObject());
                if(!Deck.IsValid() || Deck->GetOwner()!=&Line || !Deck->IsNameStableForNetworking()) return false;
                Move->StopMovementImmediately();
                Stage=2;
                return true;
            }
            const auto Velocity=Frame.TransformVectorNoScale(FVector(0,Stage==1?-175:175,0));
            Move->FindFloor(P->GetActorLocation(),Move->CurrentFloor,false);
            Move->SetBaseFromFloor(Move->CurrentFloor);
            Move->MoveSmooth(Velocity,FMath::Min(.04f,Line.GetWorld()->GetDeltaSeconds()));
            Move->StopMovementImmediately();
            return true;
        }
    };

    void Start(APryorsFunicular& Line)
    {
        if(!Line.HasAuthority()) return;
        auto& World=*Line.GetWorld();
        const int32 Count=World.GetNetMode()==NM_Standalone?1:2;
        auto Timer=MakeShared<FTimerHandle>();
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=2.f;
        World.GetTimerManager().SetTimer(*Timer,FTimerDelegate::CreateWeakLambda(&Line,
            [&World,&Line,Timer,Count,StartTime=World.GetTimeSeconds(),Riders=TArray<FPassenger>()]() mutable
        {
            if(Riders.Num()<Count)
            {
                Riders.Reset();
                for(auto It=World.GetPlayerControllerIterator();It && Riders.Num()<Count;++It)
                    if(auto* Player=Cast<APryorsCharacter>(It->Get()->GetPawn()))
                        Riders.AddDefaulted_GetRef().Pawn=Player;
            }
            bool Failed=World.GetTimeSeconds()-StartTime>100.;
            int32 Total=0;
            if(Riders.Num()==Count)
                for(int32 I=0;I<Count;++I)
                {
                    if(!Riders[I].Step(Line,I)) Failed=true;
                    Total+=Riders[I].Rides;
                }
            if(Failed || Total==Count*2)
            {
                UE_LOG(LogTemp,Display,TEXT("GUINDAIS_RESULT %s passengers=%d completed=%d"),
                    Failed?TEXT("FAIL"):TEXT("PASS"),Riders.Num(),Total);
                World.GetTimerManager().ClearTimer(*Timer);
            }
        }),.01f,Params);
    }
}
#endif
