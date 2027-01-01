#include "PryorsFieldGrid.h"
#include "PryorsBullion.h"
#include "PryorsShops.h"
#include "PryorsArena.h"
#include "PryorsPortoSales.h"
#include "PryorsTownLootRules.h"
#include "Heists/TierTwo.h"
#include "Heists/HeistCapacity.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsTrade.h"
#include "PryorsCaldera.h"
static_assert(Caldera::Count==7);

namespace
{
    struct FBankCollectible
    {
        const TCHAR* Name;
        uint8 Width, Height;
    };
    constexpr FBankCollectible BankCollectibles[]={
        {TEXT("Bank seal"), 1, 1}, // 88
        {TEXT("Douro medal"), 1, 1}, // 89
        {TEXT("Porto bond"), 1, 1}, // 90
        {TEXT("Vault key"), 1, 1}, // 91
        {TEXT("Gold reserve"), 2, 2}, // 92
        {TEXT("Douro bridge coin"), 1, 1}, // 93
        {TEXT("Rabelo coin"), 1, 1}, // 94
        {TEXT("Bell tower coin set"), 2, 1}, // 95
        {TEXT("Ruby ring"), 1, 1}, // 96
        {TEXT("Emerald pendant"), 1, 1}, // 97
        {TEXT("Gold bracelet"), 1, 1}, // 98
        {TEXT("Diamond earrings"), 1, 1}, // 99
        {TEXT("Gold watch"), 1, 1}, // 148
        {TEXT("Steel chronograph"), 1, 1}, // 149
        {TEXT("Leather dress watch"), 1, 1}, // 150
        {TEXT("Pocket watch"), 1, 1}, // 151
        {TEXT("Ribeira"), 2, 2}, // 152
        {TEXT("Moonlit Douro"), 2, 2}, // 153
        {TEXT("Bell tower tiles"), 2, 2}, // 68
        {TEXT("Bronze horse"), 2, 2}, // 69
        {TEXT("Rabelo model"), 2, 2}, // 77
        {TEXT("Marble bust"), 2, 2}, // 78
    };
    static_assert(UE_ARRAY_COUNT(BankCollectibles)==UE_ARRAY_COUNT(PryorsFieldGrid::BankKinds));

    struct FTraits
    {
        const TCHAR* Detail;
        uint8 Rarity;
        uint8 Width;
        uint8 Height;
    };

    static_assert(PryorsFieldGrid::Capacity==PryorsTrade::BackpackCells);
    static_assert(PryorsFieldGrid::PackLimit==PryorsTrade::MostPackCells && PryorsFieldGrid::PackLimit<64);
    constexpr FTraits TradeTraits[]={
        {TEXT(""),0,0,0},
        // One bag, four levels. The rarity tells them apart.
        {TEXT(""),0,0,0},
        {TEXT("Backpack"),1,2,1},
        {TEXT("Backpack"),3,2,2},
        {TEXT("Backpack"),4,2,2},
        {TEXT("Backpack"),5,2,1},
        {TEXT(""),0,0,0},
        {TEXT("Vest"),1,2,2},
        {TEXT("Vest"),3,2,2},
        {TEXT("Vest"),4,2,2},
        {TEXT("Vest"),5,2,2},
        {TEXT(""),0,0,0},
        {TEXT(""),0,0,0},
        {TEXT("Repair Kit"),1,2,1},
        {TEXT(""),0,0,0},
        {TEXT(""),0,0,0},
        {TEXT(""),0,0,0},
        {TEXT("Medic kit"),1,2,1},
        {TEXT("Cocaine"),3,1,1},
        {TEXT("Armor plate"),1,1,1},
        {TEXT("Self-revive while knocked"),PryorsFieldGrid::Legendary,2,1},
        {TEXT("Restores 50 HP over 4 s"),1,1,1}
    };
    static_assert(UE_ARRAY_COUNT(TradeTraits)==PryorsTrade::Count);
    static_assert([] {
        for (int Id=PryorsTrade::FirstStock;Id<PryorsTrade::Count;++Id)
            if (PryorsTrade::Valid(Id) && TradeTraits[Id].Width*TradeTraits[Id].Height!=PryorsTrade::Size[Id-PryorsTrade::FirstStock]) return false;
        return true;
    }());
    static_assert(PryorsTrade::Count<=PryorsFieldGrid::WeaponBase);
    static_assert(PryorsFieldGrid::Cash<PryorsFieldGrid::UtilityBase);
    static_assert(PryorsFieldGrid::UtilityBase+Caldera::Count<=PryorsFieldGrid::PouchBase);
    static_assert(PryorsFieldGrid::Epic+PryorsFieldGrid::PouchCount==PryorsFieldGrid::RarityCount);

    constexpr const TCHAR* PouchDetails[]={
        TEXT("Keeps 2 slots of consumables when you die"),
        TEXT("Keeps 4 slots of consumables when you die"),
        TEXT("Keeps 6 slots of consumables when you die")
    };
    static_assert(UE_ARRAY_COUNT(PouchDetails)==PryorsFieldGrid::PouchCount);
    static_assert(PryorsFieldGrid::WeaponBase+WeaponDesigns::Count<=PryorsFieldGrid::Silk);

    struct FAmmo
    {
        const TCHAR* Name;
        int32 Box;
        int32 Stack;
    };

