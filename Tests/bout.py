"""The fist fight: guard, breath, rounds, leaving the ring and how long a fight lasts.

python Tests/bout.py
Compiles the engine-free header PryorsBoutRules.h alone. It does not open the game.
"""
import subprocess
import tempfile
from pathlib import Path

from loot_reveal import compiler

ROOT = Path(__file__).resolve().parents[1]
MAIN = r"""
#include "PryorsBoutRules.h"
#include <cstdio>
#include <random>
using namespace PryorsBoutRules;
int Bad=0;
void Check(bool bGood,const char* What,double Value) { printf("%s %s %.2f\n",bGood ? "ok  " : "FAIL",What,Value); Bad+=!bGood; }
constexpr double Dt=1/60.;
FBout Ready()
{
    FBout B; B.NewRound(); B.Phase=EPhase::Fight; B.Left=RoundSeconds; return B;
}
// Someone who punches with a chance of landing and guards for a share of the time between punches.
struct FStyle { double Lands,Guards,Waits; };
double Round(FStyle A,FStyle C,unsigned Seed,int& Won)
{
    std::mt19937 R(Seed); std::uniform_real_distribution<> U(0,1);
    FBout B=Ready(); FStyle S[2]={A,C}; double Hands[2]={U(R)*.4,U(R)*.4},Now=0; bool Cross[2]={},Guard[2]={};
    const double Away[2]={};
    while (B.Fighting())
    {
        Now+=Dt;
        for (int I=0;I<2 && B.Fighting();++I)
        {
            if (Now<Hands[I]) continue;
            auto& F=B.Side[I];
            if (F.Air<30 && U(R)<.9) { Guard[I]=U(R)<S[I].Guards; Hands[I]=Now+.3; continue; }
            Guard[I]=false; Cross[I]=!Cross[I];
            const double Pace=F.IsTired() ? TiredPace : 1;
            B.Throw(I,Cross[I],Now);
            if (U(R)<S[I].Lands) B.Land(1-I,U(R)<.2 ? 18 : 15,Guard[1-I],1,Now);
            Hands[I]=Now+(Cross[I] ? .58 : .46)*Pace;
            if (U(R)<S[I].Waits) { Guard[I]=U(R)<S[I].Guards; Hands[I]+=.4+U(R)*.6; }
        }
        B.Step(Dt,Now,true,Away,Guard);
    }
    Won=B.Winner; return Now;
}
int main()
{
    FLine Single;
    Single.Toggle(1);
    Check(Single.Call(1,true) && Single.Called(1),"walk-in starts lone call",Single.Deadline);
    Single.Expire(21,[](int){return false;});
    Check(Single.Names.empty(),"two walk-ins can use sand",0);
    Single.Toggle(1); Single.Toggle(2); Single.Call(30); Single.Toggle(1);
    Check(Single.Called(2) && Single.Deadline==50,"dropout preserves call",Single.Deadline);
    Single.Expire(50,[](int){return false;});
    Check(Single.Names.empty(),"last no-show removed",0);
    FBout Lost=Ready(); Lost.Missing(true,true);
    Check(Lost.Phase==EPhase::Over && Lost.Winner==-1,"both unavailable refund",0);
    FBout Won=Ready(); Won.Forfeit(1); Won.Missing(true,true);
    Check(Won.Winner==0,"terminal result preserved",0);
    FBout Draw=Ready();
    for (int I=1;I<=3;++I) {
        Draw.Finish(-1,EEnd::Time);
        Check(Draw.Phase==(I==3 ? EPhase::Over : EPhase::Break) && Draw.Winner==-1,"three consecutive draws",I);
        if (I<3) Draw.NewRound();
    }
    FBout Active=Ready(); Active.Finish(-1,EEnd::Time); Active.NewRound(); Active.Finish(0,EEnd::Time);
    Check(!Active.Draws,"scored round clears drawn streak",0);
    FLine Q;
    Check(Q.Toggle(4) && !Q.Call(3) && Q.Toggle(7) && Q.Call(5) && Q.Toggle(9),"queue calls two",Q.Deadline);
    Q.Expire(24,[](int){return false;});
    Check(Q.Called(7) && !Q.Called(9),"twenty seconds reserved",Q.Deadline);
    Q.Expire(25,[](int Id){return Id==7;});
    Check(Q.Call(25) && Q.Called(7) && Q.Called(9) && !Q.Called(4),"only missing fighter loses turn",Q.Deadline);
    Q.Take();
    Check(Q.Names.empty() && !Q.Deadline && BetSeconds==20,"next pair consumed once",BetSeconds);
    const double In[2]={},Out0[2]={Ring+1,0}; const bool Down[2]={},Up[2]={true,true};
    {
        FBout B=Ready();
        Check(B.Land(1,15,false,1,0)==15,"open punch takes it all",B.Side[1].HP);
        const double G=B.Land(1,15,true,1,0);
        Check(G>4.49 && G<4.51,"guard stops 70 percent",G);
        Check(B.Side[1].Air==Breath-GuardBreath,"guard costs breath",B.Side[1].Air);
        Check(B.Land(1,15,true,-1,0)==15,"a punch from behind ignores the guard",B.Side[1].HP);
        B.Side[1].Air=5;
        Check(B.Land(1,15,true,1,0)==15,"a tired guard does not hold",B.Side[1].Air);
    }
    {
        FBout B=Ready(); int N=0; while (B.Fighting()) { B.Land(1,15,false,1,0); ++N; }
        Check(N==7 && B.Winner==0 && B.End==EEnd::Down && B.Side[0].Wins==1,"seven open punches end the round",N);
        Check(B.Land(1,15,false,1,0)==0,"nothing lands after the round",0);
        for (double T=0;T<BreakSeconds+CountSeconds+.1;T+=Dt) B.Step(Dt,T,true,In,Down);
        Check(B.Fighting() && B.Round==2 && B.Side[1].HP==Health && B.Side[0].Wins==1,"next round starts fresh and keeps the wins",B.Round);
        while (B.Fighting()) B.Land(1,15,false,1,0);
        Check(B.Phase==EPhase::Over && B.Winner==0,"two rounds win the fight",B.Side[0].Wins);
        for (double T=0;T<OverSeconds+.1;T+=Dt) B.Step(Dt,T,false,In,Down);
        Check(B.Phase==EPhase::Open && !B.Side[0].Wins,"the ring opens again",0);
    }
    {
        FBout B; for (double T=0;T<1;T+=Dt) B.Step(Dt,T,true,In,Down);
        B.Step(Dt,1,false,In,Down);
        Check(B.Phase==EPhase::Open,"stepping away cancels the start",0);
        B=Ready(); double T=0; while (B.Fighting() && T<10) { T+=Dt; B.Step(Dt,T,true,Out0,Down); }
        Check(B.Winner==1 && T>OutSeconds-.1 && T<OutSeconds+.1,"three seconds outside lose the round",T);
        B=Ready(); B.Land(0,15,false,1,0); T=0; while (B.Fighting() && T<90) { T+=Dt; B.Step(Dt,T,true,In,Down); }
        Check(B.Winner==1 && B.End==EEnd::Time && T>59.9 && T<60.1,"time gives it to the healthier one",T);
        B=Ready(); while (B.Fighting()) B.Step(Dt,0,true,In,Up);
        Check(B.Winner==-1 && !B.Side[0].Wins && !B.Side[1].Wins,"a level round is fought again",B.Winner);
        B=Ready(); B.Forfeit(0);
        Check(B.Phase==EPhase::Over && B.Winner==1,"walking away loses the fight",B.Winner);
    }
    struct { const char* Name; FStyle A,C; } Cases[]={{"two brawlers",{.45,0,.1},{.45,0,.1}},{"two boxers",{.45,.8,.6},{.45,.8,.6}},{"brawler against boxer",{.45,0,.1},{.45,.8,.6}}};
    for (auto& C : Cases)
    {
        double Sum=0; int First=0; constexpr int N=4000;
        for (int I=0;I<N;++I) { int W; Sum+=Round(C.A,C.C,I,W); First+=W==0; }
        const double Mean=Sum/N;
        printf("     %s: %.1f s a round, first wins %.0f%%\n",C.Name,Mean,100.*First/N);
        Check(Mean>6 && Mean<60,"a round can be watched",Mean);
    }
    return Bad ? 1 : 0;
}
"""

if __name__ == "__main__":
    (ROOT / "output").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bout-", dir=ROOT / "output") as folder:
        main = Path(folder) / "main.cpp"
        main.write_text(MAIN, encoding="utf-8")
        command = (compiler() + f'cl.exe /nologo /O2 /std:c++20 /utf-8 /W4 /EHsc /I"{ROOT / "Source/Pryors/Gameplay/Equipment"}" "{main}" '
                   f'/Fo"{folder}\\\\" /Fe"{folder}\\bout.exe" && "{folder}\\bout.exe"')
        raise SystemExit(subprocess.run(command, shell=True).returncode)
