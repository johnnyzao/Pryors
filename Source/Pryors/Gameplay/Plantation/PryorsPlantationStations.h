#pragma once

#include "CoreMinimal.h"
#include "PryorsInteraction.h"
#include "PryorsPlantationApi.h"

namespace PryorsPlantation
{
    enum class EStation : uint8 { None, Hatch, Stairs, Planter, Processing, Guns, Shelf, Locker, Panel, Grate, Ladder, Sign, Gate, Desk, Safe, Lockers, GateBox, Door, Workshop, KeyRack };
    enum class EPlant : uint8 { Empty, Cutting, Young, Ready, Harvested, Dry };
    EPlant PlantStage(const State& Plantation,int Index);

    struct FFocus
    {
        EStation Station=EStation::None;
        int Index=0;
        FVector Target=FVector::ZeroVector;
    };

    // Coordinates in cm. All furniture and interaction anchors share the same layout.
    struct FStations
    {
        int Look=1;
        // Outer doors of the own house that are open now.
        uint32 Doors=0;
        static FVector Hatch();
        // Second way out: a grate in the yard, over a ladder at the far end of the room.
        static FVector Grate();
        static FVector GrateStep();
        FVector Ladder() const;
        // The street sign, at the entrance of the street.
        static FVector Sign();
        // Plate beside the own gate, where the plot is bought, and the computer and the safe of the house.
        static FVector Gate();
        static FVector GateBox();
        static FVector Desk();
        static FVector Safe();
        static FVector Lockers();
        static FVector Floor() { return FVector(0,0,-1100); }
        // The lift in the yard, and its other end in the wall of the room. Feet inside the cabin below, for whoever comes from elsewhere.
        static FTransform LiftAbove();
        static FTransform LiftBelow() { return FTransform(Floor()+FVector(-900,0,0)); }
        FVector Table(int Row) const;
        FVector Plant(int Index) const;
        FVector Bench(int Index) const;
        FVector Guns() const;
        FVector Shelf() const;
        FVector Locker() const;
        FVector Panel() const;
        FFocus Find(const State& Plantation,FVector Position,FVector Direction,bool Inside,const FPryorsInteractionRay* Ray=nullptr,const FFocus* Held=nullptr) const;
    };
}
