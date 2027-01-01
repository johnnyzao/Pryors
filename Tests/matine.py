"""The Matiné, the walkable lobby: free ways, reachable places, parked cars and the map on every side.

python Tests/matine.py
Compiles the engine-free header PryorsMatinePlan.h alone. It does not open the game.
"""
import hashlib
import json
import runpy
import re
import subprocess
import tempfile
from pathlib import Path

from loot_reveal import compiler

ROOT = Path(__file__).resolve().parents[1]
MAIN = r"""
#include "PryorsMatinePlan.h"
#include <algorithm>
#include <cstdio>
#include <queue>
#include <iterator>
#include <vector>
using namespace PryorsMatinePlan;
int Bad=0;
void Check(bool bGood,const char* What,double Value) { printf("%s %s %.2f\n",bGood ? "ok  " : "FAIL",What,Value); Bad+=!bGood; }
struct FSolid { FHouse At; double Along,Out,W,D; };
double Off(const FSolid& S,FSpot P)
{
    const double C=std::cos(S.At.Turn),N=std::sin(S.At.Turn),X=P.X-S.At.X,Y=P.Y-S.At.Y;
    return std::hypot(std::max(0.,std::abs(X*C+Y*N-S.Along)-S.W/2),std::max(0.,std::abs(-X*N+Y*C-S.Out)-S.D/2));
}
int main()
{
    double Separation=1e6;
    for (int I=0;I<36;++I)
    {
        const auto A=Hill::ExitSite(I);
        for (int J=0;J<I;++J)
        {
            const auto B=Hill::ExitSite(J);
            Separation=std::min(Separation,std::hypot(A.X-B.X,A.Y-B.Y));
        }
        for (const auto& W:Hill::Waiting)
            Separation=std::min(Separation,std::hypot(A.X-100*(W.X-Ring.X),A.Y+100*(W.Y-Ring.Y)));
    }
    Check(Separation>=82,"free centres for 36 exits and both waiting places in cm",Separation);
    // The solid pieces of PryorsMatine.cpp near the ways of a player, with every place taken by the widest car.
    std::vector<FSolid> Solids={{Bar,0,0,BarWide,BarDeep},{Bar,-5.95,-5.2,.06,.06},{Bar,.95,-5.2,.06,.06},{Bar,-6.05,-3.25,.8,.8},{Bar,-7.4,-2.6,.9,.9},{Bar,7.2,-3.3,.6,.6},
        {Booth,0,.1,2.5,2.3},{{Screen.X,Screen.Y,0},0,.35,ScreenWide,1.6},{{39.5,51,0},0,0,5.4,.4},{{-3.3,10.8,0},0,0,.92,.92},{{-8.4,10.4,0},0,0,.92,.92},
        {{4.2,22.5,0},0,0,.15,.15},{{3.4,34,0},0,0,.15,.15},{Bar,MachineAlong,MachineOut,.78,.6}};
    for (const FTable& T : Tables) Solids.push_back({T.Frame,0,0,T.Long,TableDeep});
    // The ring: eight tyres on each side, touching the chain between them, and four drums.
    std::vector<FSolid> Fence;
    const auto Out=[](double R,double A){ A+=Ring.Turn; return FHouse{Ring.X+R*std::cos(A),Ring.Y+R*std::sin(A),A}; };
    for (int Side=0;Side<2;++Side) for (int I=0;I<8;++I) Fence.push_back({Out(RingTyres,Side*Pi+RingWay+(I+.5)*(Pi-2*RingWay)/8),0,0,.42,1.08});
    for (int I=0;I<4;++I) Fence.push_back({Out(RingDrums,(I+.5)*Pi/2),0,0,.61,.61});
    double RingRoom=99;
    for (auto& F : Fence) for (auto& S : Solids) for (int I=0;I<=8;++I) for (int J=0;J<=8;++J)
        RingRoom=std::min(RingRoom,Off(S,At(F.At,(I/8.-.5)*F.W,(J/8.-.5)*F.D)));
    Check(RingRoom>2.5,"ring away from the tables",RingRoom);
    Solids.insert(Solids.end(),Fence.begin(),Fence.end());
    for (FSpot P : {FSpot{-3.4,10},FSpot{-2.3,10.8},FSpot{-4.1,11.2},FSpot{-7.6,10.4},FSpot{-8.9,9.7}}) Solids.push_back({{P.X,P.Y,0},0,0,.6,.6});
    // The parking rows have no speaker posts.
    std::vector<FSolid> Cars;
    for (int I=0;I<Bays;++I) Cars.push_back({{Bay(I).X,Bay(I).Y,0},0,0,2.1,5.2});
    namespace H=Hill;
    std::vector<FSolid> Stand;
    const auto Box=[](H::FDeck D) {
        return FSolid{{0,0,0},(D.X0+D.X1)/2,(D.Y0+D.Y1)/2,std::abs(D.X1-D.X0),D.Y1-D.Y0};
    };
    for (auto D:H::Decks) Stand.push_back(Box(D));
    for (auto D:H::Flights) Stand.push_back(Box(D));
    double Lane=99,View=99,TablesGap=99,Boundary=99;
    for (auto& D : Stand) {
        for (auto& C : Cars) {
            // Include the full parking rectangle and the last 3 cm of the stair stringers.
            Lane=std::min(Lane,std::hypot(
                std::max(0.,std::abs(C.At.X-D.At.X-D.Along)-(C.W+D.W)/2-.03),
                std::max(0.,std::abs(C.At.Y-D.At.Y-D.Out)-(C.D+D.D)/2)));
            for (int I=0;I<=100;++I) {
                double T=I*.01;
                View=std::min(View,Off(D,{(C.At.X+C.W/2)*(1-T)+(Screen.X+ScreenWide/2)*T,C.At.Y*(1-T)+Screen.Y*T}));
            }
        }
        for (auto& T : Tables) TablesGap=std::min(TablesGap,Off(D,{T.Frame.X,T.Frame.Y})-std::hypot(T.Long,TableDeep)/2);
        for (double A : {-.5,.5}) for (double B : {-.5,.5}) {
            auto P=At(D.At,D.Along+A*D.W,D.Out+B*D.D);
            Boundary=std::min(Boundary,Room(P.X,P.Y));
        }
        // The gallery is a bridge above the fighter lane. Test the deck
        // footprint for sight lines, but do not wall up the lane underneath.
        if (D.Along>H::Upper[0].X && D.Along<Ring.X+StandOuter &&
            D.Along-D.W/2>=Ring.X+StandFront-1.e-6) Solids.push_back(D);
    }
    Check(Lane>3 && View>2 && TablesGap>2 && Boundary>8,"stand lane, sight, tables and boundary",Lane);
    const auto RowCheck=[&](const auto& Row) {
        double Space=99,Clearance=99;
        for (size_t I=0;I<std::size(Row);++I) {
            auto P=Row[I];
            Clearance=std::min(Clearance,Room(P.X,P.Y));
            bool Supported=false;
            for (auto D:H::Decks)
                Supported|=D.Z==P.Z && Off(Box(D),{P.X,P.Y})==0.;
            Check(Supported,"place on deck",P.Z);
            for (size_t J=0;J<I;++J) Space=std::min(Space,std::hypot(P.X-Row[J].X,P.Y-Row[J].Y));
        }
        Check(Space>=.8 && Clearance>=Margin,"standing diameter and safe return",Space);
    };
    RowCheck(H::Lower); RowCheck(H::Upper);
    Check(std::size(H::Lower)+std::size(H::Upper)>=36,"places on both levels",double(std::size(H::Upper)));
    double MachineGap=99;
    for (auto& C : Cars) for (int I=0;I<=8;++I) for (int J=0;J<=8;++J)
        MachineGap=std::min(MachineGap,Off(C,At(Bar,MachineAlong+(I/8.-.5)*.78,MachineOut+(J/8.-.5)*.6)));
    Check(MachineGap>3.,"shared car machine is clear of every bay",MachineGap);
    // The cans reach 5.6 m along the bar, its wall ends at 6.6 and the litter bin starts at 6.9.
    Check(MachineAlong-.39>5.6 && MachineAlong+.39<BarWide/2,"car machine to the right of the film cans",MachineAlong-.39-5.6);
    Check(MachineOut+.3<=-BarDeep/2 && MachineOut-.3>-4,"car machine against the wall of the bar",-BarDeep/2-MachineOut-.3);
    const double Way=std::hypot(CarMachine.X-Arrival.X,CarMachine.Y-Arrival.Y);
    Check(Way>15,"car machine away from the arrival",Way);
    // In front of each one, that one is the nearest.
    const FSpot AtCans=At(Bar,3.9,-3.4),AtMachine=At(Bar,MachineAlong,-4.1);
    const auto Away=[](FSpot A,FSpot B){ return std::hypot(A.X-B.X,A.Y-B.Y); };
    Check(Away(AtCans,Use(Cans).At)<Away(AtCans,Use(Garage).At) && Away(AtMachine,Use(Garage).At)<Away(AtMachine,Use(Cans).At),
        "machine and film cans kept apart",Away(AtMachine,Use(Cans).At));
    double Near1=99;
    for (auto& C : Cars) for (auto& S : Solids) for (int I=0;I<=20;++I) for (int J=0;J<=20;++J)
        Near1=std::min(Near1,Off(S,{C.At.X+(I/20.-.5)*C.W,C.At.Y+(J/20.-.5)*C.D}));
    Check(Near1>.4,"room beside a parked car",Near1);
    Solids.insert(Solids.end(),Cars.begin(),Cars.end());
    // Walk from the arrival in steps of a quarter of a metre, as wide as a player.
    constexpr double Step=.25;
    const int W=int(std::ceil((Hill::Max.X-Hill::Min.X+4)/Step)),Height=int(std::ceil((Hill::Max.Y-Hill::Min.Y+4)/Step));
    const auto Where=[&](int I,int J){ return FSpot{Hill::Min.X-2+I*Step,Hill::Min.Y-2+J*Step}; };
    std::vector<char> Seen(W*Height,0);
    std::queue<int> Next;
    const auto Cell=[&](double X,double Y) {
        return int(std::round((Y-Hill::Min.Y+2)/Step))*W+int(std::round((X-Hill::Min.X+2)/Step));
    };
    const int First=Cell(Arrival.X,Arrival.Y);
    Seen[First]=1; Next.push(First);
    const auto Free=[&](FSpot P){ for (auto& S : Solids) if (Off(S,P)<.42) return false; return true; };
    Check(Free(Arrival),"arrival is free",0);
    double Reach[Spots]; std::fill(Reach,Reach+Spots,99.);
    std::vector<double> CarReach(Bays,99.);
    int Sides=0,Edge=0;
    while (!Next.empty())
    {
        const int K=Next.front(); Next.pop();
        const int I=K%W,J=K/W;
        const FSpot P=Where(I,J);
        for (int S=0;S<Spots;++S) { const FUse U=Use(S); Reach[S]=std::min(Reach[S],std::hypot(U.At.X-P.X,U.At.Y-P.Y)); }
        for (int C=0;C<Bays;++C) CarReach[C]=std::min(CarReach[C],Off(Cars[C],P));
        if (Room(P.X,P.Y)<0) continue;
        for (auto [A,B] : {std::pair{1,0},{-1,0},{0,1},{0,-1}})
        {
            const int X=I+A,Y=J+B;
            if (X<0 || Y<0 || X>=W || Y>=Height || Seen[Y*W+X] || !Free(Where(X,Y))) continue;
            Seen[Y*W+X]=1; Next.push(Y*W+X);
        }
    }
    const char* Names[]={"counter","film cans","police","group","car machine","popcorn","roulette","blackjack","fight bets"};
    static_assert(Spots==9 && Popcorn==5 && Fights==8);
    for (int S=0;S<Spots;++S) Check(Reach[S]<Use(S).Reach-.3,Names[S],Reach[S]);
    // All six places of each table are free, with a way behind them.
    for (int T=0;T<3;++T) for (double Side : {-2.,2.}) for (int I=-1;I<=1;++I)
    {
        const FTable& A=Tables[T];
        const FSpot P=TablePlace(T,At(A.Frame,A.Paper+I*PlaceStep,Side));
        double Behind=99;
        for (auto& S : Solids) if (S.At.X!=A.Frame.X || S.At.Y!=A.Frame.Y) Behind=std::min(Behind,Off(S,P));
        const double Own=Off({A.Frame,0,0,A.Long,TableDeep},P);
        Check(Own>.25 && Own<.3 && Behind>.9,"place at a table, way behind it",Behind);
    }
    // Two people walk into the ring, and it stands inside the yard.
    Check(Seen.at(Cell(Ring.X,Ring.Y)),"way into the ring",1);
    // Ground-plane reachability only. The stand walk tests own vertical contacts.
    const auto Path=[&](const auto& Points,const char* Name) {
        double Gap=99;
        for (size_t I=1;I<std::size(Points);++I) {
            const auto A=Points[I-1],B=Points[I];
            const int N=int(std::ceil(std::hypot(B.X-A.X,B.Y-A.Y)/Step));
            for (int J=0;J<=N;++J) {
                double X=std::lerp(A.X,B.X,double(J)/N),Y=std::lerp(A.Y,B.Y,double(J)/N);
                Gap=std::min(Gap,Room(X,Y));
                for (auto& C:Cars) Gap=std::min(Gap,Off(C,{X,Y}));
                for (auto& T:Tables) Gap=std::min(Gap,Off({T.Frame,0,0,T.Long,TableDeep},{X,Y}));
            }
        }
        Check(Gap>.42,Name,Gap);
    };
    Path(H::Climb,"climb"); Path(H::Fighters,"fighters"); Path(H::Exit,"second exit");
    for (auto P:H::Waiting) Check(Seen.at(Cell(P.X,P.Y)),"waiting place reached under gallery",P.Z);
    Check(Seen.at(Cell(H::Climb[0].X,H::Climb[0].Y)),"way to stair foot",1);
    Check(Seen.at(Cell(H::Exit[1].X,H::Exit[1].Y)),"way to second exit",1);
    double RingYard=99;
    for (auto& F : Fence) RingYard=std::min(RingYard,Room(F.At.X,F.At.Y));
    Check(RingYard>Margin,"ring inside the yard",RingYard-Margin);
    const double Farthest=*std::max_element(CarReach.begin(),CarReach.end());
    Check(Farthest<.6,"every parked car can be reached",Farthest);
    // Every point of the line where the map opens is reached on foot.
    for (int J=0;J<Height;++J) for (int I=0;I<W;++I)
    {
        const double R=Room(Where(I,J).X,Where(I,J).Y);
        if (R<0 || R>Step) continue;
        ++Edge; Sides+=Seen[J*W+I];
    }
    Check(Edge>0 && Sides==Edge,"map opens all round, share reached",Edge ? double(Sides)/Edge : 0);
    double Inside=99;
    for (int I=0;I<Bays;++I) Inside=std::min(Inside,Room(Bay(I).X,Bay(I).Y));
    for (int S=0;S<Spots;++S) Inside=std::min(Inside,Room(Use(S).At.X,Use(S).At.Y));
    Check(Room(Arrival.X,Arrival.Y)>10 && Inside>Margin,"nothing to use outside the yard",Inside);
    return Bad ? 1 : 0;
}
"""

