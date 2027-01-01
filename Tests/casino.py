"""The sums of the house: bets on a fight, every roulette bet and blackjack.

python Tests/casino.py
Compiles the engine-free headers PryorsCasinoRules.h and PryorsBetLayout.h alone. It does not open the game.
"""
import subprocess
import tempfile
from pathlib import Path

from loot_reveal import compiler

ROOT = Path(__file__).resolve().parents[1]
MAIN = r"""
#include "PryorsBetLayout.h"
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
using namespace PryorsCasino;
int Bad=0;
void Check(bool bGood,const char* What,double Value) { printf("%s %s %.4f\n",bGood ? "ok  " : "FAIL",What,Value); Bad+=!bGood; }

// Common basic strategy for six decks, house stands on 17.
char Move(Blackjack::FRound& R)
{
    using namespace Blackjack;
    auto& H=*R.Playing(); const int T=H.Total(),D=Value(R.House.Cards[0])==1 ? 11 : Value(R.House.Cards[0]);
    if (R.CanSplit(1000000))
    {
        const int V=Value(H.Cards[0]);
        if (V==1 || V==8 || (V==9 && D!=7 && D<10) || (V==7 && D<8) || (V==6 && D<7) || ((V==2 || V==3) && D<8) || (V==4 && (D==5 || D==6))) return 'P';
    }
    const bool Two=H.Cards.size()==2;
    if (H.Soft())
    {
        if (Two && ((T==18 && D>=3 && D<=6) || (T==17 && D>=3 && D<=6) || ((T==15 || T==16) && D>=4 && D<=6) || ((T==13 || T==14) && (D==5 || D==6)))) return 'D';
        return T>=19 || (T==18 && D<=8) ? 'S' : 'H';
    }
    if (Two && ((T==11 && D<11) || (T==10 && D<10) || (T==9 && D>=3 && D<=6))) return 'D';
    if (T>=17 || (T>=13 && D<7) || (T==12 && D>=4 && D<=6)) return 'S';
    return 'H';
}

int main()
{
    std::mt19937 R(20261230);
    const auto Roll=[&]{ return std::uint32_t(R()); };
    {
        FFightWallet Practice;
        Money Debit=0;
        Check(!Practice.Change(50,0,Debit) && Practice.Exchangeable(49)==0 && Practice.Exchangeable(50731)==50000,"real exchangeable balance",0);
        Check(Practice.Change(500,1000,Debit) && Debit==500 && Practice.Change(-250,500,Debit,true,1) &&
              !Practice.Notes && Practice.Chips==250,"partial with backpack return",0);
        Check(Practice.Change(750,750,Debit,false,2) && Debit==750 && !Practice.Change(50,0,Debit) &&
              Practice.Change(-500,0,Debit,false,3) && Practice.Notes==500 && Practice.Chips==500 &&
              Practice.Change(500,0,Debit,false,4) && !Debit && !Practice.Notes && Practice.Chips==1000,"full pack credit spent once",0);
        FFightWallet Return;
        Return.Chips=1266;
        Check(!Return.Hold(0,51) && !FFightBook().Place(0,0,51,1000,false),"only paper denominations",0);
        Check(Return.Change(-1266,0,Debit,true,0) && !Return.Chips && Return.Delivered==1266,"cash out exact prize",0);
        Return.Recover(1266); Return.Recover(1266);
        Check(Return.Notes==1266 && !Return.Change(500,0,Debit,false,0) && Return.Change(500,0,Debit,false,1)
              && !Return.Change(500,0,Debit,false,1) && Return.Chips+Return.Notes==1266,"reconnect and delayed replay",0);
        Return.Delivered=90; Return.Recover(40);
        Check(Return.Notes==806,"consumed delivery not restored",0);
        FFightWallet Rich; Rich.Chips=Rich.Limit-1000000;
        for (int I=0;I<25;++I) {
            FFightBook Room;
            Check(Room.Place(0,0,2500,Rich.Chips,false) && Rich.Hold(0,2500),"next book opens",I);
            for (int J=1;J<=21;++J) Room.Place(J,1,2500,2500,false);
            Check(Rich.Pay(Room.Return(Room.Bets[0],0)) && Rich.Chips<=Rich.Limit,"all accepted wins payable",I);
        }
        Check(Rich.Change(-50000,0,Debit) && Rich.Chips<Rich.Limit,"withdraw above buying ceiling",0);
        FFightWallet A,C;
        Money Used=0;
        Check(A.Change(1000,1000,Used) && Used==1000 && !A.Change(50,0,Used),"exchange needs real funds",0);
        C.Chips=1000;
        FFightBook Live;
        Check(A.Hold(0,500) && C.Hold(1,500) && !A.Hold(1,50) && !C.Hold(0,50),"one debit each",0);
        Live.Place(0,0,500,1000,false);
        Live.Place(1,1,500,1000,false);
        Live.bOpen=false;
        Check(!Live.Place(2,1,50,100,false) && A.Pay(Live.Return(Live.Bets[0],0)) &&
              C.Pay(Live.Return(Live.Bets[1],0)) && !A.Pay(950),"closed and paid once",0);
        Check(A.Chips+C.Chips+50==2000 && C.Hold(1,100) && C.Pay(C.Pending) && !C.Pay(100) && C.Chips==500,
              "balances plus house, crash refund once",double(C.Chips));
        FFightBook B;
        Check(B.Place(1,0,1000,5000,false),"a bet is taken",double(B.Side(0)));
        Check(!B.Place(1,1,1000,5000,false),"one bet each",0);
        Check(!B.Place(2,1,1000,5000,true),"fighters and their people do not bet",0);
        Check(!B.Place(3,1,3000,5000,false) && !B.Place(3,1,10,5000,false) && !B.Place(3,1,600,500,false),"limits and balance",0);
        Check(B.Return(B.Bets[0],0)==1266,"a lone bet is paid by the house",double(B.Return(B.Bets[0],0)));
        Check(B.Return(B.Bets[0],1)==0 && B.Return(B.Bets[0],-1)==1000,"lost, and returned when nobody won",0);
        B.bOpen=false;
        Check(!B.Place(4,1,1000,5000,false),"closed book refuses",0);
        Money Worst=0; bool bNeverLess=true;
        for (int T=0;T<200000;++T)
        {
            FFightBook X; const int N=1+Draw(Roll,23);
            for (int I=0;I<N;++I) X.Place(I,int(Draw(Roll,2)),FFightBook::Chips[Draw(Roll,5)],1000000,false);
            for (int W=0;W<2;++W)
            {
                Money In=0,Out=0;
                for (auto& Bet : X.Bets) { In+=Bet.Stake; const Money Back=X.Return(Bet,W); Out+=Back; if (Bet.Side==W) bNeverLess&=Back>=Bet.Stake; }
                Worst=std::max(Worst,Out-In);
            }
        }
        Check(Worst<=2*FFightBook::Float,"most the house can lose in a fight",double(Worst));
        Check(bNeverLess,"a winner never gets back less than the stake",0);
        // Everybody on the same side is the case where the winners must share only the floats.
        FFightBook All; for (int I=0;I<23;++I) All.Place(I,0,2500,1000000,false);
        Money In=0,Out=0; for (auto& Bet : All.Bets) { In+=Bet.Stake; Out+=All.Return(Bet,0); }
        Check(Out-In<=2*FFightBook::Float,"a one-sided book stays within the floats",double(Out-In));
    }
    {
        using namespace Roulette;
        int Reds=0; for (int N=0;N<Pockets;++N) Reds+=IsRed(N);
        const int Known[]={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}; bool bReds=Reds==18; for (int N : Known) bReds&=IsRed(N);
        Check(bReds,"the eighteen reds",Reds);
        int Count=0; double Low=9,High=-9;
        for (int K=0;K<=int(EBet::High);++K) for (int At=-36;At<=36;++At)
        {
            const FBet B{EBet(K),At,100};
            if (!Valid(B)) continue;
            Money Back=0; for (int N=0;N<Pockets;++N) Back+=Return(B,N);
            const double Edge=1-Back/3700.; Low=std::min(Low,Edge); High=std::max(High,Edge); ++Count;
        }
        // 37 numbers, 57 splits, 12 streets, 22 corners, 11 lines, 3 columns, 3 dozens and 6 even chances.
        Check(Count==151,"bets on the cloth",Count);
        Check(std::abs(Low-1/37.)<1e-9 && std::abs(High-1/37.)<1e-9,"the house keeps one in 37 on every bet",High);
        int Hits[Pockets]={}; constexpr int N=3700000; for (int I=0;I<N;++I) ++Hits[Draw(Roll,Pockets)];
        double Chi=0; for (int H : Hits) Chi+=(H-N/37.)*(H-N/37.)/(N/37.);
        Check(Chi<68,"the ball has no favourite pocket",Chi);
    }
    {
        using namespace Blackjack;
        FHand H; H.Cards={0,12}; Check(H.Natural() && H.Total()==21,"ace and king",H.Total());
        H.Cards={0,0,8}; Check(H.Total()==21 && H.Soft(),"two aces and a nine",H.Total());
        H.Cards={0,12,11}; Check(H.Total()==21 && !H.Soft(),"the ace drops to one",H.Total());
        FShoe S; S.Shuffle(Roll); int Seen[52]={}; for (int C : S.Cards) ++Seen[C];
        bool bWhole=S.Cards.size()==312; for (int N : Seen) bWhole&=N==6; Check(bWhole,"six whole decks",double(S.Cards.size()));
        FRound F; F.Hands.assign(1,{}); F.Hands[0].Cards={0,12}; F.Hands[0].Stake=100; F.House.Cards={9,8}; F.bSettled=true;
        Check(F.Return()==250,"blackjack pays 3 to 2",double(F.Return()));
        F.House.Cards={0,9}; Check(F.Return()==100,"two blackjacks give the stake back",double(F.Return()));
        F.Hands[0].Cards={6,6,6}; Check(F.Return()==0,"a drawn 21 loses to a blackjack",double(F.Return()));
        double In=0,Out=0; constexpr int N=3000000; std::size_t Most=0;
        for (int I=0;I<N;++I)
        {
            if (S.Low()) S.Shuffle(Roll);
            FRound G; G.Deal(S,100);
            while (G.Playing()) { const char M=Move(G); if (M=='P') G.Split(S,1000000); else if (M=='D') G.Double(S,1000000); else if (M=='H') G.Hit(S); else G.Stand(S); }
            for (auto& P : G.Hands) In+=double(P.Stake); Out+=double(G.Return()); Most=std::max(Most,G.Hands.size());
        }
        const double Edge=(In-Out)/(100.*N);
        Check(Edge>.001 && Edge<.010,"house edge against good play, per hand",Edge);
        Check(Most==2,"one split only",double(Most));
    }
    {
        // Every point of the paper gives a real bet, and each bet of the table can be reached.
        using namespace PryorsBetLayout; using namespace Roulette;
        int Wrong=0,Out=0; bool Num[37]={}; std::vector<std::pair<int,int>> All;
        for (double Y=-20;Y<High+20;Y+=1) for (double X=-20;X<Wide+20;X+=1)
        {
            FPlace P; if (!Find(X,Y,P)) continue;
            int Count=0; for (int N=0;N<Pockets;++N) Count+=Wins({P.Kind,P.At,1},N);
            // The pay of the house follows the numbers covered.
            Wrong+=!Count || Pays(P.Kind)!=36/Count-1 || P.X<0 || P.X>Wide || P.Y<0 || P.Y>High;
            if (P.Kind==EBet::Number) { Num[P.At]=true; const auto C=Cell(P.At); Out+=!(P.X>C.X && P.X<C.X+C.W && P.Y>C.Y && P.Y<C.Y+C.H); }
            const std::pair<int,int> Key{int(P.Kind),P.At};
            if (std::find(All.begin(),All.end(),Key)==All.end()) All.push_back(Key);
        }
        Check(Wrong==0,"points of the paper with a wrong bet",Wrong); Check(Out==0,"numbers outside their cell",Out);
        int Got=0; for (bool B : Num) Got+=B; Check(Got==37,"numbers reached",Got);
        // 37 numbers, 57 splits, 12 streets, 22 corners, 11 lines, 3 dozens, 3 columns and 6 even bets.
        Check(All.size()==151,"different bets on the paper",double(All.size()));
        int Sum=0; bool Once[37]={}; for (int N : Pocket) { Sum+=!Once[N]; Once[N]=true; } Check(Sum==37,"pockets of the wheel",Sum);
    }
    return Bad ? 1 : 0;
}
"""

if __name__ == "__main__":
    (ROOT / "output").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="casino-", dir=ROOT / "output") as folder:
        main = Path(folder) / "main.cpp"
        main.write_text(MAIN, encoding="utf-8")
        command = (compiler() + f'cl.exe /nologo /O2 /std:c++20 /utf-8 /W4 /EHsc /I"{ROOT / "Source/Pryors/Visuals"}" "{main}" '
                   f'/Fo"{folder}\\\\" /Fe"{folder}\\casino.exe" && "{folder}\\casino.exe"')
        raise SystemExit(subprocess.run(command, shell=True).returncode)
