#include "PryorsShops.h"
#include "PryorsWeaponPrices.h"
#include "Modes/Home/PryorsStorage.h"
#include "PryorsProfile.h"
#include "PryorsNotes.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsTradeRules.h"

namespace
{
    using namespace PryorsFieldGrid;

    // Price of each weapon at the rarities Uncommon, reserved, Epic, Legendary and Mythic. Zero is not sold.
    struct FWeaponPrice { const TCHAR* Name; int32 At[5]; };
    const FWeaponPrice Weapons[]={
        {TEXT("PX9-S"),{1500,0,6000,12000,24000}},
        {TEXT("Desert Hawk"),{2000,0,8000,16000,32000}},
        {TEXT("MX7"),{3500,0,14000,28000,56000}},
        {TEXT("VX-9"),{3500,0,14000,28000,56000}},
        {TEXT("R-880"),{4000,0,16000,32000,64000}},
        {TEXT("GR-12"),{4000,0,16000,32000,64000}},
        {TEXT("MK4-A"),{4500,0,18000,36000,72000}},
        {TEXT("KA-47"),{0,0,18000,36000,72000}},
        {TEXT("AWX"),{0,0,0,50000,100000}}};
    constexpr int32 AmmoPrice=200,UtilityPrice=1500,PouchPrice=25000,BlackDiscount=30;

    int32 WeaponPrice(int32 Design,uint8 Rarity)
    {
        if (Design<0 || Design>=WeaponDesigns::StandardCount || !AllowsRarity(Design,Rarity)) return 0;
        for (const auto& Entry : Weapons)
            if (FCString::Strcmp(Entry.Name,WeaponDesigns::Designs[Design].Name)==0) return Entry.At[Rarity-Uncommon];
        return 0;
    }
}

int32 PryorsShops::Price(EShop Shop,uint8 Kind,uint8 Rarity)
{
    using namespace PryorsTrade;
    const bool bLegal=Shop==EShop::Legal;
    if (Kind==100 || Kind==101 || Kind==106)
        return bLegal ? (Kind==100 ? 100 : Kind==101 ? 400 : 3000) : 0;
    const bool bLegalRarity=Rarity==Uncommon || (Rarity==Epic && IsWeapon(Kind) && (Kind==WeaponBase+2 || Kind==WeaponBase+5));
    if (IsWeapon(Kind)) return bLegal==bLegalRarity ? WeaponPrice(Kind-WeaponBase,Rarity) : 0;
    if (IsAmmo(Kind)) return bLegal ? AmmoPrice : 0;
    if (IsUtility(Kind)) return bLegal ? 0 : UtilityPrice;
    if (IsPouch(Kind)) return !bLegal && Kind==PouchBase+2 ? PouchPrice : 0;
    if (!PryorsTrade::Valid(Kind)) return 0;
    const int32 Normal=PryorsTrade::Price[Kind];
    if (Wear(Kind)) return bLegal==LegalWear(Kind) ? Normal : 0;
    switch (Kind)
    {
    case Plate: case MedicKit: case RepairKit: case Pills:
        return bLegal ? Normal : Normal*(100-BlackDiscount)/100;
    case Cocaine: case Syringe:
        return bLegal ? 0 : Normal;
    default:
        return bLegal ? Normal : 0;
    }
}

TArray<PryorsShops::FOffer> PryorsShops::Catalogue(EShop Shop)
{
    TArray<FOffer> Offers;
    auto Add=[&](uint8 Kind,uint8 Rarity)
    {
        if (const int32 Cost=Price(Shop,Kind,Rarity)) Offers.Add({Kind,Rarity,IsAmmo(Kind) ? BoxUnits(Kind) : 1,Cost});
    };
    for (int32 Design=0;Design<WeaponDesigns::StandardCount;++Design)
        Add(uint8(WeaponBase+Design),LowestRarity(Design));
    for (uint8 Kind=1;Kind<PouchBase+PouchCount;++Kind)
        if (PryorsFieldGrid::Valid(Kind) && !IsWeapon(Kind)) Add(Kind,Describe(Kind).Rarity);
    for (const uint8 Kind : {uint8(100),uint8(101),uint8(106)}) Add(Kind,Describe(Kind).Rarity);
    return Offers;
}

int32 PryorsShops::Worth(const FPryorsFieldItem& Item)
{
    if (Item.Kind==Cash) return Item.Count;
    if (IsWeapon(Item.Kind)) return PryorsEvolution::Price(Item.Kind-WeaponBase,Item.Level);
    if (IsValuable(Item.Kind)) return Describe(Item.Kind).Value*Item.Count;
    const int32 Legal=Price(EShop::Legal,Item.Kind,Item.Rarity);
    const int32 Unit=Legal ? Legal : Price(EShop::BlackMarket,Item.Kind,Item.Rarity);
    return IsAmmo(Item.Kind) ? Unit*Item.Count/BoxUnits(Item.Kind) : Unit*Item.Count;
}

PryorsShops::EResult PryorsShops::Buy(FPryorsProfile& Profile,EShop Shop,const FOffer& Offer,bool bStash)
{
    if ((Shop!=EShop::Legal && Shop!=EShop::BlackMarket) || Profile.bInBay || (Shop==EShop::BlackMarket && !Profile.bHouse) ||
        (bStash && (!Profile.bHouse || Shop!=EShop::BlackMarket))) return EResult::NotSold;
    const int32 Cost=Price(Shop,Offer.Kind,Offer.Rarity);
    if (Cost<=0 || Cost!=Offer.Price || Offer.Units!=(IsAmmo(Offer.Kind) ? BoxUnits(Offer.Kind) : 1) ||
        (!IsWeapon(Offer.Kind) && Offer.Rarity!=Describe(Offer.Kind).Rarity)) return EResult::NotSold;
    auto Paid=Profile;
    if (!PryorsNotes::Pay(Cost,Paid.Pack,Paid.Pouch,Paid.Credits)) return EResult::NoCredits;

    FPryorsFieldItem Item;
    Item.Kind=Offer.Kind;
    Item.Rarity=Offer.Rarity;
    Item.Count=Offer.Units;
    // Avoid reusing a shortcut or an equipped item's identity, even when buying for the house.
    Item.Id=1;
    auto UsesId=[&](const TArray<FPryorsFieldItem>& Items)
    {
        for (const auto& Other : Items) if (Other.Id==Item.Id) return true;
        return false;
    };
    while (UsesId(Profile.Pack) || UsesId(Profile.Equipment) || UsesId(Profile.Pouch) || UsesId(Profile.Stash)) ++Item.Id;
    if (!PryorsStorage::Put(bStash ? Paid.Stash : Paid.Pack,Item,bStash,PryorsStorage::PackCells(Paid))) return EResult::NoSpace;
    Profile=MoveTemp(Paid);
    return EResult::Ok;
}
