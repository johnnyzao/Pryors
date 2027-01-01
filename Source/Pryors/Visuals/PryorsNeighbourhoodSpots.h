#pragma once

#include "PryorsNeighbourhoodPlan.h"

// Where the security devices and the outer doors of each home are. Metres, in plot axes.
// The drawing and the raid read the same places.
namespace PryorsNeighbourhoodPlan
{
    // Way: +1 looks to +Y and -1 to -Y, or the same along X.
    struct FPoint { double X=0,Y=0,Z=0,Way=1; bool bAlongX=false; };
    inline constexpr double Cellar=-11;

    inline FPoint KeypadAt(int Kind) { return {2.8,Home[Kind].Deep/2+.19,1.26,1}; }
    inline FPoint RemoteAt(int Kind) { return {3.03,Home[Kind].Deep/2+.18,1.95,1}; }
    // Box that is hacked, on the outer face of the right pillar. Z is its base.
    inline FPoint BoxAt(int Kind) { return {2.8,Home[Kind].Deep/2+.15,1.15,1}; }
    // Cabinet where the owner puts the firewalls, on the inner face of the same wall. The gate slides to the other side.
    inline FPoint CabinetAt(int Kind) { return {4.2,Home[Kind].Deep/2-.3,.86,-1}; }
    // Front door, on the side of the drive, and the door to the courtyard.
    inline FPoint Of(const FMark& M) { return {M.X,M.Y,M.Z,M.Way,M.bAlongX}; }
    inline FPoint FrontDoor(int Kind) { if (const auto* D=Home[Kind].Data) return Of(D->Front); return {-8,-11.5-Home[Kind].Back,0,1,true}; }
    inline FPoint YardDoor(int Kind) { if (const auto* D=Home[Kind].Data) return Of(D->Back); return {Kind==Owner ? -24. : -21.,Kind==Owner ? -8. : -6.,0,1}; }
    // Gate, front door, container and plantation. The one of the container stands on a post beside its doors.
    inline FPoint SensorAt(int Kind,int I)
    {
        const FHome& H=Home[Kind];
        if (I==0) return {3.7,H.Deep/2-.35,2.2,-1};
        if (I==1) { const FPoint D=FrontDoor(Kind); if (Home[Kind].Data) return {D.X,D.Y+.19,2.64,1}; return {D.X+.09,D.Y,2.64,1,true}; }
        if (I==2) return {H.Container.X0-.35,H.Container.Y1+.3,2.3,1};
        return {0,0,Cellar+3.36,1};
    }
    // Gate, looking at the lane, and yard, looking at the courtyard from beside its door.
    inline FPoint CameraAt(int Kind,int I)
    {
        if (I==0) return {4.2,Home[Kind].Deep/2-.15,WallHigh+.72,1};
        if (I==1 && Home[Kind].Data) return Of(Home[Kind].Data->Eye);
        if (I==1) { const FPoint D=YardDoor(Kind); return {D.X+1.7,D.Y+.06,2.6,1}; }
        return {5.3,0,Cellar+2.95,0};
    }
    // Storage room, under the workbench, beside the power box, behind the water tank, on the tool chest and on the last tyre rack.
    inline FPoint UnitAt(int Kind,int I)
    {
        const double Y=-Home[Kind].Back;
        const bool bOwner=Kind==Owner;
        if (const auto* D=Home[Kind].Data)
        {
            const int Slot=I<0 || I>5 ? 0 : I;
            FPoint P=Of(D->Units[Slot]);
            // Leave room for the battery on the left and a clear approach to both controls.
            if (!Slot && D==BrickHome.Data) { P.X=-19.; P.Way=-1; }
            if (!Slot && D==FourthHome.Data) P.X=-11.14;
            return P;
        }
        const FPoint Nooks[]={{-24,-23.72+Y,1.9,1},{-12.6,-23.6+Y,.05,1},{-18.6,-24.08+Y,.8,-1},
            bOwner ? FPoint{-59.3,30.95,0,1} : FPoint{-53.3,26.95,0,1},
            bOwner ? FPoint{23.24,9.05,1.45,-1,true} : FPoint{21.24,10.05,1.45,-1,true},
            bOwner ? FPoint{23.15,22.9,1.43,-1,true} : FPoint{21.15,23.9,1.43,-1,true}};
        return Nooks[I<0 || I>5 ? 0 : I];
    }
    // Fake terminals hang on walls of the first rooms without furniture.
    inline FPoint DecoyAt(int Kind,int I)
    {
        const double Y=-Home[Kind].Back;
        if (const auto* D=Home[Kind].Data) return Of(D->Decoys[I<0 || I>2 ? 0 : I]);
        const FPoint Walls[]={{-28.6,-23.72+Y,1.1,1},{-34.3,-15.72+Y,1.1,1},{-21.2,-15.72+Y,1.1,1}};
        return Walls[I<0 || I>2 ? 0 : I];
    }

