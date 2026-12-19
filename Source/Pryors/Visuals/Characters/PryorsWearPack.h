#pragma once

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsWearPack.generated.h"

class APryorsCharacter;

namespace PryorsWearPack
{
    void Apply(APryorsCharacter* Runner, uint8 Id);
}

// The duffel bag: worn across the body, with its strap over the left shoulder and under the right arm.
// The bag is fixed to one bone, like the ends of the strap, so the clips never leave it.
// The strap is a skinned part with one shape per street body. Assets/Equipamento/Mochilas/Duffel.
UCLASS()
class UPryorsDuffelPart : public UStaticMeshComponent
{
    GENERATED_BODY()
public:
    static constexpr const TCHAR* Mount=TEXT("spine_04");
    UPryorsDuffelPart();
    void Dress(USkeletalMeshComponent& InBody);
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
    void Fit(USkeletalMeshComponent& Driver);

    TWeakObjectPtr<USkeletalMeshComponent> Body;
    TWeakObjectPtr<USkeletalMeshComponent> Strap;
};
