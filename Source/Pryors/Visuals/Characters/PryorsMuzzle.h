#pragma once

#include "CoreMinimal.h"

class UStaticMesh;
class UStaticMeshComponent;

namespace PryorsMuzzle
{
    // Local cosmetic muzzle flash and world-space powder smoke. Design follows WeaponDesigns::Designs.
    bool VisibleBore(const UStaticMeshComponent& Gun,int32 Design);
    // Body is the model in the hand: a level without its suppressor flashes in full.
    float LightScale(int32 Design,uint8 Kit,const UStaticMesh* Body);
    bool Emit(AActor* Owner,UStaticMeshComponent* Gun,int32 Design,FVector Origin,FVector Direction,uint8 Kit);
}
