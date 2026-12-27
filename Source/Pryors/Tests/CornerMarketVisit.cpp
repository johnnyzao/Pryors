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

namespace CornerMarketVisit
{
    // One arrival on the pavement. Leave the normal controls, camera and stock in charge.
    static FDelayedAutoRegisterHelper Review(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("CornerMarketReview"))) return;
        static FDelegateHandle Handle;
        Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                World->GetMapName()!=TEXT("TestZone") || World->GetTimeSeconds()<2) return;
            const auto* State=World->GetGameState<APryorsGameState>();
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player || !State || !State->Block || !State->Block->Shop.bLab || !PC->FieldReady()) return;
            FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
            const FVector Street=FPryorsBlock::Origin+FVector(-10600,10230,104);
            if (!Player->TeleportTo(Street,FRotator(0,90,0))) return;
            Player->GetCharacterMovement()->StopMovementImmediately();
            PC->SetControlRotation(FRotator(7,90,0));
            UE_LOG(LogTemp,Display,TEXT("CORNER_MARKET arrival %s"),*Player->GetActorLocation().ToString());
        });
    });
}
#endif
