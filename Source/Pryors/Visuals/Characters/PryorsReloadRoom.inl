#pragma once

// Room for the weapon while it is reloaded. The longest stocks touch the ribs standing too, but it is made for the crouch. Over a crouched walk the chest leans twice as far as standing still, and
// the head and the shoulders come down over a hold that was made for an upright trunk: the weapon went into the face and the
// firing elbow closed. Both hands and the weapon go ahead and down together, so the gesture itself does not change.
// Fitted on the recorded bodies of Raven and Hush. Tests/arm_twist.py measures what is left.
namespace PryorsReloadRoom
{
    // Centimetres ahead, out and up of the firing hand, for the right shoulder: crouched and still, crouched walking, standing.
    struct FRoom { double Still[3], Walk[3], Upright[3]; };
    static constexpr FRoom Rooms[]={
        {{2.,0.,0.},{11.5,2.,-5.}},     // MK4-A
        {{0.,0.,0.},{3.,3.,-1.5}},      // PX9-S
        {{7.4,3.5,-2.5},{1.,-.5,-1.5},{3.2,2.5,0.}}, // R-880
        {{3.5,-.5,-.5},{1.5,0.,-1.}},   // AWX
        {{2.5,0.,0.},{11.5,1.,-5.}},    // KA-47
        {{0.,0.,0.},{8.,2.,-4.}},       // MX7
        {{1.,0.,0.},{3.,3.5,-1.5}},     // GR-12
        {{0.,0.,0.},{11.5,0.,-5.5}},    // VX-9
        {{0.,0.,0.},{3.,2.,-2.}},       // Desert Hawk
        {{0.,1.5,0.},{9.5,3.,-4.}},     // R-38
        {{7.,2.,-.5},{7.5,1.,-2.},{3.2,1.8,-.3}},   // T-45
        {{7.5,2.5,-1.},{7.,7.,-2.5}},   // LB-6
        {{3.,0.,0.},{6.,2.,-3.}}};      // G-200

    // Crouched with the eyes on the ground, the magazine went into the thigh. Ahead, out and up, with the barrel on the same line.
    inline void OverThigh(double* Move,int32 Design,double Share)
    {
        static constexpr double Rows[][3]={{2.,0.,2.},{},{},{},{},{},{0.,0.,2.},{},{},{},{6.,-2.,5.},{},{9.,1.,9.}};
        static_assert(UE_ARRAY_COUNT(Rows)==UE_ARRAY_COUNT(Rooms));
        if (Design>=0 && Design<UE_ARRAY_COUNT(Rows)) for (int32 I=0;I<3;++I) Move[1+I]+=Rows[Design][I]*Share;
    }

    // Move: the values of PryorsWeaponRoom::FMove. Lean: 0 standing crouched, 1 as far as a crouched walk.
    inline void Add(double* Move,int32 Design,double Share,double Low,double Lean)
    {
        if (Design<0 || Design>=UE_ARRAY_COUNT(Rooms) || Share<=0.) return;
        for (int32 I=0;I<3;++I) Move[1+I]+=FMath::Lerp(Rooms[Design].Upright[I],FMath::Lerp(Rooms[Design].Still[I],Rooms[Design].Walk[I],Lean),Low)*Share;
    }
}
