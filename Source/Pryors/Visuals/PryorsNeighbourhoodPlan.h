#pragma once

#include <algorithm>
#include <cmath>
#include <iterator>
#include <vector>

#include "PryorsNeighbourhoodHouses.h"

// The street of walled plots, in metres. The plots of 25 December 2026 reach further to the left of
// their gate than to its right. X runs into the street, Y to its right, seen from above.
// Plot axes: origin behind the gate, half way to the back wall; +Y towards the gate, +X right seen from the street. Same handedness as Unreal.
// No engine types here: Tests/neighbourhood.py compiles this file alone.
namespace PryorsNeighbourhoodPlan
{
    inline constexpr double Pi=3.14159265358979323846, Radius=220;
    inline constexpr double RoadHalf=4.5, Front=6.9, LaneLong=93.1, LaneWide=6;
    inline constexpr double PlotDeep=56;
    inline double OwnerDeep=48.18;
    // Sides of a plot, from the middle of its gate.
    inline constexpr double PlotLeft=-56, PlotRight=36;

    inline double OwnerLeft=-40.19, OwnerRight=24.23;
    inline constexpr double WallHigh=3, GateWide=5, FenceHigh=1.6, BarrierHigh=9;
    inline constexpr int Plots=7;
    inline double Depths[Plots]={26.6,32.22,32.22,37.58,26.6,37.58,32.22};

    struct FSpot { double X=0,Y=0,A=0; };
    // A point given in the axes of a spot.
    inline FSpot From(const FSpot& S,double X,double Y,double Turn=0)
    {
        return {S.X+std::cos(S.A)*X-std::sin(S.A)*Y,S.Y+std::sin(S.A)*X+std::cos(S.A)*Y,S.A+Turn};
    }
    // The same place, seen from the axes of Base.
    inline FSpot Seen(const FSpot& Base,const FSpot& S)
    {
        const double X=S.X-Base.X, Y=S.Y-Base.Y;
        return {std::cos(Base.A)*X+std::sin(Base.A)*Y,-std::sin(Base.A)*X+std::cos(Base.A)*Y,S.A-Base.A};
    }

    // Straight metres when Turn is 0, otherwise a bend of that many degrees.
    struct FStretch { double Straight,Turn; };
    inline constexpr FStretch Road[]={{40,0},{0,21.2},{0,-38.8},{0,32.3},{0,-29.9},{0,44.9},{0,-33.6},{0,70.2},{70,0}};
    inline double Long(const FStretch& R) { return R.Turn ? std::abs(R.Turn)*Pi/180*Radius : R.Straight; }
    inline double Length()
    {
        double Sum=0;
        for (const auto& R : Road) Sum+=Long(R);
        return Sum;
    }
    // Where the middle of the road is after S metres. Before the entrance it goes on straight.
    inline FSpot RoadAt(double S)
    {
        FSpot P;
        if (S<0) { P.X=S; return P; }
        for (const auto& R : Road)
        {
            const double L=Long(R), U=std::min(S,L), K=R.Turn*Pi/180/L;
            if (R.Turn)
            {
                P.X+=(std::sin(P.A+K*U)-std::sin(P.A))/K;
                P.Y+=(std::cos(P.A)-std::cos(P.A+K*U))/K;
            }
            else { P.X+=std::cos(P.A)*U; P.Y+=std::sin(P.A)*U; }
            P.A+=K*U;
            S-=U;
            if (S<=1e-9) break;
        }
        return P;
    }
    // Where each lane leaves the road. Odd numbers on the left, even on the right.
    inline constexpr double Lanes[Plots]={51,142.3,362.8,437,651.3,767.9,951.1};
    inline double Side(int Plot) { return Plot%2==0 ? -1. : 1.; }
    inline FSpot PlotAt(int Plot)
    {
        return From(RoadAt(Lanes[Plot]),0,Side(Plot)*(Front+LaneLong+Depths[Plot]/2),Side(Plot)<0 ? 0. : Pi);
    }
    // Sign at the entrance, to the right of whoever arrives.
    inline constexpr double SignX=-.05, SignY=11.2, SignLow=1.15, SignWide=6, SignHigh=1.5;
    // The end of the street keeps its own axes: the owner's gate is at X 140.
    inline FSpot End() { return From(RoadAt(Length()),-140,0); }
    inline FSpot OwnerAt() { return From(End(),140+OwnerDeep/2,0,Pi/2); }
    inline constexpr double TurnX=122, TurnY=6.5, TurnRadius=11;