    // Approved pictures: Assets/Equipment/Ammo/Icons2D/municoes.json. Boxes and stacks set by the player.
    constexpr FAmmo Ammunition[]={
        {TEXT("Pistol Ammo"),60,60},
        {TEXT("SMG Ammo"),144,360},
        {TEXT("Rifle Ammo"),120,360},
        {TEXT("Sniper Ammo"),15,15},
        {TEXT("Shotgun Shells"),24,60}
    };
    static_assert(UE_ARRAY_COUNT(Ammunition)==PryorsFieldGrid::AmmoCount);
    static_assert(PryorsFieldGrid::UtilityBase+Caldera::Count<=PryorsFieldGrid::AmmoBase);

    FTraits Traits(uint8 Kind)
    {
        using namespace PryorsFieldGrid;
        if (const auto* Key=PryorsPortoKeys::Find(Kind))
            return {PryorsPortoFinds::Location(Key->Site),Epic,1,1};
        if (const auto* Local=PryorsPortoFinds::Find(Kind))
            return {TEXT("Valuables"),Local->Rarity,Local->Width,Local->Height};
        if (const auto* Item=PryorsPortoItems::Find(Kind))
            return {PryorsPortoItems::Detail(*Item),Item->Rarity,Item->Width,Item->Height};
        if (const auto* V=BayHeists::FindValuable(Kind))
            return {TEXT("Valuables"),uint8(V->Rarity),uint8(V->Width),uint8(V->Height)};
        if (Kind==PoliceFile) return {TEXT("Take it to the dock"),Legendary,2,1};
        if (IsBankCollectible(Kind))
        {
            const auto& Piece=BankCollectibles[BankIndex(Kind)];
            return {TEXT("Valuables"),Unranked,Piece.Width,Piece.Height};
        }
        if (Kind==SilverBar) return {TEXT("Valuables"),Unranked,2,1};
        if (IsBankContainer(Kind)) return {TEXT("Open in your backpack"),Uncommon,1,1};
        if (IsGrocery(Kind)) return {TEXT("Groceries"),Uncommon,1,1};
        if (Kind==Headphones) return {TEXT("Valuables"),Uncommon,1,1};
        if (Kind==StereoUnit) return {TEXT("Valuables"),Uncommon,2,1};
        if (Kind==Loudspeaker) return {TEXT("Valuables"),Uncommon,1,2};
        if (Kind==Television) return {TEXT("Valuables"),Epic,3,2};
        if (Kind==133) return {TEXT("Valuables"),3,2,1};
        if (Kind==134) return {TEXT("Valuables"),3,3,2};
        if (Kind>=135 && Kind<=137) return {TEXT("Valuables"),4,2,1};
        if (Kind==132) return {TEXT("Valuables"),5,3,2};
        if (IsUtility(Kind)) return {TEXT("Utility"),3,1,1};
        if (IsAmmo(Kind)) return {TEXT("Ammunition"),Uncommon,1,1};
        if (IsPouch(Kind)) return {PouchDetails[Kind-PouchBase],uint8(Epic+Kind-PouchBase),1,1};
        if (Kind==PryorsTrade::Monstro) return {TEXT("+15% sprint speed for 10 s"),Epic,1,1};
        if (Kind==PryorsTrade::Adrenaline) return {TEXT("40 HP + 25 temporary HP for 15 s"),Legendary,1,1};
        if (Kind==PryorsTrade::Regenerator) return {TEXT("Restores 80 HP over 8 s"),Legendary,1,1};
        if (PryorsTrade::Valid(Kind)) return TradeTraits[Kind];
        if (IsWeapon(Kind))
        {
            const int32 Design=Kind-WeaponBase;
            return {IsPistol(Kind) ? TEXT("Pistol") : TEXT("Primary weapon"),LowestRarity(Design),2,1};
        }
        switch (Kind)
        {
        case Silk: return {TEXT("Fabric Shop"),1,1,1};
        case Watch: return {TEXT("Jewelry Store"),3,2,1};
        case Case: return {TEXT("Bank valuables"),3,2,2};
        case Cash: return {TEXT("Banknotes"),1,1,1};
        case 100: return {TEXT("Safe tool"),1,1,1};
        case 101: return {TEXT("Pry tool"),1,2,1};
        case 106: return {TEXT("Three uses"),3,2,2};
        case Terminal: return {TEXT("Hacks gates, doors and sensors"),3,1,2};
        case Firewall: return {TEXT("Protects the gate of your house"),3,1,1};
        case GateAlarm: return {TEXT("Goes in the gate box and warns you"),3,1,1};
        case PurpleHouseKey: return {TEXT("Opens house and jeweller"),Epic,1,1};
        case LegendaryHouseKey: return {TEXT("Opens house and jeweller"),Legendary,1,1};
        case 102: case 103: case 104: return {TEXT("Access"),Uncommon,1,1};
        case 105: case 107: return {TEXT("Access"),Epic,1,1};
        case 108: return {TEXT("Access"),Legendary,1,1};
        default: return {TEXT(""),0,0,0};
        }
    }

    bool Fits(int32 Cell,const FTraits& Shape,int32 Cells=PryorsFieldGrid::HotbarCell)
    {
        using namespace PryorsFieldGrid;
        return Shape.Width && Shape.Height && Cell>=0 && Cell<Cells &&
            Cell%Columns+Shape.Width<=Columns && Cell/Columns+Shape.Height<=Cells/Columns;
    }

    bool Overlaps(int32 A,const FTraits& ShapeA,int32 B,const FTraits& ShapeB)
    {
        using PryorsFieldGrid::Columns;
        const int32 AX=A%Columns,AY=A/Columns,BX=B%Columns,BY=B/Columns;
        return AX<BX+ShapeB.Width && BX<AX+ShapeA.Width && AY<BY+ShapeB.Height && BY<AY+ShapeA.Height;
    }
}

