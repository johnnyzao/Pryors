#pragma once

#include "CoreMinimal.h"
#include "PryorsNeighbourhoodPlan.h"
#include "PryorsNeighbourhoodSpots.h"

// Guards of a plot: how many, their rounds, what they notice, and where they can walk. Metres of the plot, no world in here.
// Numbers, sight, hearing and the 40 m were approved by the player on 2026-12-24. Rounds and times are study values.
namespace PryorsGuardRules
{
    inline constexpr int32 Most=3;
    inline constexpr double Sight=18, Hearing=25, Awake=40, HalfView=.5, Forget=20, FirstShot=.75, Rest=9;
    // The owner is on the alert and looks further than somebody paid to walk round. Study values.
    inline constexpr double OwnerSight=30, OwnerHearing=50;
    inline constexpr float Stroll=120, Rush=240, Strafe=137;
    // In a fight, study values. Calling reaches the other guards by radio. Two shoot at a time, the others move or wait.
    inline constexpr double FightSight=40, Call=45, CoverNear=9, CoverClose=5, CoverFar=30;
    inline constexpr int32 Shooters=2, Plates=1;
    // Half the angle of the cone of their shots, in degrees: it closes while the raider stays in view, and opens with movement.
    inline double Spread(double Tracking,double RaiderSpeed,bool bMoving)
    {
        return FMath::Lerp(4.2,2.3,FMath::Clamp(Tracking/2.5,0.,1.))+FMath::Clamp(RaiderSpeed/570,0.,1.)*1.2+(bMoving ? 1. : 0.);
    }
    // MK4-A at the gate, MX7 by the container, VX-9 in the house.
    inline int32 Weapon(int32 Guard) { constexpr int32 All[]={0,5,7}; return All[Guard%UE_ARRAY_COUNT(All)]; }
    inline int32 Posts(int32 Kind) { return FMath::Clamp(Kind+1,1,Most); }

    // Seconds in view before a guard is sure. A crouched raider takes longer.
    inline double Doubt(double Away,bool bLow) { return (.5+Away/Sight)*(bLow ? 1.6 : 1); }
    inline bool InView(const FVector2D& From,const FVector2D& Facing,const FVector2D& To,bool bAlert,double Reach=Sight)
    {
        const FVector2D Way=To-From;
        return Way.Size()<=Reach && (bAlert || FVector2D::DotProduct(Way.GetSafeNormal(),Facing)>=HalfView);
    }
    // Metres from the walls of the plot. Nothing inside.
    inline double Outside(int32 Kind,const FVector2D& At)
    {
        const auto& H=PryorsNeighbourhoodPlan::Home[Kind];
        return FVector2D(FMath::Max3(0.,H.X0-At.X,At.X-H.X1),FMath::Max(0.,FMath::Abs(At.Y)-H.Deep/2)).Size();
    }
    // By the gate; by the container; and in the house, from the guards' room to the living room.
    inline TArray<FVector2D> Round(int32 Kind,int32 Guard)
    {
        if (const auto* D=PryorsNeighbourhoodPlan::Home[Kind].Data; D && Guard>=0 && Guard<3) return {{D->Rounds[Guard][0].X,D->Rounds[Guard][0].Y},{D->Rounds[Guard][1].X,D->Rounds[Guard][1].Y},{D->Rounds[Guard][2].X,D->Rounds[Guard][2].Y},{D->Rounds[Guard][3].X,D->Rounds[Guard][3].Y}};
        if (Kind==PryorsNeighbourhoodPlan::Owner)
        {
            // By the gate, by the container, and along the porch.
            if (Guard==0) return {{-10.5,26.2},{-6.6,22},{-6,13.6},{0,12},{3,28}};
            if (Guard==1) return {{13,-12.6},{20,-14.6},{12.8,-26.6},{1,-20},{10,-3.4}};
            return {{-14.4,-1.4},{-10.4,-16.6},{-22,-12},{-26.8,4.4}};
        }
        // Behind the planters that face the gate, and the low wall of the courtyard.
        if (Guard==0) return {{5.6,17.8},{5.6,11.2},{-13,19}};
        // Behind the planter, the crates and the bricks between the drive and the container.
        if (Guard==1) return {{11.3,-2.6},{8.6,-8.4},{5.3,-4.6}};
        return {{-13.6,.2},{-10.4,-12.6},{-22,-9.4},{-10.4,-8.6}};
    }

    // What a guard watches from a post: the gate, the drive, or the front door.
    inline FVector2D Watch(int32 Kind,int32 Guard)
    {
        const double Gate=PryorsNeighbourhoodPlan::Home[Kind].Deep/2;
        const auto Door=PryorsNeighbourhoodPlan::FrontDoor(Kind);
        return Guard==0 ? FVector2D(0,Gate) : Guard==1 ? FVector2D(1,Gate-16) : FVector2D(Door.X,Door.Y);
    }

