"""The street of walled plots: distances, the approved places of the house and both ways into the basement.

python Tests/neighbourhood.py
Compiles the engine-free headers PryorsNeighbourhood*.h alone. It does not open the game.
"""
import subprocess
import tempfile
from pathlib import Path

from loot_reveal import compiler

ROOT = Path(__file__).resolve().parents[1]
MAIN = r"""
#include "PryorsNeighbourhoodLand.h"
#include "PryorsNeighbourhoodSpots.h"
#include <cstdio>
#include <vector>
using namespace PryorsNeighbourhoodPlan;
struct FBox { FSpot At; double W,D; };
double ToBox(const FBox& B,const FSpot& P)
{
    const FSpot L=Seen(B.At,P);
    return std::hypot(std::max(0.,std::abs(L.X)-B.W/2),std::max(0.,std::abs(L.Y)-B.D/2));
}
double Gap(const FBox& A,const FBox& B)
{
    double Best=1e9;
    for (int Pass=0;Pass<2;++Pass)
    {
        const FBox& P=Pass ? B : A; const FBox& Q=Pass ? A : B;
        for (int I=0;I<=100;++I) for (double S : {-.5,.5})
        {
            Best=std::min(Best,ToBox(Q,From(P.At,P.W*(I/100.-.5),P.D*S)));
            Best=std::min(Best,ToBox(Q,From(P.At,P.W*S,P.D*(I/100.-.5))));
        }
    }
    return Best;
}
int Bad=0;
void Check(bool bGood,const char* What,double Value) { printf("%s %s %.2f\n",bGood ? "ok  " : "FAIL",What,Value); Bad+=!bGood; }
int main(int argc,char**)
{
    for (int Site=0;Site<Plots;++Site) for (int Choice : {int(Phase1),int(Phase2),int(Phase3),FourthChoice})
    {
        const int Kind=Tier(Choice);
        UseNewHomes(true,Kind,Choice,Site);
        const auto& H=Home[Kind];
        const auto FrontGate=From(PlotAt(Site),0,H.Deep/2);
        const auto LaneEnd=From(RoadAt(Lanes[Site]),0,Side(Site)*(Front+LaneLong));
        const FBox Yard={From(PlotAt(Site),(H.X0+H.X1)/2,0),H.X1-H.X0,H.Deep};
        bool Fits=H.X0>=PlotLeft && H.X1<=PlotRight && H.Deep==Depths[Site]
            && std::hypot(FrontGate.X-LaneEnd.X,FrontGate.Y-LaneEnd.Y)<.01;
        for (int I=0;I<Plots;++I) if (I!=Site)
            Fits&=Gap(Yard,{From(PlotAt(I),(PlotLeft+PlotRight)/2,0),PlotRight-PlotLeft,Depths[I]})>0;
        Fits&=Gap(Yard,{From(OwnerAt(),(OwnerLeft+OwnerRight)/2,0),OwnerRight-OwnerLeft,OwnerDeep})>0;
        printf("plot %d choice %d ",Site+1,Choice);
        Check(Fits,"full-size house and lane, depth m",H.Deep);
    }
    UseNewHomes(false);
    for (int I=0;I<Homes;++I) Check(Home[I].Walls.data()==Original[I].Walls.data(),"original layout available",I);
    UseNewHomes(true,Tier(FourthChoice),FourthChoice);
    FDoorway FourthDoors[MostDoors];
    Check(Home[Phase3].Data==&FourthData && Depths[0]==FourthHome.Deep && Doorways(Phase3,FourthDoors)==8,"fourth residence selected",Depths[0]);
    UseNewHomes(true,Tier(BrickChoice),BrickChoice);
    Check(Tier(BrickChoice)==Owner && Home[Owner].Data==&BrickData && OwnerLeft==BrickHome.X0 && OwnerRight==BrickHome.X1,"brick residence selected",OwnerDeep);
    const bool bFourth=argc==2, bBrick=argc==3;
    UseNewHomes(true,Phase1,bBrick ? BrickChoice : bFourth ? FourthChoice : Phase1);
    Check(SavedDoorBits(Phase1)==4 && SavedDoorBits(Phase2)==5 && SavedDoorBits(Phase3)>=7 && SavedDoorBits(Owner)>=9,"older door masks fit",SavedDoorBits(Owner));
    std::vector<FBox> Land;
    for (int I=0;I<Plots;++I) Land.push_back({From(PlotAt(I),(PlotLeft+PlotRight)/2,0),PlotRight-PlotLeft,Depths[I]});
    Land.push_back({From(OwnerAt(),(OwnerLeft+OwnerRight)/2,0),OwnerRight-OwnerLeft,OwnerDeep});
    double Near=1e9,Pavement=1e9,Edge=1e9,Step=0;
    for (size_t I=0;I<Land.size();++I) for (size_t K=0;K<I;++K) Near=std::min(Near,Gap(Land[I],Land[K]));
    Check(Near>=200,"nearest plots, m",Near);
    for (int I=0;I<Plots;++I) for (double S=0;S<=Length();S+=1) Pavement=std::min(Pavement,ToBox(Land[I],RoadAt(S))-Front);
    Check(Pavement>=60,"wall to pavement, m",Pavement);
    for (double S=0;S+1<Length();S+=1) { const FSpot A=RoadAt(S),B=RoadAt(S+1); Step=std::max(Step,std::abs(std::hypot(B.X-A.X,B.Y-A.Y)-1)); }
    Check(Step<.01,"road without jumps, m",Step);
    // Every gate looks at the end of its own lane.
    Step=0;
    for (int I=0;I<Plots;++I)
    {
        const FSpot Gate=From(PlotAt(I),0,Depths[I]/2),Mouth=From(RoadAt(Lanes[I]),0,Side(I)*(Front+LaneLong));
        Step=std::max(Step,std::hypot(Gate.X-Mouth.X,Gate.Y-Mouth.Y));
    }
    Check(Step<.01,"gate at the end of the lane, m",Step);
    const FSpot Gate=From(OwnerAt(),0,OwnerDeep/2),Last=RoadAt(Length());
    Check(std::hypot(Gate.X-Last.X,Gate.Y-Last.Y)<.01,"owner's gate at the end of the road, m",std::hypot(Gate.X-Last.X,Gate.Y-Last.Y));
    const auto Posts=Fence();
    // The approved line is 60 m from the plots, and comes in where it joins the walls of the entrance.
    double Long=0,Panel=0,Entrance=1e9;
    for (size_t I=1;I<Posts.size();++I)
    {
        const double L=std::hypot(Posts[I].X-Posts[I-1].X,Posts[I].Y-Posts[I-1].Y);
        Long+=L; Panel=std::max(Panel,L);
        for (const auto& P : Land) { double& Least=Posts[I].X<Lanes[0]+56 ? Entrance : Edge; Least=std::min(Least,ToBox(P,Posts[I])); }
    }
    Check(Edge>=59.4,"fence to plots, m",Edge);
    Check(Entrance>=45,"fence to plots beside the entrance, m",Entrance);
    Check(Panel<13,"longest fence panel, m",Panel);
    Check(std::abs(Posts.front().Y+15.2)<.01 && std::abs(Posts.back().Y-15.2)<.01,"fence closes on the entrance, m",Long);
    // Every home: ways out, openings, pieces of the yard and furniture.
    const char* Names[Homes]={"phase 1","phase 2","phase 3","owner"};
    const auto Meet=[](const FThing& A,double X0,double Y0,double X1,double Y1) { return A.X0<X1-.002 && A.X1>X0+.002 && A.Y0<Y1-.002 && A.Y1>Y0+.002; };
    for (int Kind=0;Kind<Homes;++Kind)
    {
        const FHome& H=Home[Kind];
        printf("home %s\n",Names[Kind]);
        const auto Roofed=[&](double X,double Y) { for (const auto& R : H.Roofs) if (X>R.X0 && X<R.X1 && Y>R.Y0 && Y<R.Y1) return true; return false; };
        const FBox Inner{{(H.X0+H.X1)/2,0},H.X1-H.X0-.6,H.Deep-.6};
        const FArea& C=H.Container; const FArea& G=H.Workshop;
        const FSpot Out=LiftStep(H),Doors{DoorsOf(H).X,DoorsOf(H).Y+2.6},Step2{H.Grate.X+GrateStep,H.Grate.Y};
        Check(ToBox(Inner,Out)==0 && ToBox(Inner,Step2)==0 && !Roofed(Step2.X,Step2.Y),"ways out inside the walls, m",Step2.X-H.X0);
        Check(Out.X>C.X0+.5 && Out.X<C.X1-.5 && Out.Y<C.Y1-1 && Out.Y>H.Hatch.Y+1.55+.4,"out of the lift, inside the container, m",C.Y1-Out.Y);
        Check(H.Hatch.X-1.6>C.X0+.08 && H.Hatch.X+1.6<C.X1-.08 && H.Hatch.Y-1.55>C.Y0+.08,"lift inside the container, m",H.Hatch.X-1.6-C.X0);
        Check(C.X0>H.X0+1 && C.X1<H.X1-1 && C.Y0>-H.Deep/2+1 && G.X1<H.X1-1 && G.Y1<H.Deep/2-1,"container and workshop inside the walls, m",H.X1-G.X1);
        Check(GrateStep-1>.5,"way out clear of the grate posts, m",GrateStep-1);
        Check(H.Start.Y>H.Deep/2+3,"visit starts outside the gate, m",H.Start.Y-H.Deep/2);
        int Wrong=0;
        for (const auto& W : H.Walls)
        {
            const bool bX=W.X1-W.X0>W.Y1-W.Y0;
            const double A=bX ? W.X0 : W.Y0,B=bX ? W.X1 : W.Y1;
            for (int I=0;I<W.Count;++I) Wrong+=!(W.Holes[I].At-W.Holes[I].Wide/2>A && W.Holes[I].At+W.Holes[I].Wide/2<B && (!I || W.Holes[I].At-W.Holes[I].Wide/2>W.Holes[I-1].At+W.Holes[I-1].Wide/2));
            // Out is what a closed house draws, so a wall with the open air on one side must have it.
            const double X=(W.X0+W.X1)/2,Y=(W.Y0+W.Y1)/2,DX=bX ? 0 : .4,DY=bX ? .4 : 0;
            const auto Open=[&](double A,double B) { if (Kind==Owner && !bBrick) for (const auto& R : RanchCovered) if (A>R.X0 && A<R.X1 && B>R.Y0 && B<R.Y1) return true; return !Roofed(A,B); };
            const int Air=int(Open(X+DX,Y+DY))-int(Open(X-DX,Y-DY));
            if (Air!=W.Out) { printf("FAIL wall %.1f %.1f out %d, air %d\n",X,Y,W.Out,Air); ++Wrong; }
        }
        Check(Wrong==0,"walls and openings wrong",Wrong);
        // Nothing stands on a way out, on the start, outside the plot or in a house.
        double Clear=1e9; int Lost=0;
        for (const auto& Part : H.Yard) for (const auto& T : Part)
        {
            const FBox Block{{(T.X0+T.X1)/2,(T.Y0+T.Y1)/2},T.X1-T.X0,T.Y1-T.Y0};
            for (const FSpot& P : {Out,Doors,Step2,H.Start}) Clear=std::min(Clear,ToBox(Block,P));
            bool bIn=T.X0<H.X0 || T.X1>H.X1 || Meet(T,C.X0,C.Y0,C.X1,C.Y1) || std::abs(T.Y0)>H.Deep/2 || std::abs(T.Y1)>H.Deep/2;
            for (const auto& R : H.Roofs) bIn=bIn || Meet(T,R.X0,R.Y0,R.X1,R.Y1);
            if (bIn) { printf("FAIL yard piece at %.2f %.2f\n",Block.At.X,Block.At.Y); ++Lost; }
        }
        // The yard of each phase: no piece in another.
        std::vector<FThing> Pieces;
        for (const auto& Part : H.Yard) for (const auto& T : Part)
        {
            for (const auto& Each : Pieces) if (Meet(T,Each.X0,Each.Y0,Each.X1,Each.Y1)) { printf("FAIL yard piece at %.2f %.2f in another\n",T.X0,T.Y0); ++Lost; }
            Pieces.push_back(T);
        }
        // Every place of a device or of the central unit is clear of doors and windows of its own wall, and inside the plot.
        int Hidden=0;
        const auto Place=[&](const FPoint& P,const char* What,int I)
        {
            bool bBad=P.X<H.X0+.3 || P.X>H.X1-.3 || std::abs(P.Y)>H.Deep/2;
            for (const auto& W : H.Walls)
            {
                const bool bX=W.X1-W.X0>W.Y1-W.Y0;
                if (bX==P.bAlongX || P.X<W.X0-.6 || P.X>W.X1+.6 || P.Y<W.Y0-.6 || P.Y>W.Y1+.6) continue;
                for (int K=0;K<W.Count;++K) if (std::abs((bX ? P.X : P.Y)-W.Holes[K].At)<W.Holes[K].Wide/2+.25 && P.Z<W.Holes[K].High) bBad=true;
            }
            if (bBad) { printf("FAIL %s %d at %.2f %.2f\n",What,I,P.X,P.Y); ++Hidden; }
        };
        for (int I=0;I<3;++I) { Place(SensorAt(Kind,I),"sensor",I); Place(DecoyAt(Kind,I),"decoy",I); }
        for (int I=0;I<2;++I) Place(CameraAt(Kind,I),"camera",I);
        for (int I=0;I<6;++I) Place(UnitAt(Kind,I),"unit",I);
        Place(RackAt(Kind),"rack",0);
        Check(Hidden==0,"places of devices wrong",Hidden);
        FDoorway List[MostDoors];
        const int Total=Doorways(Kind,List);
        const int Expected[Homes]={1,3,bFourth ? 8 : 5,bBrick ? 8 : 9};
        Check(Total==Expected[Kind],"outer doors",Total);
        // Furniture: under a roof, clear of walls and of 0.9 m before each door, and not one in another.
        std::vector<FThing> Set;
        const auto Add=[&](const FPlaced& F)
        {
            const FModel& M=Models[F.Model];
            const double W=M.Wide*F.Wide/2,D=M.Deep*F.Deep/2,X=F.Turn%2 ? W : D,Y=F.Turn%2 ? D : W;
            if (F.Up==0) Set.push_back({F.X-X,F.Y-Y,F.X+X,F.Y+Y,M.High,EThing::Wall});
        };
        for (const auto& Part : H.Set) for (const auto& F : Part) Add(F);
        for (const auto& Part : H.Pieces) for (const auto& T : Part) if (T.Kind!=EThing::Screens) Set.push_back(T);
        int Blocked=0;
        for (size_t I=0;I<Set.size();++I)
        {
            const auto& T=Set[I];
            const auto Fail=[&](const char* What) { printf("FAIL piece %zu at %.2f %.2f: %s\n",I,(T.X0+T.X1)/2,(T.Y0+T.Y1)/2,What); ++Blocked; };
            for (size_t K=0;K<I;++K) if (Meet(T,Set[K].X0,Set[K].Y0,Set[K].X1,Set[K].Y1)) Fail("in another piece");
            if (!Roofed(T.X0+.01,T.Y0+.01) || !Roofed(T.X1-.01,T.Y1-.01)) Fail("outside");
            for (const auto& W : H.Walls)
            {
                if (Meet(T,W.X0,W.Y0,W.X1,W.Y1)) Fail("in a wall");
                const bool bX=W.X1-W.X0>W.Y1-W.Y0;
                for (int O2=0;O2<W.Count;++O2)
                {
                    const auto& O=W.Holes[O2];
                    if (O.bShutter || O.bGate) continue;
                    const double A=O.At-O.Wide/2,B=O.At+O.Wide/2;
                    if (bX ? Meet(T,A,W.Y0-.9,B,W.Y1+.9) : Meet(T,W.X0-.9,A,W.X1+.9,B)) Fail("before a door");
                }
            }
        }
        Check(Blocked==0,"furniture in the way",Blocked);
        Check(Clear>.6,"pieces clear of the ways out, m",Clear);
        Check(Lost==0,"pieces out of place",Lost);
        // An upgrade only adds: what the first house holds stays where it was, and so do both ways down.
        int Moved=0;
        for (size_t I=0;Kind<Owner && !H.Data && I<10;++I)
        {
            const auto& A=Original[Phase1].Set[0][I]; const auto& B=H.Set[0][I];
            Moved+=A.Model!=B.Model || std::abs(A.X-B.X)>.01 || std::abs(A.Y-H.Back-B.Y)>.01;
        }
        Check(Moved==0,"owned pieces moved",Moved);
        const FHome& First=Original[Phase1];
        if (Kind<Owner && !H.Data) Check(H.Hatch.X==First.Hatch.X && H.Hatch.Y==First.Hatch.Y && H.Grate.X==First.Grate.X && H.Grate.Y==First.Grate.Y && H.Back==0,"ways down where they were",0);
        // Walk from outside the gate, every door open, in squares of 25 cm, for a body of 35 cm of radius.
        {
            const double Cell=.25,Body=.35;
            const int Wide=int((H.X1-H.X0)/Cell),Deep=int(H.Deep/Cell);
            std::vector<FArea> Solid;
            for (const auto& W : H.Walls)
            {
                const bool bX=W.X1-W.X0>W.Y1-W.Y0;
                double Done=bX ? W.X0 : W.Y0;
                const auto Part=[&](double A,double B) { if (B>A) Solid.push_back(bX ? FArea{A,W.Y0,B,W.Y1} : FArea{W.X0,A,W.X1,B}); };
                for (int I=0;I<W.Count;++I) if (!W.Holes[I].bShutter) { Part(Done,W.Holes[I].At-W.Holes[I].Wide/2); Done=W.Holes[I].At+W.Holes[I].Wide/2; }
                Part(Done,bX ? W.X1 : W.Y1);
            }
            for (const auto& Part : H.Yard) for (const auto& T : Part) Solid.push_back({T.X0,T.Y0,T.X1,T.Y1});
            for (const auto& Part : H.Pieces) for (const auto& T : Part) Solid.push_back({T.X0,T.Y0,T.X1,T.Y1});
            for (const auto& Part : H.Set) for (const auto& F : Part)
            {
                const FModel& M=Models[F.Model];
                const double W=M.Wide*F.Wide/2,D=M.Deep*F.Deep/2,X=F.Turn%2 ? W : D,Y=F.Turn%2 ? D : W;
                Solid.push_back({F.X-X,F.Y-Y,F.X+X,F.Y+Y});
            }
            if (H.Data)
            {
                for (const auto& T : H.Data->Posts) Solid.push_back(T);
                for (const auto& S : H.Data->Solids) if (S.Z<1.8 && S.Z+S.High>.25) Solid.push_back(S.At);
            }
            const auto Free=[&](double X,double Y)
            {
                if (X<H.X0+Body || X>H.X1-Body || std::abs(Y)>H.Deep/2-Body) return false;
                for (const auto& S : Solid) if (X>S.X0-Body && X<S.X1+Body && Y>S.Y0-Body && Y<S.Y1+Body) return false;
                return true;
            };
            std::vector<char> Seen2(Wide*Deep,0);
            std::vector<int> Todo;
            const auto Add2=[&](int X,int Y)
            {
                if (X<0 || Y<0 || X>=Wide || Y>=Deep || Seen2[Y*Wide+X] || !Free(H.X0+(X+.5)*Cell,-H.Deep/2+(Y+.5)*Cell)) return;
                Seen2[Y*Wide+X]=1; Todo.push_back(Y*Wide+X);
            };
            Add2(int(-H.X0/Cell),int((H.Deep-1.2)/Cell));
            for (size_t I=0;I<Todo.size();++I) { const int X=Todo[I]%Wide,Y=Todo[I]/Wide; Add2(X+1,Y); Add2(X-1,Y); Add2(X,Y+1); Add2(X,Y-1); }
            const auto Reached=[&](double X0,double Y0,double X1,double Y1)
            {
                for (int I : Todo) { const double X=H.X0+(I%Wide+.5)*Cell,Y=-H.Deep/2+(I/Wide+.5)*Cell; if (X>X0 && X<X1 && Y>Y0 && Y<Y1) return true; }
                return false;
            };
            int Cut=0;
            for (const auto& R : H.Rooms) if (!Reached(R.X0,R.Y0,R.X1,R.Y1)) { printf("FAIL room at %.2f %.2f not reached\n",R.X0,R.Y0); ++Cut; }
            Check(Cut==0,"rooms not reached",Cut);
            if (H.Data)
            {
                std::vector<FMark> Rounds;
                for (const auto& Each : H.Data->Rounds) for (const auto& P : Each) Rounds.push_back(P);
                int Stuck=0,Index=0;
                for (const auto& P : Rounds) { if (!Reached(P.X-.3,P.Y-.3,P.X+.3,P.Y+.3)) { printf("FAIL guard point %d at %.2f %.2f\n",Index,P.X,P.Y); ++Stuck; } ++Index; }
                Check(Stuck==0,"guard points not walkable",Stuck);
                int Full=0;
                for (const auto& Car : H.Data->Cars)
                {
                    // Bay uses the plan yaw. Project the length along the vehicle's forward axis.
                    const double Cosine=std::abs(std::cos(Car.A)), Sine=std::abs(std::sin(Car.A));
                    const double DX=2.62*Cosine+1.02*Sine,DY=2.62*Sine+1.02*Cosine;
                    const FArea B{Car.X-DX,Car.Y-DY,Car.X+DX,Car.Y+DY};
                    for (const auto& S : Solid) if (S.X0<B.X1 && S.X1>B.X0 && S.Y0<B.Y1 && S.Y1>B.Y0) { printf("FAIL car at %.2f %.2f meets %.2f %.2f %.2f %.2f\n",Car.X,Car.Y,S.X0,S.Y0,S.X1,S.Y1); ++Full; }
                }
                Check(Full==0,"cars fit",Full);
            }
            FWatch Eyes[MostWatches];
            const int Watching=Watches(Kind,Eyes);
            double Apart=1e9;
            for (int I=0;I<Watching;++I) for (int K=0;K<I;++K) Apart=std::min(Apart,std::hypot(Eyes[I].At.X-Eyes[K].At.X,Eyes[I].At.Y-Eyes[K].At.Y));
            Check(Apart>.5,"cameras apart, m",Apart);
        }
    }
    // The drawing this street was chosen from: middle of each plot.
    const double Picked[][2]={{57.4,-127.6},{104.6,144.7},{371.4,-116.6},{421.9,150.9},{688.4,-94.9},{733.4,191.2},{995,-7.9}};
    Step=0;
    for (int I=0;I<Plots;++I)
    {
        // Compare at the original depth. The gate stays fixed as the rear wall moves.
        const auto Reference=From(PlotAt(I),0,(Depths[I]-PlotDeep)/2);
        Step=std::max(Step,std::hypot(Reference.X-Picked[I][0],Reference.Y-Picked[I][1]));
    }
    Check(Step<.1,"plots where they were drawn, m",Step);
    Check(std::abs(Length()-1150.18)<.1,"length of the street, m",Length());
    // Hills.
    const FLand Hills;
    // Every sightline from the plots and gate must meet land above the eye before the mesh ends.
    double Clearance=1e9;
    auto Eyes=Hills.Yards;
    Eyes.push_back({0,0});
    for (const auto& Eye : Eyes) for (int Angle=0;Angle<360;Angle+=3)
    {
        const double DX=std::cos(Angle*Pi/180),DY=std::sin(Angle*Pi/180);
        double Peak=-1e9,EdgeHeight=0;
        for (double D=0;;D+=6)
        {
            const double X=Eye.X+D*DX,Y=Eye.Y+D*DY;
            if (X<Hills.X.front() || X>Hills.X.back() || Y<Hills.Y.front() || Y>Hills.Y.back()) break;
            EdgeHeight=Hills.Ground(X,Y);
            Peak=std::max(Peak,EdgeHeight);
        }
        Clearance=std::min(Clearance,Peak-std::max(EdgeHeight,Hills.Ground(Eye.X,Eye.Y)+3));
    }
    Check(Clearance>3,"ridge above eye and terrain edge, m",Clearance);
    Check(Hills.X.back()-Hills.X.front()<1900,"trimmed terrain width, m",Hills.X.back()-Hills.X.front());
    // Trees beside the lanes stay off the roads, the lanes and the plots.
    Step=1e9;
    const double Trees[][2]={{-9,45},{10,68},{-21,96},{62,118}};
    for (int I=0;I<Plots;++I) for (const auto& T : Trees)
    {
        const FSpot P=From(RoadAt(Lanes[I]),T[0],Side(I)*T[1]);
        for (int K=0;K<=Plots;++K) Step=std::min(Step,Hills.ToYard(K,P.X,P.Y));
        for (const auto& B : Hills.Near(P.X,P.Y)) Step=std::min(Step,B.Far);
    }
    Check(Step>.5,"trees clear of what is built, m",Step);
    const auto Slope=[](double A,double B,double Run) { return std::abs(A-B)/Run*100; };
    double Road1=0,Lane1=0,Open=0,Low=1e9,Top=-1e9,Poke=-1e9,Wall=-1e9,Rim=0,Closest=1e9;
    for (double S=0;S+2<Length();S+=2) Road1=std::max(Road1,Slope(RoadHigh(S),RoadHigh(S+2),2));
    for (int I=0;I<Plots;++I) for (double V=Front;V<100;V+=2) Lane1=std::max(Lane1,Slope(LaneHigh(I,0,V),LaneHigh(I,0,V+2),2));
    Check(Road1<=8,"steepest road, %",Road1);
    Check(Lane1<=12,"steepest lane, %",Lane1);
    // The sheet never comes through what is built on it.
    for (double S=16;S<Length()-42;S+=2) for (double O=-Front;O<=Front;O+=1.15)
    {
        const FSpot P=From(RoadAt(S),0,O); Poke=std::max(Poke,Hills.Ground(P.X,P.Y)-RoadHigh(S));
    }
    Check(Poke<-.05,"sheet under the road, m",Poke); Poke=-1e9;
    for (int I=0;I<Plots;++I) for (double V=Front;V<=100;V+=1) for (double U=-3;U<=3;U+=1)
    {
        const FSpot P=From(RoadAt(Lanes[I]),U,Side(I)*V); Poke=std::max(Poke,Hills.Ground(P.X,P.Y)-LaneHigh(I,U,V));
    }
    Check(Poke<-.05,"sheet under the lanes, m",Poke); Poke=-1e9;
    for (int I=0;I<=Plots;++I)
    {
        const double L=FLand::Left(I),W=FLand::Right(I),D=FLand::Deep(I)/2;
        for (double X=L-6;X<=W+6;X+=2) for (double Y=-D-6;Y<=D+6;Y+=2)
        {
            const FSpot P=From(Hills.Yards[I],X,Y);
            const double Over=Hills.Ground(P.X,P.Y)-FLand::Yard(I);
            const bool bYard=X>=L && X<=W && std::abs(Y)<=D;
            (bYard ? Poke : Wall)=std::max(bYard ? Poke : Wall,Over);
        }
    }
    Check(Poke<-.05,"sheet under the yards, m",Poke);
    Check(Wall<=.25,"ground beside the walls over the yard, m",Wall);
    // Shoulders: what a foot meets between a hard edge and the sheet.
    int Strips=0;
    for (const auto& Each : Hills.Rims()) for (const auto& R : Each) { ++Strips; Rim=std::max(Rim,R.Up-R.Down); }
    Check(Rim<.4,"drop along a shoulder of 4 m, m",Rim);
    // The slabs of the footpath, as Carriageway lays them. No side of one may show above the grass.
    double Bare=-1e9,Lip=0;
    const auto Edges=Hills.Rims();
    for (int H=0;H<2;++H)
    {
        const double Hand=H ? 1. : -1., Cut=H ? Hills.Total-30.6 : Hills.Total;
        const auto& Strip=Edges[H];
        const auto Ends=Slabs(0,Cut);
        for (double S=GateMargin+.1;S<Hills.Total-39.1;S+=.25)
        {
            bool Skip=false;
            for (int I=0;I<Plots;++I) Skip|=Side(I)*Hand>0 && std::abs(S-Lanes[I])<LaneWide/2+.03;
            if (Skip) continue;
            const double Slab=SlabHigh(Ends,S)+.03;
            size_t J=1; const auto At=[&](const FSpot& Q){ return Seen(RoadAt(S),Q).X; };
            while (J+1<Strip.size() && At(Strip[J].In)<0) ++J;
            const double X0=At(Strip[J-1].In), X1=At(Strip[J].In), T=X1-X0>1e-9 ? -X0/(X1-X0) : 0;
            const auto High=[&](const auto& R){ return R.Up-(R.Up-R.Down)*(Lap+.02)/(Shoulder+Lap); };
            const double Grass=High(Strip[J-1])+(High(Strip[J])-High(Strip[J-1]))*T;
            Bare=std::max(Bare,Slab-Grass); Lip=std::max(Lip,Strip[J-1].Up+(Strip[J].Up-Strip[J-1].Up)*T-Slab);
        }
    }
    Check(Bare<.002,"side of the footpath above the grass, m",Bare);
    Check(Lip<.03,"lip of grass over the footpath, m",Lip);
    // Sample the mesh driven on, including its triangle diagonals. At() is the
    // analytic design surface and does not include grading or the verge recess.
    double Grade=0, Break=0;
    for (size_t J=7;J+7<Hills.Y.size();++J) for (size_t I=7;I+7<Hills.X.size();++I)
    {
        const double X=Hills.X[I],Y=Hills.Y[J];
        if (FLand::Outside(Posts,X,Y)>0) continue;
        const double H=Hills.Ground(X,Y);
        for (double Sign : {-1.,1.})
        {
            const double Run=Sign*(Hills.X[I+1]-X);
            const double Across=Sign*(Hills.Y[J+1]-Y);
            const double A=Hills.Ground(X+Run,Y), B=Hills.Ground(X,Y+Across);
            const double C=Hills.Ground(X+Run,Y+Across);
            Grade=std::max({Grade,std::hypot((A-H)/Run,(C-A)/Across),std::hypot((B-H)/Across,(C-B)/Run)});
            Break=std::max({Break,std::abs(C-A-B+H)/std::abs(Run),
                std::abs(A+Hills.Ground(X-Run,Y)-2*H)/std::abs(Run),
                std::abs(B+Hills.Ground(X,Y-Across)-2*H)/std::abs(Across)});
        }
    }
    Check(Grade<.56,"peak triangle grade",Grade);
    Check(Break<.4,"largest change of grade",Break);
    const auto Posts2=Fence();
    // Slopes inside the fence, and from where a standing player sees a standing player over a wall.
    const auto Inside=[&](double X,double Y)
    {
        bool C=false;
        for (size_t I=0,J=Posts2.size()-1;I<Posts2.size();J=I++) if ((Posts2[I].Y>Y)!=(Posts2[J].Y>Y) && X<(Posts2[J].X-Posts2[I].X)*(Y-Posts2[I].Y)/(Posts2[J].Y-Posts2[I].Y)+Posts2[I].X) C=!C;
        return C;
    };
    int Spots=0,Seeing=0,Hitting=0; double Deepest=0,Steep=0,Cells=0;
    // Anchor the survey to the original 12 m grid, independent of the outer terrain extents.
    for (double X=Hills.X[6];X<Hills.X.back();X+=8) for (double Y=-700;Y<900;Y+=8)
    {
        if (!Inside(X,Y)) continue;
        const double H=Hills.Ground(X,Y);
        const double S=std::max(Slope(H,Hills.Ground(X+4,Y),4),Slope(H,Hills.Ground(X,Y+4),4));
        Open=std::max(Open,S); ++Cells; Steep+=S>20;
        Low=std::min(Low,H); Top=std::max(Top,H); ++Spots;
        bool bSees=false,bHits=false;
        for (int I=0;I<=Plots;++I)
        {
            const double Far=Hills.ToYard(I,X,Y);
            if (Far<1) continue;
            const double Eye=H+2-FLand::Yard(I);
            // A shot leaves from 1.6 m.
            const double Aim=Eye-.4;
            if (Aim>WallHigh && 1.2*Far/(Aim-WallHigh)<FLand::Deep(I)) bHits=true;
            if (Eye<=WallHigh) continue;
            // Metres behind the near wall where a head at 1.8 begins to show.
            const double Behind=1.2*Far/(Eye-WallHigh);
            if (Behind<FLand::Deep(I)) { bSees=true; Closest=std::min(Closest,Far); Deepest=std::max(Deepest,FLand::Deep(I)-Behind); }
        }
        Seeing+=bSees; Hitting+=bHits;
    }
    Check(Low>=-.35,"lowest ground, m",Low);
    Check(Top<=22,"highest ground, m",Top);
    printf("info steepest open land %.1f %%, over 20 %% in %.1f %% of it\n",Open,100*Steep/Cells);
    printf("info ground that sees over a wall %.0f %%, closest %.0f m, strip seen up to %.0f m\n",100.*Seeing/Spots,Closest,Deepest);
    printf("info ground from where a standing shot can reach a yard %.0f %%\n",100.*Hitting/Spots);
    printf("info sheet %zu triangles, %d shoulder points\n",2*(Hills.X.size()-1)*(Hills.Y.size()-1),Strips);
    return Bad;
}
"""


def main():
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "street.cpp"
        source.write_text(MAIN, encoding="utf-8")
        result = subprocess.run(compiler() + f'cl.exe /nologo /std:c++20 /utf-8 /EHsc /W4 /WX /I"{ROOT / "Source/Pryors/Visuals"}" "{source}" /Fo"{folder}\\\\" /Fe"{folder}\\street.exe" '
                                f'&& "{folder}\\street.exe" && "{folder}\\street.exe" fourth && "{folder}\\street.exe" owner brick', shell=True).returncode
    if result:
        raise SystemExit("Neighbourhood plan failed")
    print("PASS neighbourhood")


if __name__ == "__main__":
    main()
