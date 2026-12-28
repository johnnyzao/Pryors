#pragma once

#include "CoreMinimal.h"
#include "Components/DynamicMeshComponent.h"
#include "PryorsMeadowComponent.generated.h"

UCLASS(Transient)
class UPryorsMeadowComponent final : public UDynamicMeshComponent
{
    GENERATED_BODY()
public:
    virtual void GetMeshId(FString& OutMeshId) override;
};
