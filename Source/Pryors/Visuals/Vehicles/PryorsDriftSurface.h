#pragma once

#include "CoreMinimal.h"

struct FHitResult;

namespace PryorsDrift
{
    enum class EFloor : uint8 { Asphalt, Cobbles, Dirt, Sand, Grass };

    // Resolve the ground contacted by a wheel. Component tags take precedence
    // so map fixtures can state their intended floor explicitly.
    EFloor Resolve(const FHitResult& Hit);
}
