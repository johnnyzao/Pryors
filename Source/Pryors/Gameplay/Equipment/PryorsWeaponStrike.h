#pragma once

#include "CoreMinimal.h"

// Hand-to-hand combat strike with the weapon in the hands.
// Keeps phase timing, server hit volume and damage together as named constants.
namespace PryorsWeaponStrike
{
    // Phases from the press, in seconds.
    inline constexpr double ContactSeconds = .30;
    inline constexpr double HandsBackSeconds = .75;
    inline constexpr double CooldownSeconds = .85;

    // Server-side hit sweep and damage.
    inline constexpr double ReachCm = 150.;
    inline constexpr double RadiusCm = 20.;
    inline constexpr double MaxAngleDegrees = 45.;
    inline constexpr int32 BodyDamage = 25;
    inline constexpr int32 HeadDamage = 35;

    // Playback window inside Strike.bin (recorded blow lands at After = 0).
    // Pistols (PX9-S, Desert Hawk, R-38) are frozen to the curve approved on 31 December 2026.
    inline constexpr double WindupLead(bool bPistol) { return bPistol ? .34 : .38; }
    inline constexpr double FollowTail(bool bPistol) { return bPistol ? .48 : .50; }
    inline constexpr double BlendInEnd = .10;
    inline constexpr double BlendOutStart = .48;

    // Approved pistol curve (31 Dec 2026) and the previous 15:19 long-gun linear curve (used for before/after captures).
    inline double AfterBefore(bool bPistol, double Age)
    {
        if (bPistol)
        {
            constexpr double ContactSpeed = .85;
            const double Lead = WindupLead(true), Tail = FollowTail(true);
            if (Age <= ContactSeconds)
            {
                const double U = FMath::Clamp(Age / ContactSeconds, 0., 1.);
                const double A = ContactSpeed * ContactSeconds - Lead;
                return -Lead * (1. - U) - A * U * (1. - U);
            }
            const double V = FMath::Clamp((Age - ContactSeconds) / (HandsBackSeconds - ContactSeconds), 0., 1.);
            const double B = Tail - ContactSpeed * (HandsBackSeconds - ContactSeconds);
            return Tail * V + B * V * (V - 1.);
        }
        if (Age <= ContactSeconds)
            return -WindupLead(false) * (1. - FMath::Clamp(Age / ContactSeconds, 0., 1.));
        const double Frac = FMath::Clamp((Age - ContactSeconds) / (HandsBackSeconds - ContactSeconds), 0., 1.);
        return FollowTail(false) * Frac;
    }

    // Seconds relative to the recorded blow (0 = contact) for elapsed combat time Age.
    // Long guns load softly in the wind-up, accelerate through the last third into contact,
    // settle briefly (~0.04 s) for weight at impact, then ease back with their own recovery timing.
    inline double After(bool bPistol, double Age)
    {
        if (bPistol) return AfterBefore(true, Age);
        const double Lead = WindupLead(false), Tail = FollowTail(false);
        if (Age <= ContactSeconds)
        {
            const double U = FMath::Clamp(Age / ContactSeconds, 0., 1.);
            constexpr double S0 = .45, S1 = 1.65;
            const double H = ((S0 + S1 - 2.) * U + (3. - 2. * S0 - S1)) * U * U + S0 * U;
            return -Lead * (1. - H);
        }
        const double V = FMath::Clamp((Age - ContactSeconds) / (HandsBackSeconds - ContactSeconds), 0., 1.);
        const double Hold = FMath::SmoothStep(.06, .18, V);
        const double Eased = V * V * (3. - 2. * V);
        return Tail * (.015 * V + .985 * Hold * Eased);
    }

    // Approved pistol blend envelope (31 Dec 2026) and previous 15:19 envelope.
    inline double MixBefore(double Age)
    {
        const auto Soft = [](double A, double B, double X)
        {
            X = FMath::Clamp((X - A) / (B - A), 0., 1.);
            return X * X * X * (X * (6. * X - 15.) + 10.);
        };
        return Soft(0., BlendInEnd, Age) * (1. - Soft(BlendOutStart, HandsBackSeconds, Age));
    }

    // Smooth blend envelope: pistols stay frozen; long guns use a 0.15 s load-in, full weight through
    // contact + 0.04 s hold, and an asymmetric 0.41 s recovery back to live hold.
    inline double Mix(double Age, bool bPistol = true)
    {
        if (bPistol) return MixBefore(Age);
        const auto Soft = [](double A, double B, double X)
        {
            X = FMath::Clamp((X - A) / (B - A), 0., 1.);
            return X * X * X * (X * (6. * X - 15.) + 10.);
        };
        const double Out = FMath::Clamp((Age - .34) / (HandsBackSeconds - .34), 0., 1.);
        const double OutEase = Out * Out * (3. - 2. * Out);
        const double Ret = OutEase * OutEase * (3. - 2. * OutEase);
        return Soft(0., .15, Age) * (1. - Ret);
    }
}
