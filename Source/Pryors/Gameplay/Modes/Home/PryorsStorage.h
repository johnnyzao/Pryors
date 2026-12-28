#pragma once

#include "PryorsProfile.h"
#include "PryorsTradeRules.h"

namespace PryorsStorage
{
    inline constexpr int32 StashCells=60;
    static_assert(PryorsFieldGrid::Capacity*2==StashCells);

    // Spaces of the backpack among the equipment of a profile.
    inline int32 PackCells(const FPryorsProfile& Profile)
    {
        int32 Cells=PryorsTrade::PackCells(0);
        for (const auto& Item : Profile.Equipment) Cells=FMath::Max(Cells,PryorsTrade::PackCells(Item.Kind));
        return Cells;
    }

    // Both shelves use the field grid's placement rules. Cell numbers on shelf two
    // are offset by Capacity in the saved profile, never in the placement test.
    inline bool Put(TArray<FPryorsFieldItem>& Items,FPryorsFieldItem Item,bool bStash,int32 Pack)
    {
        using namespace PryorsFieldGrid;
        const int32 Limit=StackLimit(Item.Kind);
        if (Item.Id<=0 || !Valid(Item.Kind) || Item.Count<1 || Item.Count>Limit) return false;
        auto Next=Items;
        for (auto& Existing : Next)
        {
            if (Existing.Id==Item.Id) return false;
            if (Existing.Kind!=Item.Kind || Existing.bPersonal!=Item.bPersonal || Existing.Count>=Limit) continue;
            const int32 Add=FMath::Min(Item.Count,Limit-Existing.Count);
            Existing.Count+=Add;
            Item.Count-=Add;
        }
        if (Item.Count)
        {
            int32 Slot=INDEX_NONE;
            const int32 Page=bStash ? Capacity : PackLimit;
            for (int32 Offset=0;Offset<(bStash ? StashCells : PackLimit);Offset+=Page)
            {
                TArray<FPryorsFieldItem> Shelf;
                for (auto Stored : Next)
                {
                    if (Stored.Cell<Offset || Stored.Cell>=Offset+Page) continue;
                    Stored.Cell=uint8(Stored.Cell-Offset);
                    Shelf.Add(Stored);
                }
                const int32 Local=FirstFit(Shelf,Item,0,bStash ? Capacity : Pack);
                if (Local!=INDEX_NONE) { Slot=Offset+Local; break; }
            }
            if (Slot==INDEX_NONE) return false;
            Item.Cell=uint8(Slot);
            Next.Add(Item);
        }
        Items=MoveTemp(Next);
        return true;
    }

    inline bool Transfer(FPryorsProfile& Profile,int32 Id,bool bToStash)
    {
        if (!Profile.bHouse || Profile.bInBay || Id<=0) return false;
        auto& From=bToStash ? Profile.Pack : Profile.Stash;
        auto& To=bToStash ? Profile.Stash : Profile.Pack;
        for (int32 I=0;I<From.Num();++I)
        {
            if (From[I].Id!=Id) continue;
            if (!Put(To,From[I],bToStash,PackCells(Profile))) return false;
            From.RemoveAt(I);
            if (bToStash) for (int32& Key : Profile.Shortcuts) if (Key==Id) Key=0;
            return true;
        }
        return false;
    }
}
