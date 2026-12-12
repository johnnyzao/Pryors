#pragma once

#include "CoreMinimal.h"

class AActor;

namespace PryFleet
{
    struct FVehicle
    {
        FString Name, Variant, Place;
        double Length, Width, Height;
    };

    const TArray<FVehicle>& Catalog();
    void Build(AActor* Owner,int32 Index);
}
