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
    static UStaticMesh* ProductMesh(uint8 Kind);
    static FVector Centre();
    static void Build(AActor& Owner,int32 Site=6);
    static APryorsMarket* Find(UWorld* World,int32 Site=6);
    static int32 Nearby(const APryorsCharacter& Runner);
    static void NearbyRacks(const APryorsCharacter& Runner,double MaxRange,TArray<FVector>& OutPoints,int32 SkipSlot=INDEX_NONE);
    static FVector Focus(int32 Slot,const UWorld* World=nullptr);
    static uint8 Kind(int32 Slot,const UWorld* World=nullptr);
    static int32 Capacity(const UWorld* World=nullptr,int32 Site=6);
    static FTransform HallPose(const UWorld* World,int32 Site=6);
    void Restock();
    int32 Remaining() const;
    void Use(APryorsPlayerController& Player,int32 Slot);
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    static constexpr int32 K2Base=10000;
    static constexpr int32 K3Base=20000;
    // Internal market key only. River building 356 has no heist site.
    static constexpr int32 K3Site=8;
    static int32 SiteForSlot(int32 Slot) { return Slot>=K3Base ? K3Site : Slot>=K2Base ? 7 : 6; }
    static int32 SlotBase(int32 Site) { return Site==K3Site ? K3Base : Site==7 ? K2Base : 0; }
private:
    UPROPERTY(Replicated) int32 MarketSite=6;
    bool CanReach(const APryorsCharacter& Runner,int32 Slot) const;
    UFUNCTION() void RefreshStock();
    UPROPERTY(ReplicatedUsing=RefreshStock) TArray<uint8> Taken;
    UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Goods;
    TArray<uint8> Applied;
};
