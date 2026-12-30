#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameFramework/Actor.h"
#include "PryorsPortoLoot.generated.h"

class APryorsFieldCache;

UCLASS()
class UPryorsPortoLoot final : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    void ClaimKey(const APryorsFieldCache& Box,int32 Id);
    void UnlockReserve(uint8 Kind);
private:
    struct FKeySlot
    {
        uint8 Kind=0;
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
