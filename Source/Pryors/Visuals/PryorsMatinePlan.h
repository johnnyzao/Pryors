#pragma once

#include <cmath>

// The Matiné, a closed drive-in cinema: the walkable lobby. Approved plan of 25 December 2026.
// Metres, seen from above: X to the right and Y towards the screen, from the place where a player arrives.
// No engine types here, so Tests/matine.py compiles this header alone.
namespace PryorsMatinePlan
{
    struct FSpot { double X,Y; };
    constexpr double Pi=3.14159265358979323846;

    // The yard. It has no fence: the map opens all the way round it, this far from its edge.
    constexpr double Left=-22,Right=38,Near=-6,Far=62,Margin=10;
    struct FHouse { double X,Y,Turn; };
    #include "PryorsHill.inl"

    namespace Hill
    {
        static_assert(Edge[LowerJoin].Y==Near-Margin && Edge[UpperJoin].X==Right+Margin &&
            Min.X==Left-Margin && Max.Y==Far+Margin);

        // A single, solid, vehicle-only volume extends through both exposed sides.
        constexpr bool Pedestrian(double X,double Y) { return X>=CarLimit && Y<=CarTop; }

        // Local centimetres on the flat floor, either side of the open lane.
        // Five rows stop short of the bank. The last six sites flank the gallery.
        constexpr FSpot ExitSite(int I)
        {
            return {-515.-87*(I<30 ? I/6 : (I-30)/2),
                (I%2 ? 1 : -1)*(I<30 ? 145.+87*((I%6)/2) : 406.)};
        }

        struct FProjection
        {
            double Scale,OriginX,OriginY;
            FSpot Map(double X,double Y) const { return {OriginX+X*Scale,OriginY-Y*Scale}; }
        };
        inline FProjection Fit(double W,double H,double Pad)
        {
            const double Scale=std::fmin((W-2*Pad)/(Max.X-Min.X),(H-2*Pad)/(Max.Y-Min.Y));
            return {Scale,(W-(Max.X+Min.X)*Scale)/2,(H+(Max.Y+Min.Y)*Scale)/2};
        }
    }

    // Only exposed segments count. Half-open crossings count a vertex once.
    inline double Room(double X,double Y)
    {
        bool Inside=false;
        double Best=0;
        for (int I=0;I<Hill::Count;++I)
        {
            const FSpot A=Hill::Edge[I],B=Hill::Edge[(I+1)%Hill::Count];
            const double DX=B.X-A.X,DY=B.Y-A.Y,U=X-A.X,V=Y-A.Y;
            const double Along=DX*U+DY*V,Length2=DX*DX+DY*DY,Cross=DX*V-DY*U;
            if ((A.Y>Y)!=(B.Y>Y) && ((Cross>0)==(DY>0))) Inside=!Inside;
            // Do the axial subtractions directly to retain the old numbers.
            const double Distance=Along<=0 ? std::hypot(U,V) : Along>=Length2 ? std::hypot(X-B.X,Y-B.Y) :
                DX==0 ? std::abs(U) : DY==0 ? std::abs(V) : std::abs(Cross)/std::sqrt(Length2);
            if (!I || Distance<Best) Best=Distance;
        }
        return Inside || Best==0 ? Best : -Best;
    }

    constexpr FSpot Arrival{0,1.5};

    // The snack bar and the ticket booth stand turned. Along is their width and Out runs to the back.
    constexpr FHouse Bar{-6.6,19.6,40*Pi/180},Booth{-7,5.6,62*Pi/180};
    inline FSpot At(const FHouse& House,double Along,double Out)
    {
        const double C=std::cos(House.Turn),S=std::sin(House.Turn);
        return {House.X+Along*C-Out*S,House.Y+Along*S+Out*C};
    }
    constexpr double BarWide=13.2,BarDeep=5.4,BarHigh=3.25,BarFloor=.19;
    // The only thing that gives a car: against the plain end of the snack bar, to the right of the film cans.
    constexpr double MachineAlong=6.15,MachineOut=-3.04;
    inline const FSpot CarMachine=At(Bar,MachineAlong,MachineOut);

