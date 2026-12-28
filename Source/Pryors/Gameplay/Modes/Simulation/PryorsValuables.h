#pragma once

#include "CoreMinimal.h"
#include "PryorsFieldCache.h"
#include "PryorsValuables.generated.h"

// The open watch case and the individual table items use the ordinary replicated shelf sweep.
UCLASS()
class APryorsJewelleryCase final : public APryorsFieldCache
{
    GENERATED_BODY()
public:
    APryorsJewelleryCase();
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    void ShowContents(TConstArrayView<FPryorsShownItem> Items);

    // INDEX_NONE is the open case. Each other index selects one independent pickup.
    UPROPERTY(Replicated)
    int32 PlanIndex=INDEX_NONE;

private:
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Jewels[3];
};

namespace PryorsValuables
{
    void Build(AActor& Owner);
    void BuildEstate(AActor& Owner);
}