uint8 PryorsFieldGrid::AmmoOf(int32 Design)
{
    // Same order as WeaponDesigns::Designs.
    static constexpr EAmmo Calibres[]={RifleAmmo,PistolAmmo,ShotgunShells,SniperAmmo,RifleAmmo,SMGAmmo,ShotgunShells,SMGAmmo,PistolAmmo,
        PistolAmmo,SMGAmmo,RifleAmmo,RifleAmmo};
    static_assert(UE_ARRAY_COUNT(Calibres)==WeaponDesigns::Count);
    return Design>=0 && Design<WeaponDesigns::Count ? uint8(AmmoBase+Calibres[Design]) : 0;
}

bool PryorsFieldGrid::IsTrialWeapon(uint8 Kind)
{
    return WeaponDesigns::IsTrial(int32(Kind)-WeaponBase);
}

uint8 PryorsFieldGrid::LowestRarity(int32 Design)
{
    // Persisted design order, including the four TestZone models.
    static constexpr uint8 Grades[]={Uncommon,Legendary,Epic,Legendary,Epic,Epic,Uncommon,Legendary,Legendary,
                                     Uncommon,Epic,Mythic,Mythic};
    static_assert(UE_ARRAY_COUNT(Grades)==WeaponDesigns::Count);
    return Design>=0 && Design<WeaponDesigns::Count ? Grades[Design] : uint8(Uncommon);
}

bool PryorsFieldGrid::AllowsRarity(int32 Design,uint8 Rarity)
{
    return Design>=0 && Design<WeaponDesigns::Count && Rarity==LowestRarity(Design);
}

uint8 PryorsFieldGrid::ClampRarity(int32 Design,uint8)
{
    return LowestRarity(Design);
}

bool PryorsFieldGrid::IsWeapon(uint8 Kind)
{
    return Kind>=WeaponBase && Kind<WeaponBase+WeaponDesigns::Count;
}

bool PryorsFieldGrid::IsPistol(uint8 Kind)
{
    return IsWeapon(Kind) && WeaponDesigns::IsPistol(Kind-WeaponBase);
}

bool PryorsFieldGrid::IsPortoCredential(uint8 Kind)
{
    return (Kind>=BayHeists::FirstSafeKey && Kind<=BayHeists::MedicalPass) ||
        PryorsPortoKeys::Find(Kind) || PryorsPortoItems::IsCredential(Kind);
}

int32 PryorsFieldGrid::FencePrice(const FPryorsFieldItem& Item,int32 Point,int32 Count)
{
    const uint8 Kind=Item.Kind;
    if (Item.bAdminSample || !Valid(Kind) || IsUnpricedBankItem(Kind) || IsBankContainer(Kind) || Kind==Cash || (Item.bPersonal && IsTrialWeapon(Kind)) ||
        IsPracticeKey(Kind) || IsPortoCredential(Kind)) return 0;
    auto Lot=Item;
    if (Count!=INDEX_NONE) Lot.Count=Count;
    if (Lot.Count<=0 || Lot.Count>Item.Count) return 0;
    if (Point==PryorsPortoSales::Inventory || Point==PryorsPortoSales::Cargo)
    {
        if (Item.bPersonal || !IsValuable(Kind) || Kind==133 ||
            (Kind==PryorsPortoSales::CargoKind)!=(Point==PryorsPortoSales::Cargo)) return 0;
        const int32 UnitPrice=Describe(Kind).Value;
        return UnitPrice>0 && Lot.Count<=MAX_int32/UnitPrice ? UnitPrice*Lot.Count : 0;
    }
    if (Point==PryorsArena::BuyerPriceList)
    {
        if (Item.bPersonal || !IsValuable(Kind)) return 0;
        const int32 UnitPrice=IsGrocery(Kind) ? 15000 : IsElectronicsGoods(Kind) ? 25000 :
            Kind==PryorsTownLoot::GoldBar || Kind==PryorsTownLoot::Violin ? 40000 :
            Kind==PryorsTownLoot::Diamonds || Kind==PryorsTownLoot::Painting ||
            Kind==PryorsTownLoot::Statuette || Kind==PryorsTownLoot::Server ? 30000 : 20000;
        return Lot.Count<=MAX_int32/UnitPrice ? UnitPrice*Lot.Count : 0;
    }
    if (IsValuable(Kind))
    {
        const int32 Base=SaleValue(Lot);
        namespace Events=BayHeists::Events;
        const int32 Category=Events::Group(Kind);
        const int32 Specialty=Point==0 && (Category==Events::Electronics || Category==Events::Medical) ? Category : -1;
        return Base+Events::Extra(Events::HotGoods,Specialty,Kind,Base);
    }
    if (IsWeapon(Kind)) Lot.Rarity=ClampRarity(Kind-WeaponBase,Lot.Rarity);
    if (IsAmmo(Kind)) return FMath::Max(1,PryorsShops::Worth(Lot)/2);
    if (IsPouch(Kind)) return (3125 << (Kind-PouchBase))*Lot.Count;
    if (const int32 Worth=PryorsShops::Worth(Lot)) return FMath::Max(1,Worth/2);
    // Unlisted practice supplies use the medic kit rate. Other unpriced items use the cheapest tool.
    if (PryorsTrade::FieldSupply(Kind)) return PryorsTrade::Price[PryorsTrade::MedicKit]*Lot.Count/2;
    if (const int32 Value=Describe(Kind).Value) return Value*Lot.Count;
    return PryorsShops::Worth({1,100})*Lot.Count/2;
}

