#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameFramework/Actor.h"
#include "Engine/NetSerialization.h"
#include "PryorsFieldCache.h"
#include "PryorsPortoLoot.generated.h"

// Stock and opening progress use the standard, proximity-replicated furniture.
UCLASS()
class APryorsPortoLock final : public APryorsFieldCache
{
    GENERATED_BODY()
public:
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    UPROPERTY(Replicated) uint8 AccessKind=0;
    FVector Approach=FVector::ZeroVector;
};

// Only the permanent positions travel across the city. Opening a lock, taking
// its contents or acquiring a key never changes this public directory.
UCLASS()
class APryorsPortoDirectory final : public AActor
{
    GENERATED_BODY()
public:
    APryorsPortoDirectory();
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    UPROPERTY(Replicated) TArray<FVector_NetQuantize> Stops;
};

UCLASS()
class UPryorsPortoLoot final : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    void ClaimKey(const APryorsFieldCache& Box,int32 Id);
    void UnlockReserve(uint8 Kind);
    static bool Destination(const UWorld* World,uint8 Kind,FVector& Out);
private:
    void StockRoutes(const TMap<FName,TArray<FVector>>& Sites);
    TWeakObjectPtr<APryorsPortoDirectory> RouteDirectory;
    struct FKeySlot
    {
        uint8 Kind=0;
        bool bStoreRoute=false;
        int32 Id=0;
        uint64 Cycle=0;
        TWeakObjectPtr<APryorsFieldCache> Box;
    };
    TArray<FKeySlot> KeySlots;
    FTimerHandle KeyTimer;
    void SeedKeys();
    void RestockKeys();
    bool bStocked=false;
    void StockInteriors();
};


// Only the server chooses a clear bay. Replicate that choice to late joiners.
UCLASS()
class APryorsPortoTable final : public AActor
{
    GENERATED_BODY()
public:
    APryorsPortoTable();
};
