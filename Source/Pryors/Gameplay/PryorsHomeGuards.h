#pragma once

#include "PryorsCity.h"
#include "PryorsGuardRules.h"

// Guards hired at the computer of the house. Practice only for now.
// Prices and posts approved by the player on 2026-12-24: 6 000 to hire, 6 000 a week, unpaid guards leave.
namespace PryorsHomeGuards
{
    using PryorsCity::FBase;
    inline constexpr int32 Hire=6000, Week=6000, WeekHours=168, Most=FBase::GuardsMost;
    static_assert(Most==PryorsGuardRules::Most);

    inline int32 Clock() { return int32(FDateTime::UtcNow().ToUnixTimestamp()/3600); }
    inline int32 Posts(const FBase& Base) { return Base.House ? PryorsGuardRules::Posts(Base.HouseTier()) : 0; }
    inline int32 Count(const FBase& Base) { int32 Total=0; for (const int32 Due : Base.GuardsDue) Total+=Due>0; return Total; }
    // Posts taken, as bits.
    inline uint32 Mask(const FBase& Base) { uint32 Bits=0; for (int32 I=0;I<Most;++I) if (Base.GuardsDue[I]) Bits|=1u<<I; return Bits; }
    // Hour of the next payment, or 0.
    inline int32 Next(const FBase& Base)
    {
        int32 Best=0;
        for (const int32 Due : Base.GuardsDue) if (Due && (!Best || Due<Best)) Best=Due;
        return Best;
    }
    inline bool Valid(const FBase& Base)
    {
        for (int32 I=0;I<Most;++I) if (Base.GuardsDue[I]<0 || (Base.GuardsDue[I] && I>=Posts(Base))) return false;
        return true;
    }

    enum class EStop : uint8 { None, NoHouse, Full, Money };
    inline EStop Stops(const FBase& Base)
    {
        return !Base.House ? EStop::NoHouse : Count(Base)>=Posts(Base) ? EStop::Full : Base.AvailableNotes()<Hire ? EStop::Money : EStop::None;
    }
    // The first free post. The first week is due seven days later.
    inline bool Take(FBase& Base,int32 Now)
    {
        if (Stops(Base)!=EStop::None) return false;
        for (int32& Due : Base.GuardsDue) if (!Due) { Due=Now+WeekHours; break; }
        Base.PayNotes(Hire);
        return true;
    }
    // The last post first, so the gate is the last one without a guard. Nothing is given back.
    inline bool LetGo(FBase& Base)
    {
        for (int32 I=Most-1;I>=0;--I) if (Base.GuardsDue[I]) { Base.GuardsDue[I]=0; return true; }
        return false;
    }

    struct FPay { int32 Paid=0,Left=0; };
    // Every week that has passed, in order, from the money at home. Whoever cannot be paid leaves.
    inline FPay Settle(FBase& Base,int32 Now)
    {
        FPay Result;
        for (;;)
        {
            int32* First=nullptr;
            for (int32& Due : Base.GuardsDue) if (Due && Due<=Now && (!First || Due<*First)) First=&Due;
            if (!First) return Result;
            if (Base.AvailableNotes()>=Week) { Base.PayNotes(Week); Result.Paid+=Week; *First+=WeekHours; }
            else { *First=0; ++Result.Left; }
        }
    }

    // Hours of the next payments, one for each post.
    inline FString Write(const FBase& Base) { return FString::Printf(TEXT("%d.%d.%d"),Base.GuardsDue[0],Base.GuardsDue[1],Base.GuardsDue[2]); }
    inline bool Read(const FString& Text,FBase& Base)
    {
        TArray<FString> Parts;
        Text.ParseIntoArray(Parts,TEXT("."),false);
        if (Parts.Num()!=Most) return false;
        for (int32 I=0;I<Most;++I)
        {
            if (Parts[I].IsEmpty() || Parts[I].Len()>7) return false;
            for (const TCHAR C : Parts[I]) if (C<'0' || C>'9') return false;
            Base.GuardsDue[I]=FCString::Atoi(*Parts[I]);
        }
        return Count(Base)>0 && Valid(Base);
    }
}
