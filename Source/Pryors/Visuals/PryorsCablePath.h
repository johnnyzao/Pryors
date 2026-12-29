#pragma once
#include <cmath>

namespace GaiaLine
{
    constexpr double Length=435.5, Radius=2.65, Heading=.365;
    constexpr double Leg=300., Turn=16., Cycle=2*(Leg+Turn), Ramp=15.;
    constexpr int Count=20;
    constexpr double Pi=3.141592653589793;
    struct FSpan { double End, Level, Sag; };
    // Place towers clear of the actual quay road, lots and bridge approaches.
    constexpr FSpan Spans[]={{0,8,0},{11,8,0},{117.6,34,1.1},{301.35,53,1.6},
                             {404.25,49,.65},{Length-11,41.7,.05},{Length,41.7,0}};
    inline double Height(double D)
    {
        if (D<=0) return Spans[0].Level;
        for (int I=1; I<7; ++I)
        {
            const auto A=Spans[I-1], B=Spans[I];
            if (D<=B.End)
            {
                const double U=(D-A.End)/(B.End-A.End);
                return A.Level+(B.Level-A.Level)*U-4*B.Sag*U*(1-U);
            }
        }
        return Spans[6].Level;
    }
    struct FPose { double D, Lane, Yaw; };
    inline FPose Pose(double Time,int Index)
    {
        const double Phase=std::fmod(Time+Index*Cycle/Count,Cycle);
        const double T=std::fmod(Phase,Leg+Turn);
        const double Dir=Phase<Leg+Turn ? 1. : -1.;
        const double Angle=Dir>0 ? 0. : Pi;
        if (T>=Leg)
        {
            const double A=Pi*(T-Leg)/Turn;
            return {(Dir>0 ? Length : 0.)+Dir*Radius*std::sin(A),-Dir*Radius*std::cos(A),Angle+A};
        }
        constexpr double Slow=Pi*Radius/Turn, Fast=(Length-Ramp*Slow)/(Leg-Ramp);
        const auto Start=[](double S) {
            return Slow*S+.5*(Fast-Slow)*(S-Ramp/Pi*std::sin(Pi*S/Ramp));
        };
        const double S=T<Ramp ? Start(T) : T>Leg-Ramp ? Length-Start(Leg-T) : Start(Ramp)+Fast*(T-Ramp);
        return {Dir>0 ? S : Length-S,-Dir*Radius,Angle};
    }
}