    // Just inside and just outside the gate.
    inline FVector2D GateIn(int32 Kind) { return {0,PryorsNeighbourhoodPlan::Home[Kind].Deep/2-1.8}; }
    inline FVector2D GateOut(int32 Kind) { return {0,PryorsNeighbourhoodPlan::Home[Kind].Deep/2+2.5}; }

    // The ground of a plot in half metre squares, with the pieces that a guard has to walk round.
    struct FGround
    {
        static constexpr double Side=.5, Body=.42;
        int32 Wide=0,Deep=0;
        // Side of the plot where the squares begin.
        double Edge=0;
        TArray<uint8> Shut;

        FVector2D At(int32 Cell) const { return {Edge+(Cell%Wide+.5)*Side,(Cell/Wide+.5-Deep/2.)*Side}; }
        int32 Cell(const FVector2D& P) const
        {
            return FMath::Clamp(FMath::FloorToInt32(P.Y/Side+Deep/2.),0,Deep-1)*Wide+FMath::Clamp(FMath::FloorToInt32((P.X-Edge)/Side),0,Wide-1);
        }
        bool Free(const FVector2D& P) const { return !Shut[Cell(P)]; }
        void Fill(double X0,double Y0,double X1,double Y1,double Room=Body)
        {
            for (int32 I=0;I<Shut.Num();++I)
            {
                const FVector2D P=At(I);
                if (P.X>X0-Room && P.X<X1+Room && P.Y>Y0-Room && P.Y<Y1+Room) Shut[I]=1;
            }
        }
        void Build(int32 Kind,uint32 OpenDoors)
        {
            using namespace PryorsNeighbourhoodPlan;
            const auto& H=Home[Kind];
            Edge=H.X0;
            Wide=FMath::RoundToInt32((H.X1-H.X0)/Side);
            Deep=FMath::RoundToInt32(H.Deep/Side);
            Shut.Init(0,Wide*Deep);
            // Never against the outer wall, and never out of the gate.
            for (int32 I=0;I<Shut.Num();++I)
                if (const FVector2D P=At(I); P.X<H.X0+1 || P.X>H.X1-1 || FMath::Abs(P.Y)>H.Deep/2-1) Shut[I]=1;
            for (const FWall& W : H.Walls)
            {
                const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
                double Done=bAlongX ? W.X0 : W.Y0;
                const auto Part=[&](double A,double B) { if (bAlongX) Fill(A,W.Y0,B,W.Y1); else Fill(W.X0,A,W.X1,B); };
                for (int32 I=0;I<W.Count;++I)
                {
                    if (W.Holes[I].bShutter) continue;
                    Part(Done,W.Holes[I].At-W.Holes[I].Wide/2);
                    Done=W.Holes[I].At+W.Holes[I].Wide/2;
                }
                Part(Done,bAlongX ? W.X1 : W.Y1);
            }
            FDoorway Doors[MostDoors];
            const int32 Total=Doorways(Kind,Doors);
            for (int32 I=0;I<Total;++I)
            {
                if (OpenDoors>>I&1) continue;
                const auto& D=Doors[I];
                const double X=D.bAlongX ? D.Wide/2 : .1, Y=D.bAlongX ? .1 : D.Wide/2;
                Fill(D.X-X,D.Y-Y,D.X+X,D.Y+Y);
            }
            for (const auto& Yards : H.Yard) for (const auto& T : Yards) Fill(T.X0,T.Y0,T.X1,T.Y1);
            for (const auto& Pieces : H.Pieces) for (const auto& T : Pieces) Fill(T.X0,T.Y0,T.X1,T.Y1);
            const auto Piece=[&](const FPlaced& P)
            {
                const auto& M=Models[P.Model];
                const double W=M.Wide*P.Wide/2, D=M.Deep*P.Deep/2, X=P.Turn%2 ? W : D, Y=P.Turn%2 ? D : W;
                Fill(P.X-X,P.Y-Y,P.X+X,P.Y+Y);
            };
            for (const auto& Set : H.Set) for (const auto& P : Set) Piece(P);
            if (H.Data) for (const auto& S : H.Data->Solids)
                if (S.Z<1.8 && S.Z+S.High>.25) Fill(S.At.X0,S.At.Y0,S.At.X1,S.At.Y1);
            if (H.Data) for (const auto& T : H.Data->Posts) Fill(T.X0,T.Y0,T.X1,T.Y1);
            // Nobody walks into the container after somebody: there is one way out.
            Fill(H.Container.X0,H.Container.Y0,H.Container.X1,H.Container.Y1);
            Fill(H.Grate.X-1,H.Grate.Y-1,H.Grate.X+1,H.Grate.Y+1);
        }
        int32 Nearest(const FVector2D& P) const
        {
            int32 Found=Cell(P);
            if (!Shut[Found]) return Found;
            double Best=MAX_dbl;
            for (int32 I=0;I<Shut.Num();++I)
                if (const double Away=FVector2D::DistSquared(At(I),P); !Shut[I] && Away<Best) { Best=Away; Found=I; }
            return Found;
        }
        bool Straight(const FVector2D& A,const FVector2D& B) const
        {
            const int32 Steps=FMath::CeilToInt32(FVector2D::Distance(A,B)/.2);
            for (int32 I=0;I<=Steps;++I) if (!Free(FMath::Lerp(A,B,Steps ? double(I)/Steps : 0.))) return false;
            return true;
        }
        // Places with something between them and the raider, the best first. Heights are for the world to check.
        TArray<FVector2D> Shelter(const FVector2D& From,const FVector2D& Threat,const TArray<FVector2D>& Taken) const
        {
            struct FPlace { double Score; FVector2D At; };
            TArray<FPlace> Found;
            const int32 Reach=FMath::CeilToInt32(CoverNear/Side),Mid=Cell(From),MX=Mid%Wide,MY=Mid/Wide;
            for (int32 Y=FMath::Max(0,MY-Reach);Y<=FMath::Min(Deep-1,MY+Reach);++Y) for (int32 X=FMath::Max(0,MX-Reach);X<=FMath::Min(Wide-1,MX+Reach);++X)
            {
                const int32 I=Y*Wide+X;
                if (Shut[I]) continue;
                const FVector2D P=At(I),Way=Threat-P;
                const double Far=Way.Size(),Walk=FVector2D::Distance(P,From);
                if (Far<CoverClose || Far>CoverFar || Walk>CoverNear || Free(P+Way/Far*.75)) continue;
                if (Taken.ContainsByPredicate([&](const FVector2D& T) { return FVector2D::Distance(T,P)<3; })) continue;
                Found.Add({Walk+FMath::Abs(Far-13)*.4,P});
            }
            Found.Sort([](const FPlace& A,const FPlace& B) { return A.Score<B.Score; });
            TArray<FVector2D> Best;
            for (const auto& Each : Found)
            {
                // Neighbouring squares are the same place.
                if (Best.ContainsByPredicate([&](const FVector2D& T) { return FVector2D::Distance(T,Each.At)<1.1; })) continue;
                Best.Add(Each.At);
                if (Best.Num()==5) break;
            }
            return Best;
        }
        // Corners of the shortest way round. Where the goal cannot be reached, the way to the closest place to it.
        TArray<FVector2D> Way(const FVector2D& From,const FVector2D& To) const
        {
            const int32 Start=Nearest(From),Goal=Nearest(To);
            const FVector2D Target=At(Goal);
            TArray<int32> Back;
            TArray<float> Cost;
            Back.Init(INDEX_NONE,Shut.Num());
            Cost.Init(MAX_flt,Shut.Num());
            struct FOpen { float Total; int32 Cell; bool operator<(const FOpen& O) const { return Total<O.Total; } };
            TArray<FOpen> Open;
            Cost[Start]=0;
            Open.HeapPush({float(FVector2D::Distance(At(Start),Target)),Start});
            int32 Close=Start;
            double Left=FVector2D::DistSquared(At(Start),Target);
            while (!Open.IsEmpty())
            {
                FOpen Next;
                Open.HeapPop(Next,EAllowShrinking::No);
                const int32 Here=Next.Cell;
                if (Next.Total>Cost[Here]+FVector2D::Distance(At(Here),Target)+.01) continue;
                if (const double Away=FVector2D::DistSquared(At(Here),Target); Away<Left) { Left=Away; Close=Here; }
                if (Here==Goal) break;
                for (int32 Y=-1;Y<=1;++Y) for (int32 X=-1;X<=1;++X)
                {
                    const int32 CX=Here%Wide+X,CY=Here/Wide+Y;
                    if ((!X && !Y) || CX<0 || CY<0 || CX>=Wide || CY>=Deep) continue;
                    const int32 There=CY*Wide+CX;
                    // No cutting corners.
                    if (Shut[There] || Shut[Here/Wide*Wide+CX] || Shut[CY*Wide+Here%Wide]) continue;
                    const float Price=Cost[Here]+float(Side*(X && Y ? UE_SQRT_2 : 1));
                    if (Price>=Cost[There]) continue;
                    Cost[There]=Price;
                    Back[There]=Here;
                    Open.HeapPush({Price+float(FVector2D::Distance(At(There),Target)),There});
                }
            }
            TArray<FVector2D> All;
            for (int32 I=Close;I!=INDEX_NONE;I=Back[I]) All.Insert(At(I),0);
            TArray<FVector2D> Corners;
            for (int32 I=0;I<All.Num();)
            {
                int32 Far=I+1;
                while (Far+1<All.Num() && Straight(All[I],All[Far+1])) ++Far;
                if (Far<All.Num()) Corners.Add(All[Far]);
                I=Far;
            }
            return Corners;
        }
    };
}
