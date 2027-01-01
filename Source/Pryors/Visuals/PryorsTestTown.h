#pragma once

#include "CoreMinimal.h"

class AActor;

// The town of the TestZone: streets, shops, houses, cover and firing line, from PryorsTestTownPlan.inl.
namespace PryorsTestTown
{
    // The west cobbled plot, outside the driving loop. Local centimetres.
    inline const FVector FightPlot{-17000,-2800,0};
    // Furniture that opens. The server spawns it, everything else is built locally on each machine.
    enum class EStock : uint8 { Default, Computers, Phones, PurpleHouse, WatchCounter, StoneCounter, GoldSafe, Market, LegendaryJeweller, Dispensary, CedarEstate, HouseY };
    struct FPiece
    {
        int32 Model;
        FVector At;
        double Yaw;
        EStock Stock=EStock::Default;
    };
    TConstArrayView<FPiece> Pieces();
    // The police archive, numbered after the last piece of the heist sites.
    inline constexpr int32 Records=42;
    // Middle of the cash table on the floor, from FPryorsBlock::Origin. Its front is +X.
    FTransform CashTable();
    void Build(AActor& Owner);
}
