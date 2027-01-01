#pragma once

#include <algorithm>
#include <vector>
#include <cstdint>

// A fist fight between two people: health, breath, guard and rounds. The numbers are starting points for the TestZone trial.
// No engine types here, so Tests/bout.py compiles this header alone.
namespace PryorsBoutRules
{
    constexpr double Health=100,Breath=100;
    // A guard stops this share of a punch that comes from the front.
    constexpr double GuardStops=.70,GuardFront=.35;
    constexpr double JabBreath=10,CrossBreath=14,GuardBreath=12;
    constexpr double RestDelay=.5,RestRate=22,GuardRestRate=8;
    // Below this the arms are heavy: punches recover slower and the guard does not hold.
    constexpr double Tired=10,TiredPace=1.7;
    constexpr double Ring=350,OutSeconds=3;
    constexpr double GatherSeconds=3,CountSeconds=3,RoundSeconds=60,BreakSeconds=4,OverSeconds=5;
    constexpr int RoundsToWin=2;

    enum class EPhase : std::uint8_t { Open, Gather, Count, Fight, Break, Over };
    enum class EEnd : std::uint8_t { None, Down, Time, Left };

    constexpr double CallSeconds=20,BetSeconds=20;
    struct FLine
    {
        std::vector<int> Names;
        double Deadline=0;
        int Reserved=0;
        bool Called(int Id) const { return (Reserved>0 && Names[0]==Id) || (Reserved>1 && Names[1]==Id); }
        bool Toggle(int Id)
        {
            auto It=std::find(Names.begin(),Names.end(),Id);
            if (It==Names.end()) { Names.push_back(Id); return true; }
            if (Called(Id) && !--Reserved) Deadline=0;
            Names.erase(It);
            return false;
        }
        bool Call(double Now,bool WalkIn=false)
        {
            if (Names.empty() || (Names.size()<2 && !WalkIn)) return false;
            const int Count=Names.size()>1 ? 2 : 1;
            if (Count==Reserved) return false;
            if (!Deadline) Deadline=Now+CallSeconds;
            Reserved=Count;
            return true;
        }
        template<class Present> void Expire(double Now,Present Here)
        {
            if (!Deadline || Now<Deadline) return;
            Deadline=0;
            for (int I=Reserved-1;I>=0;--I) if (!Here(Names[I])) Names.erase(Names.begin()+I);
            Reserved=0;
        }
        void Take()
        {
            Names.erase(Names.begin(),Names.begin()+Reserved);
            Reserved=0;
            Deadline=0;
        }
    };

    struct FFighter
    {
        double HP=Health,Air=Breath,Spent=-10,Outside=0;
        int Wins=0;
        bool IsTired() const { return Air<Tired; }
    };

    struct FBout
    {
        FFighter Side[2];
        EPhase Phase=EPhase::Open;
        EEnd End=EEnd::None;
        double Left=0;
        int Round=0,Winner=-1,Draws=0;

        bool Busy() const { return Phase!=EPhase::Open && Phase!=EPhase::Gather; }
        bool Fighting() const { return Phase==EPhase::Fight; }

        void Clear() { *this=FBout(); }
        void NewRound()
        {
            for (auto& F : Side) { const int Won=F.Wins; F=FFighter(); F.Wins=Won; }
            ++Round;
            Phase=EPhase::Count;
            Left=CountSeconds;
            End=EEnd::None;
        }

        // Pays for a punch. The caller has already checked that the hands are ready.
        void Throw(int Who,bool bCross,double Now)
        {
            auto& F=Side[Who];
            F.Air=std::max(0.,F.Air-(bCross ? CrossBreath : JabBreath));
            F.Spent=Now;
        }

        // Returns the health taken. Facing is the cosine between the look of the victim and the attacker.
        double Land(int Victim,double Damage,bool bGuard,double Facing,double Now)
        {
            if (!Fighting()) return 0;
            auto& F=Side[Victim];
            if (bGuard && Facing>=GuardFront && !F.IsTired())
            {
                Damage*=1-GuardStops;
                F.Air=std::max(0.,F.Air-GuardBreath);
                F.Spent=Now;
            }
            Damage=std::min(Damage,F.HP);
            F.HP-=Damage;
            if (F.HP<=0) Finish(1-Victim,EEnd::Down);
            return Damage;
        }

        // Nobody wins a round that ends level: it is fought again.
        void Finish(int Who,EEnd Why)
        {
            End=Why;
            Winner=Who;
            if (Who>=0) ++Side[Who].Wins;
            Draws=Who<0 ? Draws+1 : 0;
            const bool bDone=Draws>=3 || (Who>=0 && Side[Who].Wins>=RoundsToWin);
            Phase=bDone ? EPhase::Over : EPhase::Break;
            Left=bDone ? OverSeconds : BreakSeconds;
        }

        // Someone went away or took a weapon: the other one wins the fight at once.
        void Forfeit(int Who)
        {
            if (!Busy() || Phase==EPhase::Over) return;
            Side[1-Who].Wins=RoundsToWin;
            Winner=1-Who;
            End=EEnd::Left;
            Phase=EPhase::Over;
            Left=OverSeconds;
        }

        void Missing(bool A,bool B)
        {
            if (!Busy() || Phase==EPhase::Over || (!A && !B)) return;
            if (A && B) { Winner=-1; End=EEnd::Left; Phase=EPhase::Over; Left=OverSeconds; }
            else Forfeit(A ? 0 : 1);
        }

        // Both ready: two people with free hands inside the ring. Distances are from the centre of the ring.
        void Step(double Dt,double Now,bool bBothReady,const double (&Away)[2],const bool (&Guard)[2])
        {
            switch (Phase)
            {
            case EPhase::Open:
                if (bBothReady) { Phase=EPhase::Gather; Left=GatherSeconds; }
                return;
            case EPhase::Gather:
                if (!bBothReady) { Clear(); return; }
                if ((Left-=Dt)<=0) NewRound();
                return;
            case EPhase::Count:
                if ((Left-=Dt)<=0) { Phase=EPhase::Fight; Left=RoundSeconds; }
                return;
            case EPhase::Break:
                if ((Left-=Dt)<=0) NewRound();
                return;
            case EPhase::Over:
                if ((Left-=Dt)<=0) Clear();
                return;
            case EPhase::Fight: break;
            }
            for (int I=0;I<2;++I)
            {
                auto& F=Side[I];
                if (Now-F.Spent>=RestDelay) F.Air=std::min(Breath,F.Air+Dt*(Guard[I] ? GuardRestRate : RestRate));
                F.Outside=Away[I]>Ring ? F.Outside+Dt : 0;
            }
            const bool A=Side[0].Outside>=OutSeconds,B=Side[1].Outside>=OutSeconds;
            if (A || B) { Finish(A && B ? -1 : A ? 1 : 0,EEnd::Left); return; }
            if ((Left-=Dt)>0) return;
            const double Gap=Side[0].HP-Side[1].HP;
            Finish(Gap>0 ? 0 : Gap<0 ? 1 : -1,EEnd::Time);
        }
    };
}
