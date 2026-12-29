#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsInkBody.generated.h"

class APryorsCharacter;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPoseableMeshComponent;
class UStaticMeshComponent;

// The body turns to ink and runs to the ground when the player enters noclip, and rises from it on the way back.
// Effect "Runs", chosen by the player on 29 December 2026. Every machine draws its own and nothing is replicated:
// the replicated movement mode starts it. A dedicated server never draws it. Material and drop: Assets/Effects/InkBody.
UCLASS(NotPlaceable,Transient)
class APryorsInkBody : public AActor
{
    GENERATED_BODY()
public:
    static constexpr float Length=.8f;
    APryorsInkBody();
    // Out hides the player and leaves the ink behind. In brings the player back out of it.
    static void Play(APryorsCharacter& Runner,bool bOut,float Rate=1.f);
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
    struct FPart { TWeakObjectPtr<class USceneComponent> Source; TWeakObjectPtr<class UMeshComponent> Ink,Skin; };
    struct FDrop { FVector At,Speed; float Size=0,From=0; bool bGone=false; };
    TWeakObjectPtr<APryorsCharacter> Runner;
    TArray<FPart> Parts;
    TArray<FDrop> Drops;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Paint;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Pool;
    UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Beads;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Puddle;
    FVector Feet=FVector::ZeroVector;
    float Age=0,Rate=1,Floor=0;
    uint8 KeptTick=0;
    bool bOut=true,bShown=true,bFloor=false;

    void Gather(APryorsCharacter& Who,class UMaterialInterface& Look);
    void Follow();
    void Show(bool bBody);
    void MoveDrops(float Dt,float T);
};
