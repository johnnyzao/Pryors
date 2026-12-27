#pragma once

#include "CoreMinimal.h"
#include "PryorsTownLootRules.h"

class APryorsFieldCache;

namespace PryorsLegendaryJeweller
{
    inline const FVector Centre(18000,-5500,0);
    inline constexpr int CaseCount=22, SafeCount=8, LooseCount=190;
    // The preview of each closed case is driven by the same four entries as the loot grid.
    inline constexpr PryorsTownLoot::FSet Cases[]={
        {{PryorsTownLoot::One(PryorsTownLoot::Ring),PryorsTownLoot::One(PryorsTownLoot::Watch),
          PryorsTownLoot::One(PryorsTownLoot::Diamonds),PryorsTownLoot::One(PryorsTownLoot::Necklace)}},
        {{PryorsTownLoot::One(PryorsTownLoot::Necklace),PryorsTownLoot::One(PryorsTownLoot::Diamonds),
          PryorsTownLoot::One(PryorsTownLoot::Ring),PryorsTownLoot::One(PryorsTownLoot::Watch)}},
        {{PryorsTownLoot::One(PryorsTownLoot::Diamonds),PryorsTownLoot::One(PryorsTownLoot::Ring),
          PryorsTownLoot::One(PryorsTownLoot::Necklace),PryorsTownLoot::One(PryorsTownLoot::Watch)}},
        {{PryorsTownLoot::One(PryorsTownLoot::Watch),PryorsTownLoot::One(PryorsTownLoot::Necklace),
          PryorsTownLoot::One(PryorsTownLoot::Ring),PryorsTownLoot::One(PryorsTownLoot::Diamonds)}}
    };
    inline constexpr PryorsTownLoot::FSet Reserve={{
        PryorsTownLoot::One(PryorsTownLoot::GoldBar),PryorsTownLoot::One(PryorsTownLoot::Diamonds),
        PryorsTownLoot::Some(PryorsTownLoot::Cash,2200,3200),PryorsTownLoot::One(PryorsTownLoot::Coins)
    }};
    inline constexpr PryorsTownLoot::FSet Deposit={{
        PryorsTownLoot::One(PryorsTownLoot::Ring),PryorsTownLoot::One(PryorsTownLoot::Diamonds),
        PryorsTownLoot::Some(PryorsTownLoot::Cash,900,1750)
    }};

    inline bool OnPlot(const FVector& At)
    {
        return FMath::Abs(At.X-Centre.X)<1800. && FMath::Abs(At.Y-Centre.Y)<1250.;
    }

    inline const PryorsTownLoot::FSet* Stock(int Model,const FVector& At)
    {
        if (Model==8) return &Reserve;
        if (Model==7) return &Deposit;
        const FVector Local=At-Centre;
        const int Band=Local.Y>0 ? 0 : (Local.Y < -535 ? 2 : 1);
        const int Column=FMath::RoundToInt(FMath::Abs(Local.X)/145.);
        return &Cases[(Band+Column+(Local.X>0 ? 1 : 0))%4];
    }
    void DressCounter(APryorsFieldCache& Counter);
}