    // Rack with the key copy, on the inner side of the front wall, beside the door to the courtyard.
    inline FPoint RackAt(int Kind) { if (const auto* D=Home[Kind].Data) return Of(D->Rack); return {-19.3,YardDoor(Kind).Y-.2,1.45,-1}; }

    // Outer doors, in the order in which they are drawn.
    struct FDoorway { double X=0,Y=0,Wide=0; bool bAlongX=true; int Out=1; bool bGate=false,bFarHinge=false; };
    inline constexpr int MostDoors=12;
    inline int Doorways(const FHome& Layout,FDoorway (&List)[MostDoors])
    {
        int Total=0;
        for (const FWall& W : Layout.Walls)
        {
            if (!W.Out) continue;
            const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
            for (int I=0;I<W.Count;++I)
            {
                const auto& O=W.Holes[I];
                if (O.bShutter || Total==MostDoors) continue;
                List[Total++]={bAlongX ? O.At : (W.X0+W.X1)/2,bAlongX ? (W.Y0+W.Y1)/2 : O.At,O.Wide,bAlongX,W.Out,O.bGate,O.bFarHinge};
            }
        }
        return Total;
    }

    inline int Doorways(int Kind,FDoorway (&List)[MostDoors]) { return Doorways(Home[Kind],List); }
    // Only the resident can operate the bathroom leaf. Raid entrances stay unchanged.
    inline int ResidentDoors(int Kind,FDoorway (&List)[MostDoors])
    {
        int Count=Doorways(Kind,List);
        if (Home[Kind].Data==&FirstData && Count<MostDoors)
        {
            const auto& W=FirstWalls[std::size(FirstWalls)-1];
            List[Count++]={ (W.X0+W.X1)/2,W.Holes[0].At,W.Holes[0].Wide,false,1 };
        }
        return Count;
    }

    inline int SavedDoorBits(int Kind)
    {
        FDoorway List[MostDoors];
        const int Legacy=Doorways(Original[Kind],List);
        const int Active=Doorways(Home[Kind],List);
        return std::max(std::max(Legacy,Active),Kind==Phase3 ? Doorways(FourthHome,List) : Kind==Owner ? std::max(Doorways(RanchHome,List),Doorways(BrickHome,List)) : 0);
    }

    // Basic cameras, which come with every house: beside each outer door, at the gate, at the container and over the power box.
    enum class EWatch { Door, Gate, Container, Power };
    struct FWatch { FPoint At; EWatch Over=EWatch::Door; };
    inline constexpr int MostWatches=MostDoors+3;
    inline int Watches(int Kind,FWatch (&List)[MostWatches])
    {
        const FHome& H=Home[Kind];
        int Total=0;
        for (const FWall& W : H.Walls)
        {
            if (!W.Out) continue;
            const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
            const double From=bAlongX ? W.X0 : W.Y0, Until=bAlongX ? W.X1 : W.Y1;
            const double Face=bAlongX ? (W.Out>0 ? W.Y1 : W.Y0) : (W.Out>0 ? W.X1 : W.X0);
            for (int I=0;I<W.Count;++I)
            {
                const auto& O=W.Holes[I];
                if (O.bShutter || Total==MostDoors) continue;
                // On the side of smaller X or Y, where there is wall for it.
                double Along=O.At-O.Wide/2-.6;
                if (Along<From+.3) Along=O.At+O.Wide/2+.6;
                if (Along>Until-.3) Along=O.At;
                // Two gates side by side: each camera on the outer side of its own.
                if (O.bGate) Along=O.At+(O.At<(From+Until)/2 ? -1 : 1)*(O.Wide/2+.35);
                List[Total++]={{bAlongX ? Along : Face,bAlongX ? Face : Along,2.7,double(W.Out),!bAlongX},EWatch::Door};
            }
        }
        // Two on posts, one on the back wall.
        List[Total++]={{6.4,H.Deep/2-.9,2.7,-1},EWatch::Gate};
        List[Total++]={{H.Container.X1+.45,H.Container.Y1+.3,2.7,1},EWatch::Container};
        List[Total++]={{H.Power.X+1.6,H.Power.Y+(H.Data ? .085 : .1),2.7,-1},EWatch::Power};
        return Total;
    }
}