def check_stand(path):
    # Project actual collision above tread level onto each cross section, in cm.
    boxes = json.loads(path.read_bytes())["meshes"][""]["collision"]
    character = (ROOT / "Source/Pryors/Gameplay/PryorsCharacter.cpp").read_text(encoding="utf-8")
    radius, half = map(float, re.search(r"InitCapsuleSize\(([.0-9]+),\s*([.0-9]+)\)", character).groups())
    def width(axis, at, middle, floor):
        low, high = -1e6, 1e6
        for box in boxes:
            c, size = box["centre_cm"], box["size_cm"]
            if abs(at-c[axis]) > size[axis]/2 or c[2]+size[2]/2 <= floor or c[2]-size[2]/2 >= floor+2*half:
                continue
            j = 1-axis
            a, b = c[j]-size[j]/2, c[j]+size[j]/2
            assert not a <= middle <= b, (at, middle, box)
            if b < middle:
                low = max(low, b)
            else:
                high = min(high, a)
        return high-low
    for s in (-1, 1):
        gap = min(width(1, s*y, 135, 240) for y in range(685, 721))
        stairs = [width(0, x, s*795, 16*((x+310)//24+1)) for x in range(-309, 50)]
        # The rail must protect the first tread as well as the top.
        assert max(stairs) < 190 and min(stairs) >= 4*radius, (s, min(stairs), max(stairs))
        assert gap >= max(171, 4*radius), (s, gap)
        arm = min(width(0, x, s*595, 240) for x in range(-250, 596))
        rear = min(width(1, y, 595, 240) for y in range(-595, 596))
        assert min(arm, rear) >= 4*radius
        print("stand", s, "landing", gap, "stairs", min(stairs), "deck", min(arm, rear), "two players", 4*radius)


if __name__ == "__main__":
    check_stand(ROOT / "Assets/Environments/Pipas/Stand/prop.json")
    # Every place of the plan is a real choice in the mode, and the door of the basement leads here.
    mode = (ROOT / "Source/Pryors/Core/PryorsLobbyMode.cpp").read_text(encoding="utf-8")
    door = (ROOT / "Source/Pryors/Gameplay/Modes/Gallery/PryorsGalleryCave.cpp").read_text(encoding="utf-8")
    assert "APryorsLobbyMode::Travel(this)" in door
    assert "Room(Here.Y/100,Here.X/100)" in mode
    with tempfile.TemporaryDirectory(prefix="matine-", dir=ROOT / "output") as folder:
        hill = ROOT / "Assets/Environments/Pipas/Hill"
        runpy.run_path(str(hill / "zone.py"))["generate"](Path(folder))
        assert (Path(folder) / "PryorsHill.inl").read_text() == (ROOT / "Source/Pryors/Visuals/PryorsHill.inl").read_text()
        digest = hashlib.sha256((hill / "zone.json").read_bytes()).hexdigest()
        for name in ("ground/contact.json", "stand/model/prop.json", "stand/model/stairs.json"):
            assert json.loads((hill / name).read_bytes())["zone_sha256"] == digest, name
        main = Path(folder) / "main.cpp"
        main.write_text(MAIN, encoding="utf-8")
        command = (compiler() + f'cl.exe /nologo /std:c++20 /utf-8 /W4 /EHsc /I"{ROOT / "Source/Pryors/Visuals"}" "{main}" '
                   f'/Fo"{folder}\\\\" /Fe"{folder}\\matine.exe" && "{folder}\\matine.exe"')
        raise SystemExit(subprocess.run(command, shell=True).returncode)
