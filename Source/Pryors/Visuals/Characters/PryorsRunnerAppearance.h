#pragma once

#include "CoreMinimal.h"

class USkeletalMeshComponent;
class UCameraComponent;

namespace PryorsRunnerAppearance
{
    int32 Atelier(UCameraComponent* Camera);
    void UpdateOwnerVisibility(USkeletalMeshComponent& Rig);
}
