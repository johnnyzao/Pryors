#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace PryorsM1
{
    bool Build(UWorld& World, const FTransform& Site, const FName& Tag, TArray<FVector>& Points);
}
