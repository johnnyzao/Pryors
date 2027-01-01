#pragma once

#include "CoreMinimal.h"
#include "PryorsFieldGrid.h"
#include "PryorsNotes.h"
#include "PryorsTradeRules.h"

#include "PryorsRoles.h"

namespace PryorsCity
{
    constexpr int32 AdvanceDuty(double DeltaSeconds,bool Active,double& Idle,double& Fraction,int32& DutySeconds)
    {
        using namespace PryorsRoles;
        if (DeltaSeconds<=0) return 0;
        if (Active) Idle=0;
        else
        {
            if (Idle>=IdleSeconds) return 0;
            if (DeltaSeconds>IdleSeconds-Idle) DeltaSeconds=IdleSeconds-Idle;
            Idle+=DeltaSeconds;
        }
        Fraction+=DeltaSeconds;
        const int32 Whole=int32(Fraction);
        Fraction-=Whole;
        DutySeconds+=Whole;
        const int32 Periods=DutySeconds/SalarySeconds;
        DutySeconds%=SalarySeconds;
        return Periods*SalaryPay;
    }

    enum EProfile : uint8 { Thief, Police, Civil };
    inline const TCHAR* Name(uint8 Job)
    {
        return Job==Police ? TEXT("Police") : Job==Civil ? TEXT("Civilian") : TEXT("Thief");
    }
    inline const FVector Card(-1200,410,295);
    inline const FVector Vault(1000,0,265);
    inline const FVector Dispatch(-900,-430,295);
    inline const FVector Depot(15100,-600,95);
    inline constexpr double Reach=230;

    // Locations are the front edges of real counters, not pickup spawn points.
    inline const FVector Market(-8950,-11500,105);
    inline const FVector Raids[]={{-2730,-5300,110},{4670,4300,110}};
    inline const FVector Exchange(15300,420,95);
    inline bool AtCounter(const FVector& Here,const FVector& Point)
    {
        return Here.X<Point.X+18 && FVector::DistSquared(Here,Point)<=Reach*Reach;
    }

    // Security devices of the house (PryorsHomeSecurity.h): how many of each were bought, the places where they are
    // installed as bits, and the hiding place of the central unit.
    struct FSecurity
    {
        static constexpr int32 Kinds=8;
        uint8 Owned[Kinds]={}, Places[Kinds]={}, Unit=0;
        // Hour, since 1970, of the next weekly update. Late keeps the hour of the one that was not paid.
        int32 Due=0;
        bool bLate=false;
    };

    // Box beside the gate (PryorsGateBox.h).
    // Places is the space of each object when the owner arranged them.
    struct FGateBox { int32 Firewalls=0; bool bAlarm=false; FString Places; };

    struct FBase : PryorsTrade::Kit
    {
        FString LocalRevision;
        // Permanent access to the two counter kits, in order. Plates are always available.
        uint8 MeiAccess=0;
        // Per model: never acquired, acquired, Enhanced, Masterwork.
        uint8 WeaponResearch[13]={};
        int32 MythicPurchaseDay[2]={};
        int32 TableCash=0;
        int32 MissionPicks=0;
        int32 Hauls=0, Arrests=0, Deliveries=0;
        // Practice only. Credits are the notes kept at home, or in the basement of the menu without a house.
        // House: 0 nothing bought, 1 to 3 the phase, 4 the owner of the street, 5 the fourth upgrade. Safe and Pouch are notes too.
        int32 House=0, Safe=0, Pouch=0;
        // Outside a city visit this is the durable copy of the physical stacks.
        int32 PackNotes=0;
        int32 LegacyRemainder=INDEX_NONE;
        inline static uint64 NotesRevision=0;
        // Even at the vault limit, the largest pack and pouch fit in int32.
        static_assert(int64(PryorsTrade::Limit)+PryorsTrade::MostPackCells*PryorsFieldGrid::CashStack+100000<MAX_int32);
        int32 AvailableNotes() const { return PryorsNotes::Total(PackNotes,Pouch,Credits); }
        bool PayNotes(int32 Price) { return PryorsNotes::Pay(Price,PackNotes,Pouch,Credits); }
        // One-based private lease. Zero preserves existing purchases and the old save format.
        int32 RentalPlot=0;
        bool bBrickOwner=false;
        // What the chips of the betting tables in the yard are worth.
        int32 Chips=0;
        static constexpr int32 Basement=150000, SafeMost=200000, PouchMost=50000, OldPouchMost=100000;
        int32 HouseChoice() const { return House==4 && bBrickOwner ? 5 : House-1; }
        int32 HouseTier() const { return House==5 ? 2 : House-1; }
        int32 HomeLimit() const { return House ? PryorsTrade::Limit : Basement; }
        // Objects at home (PryorsHomeStore.h): two halves of the storage and the backpack for the next visit: 30 spaces each half, 18 to 54 the backpack.
        static constexpr int32 RoomCount=3, Backpack=2;
        TArray<FPryorsFieldItem> Rooms[RoomCount];
        FSecurity Security;
        // Guards of the house (PryorsHomeGuards.h): hour, since 1970, when each post is paid again. 0 is an empty post.
        static constexpr int32 GuardsMost=3;
        int32 GuardsDue[GuardsMost]={};
        FGateBox Box;
        // Outer doors left open, one bit for each (PryorsHomeDoors.h).
        uint32 Doors=0;
        // Longest text of a profile. The file holds two of them while a payment is pending.
        static constexpr int32 TextMost=2400, FileMost=6144;
        bool Load();
        bool Decode(const FString& Data);
        FString Encode() const;
        bool Save() const;
    };
}
