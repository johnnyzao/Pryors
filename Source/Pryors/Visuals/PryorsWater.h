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
    bool SurfacePoint(FVector& Point) const
    {
        if (!Bounds.IsValid || !Bounds.IsInsideXY(Point)) return false;
        Point.Z=Bounds.Max.Z;
        return true;
    }
    bool Covers(const FVector& Point) const { return Bounds.IsValid && Bounds.IsInsideXY(Point) && Point.Z<=Bounds.Max.Z+1; }
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual bool IsTickable() const override { return Surface!=nullptr; }
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override;

private:
    UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> Surface;
    FBox Bounds=FBox(ForceInit);
    FPryorsWake Wakes[4];
};