bool PryorsFieldGrid::IsVest(uint8 Kind)
{
    return Kind>=PryorsTrade::Harbor && Kind<=PryorsTrade::Riverside;
}

bool PryorsFieldGrid::Valid(uint8 Kind)
{
    return Traits(Kind).Width>0;
}

PryorsFieldGrid::FDefinition PryorsFieldGrid::Describe(uint8 Kind)
{
    const FTraits Shape=Traits(Kind);
    if (!Shape.Width) return {};
    if (IsBankCollectible(Kind))
        return {BankCollectibles[BankIndex(Kind)].Name,Shape.Detail,0,Shape.Rarity,Shape.Width,Shape.Height};
    if (Kind==SilverBar) return {TEXT("Silver bar"),Shape.Detail,0,Shape.Rarity,Shape.Width,Shape.Height};
    if (IsBankContainer(Kind))
    {
        static const TCHAR* const Names[]={TEXT("Cash envelope"),TEXT("Money clip"),TEXT("Cash bag"),
            TEXT("Cash briefcase"),TEXT("Cash drawer"),TEXT("Cash box")};
        static_assert(UE_ARRAY_COUNT(Names)==BankLast-BankFirst+1);
        return {Names[Kind-BankFirst],Shape.Detail,0,Shape.Rarity};
    }

    if (IsUtility(Kind)) return {Caldera::Label(Kind-UtilityBase),Shape.Detail,0,Shape.Rarity};
    if (IsAmmo(Kind)) return {Ammunition[Kind-AmmoBase].Name,Shape.Detail,0,Shape.Rarity};
    if (IsPouch(Kind)) return {TEXT("Pouch"),Shape.Detail,0,Shape.Rarity};
    if (const auto* Key=PryorsPortoKeys::Find(Kind))
        return {Key->Name,Shape.Detail,0,Shape.Rarity,Shape.Width,Shape.Height};
    if (const auto* Local=PryorsPortoFinds::Find(Kind))
        return {Local->Name,Shape.Detail,Local->Value,Shape.Rarity,Shape.Width,Shape.Height};
    if (const auto* Item=PryorsPortoItems::Find(Kind))
        return {Item->Name,Shape.Detail,Item->Value,Shape.Rarity,Shape.Width,Shape.Height};
    if (const auto* V=BayHeists::FindValuable(Kind))
        return {UTF8_TO_TCHAR(V->Name),Shape.Detail,V->Credits,Shape.Rarity,Shape.Width,Shape.Height};
    FString Name;
    int32 Value=0;
    if (PryorsTrade::FieldSupply(Kind)) Name=PryorsTrade::ItemName(Kind);
    else if (PryorsTrade::Valid(Kind))
    {
        Name=PryorsTrade::ItemName(Kind);
        Value=PryorsTrade::Price[Kind];
    }
    else if (IsWeapon(Kind))
    {
        const int32 Design=Kind-WeaponBase;
        Name=WeaponDesigns::Designs[Design].Name;
    }
    else
    {
        switch (Kind)
        {
        case Silk: Name=TEXT("Silk"); Value=PryorsTrade::Goods{1,0}.Value(); break;
        case Watch: Name=TEXT("Watch"); Value=PryorsTrade::Goods{0,1}.Value(); break;
        case Case: Name=TEXT("Bag"); Value=1200; break;
        case Cash: Name=TEXT("Cash"); Value=1; break;
        case 100: Name=TEXT("Lockpick"); break;
        case 101: Name=TEXT("Crowbar"); break;
        case 106: Name=TEXT("Drill"); break;
        case Terminal: Name=TEXT("Terminal"); break;
        case Firewall: Name=TEXT("Firewall"); break;
        case GateAlarm: Name=TEXT("Alarm"); break;
        case PurpleHouseKey: Name=TEXT("Purple key"); break;
        case LegendaryHouseKey: Name=TEXT("Legendary key"); break;
        case 102: case 103: case 104: Name=FString::Printf(TEXT("Corner Store %d key"),int32(Kind)-101); break;
        case 105: Name=TEXT("Medical pass"); break;
        case 107: Name=TEXT("Police pass"); break;
        case 108: Name=TEXT("Bank pass"); break;
        case GroceryFirst+0: Name=TEXT("Tea"); Value=28; break;
        case GroceryFirst+1: Name=TEXT("Coffee"); Value=45; break;
        case GroceryFirst+2: Name=TEXT("Rice"); Value=20; break;
        case GroceryFirst+3: Name=TEXT("Milk"); Value=12; break;
        case GroceryFirst+4: Name=TEXT("Olive oil"); Value=56; break;
        case GroceryFirst+5: Name=TEXT("Canned beans"); Value=15; break;
        case GroceryFirst+6: Name=TEXT("Pasta"); Value=16; break;
        case GroceryFirst+7: Name=TEXT("Oats"); Value=19; break;
        case GroceryFirst+8: Name=TEXT("Bottled water"); Value=10; break;
        case GroceryFirst+9: Name=TEXT("Red wine"); Value=75; break;
        case GroceryFirst+10: Name=TEXT("Orange juice"); Value=18; break;
        case GroceryFirst+11: Name=TEXT("Apple"); Value=8; break;
        case GroceryFirst+12: Name=TEXT("Pear"); Value=8; break;
        case GroceryFirst+13: Name=TEXT("Tangerine"); Value=7; break;
        case GroceryFirst+14: Name=TEXT("Cabbage"); Value=10; break;
        case Headphones: Name=TEXT("Headphones"); Value=350; break;
        case StereoUnit: Name=TEXT("Hi-fi unit"); Value=850; break;
        case Loudspeaker: Name=TEXT("Loudspeaker"); Value=600; break;
        case Television: Name=TEXT("Television"); Value=1900; break;
        case 133: Name=TEXT("Evidence bag"); Value=1000; break;
        case PryorsFieldGrid::PoliceFile: Name=TEXT("Police file"); break;
        case 134: Name=TEXT("Special cargo"); Value=1500; break;
        case 135: Name=TEXT("Red sails"); Value=2500; break;
        case 136: Name=TEXT("Blue lighthouse"); Value=2500; break;
        case 137: Name=TEXT("White bridge"); Value=2500; break;
        case 132: Name=TEXT("Bahia crown"); Value=15000; break;
        }
    }
    return {Name,Shape.Detail,Value,Shape.Rarity,Shape.Width,Shape.Height};
}