    // Four rows of six unobstructed parking bays.
    constexpr int Rows=4,Columns=6,Bays=Rows*Columns;
    constexpr double RowY[Rows]={15,25,35,45},FirstPost=4.6,Pitch=3.7;
    constexpr FSpot Post(int Row,int Index) { return {FirstPost+Index*Pitch,RowY[Row]+.6}; }
    constexpr FSpot Bay(int Index) { return {FirstPost+(Index%Columns+.5)*Pitch,RowY[Index/Columns]-.6}; }

    constexpr FSpot Screen{13.5,58};
    constexpr double ScreenWide=31,ScreenHigh=13.6,ScreenLow=4.1;

    // The betting tables, in the open between the arrival and the cars. Paper is how far along the drawing lies from the middle.
    struct FTable { FHouse Frame; double Long,Paper; };
    constexpr double TableDeep=1.4,TableHigh=.91;
    constexpr FTable Tables[]={{{14,2.6,4*Pi/180},3,.55},{{18.5,3.1,-3*Pi/180},2,0},{{22.6,2.5,5*Pi/180},2,0}};
    // Three places on each long side. Front looks at the screen over the table.
    constexpr double PlaceStep=.56,PlaceOut=.957;
    inline FSpot TablePlace(int Table,FSpot From)
    {
        const FTable& T=Tables[Table];
        FSpot Best{};
        double Least=1e9;
        for (int Side=-1;Side<=1;Side+=2) for (int I=-1;I<=1;++I)
        {
            const FSpot P=At(T.Frame,T.Paper+I*PlaceStep,Side*PlaceOut);
            if (const double Gap=std::hypot(P.X-From.X,P.Y-From.Y); Gap<Least) { Least=Gap; Best=P; }
        }
        return Best;
    }

    // The ring of the fist fights: lorry tyres and chain, to the right of the cars. One way in looks at the tables.
    constexpr FHouse Ring=Hill::Centre;
    // Local to the ring. The two outer flights rise towards the rear.
    constexpr double StandFront=-3.1,StandInner=4.9,StandOuter=7,StandStairs=8.9,StandDeck=2.4;
    // Middle of the tyres, middle of the drums and half the angle of a way in.
    constexpr double RingTyres=3.88,RingDrums=5.85,RingWay=17.5*Pi/180;

    // What a player can use, with the height of the caption in metres.
    enum ESpot : int { Shop,Cans,Police,Group,Garage,Popcorn,Roulette,Blackjack,Fights,Spots };
    struct FUse { FSpot At; double High,Reach; };
    inline FUse Use(int Spot)
    {
        switch (Spot)
        {
        case Shop: return {At(Bar,-2.55,-2.75),1.45,2.6};
        case Cans: return {At(Bar,3.9,-2.3),1.45,2.4};
        case Police: return {At(Booth,0,-1.05),1.5,2.2};
        case Garage: return {CarMachine,1.55+BarFloor,2.4};
        case Popcorn: return {At(Bar,-4.5,-2.7),1.62,2.5};
        case Roulette: case Blackjack: case Fights: return {TablePlace(Spot-Roulette,At(Tables[Spot-Roulette].Frame,Tables[Spot-Roulette].Paper,-2)),1.04,1.1};
        default: return {{9,9.95},1.25,1.7};
        }
    }

    // Shade and town outside the yard.
    struct FPlant { double X,Y,Size; bool bTall; };
    constexpr FPlant Plants[]={{-17,34,1.4,false},{-21,28,1.2,false},{-9,43,1.5,false},{44,40,1.6,false},{46,29,1.3,false},{-26,20,1.5,false},
        {44,14,1.2,false},{-9,47,1.3,true},{-12,50,1.2,true},{47,58,1.3,true}};
}
