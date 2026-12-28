#pragma once

#include "CoreMinimal.h"

namespace PryorsEvolution
{
    struct FTerms { int32 Purchase, Enhanced, Masterwork; };
    // Persisted design order. Research is paid once, per step, independently of the physical copy.
    inline constexpr FTerms Terms[]={
        {4500,6000,14000}, {12000,20000,45000}, {16000,12000,28000}, {50000,40000,90000},
        {18000,16000,34000}, {14000,14000,31000}, {4000,5000,11000}, {28000,32000,68000},
        {16000,24000,56000}, {2500,4000,8000}, {20000,15000,35000}, {85000,65000,135000},
        {125000,80000,170000}
    };
    inline constexpr bool ValidModel(int32 Design) { return Design>=0 && Design<13; }
    inline constexpr int32 ResearchCost(int32 Design,int32 Level)
    {
        if (!ValidModel(Design)) return 0;
        return Level==1 ? Terms[Design].Enhanced : Level==2 ? Terms[Design].Masterwork : 0;
    }
    inline constexpr int32 Price(int32 Design,int32 Level)
    {
        return ValidModel(Design) && Level>=0 && Level<=2 ? Terms[Design].Purchase*(100+15*Level)/100 : 0;
    }
}
