#pragma once

#include "CoreMinimal.h"

// TestZone centimetres. The mansion faces the village street on the west side of the test town.
// Keep the planning coordinates independent of the block's world origin.
namespace PryorsWatchmaker
{
    inline FVector At(FVector Local)
    {
        return FVector(-9650.-Local.Y,-4650.+Local.X,Local.Z);
    }

    inline FVector JewelleryTable()
    {
        return At({2938,540,90});
    }
}