bool PryorsFieldGrid::CanPlace(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell,int32 IgnoreId,int32 Cells)
{
    const FTraits Shape=Traits(Item.Kind);
    if (Item.Id<=0 || !Fits(Cell,Shape,Cells)) return false;
    for (const FPryorsFieldItem& Present : Items)
    {
        if (Present.Cell==HotbarCell || (IgnoreId>0 && Present.Id==IgnoreId)) continue;
        if (Present.Kind==SpecialCargo && Present.Cell>=CargoStart) continue;
        const FTraits OtherShape=Traits(Present.Kind);
        if (Present.Id<=0 || !Fits(Present.Cell,OtherShape,Cells>PackLimit ? Cells : PackLimit) || Overlaps(Cell,Shape,Present.Cell,OtherShape)) return false;
    }
    return true;
}

int32 PryorsFieldGrid::FirstFit(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 IgnoreId,int32 Cells)
{
    for (int32 Cell=0;Cell<Cells;++Cell)
        if (CanPlace(Items,Item,Cell,IgnoreId,Cells)) return Cell;
    return INDEX_NONE;
}

int32 PryorsFieldGrid::Occupant(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell)
{
    const FTraits Shape=Traits(Item.Kind);
    if (!Fits(Cell,Shape)) return 0;
    int32 Found=0;
    for (const auto& Present : Items)
    {
        if (Present.Id==Item.Id || Present.Cell==HotbarCell || !Overlaps(Cell,Shape,Present.Cell,Traits(Present.Kind))) continue;
        if (Found) return 0;
        Found=Present.Id;
    }
    return Found;
}

namespace
{
    // Whether every object of a grid lies inside its container without touching another. In whole rows only the
    // two that move answer for the size: what a larger backpack left below does not hold up the rest.
    bool LaidWithin(const TArray<FPryorsFieldItem>& Items,int32 Cells,int32 Moved,int32 Returned=0)
    {
        using namespace PryorsFieldGrid;
        if (Cells>=2*Columns && Cells%Columns==0)
        {
            // A death bag can extend past a 64-bit mask. Check those grids by footprint.
            if (Cells>PackLimit)
            {
                for (int32 I=0;I<Items.Num();++I)
                {
                    const auto& Item=Items[I];
                    const auto Shape=Traits(Item.Kind);
                    if (!Fits(Item.Cell,Shape,Cells)) return false;
                    for (int32 J=0;J<I;++J)
                        if (Overlaps(Item.Cell,Shape,Items[J].Cell,Traits(Items[J].Kind))) return false;
                }
                return true;
            }
            uint64 Taken=0;
            for (const auto& Item : Items)
            {
                if (Item.Cell==HotbarCell || (Item.Kind==SpecialCargo && Item.Cell>=CargoStart)) continue;
                const FTraits Shape=Traits(Item.Kind);
                const uint64 Room=CellBits(Item.Cell,Shape.Width,Shape.Height);
                if (!Room || (Taken&Room) || ((Item.Id==Moved || Item.Id==Returned) && !Fits(Item.Cell,Shape,Cells))) return false;
                Taken|=Room;
            }
            return true;
        }
        BayHeists::StockGrid Grid{Cells==SeatCells ? Capacity : Cells};
        for (const auto& Item : Items)
        {
            if (Item.Cell==HotbarCell) continue;
            const FTraits Shape=Traits(Item.Kind);
            if ((Cells==SeatCells && !FitsUnderSeat(Item.Kind,Item.Cell)) || !Grid.Place(Item.Cell,Shape.Width,Shape.Height)) return false;
        }
        return true;
    }

    void TakeOut(TArray<FPryorsFieldItem>& Items,int32 Id)
    {
        Items.RemoveAll([Id](const FPryorsFieldItem& Item){ return Item.Id==Id; });
    }
}

bool PryorsFieldGrid::CanSwap(const TArray<FPryorsFieldItem>& From,int32 FromCells,const TArray<FPryorsFieldItem>& To,int32 ToCells,
    const FPryorsFieldItem& Item,int32 Cell)
{
    const int32 OtherId=Occupant(To,Item,Cell);
    if (!OtherId || Item.Cell==HotbarCell || (Cell==Item.Cell && &From==&To)) return false;
    const auto Other=*To.FindByPredicate([OtherId](const FPryorsFieldItem& P){ return P.Id==OtherId; });
    if (Item.Kind==Case || Other.Kind==Case) return false;
    auto Moved=Item,Back=Other;
    Moved.Cell=uint8(Cell);
    Back.Cell=Item.Cell;
    auto NextTo=To;
    TakeOut(NextTo,OtherId);
    if (&From==&To)
    {
        TakeOut(NextTo,Item.Id);
        NextTo.Add(Moved);
        NextTo.Add(Back);
        return LaidWithin(NextTo,ToCells,Moved.Id,Back.Id);
    }
    auto NextFrom=From;
    TakeOut(NextFrom,Item.Id);
    NextTo.Add(Moved);
    NextFrom.Add(Back);
    return LaidWithin(NextTo,ToCells,Moved.Id) && LaidWithin(NextFrom,FromCells,Back.Id);
}

