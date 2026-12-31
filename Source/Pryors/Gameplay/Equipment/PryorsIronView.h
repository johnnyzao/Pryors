#pragma once

#include "CoreMinimal.h"

namespace PryorsIron
{
    // Reconstruct from the eye and the approved camera arm on both ends of a shot.
    FVector Lens(UWorld& World,const AActor* Owner,const FVector& Eye,const FRotator& Look,
        const FVector& Shoulder,float Offset,float Side,float Alpha);
}
