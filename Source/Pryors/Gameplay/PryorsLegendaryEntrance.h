#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsFieldGrid.h"
#include "PryorsLegendaryEntrance.generated.h"

class APryorsCharacter;
class APryorsPlayerController;
class UBoxComponent;
class UStaticMeshComponent;

// Each target travels through the usual loose-item RPC. The authority owns both the
// physical key and the two independently latched doors for this TestZone visit.
UCLASS()
class APryorsLegendaryEntrance : public AActor
{
    GENERATED_BODY()
public:
    APryorsLegendaryEntrance();
    static void Create(UWorld& World,FVector Front,FVector Rear,FVector Key,float FrontOutYaw,float Width,float Height,bool bRear=true,
        uint8 RequiredKey=PryorsFieldGrid::LegendaryHouseKey);
    static APryorsLegendaryEntrance* Nearby(const APryorsCharacter& Runner);
    FVector Focus() const;
    const TCHAR* Prompt(const APryorsCharacter& Runner,bool& bLocked) const;
    void Use(APryorsPlayerController& Player);

    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
    friend struct FLegendaryEntranceTest;
    enum EPart : uint8 { FrontDoor, RearDoor, KeyOnStand };
    UPROPERTY(Replicated) uint8 KeyKind=PryorsFieldGrid::LegendaryHouseKey;
    UPROPERTY(Replicated) uint8 Part=FrontDoor;
    UPROPERTY(Replicated) FVector2D Opening=FVector2D::ZeroVector;
    UPROPERTY(ReplicatedUsing=OnRep_Used) double UsedAt=0;
    UPROPERTY() TObjectPtr<USceneComponent> Hinge;
    UPROPERTY() TObjectPtr<UBoxComponent> Leaf;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Model;
    UFUNCTION() void OnRep_Used();
    bool CanReach(const APryorsCharacter& Runner) const;
    void Swing();

    TWeakObjectPtr<APryorsPlayerController> Holder;
    FTimerHandle Recovery;
    void CheckKey();
};
