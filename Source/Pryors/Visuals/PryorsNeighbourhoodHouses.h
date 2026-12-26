#pragma once

// The pieces the houses of the street are made of. The houses themselves are in PryorsNeighbourhoodHomes.h.
// No engine types here: Tests/neighbourhood.py compiles this file alone.
namespace PryorsNeighbourhoodPlan
{
    struct FOpening { double At,Wide,Low,High; bool bShutter; bool bGate=false,bFarHinge=false; };
    // Out is the side that looks outdoors, towards larger or smaller X or Y. Inner walls have none.
    struct FWall { double X0,Y0,X1,Y1; FOpening Holes[7]; int Count; int Out=0; };
    // Cover in the yard and pieces built with the house. The corner of least X and Y, the other corner, and the height.
    // Low pieces are seen over; hedges and the tank are not.
    enum class EThing { Hedge, Tree, Tank, Wall, Planter, Bench, Well, Logs, Pipes, Bricks, Drums, Sand, Tyres, Rubble, Patch, Washing, Crates, Fountain,
        // Garage. Everything but the posts of the car lift looks to the left, at the cars.
        CarPost, ToolBench, ToolChest, TyreRack, Compressor, Hoist, Welder, PaintShelf,
        // House. The worktop, the basins and the arcade machines have a wall behind them and look towards +Y.
        Bunk, Worktop, Screens, Basins, Bath, Shower, Weights, Press, Treadmill, Mats, PoolTable, Arcade, Board };
    struct FThing { double X0,Y0,X1,Y1,High; EThing Kind; };

    // Approved models of the world, with their size in metres: width across the front, depth and height.
    struct FModel { const char* Name; double Wide,Deep,High; };
    enum EModel : int { Bed, SmallSafe, Nightstand, Wardrobe, DrawerChest, Locker, ShopShelf, WoodCrate, RangeBench, Desk, Bookcase, Table, Sofa,
        KitchenCabinet, Fridge, Counter, ShippingContainer, BenchSeat, FilingCabinet };
    inline constexpr FModel Models[]={{"Bed",1.05,2.02,.6},{"SmallSafe",.48,.38,.38},{"Nightstand",.46,.4,.52},{"Wardrobe",1.2,.62,2.1},
        {"DrawerChest",.8,.48,.9},{"Locker",.45,.52,1.88},{"ShopShelf",1.1,.48,1.82},{"WoodCrate",1.15,.9,.9},{"RangeBench",1.6,.7,1.05},
        {"Desk",1.4,.7,.76},{"Bookcase",.94,.34,1.95},{"Table",1.35,.8,.76},{"Sofa",1.98,.85,.85},{"KitchenCabinet",.85,.38,.72},
        {"Fridge",.74,.74,1.85},{"Counter",1.8,.68,1.05},{"ShippingContainer",2.44,6.06,2.59},{"Bench",1.8,.62,.84},{"FilingCabinet",.48,.62,1.3}};
    // Middle of the piece, quarter turns (0 looks towards +X, 1 towards +Y), floor height and stretch of width and depth.
    struct FPlaced { EModel Model; double X,Y; int Turn; double Up=0,Wide=1,Deep=1; };
}
