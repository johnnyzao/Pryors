#pragma once
#include "PryorsBike.h"

// Fleet contact model. Metres, seconds and radians internally. Forces are per unit mass.
namespace PryorsRoad
{
    using namespace PryorsDriving;
    struct State
    {
        float Load[6]={1,1,1,1,1,1}; // Front pair, rear pair, optional tandem pair. Bikes use slots 0 and 2.
        float WheelSpeed[6]={};
        // A hit on the tail: seconds left and signed strength. See PryorsPit.h.
        float Pit=0, Shove=0;
        float Lock=0, Shift=0, Cooldown=0, Ax=0, Ay=0;
        int Gear=0;
        bool Rolling=false, Burnout=false;
    };

    struct Profile
    {
        float Track, Height, Front, Drive, Grip, Steering, Inertia, Damping;
        float FrontGrip=0, RearGrip=0, Downforce=0;
    };

    // Force and torque are per unit mass. Use the box centre as the height datum.
    constexpr Profile Car(int id,float damping,float front,float heightOffset,float width,float height,float length)
    {
        const auto& spec=RoadCar(id);
        return {spec.Track,height*.5f+heightOffset,front,spec.FrontDrive,1.f,spec.Lock/(34.f*Degree),
            (width*width+length*length)/12.f,damping,spec.FrontGrip,spec.RearGrip,spec.Aero};
    }

    inline constexpr Profile Chassis(int id)
    {
        constexpr Profile fleet[]={
            Car(7,1, .43f,-.25f,2.03f,1.14f,4.65f), // Sturm
            {0,.61f,.48f,0,1.08f,.96f,1.12f,1}, // Wind RS
            {0,.58f,.49f,0,1.05f,1.10f,1.04f,1}, // Spark
            Car(10,1.04f, .50f,0,2.05f,1.70f,5.10f), // Koloss
            Car(11,1, .60f,-.20f,1.75f,1.30f,4.80f), // Tartan
            Car(12,1.02f, .52f,-.12f,1.92f,1.42f,5.05f), // Stern
            Car(13,1.02f, .55f,-.10f,2,1.38f,5.25f), // Nightline
            Car(14,1, .59f,-.18f,1.84f,1.38f,4.67f), // Kouki
            Car(15,1.02f, .55f,-.10f,2,1.38f,5.25f), // Sopra
            Car(16,1.02f, .43f,-.25f,2.03f,1.14f,4.65f), // Rennard
            Car(17,.94f, .40f,.10f,2.01f,1.85f,5.57f), // Proxity
            Car(18,1.06f, .56f,-.10f,2.03f,1.96f,5.89f), // Ironhorn
            Car(19,1, .60f,-.20f,1.829f,1.47f,4.689f), // Karsen
            Car(20,1.02f, .52f,-.12f,1.83f,1.44f,4.71f), // Adler
            Car(21,1.02f, .55f,-.15f,1.95f,1.46f,5.f) // Stahl
        };
        return fleet[id>=7 && id<7+int(sizeof(fleet)/sizeof(fleet[0])) ? id-7 : 0];
    }

    inline float LockLimit(float u,float ratio,Profile car)
    {
        return Degree*(u<0 ? 34.f-9.f*ratio : 10.f+24.f*(1.f-ratio)*(1.f-.55f*ratio))*car.Steering;
    }

}
