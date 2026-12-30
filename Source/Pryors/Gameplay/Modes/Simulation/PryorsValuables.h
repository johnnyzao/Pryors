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
    UPROPERTY(Replicated)
    uint8 TableKind=0;
    // Server authority. The ordinary replicated title reports the lock to all peers.
    uint8 RequiredKey=0;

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
    bool PlaceSingle(UWorld& World,FVector At,double Yaw,uint8 Kind,int32 SourceSite=0);
    void Build(AActor& Owner);
    void BuildEstate(AActor& Owner);
}
