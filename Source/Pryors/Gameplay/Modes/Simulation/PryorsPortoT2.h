#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "PryorsPortoT2.generated.h"

UCLASS()
class UPryorsPortoT2 : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    UPryorsPortoT2();
    virtual void OnWorldBeginPlay(UWorld& World) override;
private:
    UPROPERTY()
    TArray<TSoftObjectPtr<class UStaticMesh>> Sections;
};
