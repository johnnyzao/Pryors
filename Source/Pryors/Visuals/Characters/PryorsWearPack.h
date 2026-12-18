#pragma once

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsWearPack.generated.h"

class APryorsCharacter;

namespace PryorsWearPack
{
    void Apply(APryorsCharacter* Runner, uint8 Id);
}

// The backpack hangs from the shoulders: it follows the chest (spine_05) and swings its bottom
// back on a hinge across the top of the straps when the hips come back towards it (crouch, aim),
// so the pelvis and thighs never pass through it.
UCLASS()
class UPryorsWearPackPart : public UStaticMeshComponent
{
    GENERATED_BODY()
public:
    UPryorsWearPackPart();
    void Bind(USkeletalMeshComponent* InBody);
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

    // Hinge angle (degrees) for the pelvis offset along the back axis, in the chest frame.
    static float SwingFor(float PelvisBack);

private:
    TWeakObjectPtr<USkeletalMeshComponent> Body;
    int32 Chest=INDEX_NONE;
    int32 Pelvis=INDEX_NONE;
    FTransform ChestRef;
    FVector PelvisRef=FVector::ZeroVector;
};
