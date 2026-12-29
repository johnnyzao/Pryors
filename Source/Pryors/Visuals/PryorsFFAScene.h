#pragma once

#include "CoreMinimal.h"
#include "PryorsTestTown.h"

class UWorld;
class APryorsFieldCache;

namespace PryorsFFAScene
{
    // Ground points in world centimetres. The court is closed to the street.
    inline const FVector CourtOffset(0,30000,0);
    inline const FVector Counter=CourtOffset+FVector(7200,-5700,0);
    inline const FVector Car=CourtOffset+FVector(8800,-5700,0);
    inline const FVector Exit=CourtOffset+FVector(8800,-4200,0);
    inline const FVector ShopSpawn=CourtOffset+FVector(7800,-5000,0);
    inline const FVector Safe(8200,-6500,0);
    inline const FVector Buyers[]={{-10400,-2600,0},{10900,2700,0}};
    inline const FVector Markets[]={{-3300,5500,0},{-8200,-5500,0}};
    inline const FVector Pharmacies[]={{300,5350,0},{8200,5500,0}};
    inline const FVector Electronics[]={{3300,5250,0},{8200,0,0}};
    inline const FVector ArenaSpawns[]={
        {-10800,-7900,0},{-10600,1000,0},{-10500,7900,0},{-5600,1600,0},
        {0,7850,0},{10500,7900,0},{10800,800,0},{10800,-7900,0},
        {0,-7900,0},{-5500,-4000,0},{5500,-1200,0},{5500,3000,0}
    };

    inline bool IsSafe(const FVector& At)
    {
        const FVector Local=At-CourtOffset;
        return Local.X>=6200 && Local.X<=10200 && Local.Y>=-7200 && Local.Y<=-4200;
    }

    void Build(UWorld* World);
    void Tick(UWorld* World);
    TConstArrayView<FVector> Buildings();
    TConstArrayView<PryorsTestTown::FPiece> Fixtures();
    void Refill(APryorsFieldCache& Cache);
}
