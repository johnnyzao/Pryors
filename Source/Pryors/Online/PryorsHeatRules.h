#pragma once

#include <cstdint>

// Heat: the share the wharf keeps grows with everything sold in the current police file. Example values, for testing.
// The same as HEAT in Services/Guilds/src/progress.js, compared by Tests/progress_rules.py. The service has the last word.
namespace PryorsHeat
{
    struct FStep { int64_t To; int Percent; };
    constexpr FStep Steps[]={{500000,0},{1500000,10},{3000000,20},{INT64_MAX,35}};

    constexpr int StepCount=int(sizeof(Steps)/sizeof(Steps[0]));

    // Place in Steps of the next sale.
    constexpr int StepOf(int64_t Sold)
    {
        int Step=0;
        while (Step+1<StepCount && Sold>=Steps[Step].To) ++Step;
        return Step;
    }
    static_assert(StepOf(499999)==0 && StepOf(500000)==1 && StepOf(3000000)==3);

    // Over a whole file. A sale pays the difference, so splitting it saves nothing.
    constexpr int64_t KeptUpTo(int64_t Sold)
    {
        int64_t Kept=0,From=0;
        for (const FStep& Step : Steps)
        {
            if (Sold<=From) break;
            Kept+=((Sold<Step.To ? Sold : Step.To)-From)*Step.Percent;
            From=Step.To;
        }
        return Kept/100;
    }
    constexpr int64_t Kept(int64_t Sold,int64_t Sale) { return KeptUpTo(Sold+Sale)-KeptUpTo(Sold); }
    static_assert(Kept(400000,200000)==10000 && Kept(3000000,100000)==35000);
}
