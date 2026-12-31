#pragma once

#include "PryorsHomeStore.h"
#include "PryorsWeaponPrices.h"
#include "PryorsFpsRules.h"

namespace PryorsEvolution
{
    using PryorsCity::FBase;
    inline int32 Known(const FBase& Base,int32 Design)
    {
        if (!ValidModel(Design)) return 0;
        if (Base.WeaponResearch[Design]) return Base.WeaponResearch[Design];
        for (const auto& Room : Base.Rooms)
            for (const auto& Item : Room)
                if (Item.Kind==PryorsFieldGrid::WeaponBase+Design) return 1;
        return 0;
    }
    inline bool Research(FBase& Base,int32 Design,int32 Level)
    {
        const int32 Cost=ResearchCost(Design,Level);
        if (!Cost || Known(Base,Design)!=Level || Base.AvailableNotes()<Cost) return false;
        Base.PayNotes(Cost);
        Base.WeaponResearch[Design]=uint8(Level+1);
        return true;
    }
    inline int32 Today() { return int32(FDateTime::UtcNow().ToUnixTimestamp()/86400); }
    inline bool InStock(const FBase& Base,int32 Design)
    {
        return ValidModel(Design) && (Design<11 || Base.MythicPurchaseDay[Design-11]<Today());
    }
    inline bool Buy(FBase& Base,int32 Design,int32 Level)
    {
        const int32 Cost=Price(Design,Level);
        if (!Cost || Base.AvailableNotes()<Cost || (Level && Known(Base,Design)<=Level) || !InStock(Base,Design)) return false;
        FPryorsFieldItem Item;
        Item.Kind=uint8(PryorsFieldGrid::WeaponBase+Design);
        Item.Rarity=PryorsFieldGrid::LowestRarity(Design);
        Item.Level=uint8(Level);
        if (!PryorsHomeStore::Arrive(Base,Item)) return false;
        Base.PayNotes(Cost);
        if (Design>=11) Base.MythicPurchaseDay[Design-11]=Today();
        return true;
    }
    inline bool Upgrade(FBase& Base,int32 Room,int32 Cell,int32 Level)
    {
        if (Room<0 || Room>=FBase::RoomCount || Level<1 || Level>2) return false;
        for (auto& Item : Base.Rooms[Room])
        {
            if (Item.Cell!=Cell || !PryorsFieldGrid::IsWeapon(Item.Kind)) continue;
            const int32 Design=Item.Kind-PryorsFieldGrid::WeaponBase;
            if (Item.Level>=Level || Known(Base,Design)<=Level) return false;
            const int32 Cost=Price(Design,Level)-Price(Design,Item.Level);
            if (Base.AvailableNotes()<Cost) return false;
            Base.PayNotes(Cost);
            if (Item.Loaded==INDEX_NONE) Item.Loaded=PryorsFps::Magazine(Design,Item.Level);
            Item.Level=uint8(Level);
            return true;
        }
        return false;
    }
}
