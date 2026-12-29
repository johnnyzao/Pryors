#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameFramework/Actor.h"
#include "PryorsPortoLoot.generated.h"

UCLASS()
class UPryorsPortoLoot final : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
private:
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
