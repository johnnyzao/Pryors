#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "PryorsPortoF2.generated.h"

namespace PryorsPortoF2
{
    inline FTransform Placement()
    {
        return FTransform(FRotator(0,-63.95569249,0),FVector(-9059.8,60309.05,4500.));
    }

    inline bool Inside(const FVector& WorldLocation)
    {
        const FVector P=Placement().InverseTransformPosition(WorldLocation);
        return FMath::Abs(P.X)<1500. && P.Y>-1147. && P.Y<1307. && P.Z>=-1. && P.Z<400.;
    }
}

UCLASS()
class UPryorsPortoF2 : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
};
