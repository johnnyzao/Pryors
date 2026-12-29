#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsMarket.generated.h"

class APryorsCharacter;
class APryorsPlayerController;
class UInstancedStaticMeshComponent;

// One replicated occupancy map for the hall. A slot never changes identity when a neighbour is taken.
UCLASS()
class APryorsMarket : public AActor
{
    GENERATED_BODY()
public:
    APryorsMarket();
    static FVector Centre();
    static UStaticMesh* ProductMesh(uint8 Kind);
    static void Build(AActor& Owner);
    static APryorsMarket* Find(UWorld* World);
    static int32 Nearby(const APryorsCharacter& Runner);
    static FVector Focus(int32 Slot);
    static uint8 Kind(int32 Slot);
    static int32 Capacity();
    int32 Remaining() const;
    void Use(APryorsPlayerController& Player,int32 Slot);
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
    bool CanReach(const APryorsCharacter& Runner,int32 Slot) const;
    UFUNCTION() void RefreshStock();
    UPROPERTY(ReplicatedUsing=RefreshStock) TArray<uint8> Taken;
    UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Goods;
    TArray<uint8> Applied;
};
