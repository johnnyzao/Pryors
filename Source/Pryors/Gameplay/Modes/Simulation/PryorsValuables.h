#pragma once

#include "CoreMinimal.h"
#include "PryorsFieldCache.h"
#include "PryorsValuables.generated.h"

// The open watch case uses the ordinary replicated shelf sweep.
UCLASS()
class APryorsJewelleryCase final : public APryorsFieldCache
{
    GENERATED_BODY()
public:
    APryorsJewelleryCase();
    virtual void BeginPlay() override;
    void ShowContents(TConstArrayView<FPryorsShownItem> Items);

private:
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Jewels[3];
};

namespace PryorsValuables
{
    void Build(AActor& Owner);
}
