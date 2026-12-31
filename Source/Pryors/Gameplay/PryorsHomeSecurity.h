#pragma once

#include "PryorsCity.h"

// Security devices of the house: what was bought, where it is and how many fit. Practice only for now.
// Places are bits in the order of Places. A device that was bought can be taken out and put elsewhere for nothing.
namespace PryorsHomeSecurity
{
    using PryorsCity::FBase;
    using FDevices=PryorsCity::FSecurity;
    enum EDevice : uint8 { Keypad, Sensor, Camera, Remote, Rolling, Split, Decoy, Battery, Count };
    static_assert(Count==FDevices::Kinds);
    // Rolling, the changing code, left the shop on 2026-12-25. Its place stays so that saved homes read as before.
    inline bool Sold(int32 Kind) { return Kind!=Rolling; }
    // Most: units of each. Places: spots to choose from.
    struct FRule { int32 Price,Most,Places; bool bFree; };
    inline constexpr FRule Rules[Count]={{5000,1,1,false},{5000,3,4,false},{10000,3,3,false},{10000,1,1,false},
        {10000,1,1,true},{20000,1,1,false},{20000,1,3,false},{15000,1,1,false}};

    inline int32 Slots(int32 House) { constexpr int32 Most[]={0,3,5,7,7}; return Most[FMath::Clamp(House,0,4)]; }
    // Hiding places of the central unit, which comes with the house.
    inline int32 UnitSpots(int32 House) { constexpr int32 Most[]={0,4,5,6,6}; return Most[FMath::Clamp(House,0,4)]; }
    inline bool At(const FDevices& D,int32 Kind,int32 Place) { return (D.Places[Kind]>>Place&1)!=0; }
    inline int32 Installed(const FDevices& D,int32 Kind)
    {
        int32 Total=0;
        for (int32 I=0;I<Rules[Kind].Places;++I) Total+=At(D,Kind,I);
        return Total;
    }
    inline int32 Used(const FDevices& D)
    {
        int32 Total=0;
        for (int32 K=0;K<Count;++K) if (!Rules[K].bFree) Total+=Installed(D,K);
        return Total;
    }
    inline bool Bought(const FDevices& D)
    {
        for (int32 K=0;K<Count;++K) if (D.Owned[K]) return true;
        return false;
    }
    inline bool Any(const FDevices& D) { return Bought(D) || D.Unit!=0; }
    inline bool Spare(const FDevices& D,int32 Kind) { return D.Owned[Kind]>Installed(D,Kind); }

    inline bool Valid(const FBase& Base)
    {
        const auto& D=Base.Security;
        for (int32 K=0;K<Count;++K)
            if (D.Owned[K]>Rules[K].Most || D.Places[K]>=(1<<Rules[K].Places) || Installed(D,K)>D.Owned[K]) return false;
        if (At(D,Rolling,0) && !At(D,Remote,0)) return false;
        if (D.Due<0 || (D.Due && !Bought(D)) || (D.bLate && !D.Due)) return false;
        return !Any(D) || (Base.House>0 && Used(D)<=Slots(Base.House) && D.Unit<UnitSpots(Base.House));
    }

    enum class EStop : uint8 { None, NoHouse, Here, Full, NoMore, Money };
    // Why a device cannot go there. The page shows it and the action obeys it.
    inline EStop Stops(const FBase& Base,int32 Kind,int32 Place)
    {
        const auto& D=Base.Security;
        if (Kind<0 || Kind>=Count || Place<0 || Place>=Rules[Kind].Places || !Sold(Kind) || !Base.House) return EStop::NoHouse;
        if (At(D,Kind,Place)) return EStop::Here;
        if (Installed(D,Kind)>=Rules[Kind].Most) return EStop::NoMore;
        if (!Rules[Kind].bFree && Used(D)>=Slots(Base.House)) return EStop::Full;
        return Spare(D,Kind) || Base.AvailableNotes()>=Rules[Kind].Price ? EStop::None : EStop::Money;
    }

    // Puts one that is out, or buys one. All of it or nothing.
    inline bool Install(FBase& Base,int32 Kind,int32 Place)
    {
        if (Stops(Base,Kind,Place)!=EStop::None) return false;
        if (!Spare(Base.Security,Kind))
        {
            Base.PayNotes(Rules[Kind].Price);
            ++Base.Security.Owned[Kind];
        }
        Base.Security.Places[Kind]|=1<<Place;
        return true;
    }

    inline bool TakeOut(FBase& Base,int32 Kind,int32 Place)
    {
        if (Kind<0 || Kind>=Count || Place<0 || Place>=Rules[Kind].Places || !At(Base.Security,Kind,Place)) return false;
        Base.Security.Places[Kind]&=~(1<<Place);
        return true;
    }

