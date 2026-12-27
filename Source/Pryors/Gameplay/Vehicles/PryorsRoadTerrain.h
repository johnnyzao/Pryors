#pragma once

#include "Components/PrimitiveComponent.h"
#include "Engine/HitResult.h"

// Only the continuous sheet under the neighbourhood. Trees, buildings, fences,
// kerbs and ledges remain independent collision components on the same actor.
namespace PryorsRoadTerrain
{
    inline bool Field(const FHitResult& Hit)
    {
        static const FName Tag(TEXT("NeighbourhoodTerrain"));
        return Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(Tag);
    }

    inline bool Support(const FHitResult& Hit)
    {
        return Hit.ImpactNormal.Z>=.9 || (Hit.ImpactNormal.Z>=.75 && Field(Hit));
    }
}
