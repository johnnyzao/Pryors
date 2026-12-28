#include "../Source/Pryors/Gameplay/Vehicles/PryorsRoadStep.h"
#include <cstdio>
#include <initializer_list>

using namespace PryorsDriving;

int main()
{
    using C=VehicleClass;
    constexpr struct { int Id; C Class; } Cars[]={
        {7,C::Supercar},{10,C::SportSUV},{11,C::Compact},{12,C::SportSedan},
        {13,C::Supercar},{14,C::Supercar},{15,C::Supercar},{16,C::Supercar},
        {17,C::Van},{18,C::OffRoad}
    };
    int Total=0,Failed=0;
    for (auto Car : Cars)
    for (int Hz : {30,60,120,240})
    for (int Side : {-1,1})
    {
        const auto Setup=FleetProfile(Car.Class,Car.Id);
        PryorsRoad::State Road;
        Motion BodyMotion{};
        float Speed=95.f/.036f,Rack=0,Slip=0,Peak=0;
        // Hold throttle and handbrake. Reverse the steering after one second.
        for (int Frame=0;Frame<2*Hz;++Frame)
        {
            PryorsRoad::Advance(Road,1.f/Hz,1.f,Frame<Hz ? Side : -Side,true,
                Speed,Rack,Slip,Setup,BodyMotion,Flats{},Car.Id);
            if (Abs(Slip)>Peak) Peak=Abs(Slip);
            if (Frame+1!=Hz && Frame+1!=2*Hz) continue;
            const bool First=Frame+1==Hz;
            const bool Pass=Peak<42 && (First ? -Side*Slip>27 && Speed*.036f>65 : Side*Slip>0 && Speed>0);
            if (!Pass)
            {
                ++Failed;
                std::printf("FAIL id=%d hz=%d side=%d frame=%d peak=%.2f slip=%.2f kmh=%.2f\n",
                    Car.Id,Hz,Side,Frame+1,Peak,Slip,Speed*.036f);
            }
            ++Total;
        }
    }
    std::printf("%d powered slide checks, %d failed\n",Total,Failed);
    return Failed ? 1 : 0;
}
