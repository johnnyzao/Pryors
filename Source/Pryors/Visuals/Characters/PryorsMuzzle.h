#pragma once

#include "CoreMinimal.h"

class UStaticMeshComponent;

namespace PryorsMuzzle
{
    // Local cosmetic muzzle flash and world-space powder smoke. Design follows WeaponDesigns::Designs.
    bool VisibleBore(const UStaticMeshComponent& Gun,int32 Design);
    float LightScale(int32 Design,uint8 Kit);
    bool Emit(AActor* Owner,UStaticMeshComponent* Gun,int32 Design,FVector Origin,FVector Direction,uint8 Kit);
}
