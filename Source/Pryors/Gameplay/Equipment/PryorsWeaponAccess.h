#pragma once

#include "PryorsCharacter.h"
#include "PryorsCar.h"

namespace PryorsWeaponAccess
{
    // Selection and reload only. Firing, aiming and throwing still require OnFootNow().
    inline bool CanPrepare(const APryorsCharacter& Player)
    {
        if (!Player.Ride) return Player.OnFootNow();
        return !Player.Out() && !Player.Downed() && !Player.Tumbling() && !Player.Ride->IsMotorcycle();
    }
}
