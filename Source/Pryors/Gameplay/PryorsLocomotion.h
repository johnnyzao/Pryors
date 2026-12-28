#pragma once

namespace PryorsLocomotion
{
    inline constexpr float CrouchHalfHeight=59.f;
    inline constexpr float CrouchSpeed=170.f;
    // Between the run and the sprint: louder steps, heard from further away.
    inline constexpr float SprintSteps=380.f;
    // Strides per second at a ground speed, from the approved walk (120 cm/s), run (251) and sprint (510).
    inline constexpr float Cadence(float Speed)
    {
        return Speed<=0.f ? 0.f : Speed<120.f ? Speed*.00625f : Speed<251.f ? .75f+(Speed-120.f)*.00402f :
            Speed<510.f ? 1.277f+(Speed-251.f)*.00169f : 1.714f;
    }
}
