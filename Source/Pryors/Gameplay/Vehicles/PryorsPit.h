#pragma once
#include "PryorsDriving.h"

// A nose against the tail of a car ahead, both going the same way, turns that car around.
// Centimetres, seconds and degrees. Damage, dents and sounds do not depend on this file.
namespace PryorsPit
{
    using namespace PryorsDriving;
    constexpr float Duration=2.5f;      // whole effect
    constexpr float Turn=.5f;           // first part: the hit holds the wheel and swings the tail
    constexpr float Recover=.6f;        // last part: engine and grip return
    constexpr float RearLoss=.6f;       // share of rear side grip lost at full strength
    constexpr float RearFade=.35f;      // the rear grip comes back this long after the swing
    constexpr float Scrub=5.f;          // metres per second squared lost while the car slides
    constexpr float Settle=3.f;         // extra spin damping once the swing is over
    constexpr float Lock=34.f, LockRate=300.f;
    constexpr float MinClosing=170.f;   // same threshold as a collision that counts
    constexpr float MinSpeeds=2200.f;   // both forward speeds added, about 40 km/h each
    constexpr float MinAlign=.766f;     // 40 degrees between the two cars
    constexpr float MinKick=4.f;        // a centred push stays straight

    // How much of the car the hit still holds, whatever its strength. Engine and drag follow it.
    constexpr float Held(float left)
    {
        return left<=0 ? 0.f : Cap(left/Recover,0.f,1.f);
    }
    constexpr bool Swinging(float left) { return left>Duration-Turn; }
    // Rear grip loss and forced steering, by strength.
    constexpr float Weight(float left,float shove)
    {
        return left<=0 ? 0.f : Abs(shove)*Cap((left-(Duration-Turn-RearFade))/RearFade,0.f,1.f);
    }

    // Signed strength for the car ahead, or zero. Arms run along each car's own nose.
    constexpr float Strength(float closing,float align,float speed,float otherSpeed,
        float arm,float halfLength,float otherArm,float otherHalfLength,float kick)
    {
        if (closing<MinClosing || align<MinAlign || speed<=0 || otherSpeed<=0 ||
            speed+otherSpeed<MinSpeeds || Abs(kick)<MinKick) return 0.f;
        if (arm>-.35f*halfLength || otherArm<.5f*otherHalfLength) return 0.f;
        const float power=Cap(.55f+closing/900.f,0.f,1.f);
        return kick<0 ? -power : power;
    }

    // Moves a push into the car's own speed, slip and spin, where the tyres answer it.
    // Forward and right are the total velocity on the chassis axes.
    inline void Take(float forward,float right,float& speed,float& slip,float& kick,Motion& motion)
    {
        const float size=Sqrt(forward*forward+right*right);
        speed=forward<0 ? -size : size;
        slip=size>1.f ? Angle(forward<0 ? -right : right,Abs(forward))/Degree : 0.f;
        motion.Spin=Cap(motion.Spin+kick*Degree,-3.8f,3.8f);
        kick=0;
    }
}
