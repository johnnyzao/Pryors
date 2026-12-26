#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsLift.generated.h"

class UBoxComponent;
class UMaterialInstanceDynamic;

// One end of the lift between a yard and its basement: cabin, both pairs of doors, number and shaft.
// The two ends stand apart in the world. Around the cabin they look the same while it passes from one to the other,
// so whoever rides sees a single way down. Its axes are the ones of the approved model, in centimetres:
// front towards +X at zero, floor of the landing at Z 0.
UCLASS(NotBlueprintable,NotPlaceable)
class APryorsLift : public AActor
{
    GENERATED_BODY()
public:
    // How far the cabin goes, and how deep it is when it passes to the other end: past everything that tells them apart.
    static constexpr double Travel=450,Cut=230;
    static constexpr float DoorSeconds=.9f,RideSeconds=4;

    APryorsLift();
    static APryorsLift* Build(UWorld& World,const FTransform& Frame,bool bUnder,const TArray<FName>& Tags);
    static APryorsLift* Find(UWorld& World,const FTransform& Frame);
    // A person wholly inside a cabin that stands at this frame, clear of its doors. Position is the middle of the body.
    static bool Aboard(const FTransform& Cabin,const FVector& Position);
    // Just under the plate with the buttons, so the words never cover them.
    static FVector Panel(const FTransform& Cabin) { return Cabin.TransformPosition(FVector(-54,-125,68)); }

    // Up is the height of the cabin over this landing. Open is 0 with the doors shut and 1 with them open.
    // Doors of the landing only open with the cabin there.
    void Place(double Up,double Open);
    void ShowFloor(bool bBelow);
    FTransform CabinAt() const { return Cabin->GetComponentTransform(); }
    USceneComponent* Floor() const { return Deck; }

private:
    UPROPERTY() TObjectPtr<USceneComponent> Cabin;
    UPROPERTY() TObjectPtr<USceneComponent> Deck;
    // Four panels of the landing and four of the cabin, each with its glass below it.
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Leaves;
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Stops;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Numbers;

    class UStaticMeshComponent* Part(const TCHAR* Name,USceneComponent* Under,bool bSolid);
    void Shaft(bool bUnder);
};
