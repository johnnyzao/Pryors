// The clocks and the fixed moves of a weapon in the hands: the draw and the stow (FPryorsGesture10), the room every weapon
// keeps from the body (PryorsWeaponRoom) and the still hold of the sprint and the jump (PryorsLeapHold).
// Prints one row for each question. See Tests/weapon_motion.py, which knows the answers that were approved.
#include <array>
#include <memory>
#include "PoseMath.h"

template<class T> using TUniquePtr=std::unique_ptr<T>;
template<class T> std::unique_ptr<T> MakeUnique() { return std::make_unique<T>(); }
namespace WeaponDesigns { constexpr int32 Count=13; inline bool IsPistol(int32 Model) { return Model==1 || Model==8 || Model==9; } }
namespace PryorsBolt { constexpr int32 Design=3; }
namespace PryorsPump { constexpr int32 Design=2; }
#include "Turn.inl"
#include "Gesture.inl"
#include "Room.inl"
#include "Leap.inl"

using PryorsWeaponRoom::FState;
using PryorsWeaponRoom::FMove;

void Row(const char* Kind,std::initializer_list<int32> Key,const double (&Move)[7])
{
    printf("%s",Kind);
    for (const int32 K:Key) printf(" %d",K);
    printf(" |");
    for (const double V:Move) printf(" %.4f",V);
    puts("");
}

// Every place of the table, asked the way the body asks: through its state, never by lane.
void Table()
{
    for (int32 Design=0;Design<WeaponDesigns::Count;++Design) for (int32 Body=0;Body<2;++Body)
    {
        int32 Pace=0;
        // Stand, walk, run, sprint, crouched, crouched walk and crouched step to the side of the weapon.
        for (const auto [Walk,Run,Sprint,Low,Side]:{std::array<double,5>{0,0,0,0,0},{1,0,0,0,0},{1,1,0,0,0},{1,1,1,0,0},{0,0,0,1,0},{1,0,0,1,0},{1,0,0,1,1}})
        {
            const auto Ask=[&](const char* Kind,int32 Clock,auto Set)
            {
                FState S;
                S.Walk=Walk; S.Run=Run; S.Sprint=Sprint; S.Low=Low; S.Side=Side;
                S.Carry=S.Gesture=1.;
                // The draw is over: its last key is at 1.6.
                S.Drawn=2.;
                Set(S);
                Row(Kind,{Design,Body,Pace,Clock},PryorsWeaponRoom::Of(Design,Body,S).V);
            };
            Ask("carry",0,[](FState&) {});
            for (int32 T=0;T<=20;T+=2)
            {
                const double Share=T/20.;
                Ask("draw",T,[&](FState& S) { S.Gesture=Share; S.Drawn=Share*1.6; });
                Ask("stow",T,[&](FState& S) { S.Gesture=1.-Share; S.Away=1.; });
                Ask("raise",T,[&](FState& S) { S.Aim=Share; });
                Ask("lower",T,[&](FState& S) { S.Aim=1.-Share; S.Lower=1.; });
                Ask("reload",T,[&](FState& S) { S.Reload=Share; S.Loading=1.; });
                if (Design==PryorsBolt::Design) Ask("bolt",T,[&](FState& S) { S.Aim=1.; S.Bolt=Share*1.2; S.Working=1.; });
            }
            ++Pace;
        }
        for (const double Low:{0.,1.}) for (int32 T=0;T<=4;++T)
        {
            Row("glass",{Design,Body,int32(Low),T},PryorsWeaponRoom::Over(Design,Body,T/4.,0.,Low).V);
            Row("aside",{Design,Body,int32(Low),T},PryorsWeaponRoom::Over(Design,Body,0.,T/4.,Low).V);
        }
        if (WeaponDesigns::IsPistol(Design)) continue;
        for (int32 Take=0;Take<4;++Take) for (int32 Out=0;Out<2;++Out) for (int32 T=0;T<=20;T+=2)
        {
            double Move[7];
            PryorsLeapHold::Way(Design,Body,Take,Out,T/20.,Move);
            Row("leap",{Design,Body,Take,Out,T},Move);
        }
        const auto* Hold=PryorsLeapHold::Find(Design,Body);
        printf("hold %d %d |",Design,Body);
        for (int32 I=0;I<12;++I) for (int32 K=0;K<4;++K) printf(" %.4f",!Hold ? 9. : I<8 ? Hold->Both[I][K] : Hold->Dash[I-8][K]);
        puts("");
    }
}

