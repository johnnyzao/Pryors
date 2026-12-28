#pragma once

#include "PryorsGameMode.h"
#include "PryorsFieldGrid.h"
#include "PryorsRules.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsTestTown.h"
#include "PryorsCedarEstate.h"
#include "PryorsTownLootRules.h"
#include "PryorsDispensary.h"
#include "PryorsLegendaryJeweller.h"
#include "PryorsTradeRules.h"

// Puts the sets of PryorsTownLootRules.h into the furniture of the TestZone town. The heist sites keep their own tables.
namespace PryorsTownLoot
{
    static_assert(Bag1==PryorsTrade::Duffel1 && Vest1==PryorsTrade::Harbor && RepairKit==PryorsTrade::RepairKit &&
        MedicKit==PryorsTrade::MedicKit && Pills==PryorsTrade::Pills && Regenerator==PryorsTrade::Regenerator);
    static_assert(MK4A==PryorsFieldGrid::WeaponBase && DesertHawk==MK4A+WeaponDesigns::StandardCount-1);
    static_assert(Silk==PryorsFieldGrid::Silk && Watch==PryorsFieldGrid::Watch && Cash==PryorsFieldGrid::Cash);
    static_assert(Mist==PryorsFieldGrid::UtilityBase+Caldera::Mist && Shock==PryorsFieldGrid::UtilityBase+Caldera::Shock &&
        Light==PryorsFieldGrid::UtilityBase+Caldera::Light && Gas==PryorsFieldGrid::UtilityBase+Caldera::Gas);
    static_assert(PistolAmmo==PryorsFieldGrid::AmmoBase+PryorsFieldGrid::PistolAmmo &&
        Shells==PryorsFieldGrid::AmmoBase+PryorsFieldGrid::ShotgunShells && Pouch1==PryorsFieldGrid::PouchBase);
    static_assert(Terminal==PryorsFieldGrid::Terminal && Firewall==PryorsFieldGrid::Firewall && GateAlarm==PryorsFieldGrid::GateAlarm);
    static_assert(int(Legendary)==int(PryorsFieldGrid::Legendary));

    // Index is the place of the piece in PryorsTestTown::Pieces. Each call moves that piece on to its next set.
    inline TArray<FPryorsFieldItem> Fill(APryorsGameMode& GM,int32 Index,int32 Model)
    {
        // A new world starts over, so the first walk is always the same.
        static TWeakObjectPtr<UWorld> World;
        static TMap<int32,int32> Visits;
        if (World.Get()!=GM.GetWorld())
        {
            World=GM.GetWorld();
            Visits.Reset();
        }
        const auto Pieces=PryorsTestTown::Pieces();
        int32 Twin=0;
        for (int32 I=0;I<Index;++I) Twin+=Pieces[I].Model==Model && Pieces[I].Stock==Pieces[Index].Stock;
        TArray<FPryorsFieldItem> Stock;
        const int32 Visit=Visits.FindOrAdd(Index)++;
        const FSet* Set=At(Model,Twin,Visit);
        // Keep the four places in each glazed case in the same order as the display.
        static constexpr FSet Watches={{One(Watch),One(Ring),One(Watch),One(Diamonds)}};
        static constexpr FSet Stones={{One(Necklace),One(Ring),One(Diamonds),One(Necklace)}};
        if (Pieces[Index].Stock==PryorsTestTown::EStock::WatchCounter) Set=&Watches;
        if (Pieces[Index].Stock==PryorsTestTown::EStock::StoneCounter) Set=&Stones;
        if (Pieces[Index].Stock==PryorsTestTown::EStock::GoldSafe)
        {
            static constexpr FSet Reserve={{One(GoldBar),One(Coins),Some(Cash,1200,2400)}};
            static constexpr FSet Bullion={{One(GoldBar),One(GoldBar),One(GoldBar),One(GoldBar)}};
            static constexpr FSet Repairs={{One(Watch),One(Ring),One(Diamonds)}};
            static constexpr FSet Orders={{One(Necklace),One(Watch),One(Coins)}};
            static constexpr FSet Till={{Some(Cash,700,1600)}};
            Set=Model==12 ? &Bullion : Model==0 ? &Repairs : Model==14 ? &Orders : Model==9 ? &Till : &Reserve;
        }
        if (Pieces[Index].Stock==PryorsTestTown::EStock::PurpleHouse)
            Set=PurpleHouseSet(Model,Visit+Twin);
        if (Pieces[Index].Stock==PryorsTestTown::EStock::HouseY)
        {
            // Keep the workshop and study on their own stock tables.
            if (const FSet* Home=PurpleHouseSet(Model,Visit+Twin)) Set=Home;
        }
        if (Pieces[Index].Stock==PryorsTestTown::EStock::Market)
        {
            // Only goods with shelf models. The centre of each upper board carries the local bottle.
            static constexpr FSet Groceries[]={
                {{One(Bottle),One(Bottle),One(Bottle),One(Bottle),One(Bottle),
                  One(Tobacco),One(Tobacco),One(Tobacco),One(Perfume),One(Perfume)}},
                {{One(Bottle),One(Perfume),One(Perfume),One(Tobacco),One(Tobacco),
                  One(Medicine),One(Tobacco),One(Bottle),One(Bottle),One(Medicine)}}
            };
            Set=&Groceries[(Visit+Twin)%2];
        }
        if (Pieces[Index].Stock==PryorsTestTown::EStock::LegendaryJeweller)
        {
            const auto& AtPoint=Pieces[Index].At;
            Set=PryorsLegendaryJeweller::Stock(Model,AtPoint);
        }
        if (Pieces[Index].Stock==PryorsTestTown::EStock::Dispensary)
            Set=PryorsDispensary::Goods(Model,Twin+Visit);
        if (Pieces[Index].Stock==PryorsTestTown::EStock::CedarEstate)
        {
            // The wine merchant's first bookcase shows the camera. The other
            // rooms mix household effects with bottles, records and valuables.
            static constexpr FSet Cellar[]={
                {{One(Bottle),One(Bottle),One(Cutlery),One(Coins),Some(Cash,240,600)}},
                {{One(Bottle),One(Documents),One(Statuette),One(Watch)}}
            };
            static constexpr FSet Garage[]={
                {{One(RepairKit),One(Crowbar),One(Drill),One(Radio)}},
                {{One(Bag2),One(Phone),One(Lockpick),Some(Cash,150,480)}}
            };
            if (Model==5)
                Set=(Twin+Visit)%4==0 ? &CameraShelf.Sets[0] : &Bookcase.Sets[(Twin+Visit)%3];
            if (Model==14) Set=&Garage[(Twin+Visit)%2];
            if (Model==21 && Pieces[Index].At.Y>CedarEstate::Centre.Y) Set=&Cellar[(Twin+Visit)%2];
        }
        if (!Set) return Stock;
        for (const FPick& Pick:Set->Picks)
        {
            if (!Pick.Kind) break;
            FPryorsFieldItem Item{GM.AllocateFieldItem(),uint8(Pick.Kind),0,false};
            Item.Count=FMath::RandRange(Pick.Low,Pick.High);
            Item.Rarity=uint8(Pick.Rarity);
            // A vest found here is whole, ready to wear.
            if (PryorsFieldGrid::IsVest(Item.Kind)) Item.StoredArmor=PryorsRules::PlateCapacity(Item.Kind);
            if (!PryorsFieldGrid::Insert(Stock,Item))
                UE_LOG(LogTemp,Error,TEXT("PRYORS_TESTZONE loot does not fit: model=%d kind=%d"),Model,Pick.Kind);
        }
        return Stock;
    }
}
