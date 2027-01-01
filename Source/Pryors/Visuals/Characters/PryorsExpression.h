#pragma once

#include "CoreMinimal.h"

class USkeletalMeshComponent;
enum class EPryorsMood : uint8 { Rest, Wary, Contempt, Smirk, Flinch };

namespace PryorsExpression
{
    bool Available(const USkeletalMeshComponent& Rig);
    void Apply(USkeletalMeshComponent& Rig, const TMap<EPryorsMood,float>& Weights, float Blink, FVector2f Gaze);
}
