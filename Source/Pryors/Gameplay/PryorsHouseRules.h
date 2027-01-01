#pragma once

#include "PryorsCity.h"

// What a player can do with money at home. Practice only until the street is shared by the server.
namespace PryorsHouseRules
{
    // The plot comes with the first house. Without the guild that owns the street, the plot has the price of a tenant.
    // Phases three and four share the current price. Save value 4 remains the street owner.
    inline constexpr int32 Phases=4, Cost[Phases]={120000,180000,450000,450000};
    // A private street has no shared owner or guild. Show the regular rate without billing future weeks.
    inline constexpr int32 WeeklyRent=5000;
    inline constexpr int32 StreetPlot=8, StreetCost=900000;
    inline bool BuyStreet(PryorsCity::FBase& Base,bool Brick)
    {
        if (Base.House || Base.RentalPlot || !Base.PayNotes(StreetCost)) return false;
        Base.House=4;
        Base.bBrickOwner=Brick;
        return true;
    }
    inline constexpr int32 RentalPlots[]={1,2,3,4,5,6,7};
    inline bool CanRent(int32 Plot)
    {
        for (int32 Number : RentalPlots) if (Plot==Number) return true;
        return false;
    }
    // Notes move one stack at a time. A smaller stack moves whole.
    inline constexpr int32 Step=50000;
    enum class EMove : uint8 { Buy, SafeIn, SafeOut, PouchIn, PouchOut };

    inline int32 Movable(const PryorsCity::FBase& Base,EMove Move,int32 Most=Step)
    {
        using FBase=PryorsCity::FBase;
        const int32 Room=FMath::Max(0,Base.HomeLimit()-Base.Credits);
        switch (Move)
        {
        case EMove::SafeIn: return Base.House ? FMath::Min3(Most,Base.Credits,FBase::SafeMost-Base.Safe) : 0;
        case EMove::SafeOut: return FMath::Min3(Most,Base.Safe,Room);
        case EMove::PouchIn: return FMath::Min3(Most,Base.Credits,FBase::PouchMost-Base.Pouch);
        case EMove::PouchOut: return FMath::Min3(Most,Base.Pouch,Room);
        default: return 0;
        }
    }

    // All of it or nothing. Phase counts from zero and phases are bought in order.
    inline bool Apply(PryorsCity::FBase& Base,EMove Move,int32 Phase=0,int32 Most=Step)
    {
        if (Move==EMove::Buy)
        {
            if (Phase<0 || Phase>=Phases || Base.House!=Phase || Base.AvailableNotes()<Cost[Phase]) return false;
            Base.PayNotes(Cost[Phase]);
            Base.House=Phase==3 ? 5 : Phase+1;
            // The works change the walls and leave every door shut.
            Base.Doors=0;
            return true;
        }
        const int32 Amount=Movable(Base,Move,Most);
        if (Amount<=0) return false;
        const bool bIn=Move==EMove::SafeIn || Move==EMove::PouchIn;
        (Move==EMove::SafeIn || Move==EMove::SafeOut ? Base.Safe : Base.Pouch)+=bIn ? Amount : -Amount;
        Base.Credits+=bIn ? -Amount : Amount;
        return true;
    }

    inline bool Rent(PryorsCity::FBase& Base,int32 Plot)
    {
        if (!CanRent(Plot) || Base.RentalPlot || !Apply(Base,EMove::Buy,0)) return false;
        Base.RentalPlot=Plot;
        return true;
    }
}
