#pragma once

#include "CoreMinimal.h"

namespace PryorsWeaponAudio
{
    inline constexpr const TCHAR* PulpImpacts[][2]={
        {TEXT("Pulp_body_0"),TEXT("Pulp_body_1")},
        {TEXT("Pulp_head_0"),TEXT("Pulp_head_1")}
    };

    // How far someone else's shot is heard, and seen by the visual sound option. Pawns leave the network at the same 150 m.
    inline constexpr float ShotReach=15000.f,SilencedReach=7500.f;
    // Follows the approved near levels and leaves -7 dB at 50 m for an open muzzle.
    inline constexpr float ShotLevel(float Distance,float Reach)
    {
        const float Near=Distance<Reach ? 1.f-Distance/Reach : 0.f;
        return Near*Near;
    }
    static_assert(ShotLevel(5000.f,ShotReach)>.44f && ShotLevel(5000.f,SilencedReach)>.11f && ShotLevel(ShotReach,ShotReach)==0.f);
}
