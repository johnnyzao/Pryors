#pragma once

#include "PryorsHomeStore.h"
#include <array>

// Each storage cell has exactly one hook. The two locker pages still own the
// items. Anything else occupying a cell keeps it unavailable to the rack.
namespace PryorsHomeKeyRack
{
    using PryorsCity::FBase;
    constexpr int32 PerRail=10, Hooks=FBase::Backpack*PryorsFieldGrid::Capacity;
    static_assert(Hooks%PerRail==0);
    constexpr int32 Rails=Hooks/PerRail;
    constexpr double Spacing=14.;
    constexpr double Pitch=7., RailWidth=Pitch*PerRail;
    using FHooks=std::array<uint8,Hooks>;

    inline FHooks Stored(const FBase& Base)
    {
        FHooks Result{};
        if (Base.House)
            for (int32 Room=0;Room<FBase::Backpack;++Room)
                for (const auto& Item : Base.Rooms[Room])
                    if (Item.Cell<PryorsFieldGrid::Capacity && PryorsFieldGrid::IsPortoCredential(Item.Kind))
                        Result[Room*PryorsFieldGrid::Capacity+Item.Cell]=Item.Kind;
        return Result;
    }

    inline FVector Hook(int32 Index)
    {
        // Centimetres from the middle of the fixture. The first hook is on
        // the viewer's left when looking towards the wall in the -X direction.
        return {1.,Pitch*((PerRail-1)*.5-Index%PerRail),Spacing*((Rails-1)*.5-Index/PerRail)+1.};
    }

    inline bool InReach(const FTransform& Frame,const FVector& Pawn)
    {
        const FVector Delta=Frame.InverseTransformPosition(Pawn);
        return Delta.X>0 && Delta.Size2D()<=170 && FMath::Abs(Delta.Z)<150;
    }
}
