#include "../Source/Pryors/Visuals/PryorsCablePath.h"
#include <cassert>
#include <cstdio>

int main()
{
    using namespace GaiaLine;
    double gap=1000, speed=0, distance=0;
    for (int frame=0; frame<=int(Cycle*60); ++frame)
    {
        const double t=frame/60.;
        const auto p=Pose(t,0), q=Pose(t+1./60,0);
        const double step=std::hypot(p.D-q.D,p.Lane-q.Lane,Height(p.D)-Height(q.D));
        if (t<Leg) distance+=step;
        speed=std::fmax(speed,step*60);
        assert(std::cos(p.Yaw-q.Yaw)>.9999);
        if (t>=Leg && t<Leg+Turn) assert(Height(p.D)==41.7);
        if (t>=Cycle-Turn) assert(Height(p.D)==8.);
        for (int i=1;i<Count;++i)
        {
            const auto other=Pose(t,i);
            gap=std::fmin(gap,std::hypot(other.D-p.D,other.Lane-p.Lane));
        }
    }
    assert(Pose(0,0).D==Pose(Cycle,0).D && Pose(Leg,0).D==Length);
    assert(gap>5.29 && speed<2.3 && distance>437 && distance<445);
    std::printf("PASS Gaia route %.2f m, peak %.3f m/s, minimum separation %.2f m\n",distance,speed,gap);
}