    struct FRange { double A,B; };
    // Open land beside the pavement, between one lane and the next. Trees and lamps are shared out along it.
    inline std::vector<FRange> Verges(double Hand)
    {
        std::vector<FRange> Result;
        double A=12;
        for (int I=0;I<Plots;++I)
        {
            if (Side(I)!=Hand) continue;
            Result.push_back({A,Lanes[I]-4});
            A=Lanes[I]+4;
        }
        Result.push_back({A,Hand<0 ? Length() : Length()-36});
        return Result;
    }

    // The edge of the land: 60 m from every plot, in panels of about 8 m, joined to the walls of the entrance.
    inline std::vector<FSpot> Fence()
    {
        std::vector<FSpot> All;
        const auto Round=[&](const FSpot& P)
        {
            for (int I=0;I<24;++I) All.push_back({P.X+60*std::cos(I*Pi/12),P.Y+60*std::sin(I*Pi/12)});
        };
        const auto Corners=[&](const FSpot& P,double Left,double Right,double D)
        {
            for (double X : {Left,Right}) for (double Y : {-1.,1.}) Round(From(P,X,Y*D/2));
        };
        for (int I=0;I<Plots;++I) Corners(PlotAt(I),PlotLeft,PlotRight,Depths[I]);
        Corners(OwnerAt(),OwnerLeft,OwnerRight,OwnerDeep);
        for (int I=0;I<=48;++I) Round(RoadAt(Length()*I/48));
        std::sort(All.begin(),All.end(),[](const FSpot& A,const FSpot& B) { return A.X!=B.X ? A.X<B.X : A.Y<B.Y; });
        const auto Half=[](const std::vector<FSpot>& List)
        {
            std::vector<FSpot> H;
            for (const auto& P : List)
            {
                while (H.size()>1)
                {
                    const auto& A=H[H.size()-2]; const auto& B=H.back();
                    if ((B.X-A.X)*(P.Y-A.Y)-(B.Y-A.Y)*(P.X-A.X)>0) break;
                    H.pop_back();
                }
                H.push_back(P);
            }
            H.pop_back();
            return H;
        };
        auto Hull=Half(All);
        std::reverse(All.begin(),All.end());
        for (const auto& P : Half(All)) Hull.push_back(P);
        std::vector<FSpot> Keep;
        for (const auto& P : Hull) if (P.X>=0 || std::abs(P.Y)>=45) Keep.push_back(P);
        size_t First=0;
        for (size_t I=0;I<Keep.size();++I) if (Keep[I].Y<0 && Keep[I].X<Keep[First].X) First=I;
        std::rotate(Keep.begin(),Keep.begin()+First,Keep.end());
        Keep.insert(Keep.begin(),{.15,-15.2});
        Keep.push_back({.15,15.2});
        std::vector<FSpot> Posts{Keep[0]};
        for (size_t I=1;I<Keep.size();++I)
        {
            const auto& A=Keep[I-1]; const auto& B=Keep[I];
            const int N=std::max(1,int(std::round(std::hypot(B.X-A.X,B.Y-A.Y)/8)));
            for (int K=1;K<=N;++K) Posts.push_back({A.X+(B.X-A.X)*K/N,A.Y+(B.Y-A.Y)*K/N});
        }
        return Posts;
    }

    inline constexpr double Ceiling=3.6;
}

#include "PryorsNeighbourhoodHomes.h"
