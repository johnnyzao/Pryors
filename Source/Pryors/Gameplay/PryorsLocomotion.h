#pragma once

namespace PryorsLocomotion
{
    inline constexpr float CrouchHalfHeight=59.f;
    inline constexpr float CrouchSpeed=210.f;
    // Between the run and the sprint: louder steps, heard from further away.
    inline constexpr float SprintSteps=450.f;
    // From this speed up the run takes the longer steps of RunWide.bin.
    inline constexpr float WideRun=325.f;
    // Strides per second at a ground speed. The clips were made at 120 cm/s (walk), 251 (run), 400 (the run at full pace)
    // and 510 (sprint), and each follows the body from there, with the changes of gait of FPryorsMotionPlayer.
    inline constexpr float Cadence(float Speed)
    {
        return Speed<=0.f ? 0.f : Speed<=185.f ? Speed*.00625f : Speed<=WideRun ? Speed*.005088f : Speed<=450.f ? Speed*.003792f : Speed*.003361f;
    }
}
