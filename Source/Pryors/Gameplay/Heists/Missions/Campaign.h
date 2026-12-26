#pragma once
#include "MissionRules.h"

namespace BayHeists::Campaign
{
    using namespace Missions;
    // A fresh run owns a fresh list. A contract needs at most three victims.
    template<class ListType,class KeyType>
    bool Register(ListType& Seen,const KeyType& Key)
    {
        for (const auto& Entry:Seen) if (Entry==Key) return false;
        Seen.Add(Key);
        return true;
    }

    enum Contact { Ksum, Vera, Rui };
    constexpr int Patron(int Id)
    {
        return Allowed(1,Id) ? Vera : Allowed(2,Id) ? Rui : Ksum;
    }
    struct Record
    {
        int Done=0, Route=0, Standing[3]={};
        bool Has(int Id) const { return Id>0 && Id<=25 && (Done & (1<<Id)); }
        int Chapter() const
        {
            if (!Has(FirstNight)) return 0;
            if (!Has(PharmacyRun)) return 1;
            if (!Has(Patrol)) return 2;
            if (!Route) return 3;
            return Has(24) ? 5 : 4;
        }
        bool FastCalls() const { return Chapter()>=2; }
        bool Wholesale() const { return Chapter()==5; }
        void Add(int Who,int Delta)
        {
            const int Value=Standing[Who]+Delta;
            Standing[Who]=Value>10 ? 10 : Value< -5 ? -5 : Value;
        }
        void Resolve(int Id,bool Success)
        {
            if (Id<1 || Id>23) return;
            const int Who=Patron(Id);
            if (!Success) { Add(Who,-1); return; }
            if (Chapter()==3 && (Id==InsideJob || Id==RecoveredGoods))
            {
                Route=Id==InsideJob ? 1 : 2;
                Add(Who,2);
                Add(Who==Ksum ? Vera : Ksum,-3);
            }
            // The final operation must follow the choice, even on a veteran profile.
            if (Chapter()==4 && Id==(Route==1 ? LostEvidence : GoodWitness)) Done|=1<<24;
            if (!Has(Id))
            {
                Add(Who,2);
                if (Who!=Rui) Add(Rui,1);
            }
            else if (Standing[Who]<2) Add(Who,1);
            Done|=1<<Id;
        }
        int Price(int Kind,int Normal) const
        {
            if (Kind==107) return Standing[Ksum]>=2 && Route!=2 ? 3200 : 0;
            if (Kind==108) return Standing[Vera]>=2 && Route!=1 ? 3600 : 0;
            if (Normal<=0) return 0;
            const int Discount=(Standing[Rui]>=2 ? 10 : 0)+(Wholesale() ? 5 : 0);
            return Normal*(100-Discount)/100;
        }
    };
}
