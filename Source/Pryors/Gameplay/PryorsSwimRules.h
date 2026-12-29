#pragma once

// Coordinates in centimetres, measured at the upper face of the city's water sheet.
namespace PryorsSwim
{
    constexpr double CentreDepth=55.;
    constexpr float Speed=180.f;
    constexpr double ResetZ=-180.;

    struct FSheet
    {
        double Surface=0., CentreY=0., HalfExtent=0.;
        bool Test=false;

        constexpr double Centre() const { return Surface-CentreDepth; }
        constexpr bool Covers(double X,double Y) const
        {
            return Test ? X>0. : HalfExtent>0. && X>=-HalfExtent && X<=HalfExtent &&
                Y>=CentreY-HalfExtent && Y<=CentreY+HalfExtent;
        }
        // A ground contact needs a small margin to prevent cycling modes at a sloping shore.
        constexpr bool Deep(double Z,bool Grounded) const { return Z<=Centre()-(Grounded ? 2. : 0.); }
        // Allow a fall to reach the surface even where it lies below the usual recovery plane.
        constexpr bool Recover(double X,double Y,double Z,bool CanFloat) const
        {
            return Z<ResetZ && (!CanFloat || !Covers(X,Y) || Z<Centre()-180.);
        }
    };
    constexpr FSheet Porto{-5.,0.,250000.};
    constexpr FSheet Marina{-170.,50000.,1250000.};
}
