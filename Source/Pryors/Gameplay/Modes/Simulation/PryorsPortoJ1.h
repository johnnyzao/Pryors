#pragma once

#include "CoreMinimal.h"
#include "PryorsMaps.h"

namespace PortoJ1
{
    inline FTransform Pose(const UWorld* World)
    {
        FTransform At=PryorsMaps::Site(World,32,FVector::ZeroVector);
        At.AddToTranslation(FVector(0,0,-3.5));
        return At;
    }

    inline bool Near(const UWorld* World,const FVector& Here)
    {
        return PryorsMaps::IsTwin(World) && FVector::DistSquared2D(Here,Pose(World).GetLocation())<FMath::Square(3000.);
    }

    bool Build(UWorld& World,TArray<FVector>& Points);
}
