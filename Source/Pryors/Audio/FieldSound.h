#pragma once
#include "CoreMinimal.h"

namespace PryorsPlantation { struct Command; }

namespace FieldSound
{
    enum class ECue : uint8 { Plant, Harvest, Clear, Press, Bag, Cash, Weapon, Object, Key, Cargo };
    void OnPlantation(AActor& Source, const PryorsPlantation::Command& Command, FVector At);
    void OnLoot(AActor& Source, uint8 Kind, FVector At);
    void Play(AActor& Source, ECue Cue, FVector At);
}