// The aim over the clocks of UPryorsBodyMesh: 20 up and 7 down for the sights, .16 s for a change of pace, .12 to lower
// and .3 to crouch. The largest step between two frames, scaled to 60 a second.
void Clocks()
{
    const auto Towards=[](double From,double To,double Step) { return From<To ? FMath::Min(To,From+Step) : FMath::Max(To,From-Step); };
    const auto Smooth=[](double X) { return FMath::SmoothStep(0.,1.,X); };
    for (const int32 Rate:{60,144}) for (int32 Case=0;Case<6;++Case) for (int32 Design=0;Design<WeaponDesigns::Count;++Design) for (int32 Body=0;Body<2;++Body)
    {
        double Aim=Case==2 || Case==3 || Case==5, Lower=!Aim, Walk=Case==3 || Case==4, Side=Case==4, Low=1., Most[3]={}, Was[7]={};
        const double Dt=1./Rate;
        for (int32 F=0;F<Rate*2.4;++F)
        {
            const double T=F*Dt;
            const bool bInside=T>.3 && T<1.2;
            const double WantAim=Case==0 || Case==4 ? T<1. : Case==1 ? FMath::Fmod(T,.3)<.1 : 1., WantWalk=Case==2 ? bInside : Case==3 || Case==4,
                WantSide=Case==3 ? bInside : Case==4, WantLow=Case==5 ? !bInside : 1.;
            Aim+=(WantAim-Aim)*FMath::Min(1.,Dt*(WantAim>Aim ? 20. : 7.));
            Walk=Towards(Walk,WantWalk,Dt/.16);
            Side=Towards(Side,WantSide,Dt/.16);
            Lower=Towards(Lower,WantAim<.5,Dt/.12);
            Low=Towards(Low,WantLow,Dt/.3);
            FState S;
            S.Walk=Smooth(Walk); S.Side=Smooth(Side); S.Low=Smooth(Low); S.Aim=Aim; S.Lower=Smooth(Lower);
            const auto Now=PryorsWeaponRoom::Of(Design,Body,S);
            if (F)
            {
                Most[0]=FMath::Max(Most[0],FVector(Now.V[1]-Was[1],Now.V[2]-Was[2],Now.V[3]-Was[3]).Size()*Rate/60.);
                Most[1]=FMath::Max(Most[1],FMath::Abs(Now.V[0]-Was[0])*Rate/60.);
                Most[2]=FMath::Max(Most[2],FVector(Now.V[4]-Was[4],Now.V[5]-Was[5],Now.V[6]-Was[6]).Size()*Rate/60.);
            }
            for (int32 I=0;I<7;++I) Was[I]=Now.V[I];
        }
        printf("clock %d %d %d %d | %.3f %.3f %.3f\n",Rate,Case,Design,Body,Most[0],Most[1],Most[2]);
    }
}

// One weapon through a draw, a stow, a change of weapon and a draw taken back, in the sprint, out of it, and with the
// sprint starting or ending in the middle.
void Draws()
{
    for (const int32 Rate:{60,144}) for (const int32 Design:{0,1}) for (int32 Case=0;Case<4;++Case) for (int32 Pace=0;Pace<4;++Pace)
    {
        FPryorsGesture10 Hand;
        const int32 Other=Design ? 0 : 1, None=INDEX_NONE;
        double Sprint=Pace==1 || Pace==3;
        const double Dt=1./Rate;
        Hand.Tick(Case==0 || Case==3 ? None : Case==1 ? Design : Other,Dt);
        for (int32 F=0;F<Rate*1.6;++F)
        {
            const double T=F*Dt;
            const int32 Want=Case==1 ? None : Case==3 && T>.3 ? None : Design;
            if (T>.2) Sprint=FMath::Clamp(Sprint+(Pace==2 ? Dt : Pace==3 ? -Dt : 0.)/.16,0.,1.);
            Hand.Tick(Want,Dt);
            Hand.HoldPace(Sprint);
            printf("clip %d %d %d %d %d | %.4f %d %d %d %.4f %.4f %.4f %.4f %.4f %.4f %.4f %d\n",Rate,Design,Case,Pace,F,T,Hand.Model,int(Hand.Visible()),int(Hand.Active()),
                Hand.Hold(),Hand.Raised(),Hand.Lift(),Hand.Takeover(),Hand.KeysOut(Hand.Sample()),Hand.PaceOf(Sprint),Hand.Closed(),int(Hand.bBare));
        }
    }
}

int main()
{
    Table();
    Clocks();
    Draws();
}
