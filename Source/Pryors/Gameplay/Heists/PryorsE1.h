#pragma once

#include "CoreMinimal.h"
#include "PryorsMaps.h"

class APryorsGameMode;

namespace PryorsE1
{
    inline FTransform Floor(const UWorld* World)
    {
        FTransform At=PryorsMaps::Site(World,29,FVector::ZeroVector);
        At.AddToTranslation(FVector(0,0,4));
        return At;
    }

    // TestZone coordinates include a four centimetre rise. E1 pivots on the finished floor.
    inline FVector Fit(FVector P)
    {
        P.Z-=4;
        if (FMath::Abs(P.Y)>1055) P.Y-=FMath::Sign(P.Y)*250;
        else if (FMath::Abs(P.X)>1000) P.X+=FMath::Sign(P.X)*300;
        else
        {
            P.X+=FMath::Sign(P.X)*130;
            if (FMath::Abs(P.Y)>500) P.Y-=FMath::Sign(P.Y)*125;
        }
        return P;
    }

    bool Build(UWorld& World,TArray<FVector>& Points);
    void OpenDisplays(APryorsGameMode& GM);
}