int32 PryorsFieldGrid::PouchOccupant(const TArray<FPryorsFieldItem>& Pouch,const FPryorsFieldItem& Item,int32 Cell)
{
    if (Cell<0 || !FitsPouch(Item.Kind)) return 0;
    const int32 Size=PouchSize(Item.Kind);
    if (Size==2) Cell-=Cell%2;
    int32 Found=0;
    for (const auto& Present : Pouch)
    {
        if (Present.Id==Item.Id || Cell>=Present.Cell+PouchSize(Present.Kind) || Present.Cell>=Cell+Size) continue;
        if (Found) return 0;
        Found=Present.Id;
    }
    return Found;
}

bool PryorsFieldGrid::CanSwapPouch(const TArray<FPryorsFieldItem>& Grid,int32 GridCells,const FPryorsFieldItem& Stored,int32 PouchCell,
    const TArray<FPryorsFieldItem>& Pouch,int32 Spaces,const FPryorsFieldItem& Pouched,int32 GridCell)
{
    // Notes only leave the pouch to pay, or at home.
    if (Pouched.Kind==Cash || Stored.Cell==HotbarCell || PouchCell<0 || GridCell<0) return false;
    auto NextPouch=Pouch;
    auto NextGrid=Grid;
    TakeOut(NextPouch,Pouched.Id);
    TakeOut(NextGrid,Stored.Id);
    auto Inside=Stored,Outside=Pouched;
    Inside.bPersonal=false;
    Outside.Cell=uint8(GridCell);
    NextGrid.Add(Outside);
    return PlaceInPouch(NextPouch,Spaces,Inside,PouchCell) && LaidWithin(NextGrid,GridCells,Outside.Id);
}

bool PryorsFieldGrid::SameMount(uint8 First,uint8 Second)
{
    return (IsWeapon(First) && IsWeapon(Second) && IsPistol(First)==IsPistol(Second)) ||
        (IsVest(First) && IsVest(Second)) || (IsPouch(First) && IsPouch(Second));
}

bool PryorsFieldGrid::Insert(TArray<FPryorsFieldItem>& Items,FPryorsFieldItem Item,int32 Cell,int32 Cells)
{
    if (Items.ContainsByPredicate([&Item](const FPryorsFieldItem& Present){ return Present.Id==Item.Id; })) return false;
    if (Cell==INDEX_NONE)
    {
        Cell=FirstFit(Items,Item,0,Cells);
        if (Cell==INDEX_NONE) return false;
    }
    else if (!CanPlace(Items,Item,Cell,0,Cells)) return false;
    Item.Cell=uint8(Cell);
    Items.Add(Item);
    return true;
}

bool PryorsFieldGrid::Repack(TArray<FPryorsFieldItem>& Items,int32 Cells)
{
    const auto Area=[](const FPryorsFieldItem& Item) { const FTraits Shape=Traits(Item.Kind); return Shape.Width*Shape.Height; };
    TArray<FPryorsFieldItem> Kept,Loose;
    for (const auto& Item : Items)
        (Item.Cell==HotbarCell || Fits(Item.Cell,Traits(Item.Kind),Cells) ? Kept : Loose).Add(Item);
    if (Loose.IsEmpty()) return true;
    for (int32 Pass=0;Pass<2;++Pass)
    {
        if (Pass)
        {
            Loose=Items.FilterByPredicate([](const FPryorsFieldItem& Item) { return Item.Cell!=HotbarCell; });
            Kept=Items.FilterByPredicate([](const FPryorsFieldItem& Item) { return Item.Cell==HotbarCell; });
        }
        // The largest first: the small ones close the gaps.
        Loose.StableSort([&](const FPryorsFieldItem& A,const FPryorsFieldItem& B) { return Area(A)>Area(B); });
        auto Next=Kept;
        bool bAll=true;
        for (const auto& Item : Loose) if (!Insert(Next,Item,INDEX_NONE,Cells)) { bAll=false; break; }
        if (bAll) { Items=MoveTemp(Next); return true; }
    }
    return false;
}

int32 PryorsFieldGrid::Used(const TArray<FPryorsFieldItem>& Items)
{
    int32 Total=0;
    for (const FPryorsFieldItem& Item : Items)
    {
        const FTraits Shape=Traits(Item.Kind);
        if (Item.Cell==HotbarCell) continue;
        Total+=Shape.Width*Shape.Height;
    }
    return Total;
}

int32 PryorsFieldGrid::StackLimit(uint8 Kind)
{
    if (IsUtility(Kind)) return 5;
    if (IsGrocery(Kind)) return 12;
    if (Kind==Cash) return CashStack;
    if (Kind==100) return 20;
    if (Kind==Firewall) return 5;
    if (IsAmmo(Kind)) return Ammunition[Kind-AmmoBase].Stack;
    return PryorsTrade::Valid(Kind) || PryorsTrade::FieldSupply(Kind) ? PryorsTrade::Stack(Kind) : 1;
}

