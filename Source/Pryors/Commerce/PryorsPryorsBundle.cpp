#include "PryorsPryorsBundle.h"

#if WITH_EDITOR && UE_BUILD_DEVELOPMENT
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PryorsOnline.h"
#endif

bool PryorsSC::CanWearPryors(const FCommerce* Wallet)
{
    if (Wallet) return Wallet->Owns(PryorsBundleId);
    if (Get().Owns(PryorsBundleId)) return true;
#if WITH_EDITOR && UE_BUILD_DEVELOPMENT
    // Local art review in the editor game only. Never change wallet or store eligibility.
    static const bool bLocalReview = []()
    {
        FString Profile;
        return FParse::Param(FCommandLine::Get(), TEXT("game")) &&
            !FParse::Param(FCommandLine::Get(), TEXT("PryorsOnline")) &&
            !FParse::Value(FCommandLine::Get(), TEXT("SCProfile="), Profile) &&
            FPaths::FileExists(FPaths::ProjectSavedDir() / TEXT("Development/PryorsFinishes.enabled"));
    }();
    if (!bLocalReview || PryorsOnline::On() || !GEngine || !GEngine->GameViewport) return false;
    const UWorld* World = GEngine->GameViewport->GetWorld();
    return World && World->GetNetMode() == NM_Standalone;
#else
    return false;
#endif
}
