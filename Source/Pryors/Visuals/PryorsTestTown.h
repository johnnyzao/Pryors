#pragma once

#include "CoreMinimal.h"

class AActor;

// The town of the TestZone: streets, shops, houses, cover and firing line, from PryorsTestTownPlan.inl.
namespace PryorsTestTown
{
    // Furniture that opens. The server spawns it, everything else is built locally on each machine.
    enum class EStock : uint8 { Default, Computers, Phones, WatchCounter, StoneCounter, GoldSafe, Dispensary, CedarEstate, LegendaryJeweller, Market, HouseY };
    struct FPiece
    {
        int32 Model;
        FVector At;
        double Yaw;
        EStock Stock=EStock::Default;
    };
    TConstArrayView<FPiece> Pieces();
    // Middle of the cash table on the floor, from FPryorsBlock::Origin. Its front is +X.
    FTransform CashTable();
    void Build(AActor& Owner);
}
