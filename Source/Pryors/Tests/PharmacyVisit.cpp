#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

namespace PharmacyReview
{
    // One visit on an explicitly requested local launch. Leave the regular TestZone spawn unchanged.
    static FDelayedAutoRegisterHelper RegisterVisit(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("PharmacyReview"))) return;
        static FDelegateHandle VisitHandle;
        VisitHandle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                World->GetMapName()!=TEXT("TestZone") || World->GetTimeSeconds()<2.) return;
            const auto* State=World->GetGameState<APryorsGameState>();
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Runner || !State || !State->Block || !State->Block->Shop.bLab || !PC->FieldReady()) return;
            const FVector Street=FPryorsBlock::Origin+FVector(10255,10430,101);
            if (!Runner->TeleportTo(Street,FRotator(0,101,0))) return;
            Runner->GetCharacterMovement()->StopMovementImmediately();
            PC->SetControlRotation(FRotator(8,101,0));
            FWorldDelegates::OnWorldPostActorTick.Remove(VisitHandle);
            UE_LOG(LogTemp,Display,TEXT("PHARMACY_REVIEW facing the shop from the avenue"));
        });
    });
}
#endif
