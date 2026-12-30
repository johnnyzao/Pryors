#pragma once

#include "CoreMinimal.h"

// Persistent inventory IDs. The source site applies only to first placement.
// Once picked up these are ordinary, transferable, single-unit valuables.
namespace PryorsPortoFinds
{
    enum EKind : uint8
    {
        Cup1987=169, StationWatch=170, MarketLedger=171, FirstEdition=172,
        Reserve=173, MasterRecording=174, Accreditation=175, RailTicket=176,
        CoffeeTin=177, BinderStamp=178, QuayVintage=179, StudioHeadphones=180,
        Cup2004=187
    };

    struct FItem
    {
        uint8 Kind, Site;
        const TCHAR* Name;
        uint8 Rarity, Width, Height;
        int32 Value;
        // A non-zero value leads the site's single draw. The two cups share one draw.
        int32 PerTenThousand;
    };

    inline constexpr FItem Items[]={
        {Cup1987,23,TEXT("Porto European Cup 1987"),5,2,1,7500,100},
        {StationWatch,5,TEXT("Stationmaster's Watch"),4,1,1,3200,400},
        {MarketLedger,10,TEXT("Bolhão Merchant's Ledger"),3,2,1,1050,800},
        {FirstEdition,11,TEXT("Signed First Edition"),4,2,1,4200,300},
        {Reserve,18,TEXT("Beira-Rio Reserve"),3,1,2,1250,700},
        {MasterRecording,22,TEXT("Concert Master Recording"),4,1,1,3800,300},
        {Accreditation,23,TEXT("Matchday Accreditation"),1,1,1,180,0},
        {RailTicket,5,TEXT("Stamped Rail Ticket"),1,1,1,110,0},
        {CoffeeTin,10,TEXT("Market Coffee Tin"),1,1,1,130,0},
        {BinderStamp,11,TEXT("Bookbinder's Stamp"),1,1,1,210,0},
        {QuayVintage,18,TEXT("Quayside Vintage"),1,1,2,165,0},
        {StudioHeadphones,22,TEXT("Studio Headphones"),1,1,1,260,0},
        {Cup2004,23,TEXT("Porto European Cup 2004"),5,2,1,7500,0}
    };

    inline constexpr const FItem* Find(int32 Kind)
    {
        if (Kind==Cup2004) return &Items[UE_ARRAY_COUNT(Items)-1];
        return Kind>=Cup1987 && Kind<=StudioHeadphones ? &Items[Kind-Cup1987] : nullptr;
    }

    inline constexpr bool AvailableAt(int32 Kind,int32 Site)
    {
        const auto* Item=Find(Kind);
        return !Item || Item->Site==Site;
    }

    inline constexpr uint8 Draw(int32 Site,int32 Roll)
    {
        for (const FItem& Item:Items)
            if (Item.Site==Site && Roll>=0 && Roll<Item.PerTenThousand) return Item.Kind;
        return 0;
    }

    inline const TCHAR* Location(int32 Site)
    {
        switch (Site)
        {
        case 5: return TEXT("São Bento");
        case 10: return TEXT("Bolhão");
        case 11: return TEXT("Livraria Lello");
        case 18: return TEXT("Beira-Rio");
        case 22: return TEXT("Casa da Música");
        case 23: return TEXT("Estádio do Dragão");
        default: return TEXT("");
        }
    }

    static_assert(UE_ARRAY_COUNT(Items)==StudioHeadphones-Cup1987+2);
    static_assert(Draw(23,99)==Cup1987 && Draw(23,100)==0 && !AvailableAt(Cup1987,10));
    static_assert(Find(Cup2004)->Kind==Cup2004 && !AvailableAt(Cup2004,22));
}

// Carried credentials use ordinary field cells. They have no sale value and
// cannot be granted by the catalogue or by the generic heist shop.
namespace PryorsPortoKeys
{
    struct FKey
    {
        uint8 Kind, Site;
        const TCHAR* Name;
        const TCHAR* LockedTitle;
        const TCHAR* Missing;
    };

    inline constexpr FKey Items[]={
        {181,5,TEXT("Stationmaster's Locker Key"),TEXT("Locked stationmaster's locker"),TEXT("Stationmaster's locker key required")},
        {182,10,TEXT("Bolhão Gallery Safe Key"),TEXT("Locked Bolhão gallery safe"),TEXT("Bolhão gallery safe key required")},
        {183,11,TEXT("Rare Editions Cabinet Key"),TEXT("Locked rare editions cabinet"),TEXT("Rare editions cabinet key required")},
        {184,18,TEXT("Beira-Rio Cellar Key"),TEXT("Locked Beira-Rio cellar"),TEXT("Beira-Rio cellar key required")},
        {185,22,TEXT("Recording Archive Card"),TEXT("Locked recording archive"),TEXT("Recording archive card required")},
        {186,23,TEXT("Trophy Vault Card"),TEXT("Locked trophy vault"),TEXT("Trophy vault card required")}
    };

    inline constexpr const FKey* Find(int32 Kind)
    {
        return Kind>=181 && Kind<=186 ? &Items[Kind-181] : nullptr;
    }

    inline constexpr const FKey* ForSite(int32 Site)
    {
        for (const FKey& Key:Items)
            if (Key.Site==Site) return &Key;
        return nullptr;
    }

    static_assert(ForSite(23)->Kind==186 && ForSite(5)->Kind==181 && !Find(187));
}
