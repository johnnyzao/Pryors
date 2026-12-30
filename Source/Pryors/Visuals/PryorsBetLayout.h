#pragma once

#include <algorithm>
#include <cmath>

#include "../Gameplay/PryorsCasinoRules.h"

// Where every bet lies on the paper of the roulette table. Units are those of the drawing, 976 by 472, from its upper left corner.
// No engine types here, so Tests/casino.py compiles this header alone. The lines are drawn by Assets/Environments/Pipas/Tables/Pieces.
namespace PryorsBetLayout
{
    using PryorsCasino::Roulette::EBet;

    constexpr double Wide=976,High=472;
    // One cell of the numbers, and the upper left corner of the first.
    constexpr double CellW=66,CellH=88,Left=82,Top=36,ZeroW=56,DozenH=56,EvenH=60,ColumnW=58;

    struct FRect { double X=0,Y=0,W=0,H=0; };
    // The bet, and where its chips stand.
    struct FPlace { EBet Kind=EBet::Number; int At=0; double X=0,Y=0; };

    constexpr EBet Outside[]={EBet::Low,EBet::Even,EBet::Red,EBet::Black,EBet::Odd,EBet::High};

    constexpr FRect Cell(int N)
    {
        return N ? FRect{Left+(N-1)/3*CellW,Top+(2-(N-1)%3)*CellH,CellW,CellH} : FRect{Left-ZeroW,Top,ZeroW,CellH*3};
    }

    // The box of a bet that has its own words. False for the numbers, which are marked one by one.
    inline bool Box(const FPlace& P,FRect& Out)
    {
        const double Low=Top+3*CellH;
        if (P.Kind==EBet::Dozen) Out={Left+P.At*4*CellW,Low,4*CellW,DozenH};
        else if (P.Kind==EBet::Column) Out={Left+12*CellW,Top+(2-P.At)*CellH,ColumnW,CellH};
        else if (PryorsCasino::Roulette::Pays(P.Kind)==1)
            Out={Left+double(std::find(std::begin(Outside),std::end(Outside),P.Kind)-std::begin(Outside))*2*CellW,Low+DozenH,2*CellW,EvenH};
        else return false;
        return true;
    }

    // The bet under a point of the paper. Near a line it covers the numbers of both sides.
    inline bool Find(double PX,double PY,FPlace& Out)
    {
        const double X=PX-Left,Y=PY-Top;
        if (X<0 && X>-ZeroW && Y>0 && Y<3*CellH) { Out={EBet::Number,0,Left-ZeroW/2,Top+CellH*1.5}; return true; }
        if (X<0 || Y<-6) return false;
        if (X>=12*CellW)
        {
            const int Row=int(std::floor(Y/CellH));
            if (X>=12*CellW+ColumnW || Row<0 || Row>2) return false;
            Out={EBet::Column,2-Row,Left+12*CellW+ColumnW/2,Top+(Row+.5)*CellH};
            return true;
        }
        if (Y<3*CellH+9)
        {
            const int Col=std::min(11,int(X/CellW)),Row=std::clamp(int(std::floor(Y/CellH)),0,2),N=Col*3+3-Row;
            const double FX=X-Col*CellW,FY=Y-Row*CellH;
            const bool bLeft=FX<11 && Col>0,bSide=bLeft || (FX>CellW-11 && Col<11),bUp=FY<13 && Row>0,bLine=bUp || FY>CellH-13;
            const int C=bLeft ? Col-1 : Col,R=bUp ? Row-1 : Row,First=C*3+3-R;
            const double AtX=Left+(bSide ? (C+1)*CellW : C*CellW+CellW/2),AtY=Top+(bLine ? (R+1)*CellH : R*CellH+CellH/2);
            if (bLine && R==2) Out={bSide ? EBet::Line : EBet::Street,C*3+1,AtX,AtY};
            else if (bSide && bLine) Out={EBet::Corner,First-1,AtX,AtY};
            else if (bSide) Out={EBet::Split,-First,AtX,AtY};
            else if (bLine) Out={EBet::Split,First-1,AtX,AtY};
            else Out={EBet::Number,N,AtX,AtY};
            return true;
        }
        if (Y<3*CellH+DozenH)
        {
            const int D=std::min(2,int(X/(4*CellW)));
            Out={EBet::Dozen,D,Left+(D*4+3.4)*CellW,Top+3*CellH+DozenH/2};
            return true;
        }
        if (Y>=3*CellH+DozenH+EvenH) return false;
        const int I=std::min(5,int(X/(2*CellW)));
        Out={Outside[I],0,Left+(I*2+1.62)*CellW,Top+3*CellH+DozenH+EvenH/2};
        return true;
    }

    // The pockets of the wheel in order, from the zero.
    constexpr int Pocket[37]={0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26};
}
