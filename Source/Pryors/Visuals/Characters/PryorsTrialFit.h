#pragma once

#include "PryorsWeaponDesigns.h"

// K trials use existing grips and clips. Keep the actual design for mesh contacts.
namespace PryorsTrialFit
{
    inline constexpr int32 R38=9, T45=10, LB6=11, G200=12;
    static_assert(R38==WeaponDesigns::StandardCount && G200+1==WeaponDesigns::Count);

    inline constexpr int32 HandProfile(int32 Design)
    {
        switch (Design)
        {
        case R38: return 8; // Desert Hawk
        case T45: return 7; // VX-9
        case LB6:
        case G200: return 6; // GR-12, with room beside the rear magazine or box
        default: return Design;
        }
    }

    // Their butts lie 33 to 37 cm behind the grip, 8 to 11 more than on the
    // weapons whose hands they borrow, so the arm needs more room.
    inline constexpr bool LongStock(int32 Design)
    {
        return Design==T45 || Design==LB6 || Design==G200;
    }
}