    inline bool Hide(FBase& Base,int32 Spot)
    {
        if (Spot<0 || Spot>=UnitSpots(Base.House) || Spot==Base.Security.Unit) return false;
        Base.Security.Unit=uint8(Spot);
        return true;
    }

    // Whoever still had the changing code gets its price back.
    inline void Refund(FBase& Base)
    {
        auto& D=Base.Security;
        if (!D.Owned[Rolling]) return;
        D.Owned[Rolling]=D.Places[Rolling]=0;
        Base.Credits=FMath::Min(PryorsTrade::Limit,Base.Credits+Rules[Rolling].Price);
        if (!Bought(D)) { D.Due=0; D.bLate=false; }
    }

    // Weekly updates, approved by the player on 2026-12-24: 4% of the value of what is installed. A late house still works.
    // From the second week on, a terminal reads its devices from outside. The hack itself is the same for every house.
    inline constexpr int32 UpdateHours=168, UpdateShare=4;
    inline int32 Fee(const FDevices& D)
    {
        int32 Total=0;
        for (int32 K=0;K<Count;++K) Total+=Installed(D,K)*Rules[K].Price;
        return Total*UpdateShare/100;
    }
    // 0 up to date, 1 one week late, 2 two weeks late or more.
    inline int32 Behind(const FDevices& D,int32 Now) { return !D.bLate ? 0 : Now-D.Due>=UpdateHours ? 2 : 1; }
    // Something changes if it is settled now.
    inline bool Pending(const FBase& Base,int32 Now)
    {
        const auto& D=Base.Security;
        if (!Bought(D)) return false;
        return !D.Due || (D.bLate ? Fee(D)>0 && Base.AvailableNotes()>=Fee(D) : D.Due<=Now);
    }
    struct FBill { int32 Paid=0; bool bMissed=false,bCaught=false; };
    // Paid from the money at home. Late weeks are never a debt: one payment brings everything up to date.
    inline FBill Settle(FBase& Base,int32 Now)
    {
        FBill Bill;
        auto& D=Base.Security;
        if (!Pending(Base,Now)) return Bill;
        const int32 Price=Fee(D);
        if (!D.Due) { D.Due=Now+UpdateHours; return Bill; }
        if (D.bLate)
        {
            Base.PayNotes(Price);
            D.Due=Now+UpdateHours;
            D.bLate=false;
            Bill.Paid=Price;
            Bill.bCaught=true;
            return Bill;
        }
        while (D.Due<=Now)
        {
            if (Base.AvailableNotes()<Price) { D.bLate=Bill.bMissed=true; break; }
            Base.PayNotes(Price);
            Bill.Paid+=Price;
            D.Due+=UpdateHours;
        }
        return Bill;
    }

    // Two digits for each device, owned and places, and one for the central unit. Then the hour of the update and whether it is late.
    inline FString Write(const FDevices& D)
    {
        FString Text;
        for (int32 K=0;K<Count;++K) Text+=FString::Printf(TEXT("%X%X"),D.Owned[K],D.Places[K]);
        Text+=FString::Printf(TEXT("%X"),D.Unit);
        return D.Due ? Text+FString::Printf(TEXT(".%d.%d"),D.Due,int32(D.bLate)) : Text;
    }
    inline bool Read(const FString& Text,FBase& Base)
    {
        constexpr int32 Long=2*Count+1;
        if (Text.Len()<Long) return false;
        if (Text.Len()>Long)
        {
            TArray<FString> Parts;
            Text.Mid(Long).ParseIntoArray(Parts,TEXT("."),false);
            if (Parts.Num()!=3 || !Parts[0].IsEmpty() || Parts[1].IsEmpty() || Parts[1].Len()>7 || (Parts[2]!=TEXT("0") && Parts[2]!=TEXT("1"))) return false;
            for (const TCHAR C : Parts[1]) if (C<'0' || C>'9') return false;
            Base.Security.Due=FCString::Atoi(*Parts[1]);
            Base.Security.bLate=Parts[2]==TEXT("1");
            if (!Base.Security.Due) return false;
        }
        const auto Digit=[&](int32 I) { const TCHAR C=Text[I]; return C>='0' && C<='9' ? C-'0' : C>='A' && C<='F' ? C-'A'+10 : 255; };
        for (int32 K=0;K<Count;++K)
        {
            Base.Security.Owned[K]=uint8(Digit(2*K));
            Base.Security.Places[K]=uint8(Digit(2*K+1));
        }
        Base.Security.Unit=uint8(Digit(2*Count));
        if (!Any(Base.Security) || !Valid(Base)) return false;
        Refund(Base);
        return true;
    }
}
