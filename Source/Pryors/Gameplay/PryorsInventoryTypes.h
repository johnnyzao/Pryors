#pragma once

#include "CoreTypes.h"

namespace PryorsInventory
{
    // RPC byte values. Authority checks also rely on external modes sorting after Player.
    enum class EMode : uint8
    {
        Closed=0, Player=1, Loot=2, Vehicle=3, Home=4, Fence=5, ArenaSafe=6
    };

    enum class EZone : uint8
    {
        None=0, Pack=1, External=2, Equipment=3, Hotbar=4, Action=5,
        Pouch=6, Ground=7, Store=8, Card=9
    };
}