int32 PryorsFieldGrid::BoxUnits(uint8 Kind)
{
    return IsAmmo(Kind) ? Ammunition[Kind-AmmoBase].Box : StackLimit(Kind);
}

int32 PryorsFieldGrid::FindStack(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell)
{
    const FTraits Shape=Traits(Item.Kind);
    if (Cell!=INDEX_NONE && !Fits(Cell,Shape)) return INDEX_NONE;
    return Items.IndexOfByPredicate([&](const FPryorsFieldItem& Present)
    {
        return Present.Cell!=HotbarCell && Present.Id!=Item.Id && Present.Kind==Item.Kind && Present.bPersonal==Item.bPersonal &&
            Present.Count<StackLimit(Item.Kind) && (Cell==INDEX_NONE || Overlaps(Cell,Shape,Present.Cell,Shape));
    });
}

bool PryorsFieldGrid::FitsPouch(uint8 Kind)
{
    return IsAmmo(Kind) || Kind==Cash || (Kind>=PryorsTrade::RepairKit && PryorsTrade::Valid(Kind));
}

int32 PryorsFieldGrid::PouchSize(uint8 Kind)
{
    const auto Shape=Traits(Kind);
    return Shape.Width*Shape.Height;
}

bool PryorsFieldGrid::FitsPouchLimits(const TArray<FPryorsFieldItem>& Pouch,int32 Spaces)
{
    if (Spaces<0 || Spaces>PouchCapacity || Spaces%2) return false;
    // Two stacks of notes at most, whatever the pouch.
    int32 Notes=2;
    for (const auto& Item : Pouch)
    {
        if (Item.Kind==Cash && --Notes<0) return false;
        if (!FitsPouch(Item.Kind) || Item.Count<1 || Item.Count>StackLimit(Item.Kind)) return false;
        Spaces-=PouchSize(Item.Kind);
    }
    return Spaces>=0;
}

// Columns run top to bottom. Fill complete columns before placing single cells.
void PryorsFieldGrid::CompactPouch(TArray<FPryorsFieldItem>& Pouch)
{
    int32 Cell=0;
    for (int32 Size : {2,1})
        for (auto& Item : Pouch)
            if (PouchSize(Item.Kind)==Size)
            {
                Item.Cell=uint8(Cell);
                Cell+=Size;
            }
}

int32 PryorsFieldGrid::FindPouchStack(const TArray<FPryorsFieldItem>& Pouch,const FPryorsFieldItem& Item,int32 Cell)
{
    return Pouch.IndexOfByPredicate([&](const FPryorsFieldItem& Present)
    {
        return Present.Id!=Item.Id && Present.Kind==Item.Kind && Present.Count<StackLimit(Item.Kind) &&
            (Cell==INDEX_NONE || (Cell>=Present.Cell && Cell<Present.Cell+PouchSize(Present.Kind)));
    });
}

bool PryorsFieldGrid::PlaceInPouch(TArray<FPryorsFieldItem>& Pouch,int32 Spaces,FPryorsFieldItem Item,int32 Cell)
{
    if (!FitsPouch(Item.Kind) || Cell<INDEX_NONE || Cell>=Spaces || !FitsPouchLimits(Pouch,Spaces)) return false;
    const int32 Size=PouchSize(Item.Kind);
    auto Next=Pouch;
    auto* Inside=Next.FindByPredicate([&](const auto& P){return P.Id==Item.Id;});
    if (Inside && (Inside->Kind!=Item.Kind || Inside->Count!=Item.Count || Cell==INDEX_NONE)) return false;
    if (Cell==INDEX_NONE)
    {
        for (int32 I=0;I<Spaces;I+=Size)
            if (PlaceInPouch(Pouch,Spaces,Item,I)) return true;
        Next.Add(Item);
        if (!FitsPouchLimits(Next,Spaces)) return false;
        CompactPouch(Next);
    }
    else
    {
        if (Size==2) Cell-=Cell%2;
        if (Inside)
        {
            for (auto& P : Next)
                if (P.Id!=Item.Id && Cell>=P.Cell && Cell<P.Cell+PouchSize(P.Kind))
                    P.Cell=uint8(PouchSize(P.Kind)==2 ? Inside->Cell/2*2 : Inside->Cell);
            Inside->Cell=uint8(Cell);
        }
        else
        {
            Item.Cell=uint8(Cell);
            Next.Add(Item);
        }
        if (!FitsPouchLimits(Next,Spaces)) return false;
        int32 Used=0;
        for (const auto& P : Next)
        {
            const int32 N=PouchSize(P.Kind);
            if (P.Cell+N>Spaces || (N==2 && P.Cell%2)) return false;
            const int32 Mask=((1<<N)-1)<<P.Cell;
            if (Used&Mask) return false;
            Used|=Mask;
        }
    }
    Pouch=MoveTemp(Next);
    return true;
}

bool PryorsFieldGrid::CanPouch(const TArray<FPryorsFieldItem>& Pouch,int32 Spaces,const FPryorsFieldItem& Item,int32 Cell)
{
    if (Cell<0 || Cell>=Spaces || !FitsPouch(Item.Kind) || Item.Count<1 || Item.Count>StackLimit(Item.Kind) ||
        !FitsPouchLimits(Pouch,Spaces)) return false;
    if (FindPouchStack(Pouch,Item,Cell)!=INDEX_NONE) return true;
    auto Next=Pouch;
    return PlaceInPouch(Next,Spaces,Item,Cell);
}

