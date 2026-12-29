#include "PryorsValuables.h"

#if !UE_BUILD_SHIPPING
#include "PryorsConnection.h"
#include "UObject/ObjectKey.h"
#include "PryorsCharacter.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace PortoLootTest
{
    // Exercise the real use distance and line of sight without emptying all the shelves.
    struct FVisit
    {
        FTimerHandle Timer;
        TMap<FName,TArray<FVector>> Sites;
        TArray<FName> Order;
        FString Directory;
        int32 Index=0,Passed=0;
        bool bCapture=false;

        void Step(UWorld& World)
        {
            auto* PC=World.GetFirstPlayerController();
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || World.GetTimeSeconds()<4.) return;
            if (Index==Order.Num())
            {
                UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT visits=%d reachable_sites=%d"),Index,Passed);
                World.GetTimerManager().ClearTimer(Timer);
                return;
            }
            const FName Code=Order[Index];
            if (bCapture)
            {
                FScreenshotRequest::RequestScreenshot(Directory/(Code.ToString()+TEXT(".png")),false,false);
                ++Index;
                bCapture=false;
                return;
            }
            for (const FVector& Top:Sites.FindChecked(Code))
            {
                for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                {
                    if (!It->TableKind || FVector::DistSquared(It->GetActorLocation(),Top)>FMath::Square(32.)) continue;
                    for (int32 I=0;I<8;++I)
                    {
                        const FVector Side=Top+FRotator(0,I*45.,0).Vector()*114.;
                        FHitResult Hit;
                        FCollisionQueryParams Query(SCENE_QUERY_STAT(PortoLootVisit),false,Pawn);
                        if (!World.LineTraceSingleByChannel(Hit,Side+FVector(0,0,10),Side-FVector(0,0,145),ECC_Pawn,Query)
                            || Hit.ImpactPoint.Z>Top.Z-35.) continue;
                        const FVector At=Hit.ImpactPoint+FVector(0,0,96);
                        const FRotator Facing=(Top-At).Rotation();
                        if (!Pawn->TeleportTo(At,FRotator(0,Facing.Yaw,0)) || !It->CanReach(*Pawn)) continue;
                        Pawn->GetCharacterMovement()->StopMovementImmediately();
                        PC->SetControlRotation(FRotator(-25,Facing.Yaw,0));
                        ++Passed;
                        bCapture=true;
                        UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT visited=%s"),*Code.ToString());
                        return;
                    }
                }
            }
            UE_LOG(LogTemp,Warning,TEXT("PORTO_LOOT unreachable=%s"),*Code.ToString());
            ++Index;
        }
    };

    void Visit(UWorld& World,TMap<FName,TArray<FVector>>&& Sites,const FString& Directory)
    {
        auto Run=MakeShared<FVisit>();
        Run->Directory=Directory;
        Run->Sites=MoveTemp(Sites);
        Run->Sites.GetKeys(Run->Order);
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateWeakLambda(&World,
            [Run,&World](){Run->Step(World);}),.85f,true);
    }

    struct FRun
    {
        FTimerHandle Timer;
        TWeakObjectPtr<APryorsJewelleryCase> Target;
        TSet<FObjectKey> Seen;
        int32 Before=0;
        double TakeAt=0;

        void Step(UWorld& World)
        {
            if (World.GetNetMode()==NM_Client)
            {
                for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                {
                    if (!It->TableKind) continue;
                    const FObjectKey Key(*It);
                    if (It->GetRootComponent()->IsVisible()) Seen.Add(Key);
                    else if (Seen.Contains(Key))
                    {
                        UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT remote_removed kind=%d"),int32(It->TableKind));
                        World.GetTimerManager().ClearTimer(Timer);
                        return;
                    }
                }
                return;
            }
            auto* PC=Cast<APryorsPlayerController>(World.GetFirstPlayerController());
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || World.GetNumPlayerControllers()!=2) return;
            auto Units=[&](uint8 Kind)
            {
                int32 Count=0;
                for (const auto& Item:PC->SeizablePack()) if (Item.Kind==Kind) Count+=Item.Count;
                return Count;
            };
            if (!Target.IsValid())
            {
                for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                {
                    if (!It->TableKind || It->Stock.Num()!=1) continue;
                    const FVector P=It->GetActorLocation();
                    for (int32 I=0;I<8;++I)
                    {
                        const FVector Side=P+FRotator(0,I*45.,0).Vector()*108.;
                        FHitResult Hit;
                        if (!World.LineTraceSingleByChannel(Hit,Side+FVector(0,0,10),Side-FVector(0,0,145),ECC_Pawn)
                            || Hit.ImpactPoint.Z>P.Z-35.) continue;
                        const FVector At=Hit.ImpactPoint+FVector(0,0,96);
                        if (!Pawn->TeleportTo(At,(P-At).Rotation()) || !It->CanReach(*Pawn)) continue;
                        for (auto Controller=World.GetPlayerControllerIterator();Controller;++Controller)
                        {
                            auto* Other=Controller->Get();
                            if (!Other || Other==PC || !Other->GetPawn()) continue;
                            Other->GetPawn()->TeleportTo(At+(At-P).GetSafeNormal2D()*125.,(P-At).Rotation());
                        }
                        Target=*It;
                        Before=Units(It->TableKind);
                        TakeAt=World.GetTimeSeconds()+5.;
                        UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT reachable kind=%d"),int32(It->TableKind));
                        return;
                    }
                }
                UE_LOG(LogTemp,Error,TEXT("PORTO_LOOT no reachable target"));
                World.GetTimerManager().ClearTimer(Timer);
                return;
            }
            if (World.GetTimeSeconds()<TakeAt) return;
            auto* Item=Target.Get();
            PC->ServerEmptyShelf(Item);
            if (World.GetTimeSeconds()<TakeAt+3.) return;
            const int32 Delta=Units(Item->TableKind)-Before;
            UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT pickup kind=%d delta=%d empty=%d reachable=%d"),
                int32(Item->TableKind),Delta,int32(Item->Stock.IsEmpty()),int32(Item->CanReach(*Pawn)));
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World)
    {
        auto Run=MakeShared<FRun>();
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateWeakLambda(&World,
            [Run,&World](){Run->Step(World);}),.25f,true);
    }
}
#endif
