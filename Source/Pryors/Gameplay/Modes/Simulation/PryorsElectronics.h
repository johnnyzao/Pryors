#pragma once

#include "CoreMinimal.h"

class APryorsFieldCache;
class APryorsGameMode;
class APryorsCharacter;
struct FPryorsInteractionRay;

namespace PryorsElectronics
{
    // One-based numbers. Zero belongs to all other loot.
    inline constexpr uint8 Computers=1, Phones=2;
    inline const FVector Centre(0,-12100,0);
    FTransform ShopTransform(const UWorld* World);
    void Build(APryorsGameMode& GM);
    void Stock(APryorsGameMode& GM,APryorsFieldCache& Display);
}
