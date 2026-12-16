#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace PryorsPort
{
    // Build the same static dressing in each copy of the Baía world.
    void Build(UWorld* World);
    bool AtQuay(const FVector& Position);
    FVector Destination();
}
