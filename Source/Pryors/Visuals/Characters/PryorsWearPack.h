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
// The strap is a skinned part with one shape per street body. Assets/Equipment/Backpacks/Duffel.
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
    void Follow(const APryorsCharacter& Runner,float DeltaTime);
    // Share of the full swing, with a late and slightly loose follow.
    double Swing=0,SwingSpeed=0,Hang=0;
    float Low=0.f;               // Crouched.
    float NextFit=0.f;           // Seconds until the next look for a change of body.
    bool bHangLeft=false,bFittedRaven=false;

    TWeakObjectPtr<USkeletalMeshComponent> Body;
    TWeakObjectPtr<USkeletalMeshComponent> Strap;
};
