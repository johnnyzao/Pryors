#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsFieldCache.h"
#include "PryorsElectronics.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

namespace ElectronicsVisit
{
    // Keep normal movement, the player's camera, both cases and their refills intact.
    static bool Stand(UWorld* World, double X=0, double Y=-10160, double Pitch=5, double Yaw=-90)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            World->GetMapName()!=TEXT("TestZone")) return false;
        const auto* State=World->GetGameState<APryorsGameState>();
        auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
        auto* Visitor=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Visitor || !State || !State->Block || !State->Block->Shop.bLab || !PC->FieldReady()) return false;
        if (!Visitor->TeleportTo(FPryorsBlock::Origin+FVector(X,Y,104),FRotator(0,Yaw,0))) return false;
        Visitor->GetCharacterMovement()->StopMovementImmediately();
        PC->SetControlRotation(FRotator(Pitch,Yaw,0));
        UE_LOG(LogTemp,Display,TEXT("ELECTRONICS_VISIT x=%.0f y=%.0f"),X,Y);
        return true;
    }

    static FAutoConsoleCommandWithWorldAndArgs Command(TEXT("Pryors.Electronics"),
        TEXT("Visit the electronics shop in the local TestZone."),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args,UWorld* World)
        {
            if (Args.IsEmpty()) Stand(World);
            else if (Args.Num()==4 && FParse::Param(FCommandLine::Get(),TEXT("HeistTest")))
            {
                const double X=FCString::Atod(*Args[0]),Y=FCString::Atod(*Args[1]);
                if (X>=-1750 && X<=1750 && Y>=-13800 && Y<=-9800)
                    Stand(World,X,Y,FCString::Atod(*Args[2]),FCString::Atod(*Args[3]));
            }
        }));

    // The local regression samples the real reticle, server stock and rendered components.
    // Aim correction only changes view rotation. E still goes through normal player input.
    static FAutoConsoleCommandWithWorldAndArgs Sample(TEXT("Pryors.ElectronicsInfo"),
        TEXT("Inspect the local electronics review in a Development test."),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args,UWorld* World)
        {
            if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                !FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) || World->GetMapName()!=TEXT("TestZone") || Args.IsEmpty()) return;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Body=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Body) return;
            if (Args.Num()==4)
            {
                const FVector Goal=FPryorsBlock::Origin+PryorsElectronics::Centre+
                    FVector(FCString::Atod(*Args[1]),FCString::Atod(*Args[2]),FCString::Atod(*Args[3]));
                FVector Here;
                FRotator Facing;
                PC->GetPlayerViewPoint(Here,Facing);
                const FVector Offset=Here-Body->GetActorLocation();
                const double Arm=FMath::Max(0.,-FVector::DotProduct(Offset,Facing.Vector()));
                PC->SetControlRotation((Goal-Here-Arm*Facing.Vector()).Rotation());
            }
            int32 Id=0,StockCount=0,Drawn=0;
            const auto* Near=APryorsFieldCache::Nearby(*Body,&Id);
            const auto* Entry=Near && Id ? Near->FindShown(Id) : nullptr;
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
            {
                if (!It->ElectronicsDisplay) continue;
                for (const auto& Product:It->Stock)
                    if (Product.Kind!=PryorsFieldGrid::Firewall) ++StockCount;
                TInlineComponentArray<UStaticMeshComponent*> Pieces(*It);
                for (const auto* Part:Pieces)
                    if (Part && Part->IsVisible() && Part->GetStaticMesh() &&
                        Part->GetStaticMesh()->GetName().StartsWith(TEXT("SM_Product_"))) ++Drawn;
            }
            UE_LOG(LogTemp,Display,TEXT("ELECTRONICS_SAMPLE %s display=%d item=%d kind=%d stock=%d drawn=%d"),
                *Args[0],Near ? int32(Near->ElectronicsDisplay) : 0,Id,Entry ? int32(Entry->Kind) : 0,StockCount,Drawn);
        }));

    static FDelayedAutoRegisterHelper Review(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("ElectronicsReview"))) return;
        static FDelegateHandle Handle;
        Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (World && World->GetTimeSeconds()>2 && Stand(World))
                FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
        });
    });
}
#endif
