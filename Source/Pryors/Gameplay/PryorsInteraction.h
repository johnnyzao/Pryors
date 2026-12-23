#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;

// One ray for the displayed frame. Reach is measured separately from the pawn.
struct FPryorsInteractionRay
{
    explicit FPryorsInteractionRay(const APryorsCharacter& Runner);
    FVector Origin, Direction;
    static constexpr double Margin=6.;
    static constexpr double Depth=2000.;
    double Score(const FVector& Centre,const FVector& Extent,const FQuat& Rotation=FQuat::Identity) const;
};
