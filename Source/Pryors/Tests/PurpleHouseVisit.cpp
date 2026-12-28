#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

namespace PurpleHouseReview
{
    // Frame the entrance once, leaving the key, door and loot in their actual states.
    static bool Visit(UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            World->GetMapName()!=TEXT("TestZone")) return false;
        const auto* State=World->GetGameState<APryorsGameState>();
        auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
        auto* Visitor=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Visitor || !State || !State->Block || !State->Block->Shop.bLab || !PC->FieldReady()) return false;
        const FRotator Facing(0,115,0);
        const FVector Street=FPryorsBlock::Origin+FVector(-6327,2042,101);
        if (!Visitor->TeleportTo(Street,Facing)) return false;
        Visitor->GetCharacterMovement()->StopMovementImmediately();
        PC->SetControlRotation(FRotator(8,Facing.Yaw,0));
        UE_LOG(LogTemp,Display,TEXT("PURPLE_HOUSE at the entrance"));
        return true;
    }

    static FAutoConsoleCommandWithWorld Command(TEXT("Pryors.PurpleHouse"),
        TEXT("Visit the purple-key villa in the local TestZone."),
        FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World){ Visit(World); }));

    static FDelayedAutoRegisterHelper RegisterReview(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("PurpleHouseReview"))) return;
        static FDelegateHandle Handle;
        Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (World && World->GetTimeSeconds()>2 && Visit(World))
                FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
        });
    });
}
#endif
