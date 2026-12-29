#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsSwimRules.h"
#include "PryorsSwimMovement.generated.h"

// Both city levels use a non-colliding sheet, with no physics volume underneath.
// Run the surface constraint inside each predicted move, including server replays.
UCLASS()
class UPryorsSwimMovement : public UCharacterMovementComponent
{
    GENERATED_BODY()
public:
    virtual void OnRegister() override;
    bool NeedsRecovery() const;
    double Surface() const { return Water.Surface; }
protected:
    virtual void UpdateCharacterStateBeforeMovement(float DeltaSeconds) override;
    virtual void UpdateCharacterStateAfterMovement(float DeltaSeconds) override;
    virtual void PhysSwimming(float DeltaTime,int32 Iterations) override;
    virtual float SlideAlongSurface(const FVector& Delta,float Time,const FVector& Normal,
        FHitResult& Hit,bool bHandleImpact) override;
private:
    PryorsSwim::FSheet Water;
    bool Eligible() const;
    void CheckWater();
};
