#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "PryorsWater.generated.h"

struct FPryorsWake
{
    uint32 Source=0;
    FLinearColor Value=FLinearColor::Transparent;
};

UCLASS()
class UPryorsWater : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual bool IsTickable() const override { return Surface!=nullptr; }
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override;

private:
    UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> Surface;
    FBox Bounds=FBox(ForceInit);
    FPryorsWake Wakes[4];
};
