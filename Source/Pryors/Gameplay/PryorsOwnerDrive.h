#pragma once

#include "CoreMinimal.h"
#include "PryorsNeighbourhoodLand.h"

// Way of the car on loan from the entrance of the street to a gate, in metres of the plot. No world in here.
struct FPryorsOwnerDrive
{
    // Where it parks: on the left half of the lane, beside the car of the raiders.
    static constexpr double Across=-1.6, Short=9;
    TArray<FVector> Points;
    TArray<double> Along,At;

    void Build(int32 Plot,int32 Kind,double Seconds)
    {
        using namespace PryorsNeighbourhoodPlan;
        Points.Reset(); Along.Reset(); At.Reset();
        const FSpot Base=PlotAt(Plot);
        const double Gate=Home[Kind].Deep/2, Low=PlotHigh[Plot], Turn=9;
        const auto OnRoad=[&](double S)
        {
            const FSpot P=Seen(Base,From(RoadAt(S),0,RoadHalf/2));
            return FVector(P.X,P.Y,RoadHigh(S)-Low);
        };
        const auto OnLane=[&](double Y) { return FVector(Across,Y,LaneHigh(Plot,0,Front+LaneLong-(Y-Gate))-Low); };
        const double Last=Lanes[Plot]-Turn;
        const int32 Steps=FMath::CeilToInt32((Last-2)/4);
        for (int32 I=0;I<=Steps;++I) Points.Add(OnRoad(FMath::Lerp(2.,Last,double(I)/Steps)));
        const int32 Bend=Points.Num()-1;
        const FVector A=Points.Last(),B=OnLane(OnRoad(Lanes[Plot]).Y),C=OnLane(Gate+LaneLong-6);
        for (int32 I=1;I<=10;++I)
        {
            const double T=I/10.;
            Points.Add(A*FMath::Square(1-T)+B*2*T*(1-T)+C*T*T);
        }
        const int32 Straight=Points.Num()-1;
        for (double Y=C.Y-4;Y>Gate+Short;Y-=4) Points.Add(OnLane(Y));
        Points.Add(OnLane(Gate+Short));

        // As fast as the bend and the brakes allow, then stretched to the time measured for this gate.
        TArray<double> Speed;
        for (int32 I=0;I<Points.Num();++I)
        {
            Along.Add(I ? Along.Last()+FVector::Dist(Points[I-1],Points[I]) : 0);
            Speed.Add(I>=Bend && I<=Straight ? 11 : 42);
        }
        Speed[0]=3;
        Speed.Last()=1;
        for (int32 I=1;I<Speed.Num();++I) Speed[I]=FMath::Min(Speed[I],FMath::Sqrt(FMath::Square(Speed[I-1])+2*11*(Along[I]-Along[I-1])));
        for (int32 I=Speed.Num()-2;I>=0;--I) Speed[I]=FMath::Min(Speed[I],FMath::Sqrt(FMath::Square(Speed[I+1])+2*10*(Along[I+1]-Along[I])));
        for (int32 I=0;I<Points.Num();++I) At.Add(I ? At.Last()+2*(Along[I]-Along[I-1])/(Speed[I]+Speed[I-1]) : 0);
        const double Stretch=Seconds/At.Last();
        for (double& Each : At) Each*=Stretch;
    }
    double Seconds() const { return At.IsEmpty() ? 0 : At.Last(); }
    double Metres(double Time) const { return Read(At,Along,Time); }
    FVector Place(double Far) const
    {
        const int32 I=Before(Along,Far);
        return FMath::Lerp(Points[I],Points[I+1],FMath::Clamp((Far-Along[I])/FMath::Max(Along[I+1]-Along[I],.001),0.,1.));
    }

private:
    static int32 Before(const TArray<double>& List,double Value)
    {
        int32 I=0;
        while (I<List.Num()-2 && List[I+1]<Value) ++I;
        return I;
    }
    static double Read(const TArray<double>& From,const TArray<double>& To,double Value)
    {
        const int32 I=Before(From,Value);
        return FMath::Lerp(To[I],To[I+1],FMath::Clamp((Value-From[I])/FMath::Max(From[I+1]-From[I],.0001),0.,1.));
    }
};