bool PryorsFieldGrid::AddUnits(TArray<FPryorsFieldItem>& Items,uint8 Kind,int32 Units,bool bPersonal,TFunctionRef<int32()> NextId,int32 Cells)
{
    if (!Valid(Kind) || Units<=0) return false;
    auto Next=Items;
    while (Units>0)
    {
        FPryorsFieldItem Extra{0,Kind,0,bPersonal};
        if (const int32 Stack=FindStack(Next,Extra); Stack!=INDEX_NONE)
        {
            const int32 Added=FMath::Min(Units,StackLimit(Kind)-Next[Stack].Count);
            Next[Stack].Count+=Added;
            Units-=Added;
            continue;
        }
        Extra.Id=1;
        if (FirstFit(Next,Extra,0,Cells)==INDEX_NONE) return false;
        Extra.Id=NextId();
        Extra.Count=FMath::Min(Units,StackLimit(Kind));
        if (!Insert(Next,Extra,INDEX_NONE,Cells)) return false;
        Units-=Extra.Count;
    }
    Items=MoveTemp(Next);
    return true;
}

int32 PryorsFieldGrid::Units(const TArray<FPryorsFieldItem>& Items,uint8 Kind)
{
    int32 Total=0;
    for (const auto& Item : Items) if (Item.Kind==Kind) Total+=Item.Count;
    return Total;
}

int32 PryorsFieldGrid::TakeUnits(TArray<FPryorsFieldItem>& Items,uint8 Kind,int32 Wanted)
{
    int32 Taken=0;
    while (Taken<Wanted)
    {
        int32 Smallest=INDEX_NONE;
        for (int32 I=0;I<Items.Num();++I)
            if (Items[I].Kind==Kind && (Smallest==INDEX_NONE || Items[I].Count<Items[Smallest].Count)) Smallest=I;
        if (Smallest==INDEX_NONE) break;
        const int32 Part=FMath::Min(Wanted-Taken,Items[Smallest].Count);
        Taken+=Part;
        Items[Smallest].Count-=Part;
        if (Items[Smallest].Count<=0) Items.RemoveAt(Smallest);
    }
    return Taken;
}

int32 PryorsFieldGrid::HotbarSize(int32 Pack)
{
    using namespace PryorsTrade;
    switch (Pack)
    {
    case Duffel2: return 3;
    case Duffel3: return 4;
    case Duffel4: return 5;
    case Duffel5: return 6;
    default: return 2;
    }
}

bool PryorsFieldGrid::AcceptsShortcut(int32 Cell,uint8 Kind)
{
    using namespace PryorsTrade;
    if (Kind>=UtilityBase && Kind<UtilityBase+Caldera::Count) return IsUtility(Kind) && Cell>=2 && Cell<=4;
    switch (Cell)
    {
    // Slot 1 takes any weapon but a pistol; slot 2 takes pistols only.
    case 0: return IsWeapon(Kind) && !IsPistol(Kind);
    case 1: return IsPistol(Kind);
    case 2: case 3: return Kind!=Case && Kind!=Cash && !IsAmmo(Kind) && !IsPouch(Kind) && !IsWeapon(Kind);
    case 5: return Kind==MedicKit || Kind==Pills || FieldSupply(Kind);
    default: return false;
    }
}

int32 PryorsFieldGrid::FreeShortcut(const TArray<int32>& Keys,uint8 Kind)
{
    // Fill dedicated slots before consuming a flexible slot.
    for (int32 Cell : {4,5,0,1,2,3})
        if (Keys.IsValidIndex(Cell) && !Keys[Cell] && AcceptsShortcut(Cell,Kind)) return Cell;
    return INDEX_NONE;
}

bool PryorsFieldGrid::CanBindShortcut(const TArray<int32>& Keys,const TArray<FPryorsFieldItem>& Pack,
    const TArray<FPryorsFieldItem>& Equipment,const FPryorsFieldItem& Item,int32 Cell)
{
    if (!Keys.IsValidIndex(Cell) || !AcceptsShortcut(Cell,Item.Kind)) return false;
    const auto Matches=[&](const FPryorsFieldItem& Entry){return Entry.Id==Item.Id;};
    if (!(IsWeapon(Item.Kind) ? Equipment : Pack).ContainsByPredicate(Matches)) return false;
    const int32 Previous=Keys.IndexOfByKey(Item.Id);
    if (Previous==INDEX_NONE || !Keys[Cell]) return true;
    const auto Other=[&](const FPryorsFieldItem& Entry){return Entry.Id==Keys[Cell];};
    const auto* Bound=Pack.FindByPredicate(Other);
    if (!Bound) Bound=Equipment.FindByPredicate(Other);
    return Bound && AcceptsShortcut(Previous,Bound->Kind);
}

bool PryorsFieldGrid::CanTakeToShortcut(const TArray<int32>& Keys,const TArray<FPryorsFieldItem>& Pack,
    const FPryorsFieldItem& Item,int32 Cell,int32 Cells)
{
    if (!Keys.IsValidIndex(Cell) || IsWeapon(Item.Kind) || !AcceptsShortcut(Cell,Item.Kind)) return false;
    if (const int32 BoundId=Keys[Cell])
        if (const auto* Bound=Pack.FindByPredicate([BoundId](const FPryorsFieldItem& Entry){ return Entry.Id==BoundId; });
            Bound && Bound->Kind==Item.Kind && !Bound->bPersonal && Bound->Count<StackLimit(Item.Kind))
            return true;
    return FindStack(Pack,Item)!=INDEX_NONE || FirstFit(Pack,Item,0,Cells)!=INDEX_NONE;
}
