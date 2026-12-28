#include "PryorsNeighbourhood.h"
#include "PryorsFootAudio.h"
#include "PryorsNeighbourhoodLand.h"

// The home of this visit, chosen when the street is built. Defined in PryorsNeighbourhood.cpp.
namespace PryorsNeighbourhoodPlan::Built { extern int32 Living; }

// Which ground lies under a foot in My Base, from the plan: paths have no collision of their own.
namespace PryorsNeighbourhoodPlan::Steps
{
    // The road, sampled once: distance along it of the point closest to P.
    double Along(const FSpot& P)
    {
        constexpr double Start=-30, Step=4;
        static const double Total=Length();
        static const std::vector<FSpot> Line=[]
        {
            std::vector<FSpot> Result;
            for (double S=Start;S<=Total;S+=Step) Result.push_back(RoadAt(S));
            return Result;
        }();
        size_t Best=0; double Least=1e18;
        for (size_t I=0;I<Line.size();++I)
        {
            const double D=(Line[I].X-P.X)*(Line[I].X-P.X)+(Line[I].Y-P.Y)*(Line[I].Y-P.Y);
            if (D<Least) { Least=D; Best=I; }
        }
        double S=Start+Best*Step;
        for (int I=0;I<3;++I) S=std::clamp(S+Seen(RoadAt(S),P).X,Start,Total);
        return S;
    }

    // Inside a plot, in its own axes. Kind is the home that stands there.
    EPryorsFloor Plot(const FHome& H,const FSpot& P)
    {
        // The walls between two rooms count as the house too.
        for (const auto& R : H.Rooms) if (P.X>R.X0-.2 && P.X<R.X1+.2 && P.Y>R.Y0-.2 && P.Y<R.Y1+.2) return EPryorsFloor::Hard;
        // The last path of the list that holds the foot is the one on top.
        for (size_t I=H.Paths.size();I-->0;)
        {
            const auto& Path=H.Paths[I];
            if (P.X<Path.X0 || P.X>Path.X1 || P.Y<Path.Y0 || P.Y>Path.Y1) continue;
            return Path.Kind==EPath::Earth ? EPryorsFloor::Earth : Path.Kind==EPath::Paving ? EPryorsFloor::Stone : EPryorsFloor::Hard;
        }
        return EPryorsFloor::Earth;
    }

    // Outside the plots, in street axes: road and circle, then verge and lanes. The open land stays as it was.
    EPryorsFloor Street(const FSpot& P)
    {
        static const double Total=Length();
        static const FSpot Last=End();
        const FSpot Circle=Seen(Last,P);
        const double CircleX=Circle.X-TurnX, CircleY=Circle.Y-TurnY, Round=std::hypot(CircleX,CircleY);
        const double S=Along(P);
        const FSpot Beside=Seen(RoadAt(S),P);
        const double Off=std::hypot(Beside.X,Beside.Y);
        if (Off<=RoadHalf || Round<=TurnRadius) return EPryorsFloor::Hard;
        for (int I=0;I<Plots;++I)
        {
            const FSpot Lane=Seen(RoadAt(Lanes[I]),P);
            const double V=Lane.Y*Side(I);
            if (std::abs(Lane.X)<=LaneWide/2 && V>RoadHalf && V<=Front+LaneLong) return EPryorsFloor::Gravel;
        }
        // Pavement round the circle, with the straight piece that closes it.
        if ((Round<=13.4 && CircleY>=Round*(RoadHalf-TurnY)/TurnRadius) || (std::abs(Circle.X-138)<=2 && std::abs(Circle.Y-5.7)<=1.2))
            return EPryorsFloor::Stone;
        // On the side of the circle the pavement stops before the road does.
        if (Off<=Front && S>=0 && S<=(Beside.Y>0 ? Total-30.6 : Total)) return EPryorsFloor::Stone;
        return EPryorsFloor::Hard;
    }
}

EPryorsFloor PryorsNeighbourhood::StepFloor(const FVector& Feet,int32 Kind)
{
    using namespace PryorsNeighbourhoodPlan;
    const int32 Living=Kind==INDEX_NONE ? Built::Living : Kind;
    // The own yard is the zero of the world. Far below the lowest ground there is only the basement.
    const bool bOwner=Living==Owner;
    const int32 Resident=PryorsNeighbourhood::ResidentIndex();
    if (Feet.Z<-100*(bOwner ? EndHigh() : PlotHigh[Resident])-200) return EPryorsFloor::Hard;
    const FSpot P=From(bOwner ? OwnerAt() : PlotAt(Resident),Feet.X/100,Feet.Y/100);
    for (int I=0;I<=Plots;++I)
    {
        // The leased plot takes the home of the player, the others their drawn phase.
        const int32 There=I==Plots ? int32(Owner) : I==Resident && !bOwner ? Living : int32(Drawn[I]);
        const FHome& H=Home[There];
        const FSpot Q=Seen(I==Plots ? OwnerAt() : PlotAt(I),P);
        if (Q.X>=H.X0 && Q.X<=H.X1 && std::abs(Q.Y)<=H.Deep/2)
            return PryorsNeighbourhood::Vacant(I) ? EPryorsFloor::Earth : Steps::Plot(H,Q);
    }
    return Steps::Street(P);
}
