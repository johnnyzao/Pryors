#pragma once

#include "CoreMinimal.h"
#include "PryorsCaldera.h"
#include "PryorsPortoFinds.h"
#include "PryorsPortoItems.h"
#include "Heists/Events/EventRules.h"
#include "PryorsFieldGrid.generated.h"

USTRUCT()
struct FPryorsFieldItem
{
    GENERATED_BODY()

    UPROPERTY() int32 Id=0;
    UPROPERTY() uint8 Kind=0;
    UPROPERTY() uint8 Cell=0;
    UPROPERTY() bool bPersonal=false;
    // While equipped, the character owns the current protection.
    UPROPERTY() int32 StoredArmor=0;
    // Per-instance rarity of a weapon (PryorsFieldGrid::ERarity). Other items take the rarity of their kind.
    UPROPERTY() uint8 Rarity=0;
    // Units in this stack, up to PryorsFieldGrid::StackLimit.
    UPROPERTY() int32 Count=1;
    // Rounds inside this weapon. INDEX_NONE is a full magazine. The character owns the number while it is equipped.
    UPROPERTY() int32 Loaded=INDEX_NONE;
    UPROPERTY() uint8 DrillUses=0;
    // Physical firearm level travels with the item, independently of its owner's research.
    UPROPERTY() uint8 Level=0;
    UPROPERTY() bool bAdminSample=false;
    // Server-only, scoped to this controller lifetime even when a bag outlives its owner.
    TWeakObjectPtr<AActor> SampleOwner;
    // Server-only. Follow the actual displaced weapon through a chain of samples.
    int32 DisplacedWeaponId=0;

    // Sealed cash is rolled once at the bank and travels with the instance.
    UPROPERTY() int32 EnclosedCash=0;

    bool operator==(const FPryorsFieldItem& Other) const
    {
        return Id==Other.Id && Kind==Other.Kind && Cell==Other.Cell && bPersonal==Other.bPersonal &&
            StoredArmor==Other.StoredArmor && Rarity==Other.Rarity && Count==Other.Count && Loaded==Other.Loaded && DrillUses==Other.DrillUses && Level==Other.Level && bAdminSample==Other.bAdminSample && EnclosedCash==Other.EnclosedCash;
    }
};

// What a player knows of an item still closed in an open drawer: where it lies and how much room it takes.
// Rarity and price come only when its count starts, and what it is only when its reel stops.
USTRUCT()
struct FPryorsClosedItem
{
    GENERATED_BODY()

    UPROPERTY() int32 Id=0;
    UPROPERTY() uint8 Cell=0;
    UPROPERTY() uint8 Width=1;
    UPROPERTY() uint8 Height=1;
    // Its drawer is still coming out.
    UPROPERTY() bool bFalling=false;
    // Rarity plus one while it counts, otherwise zero.
    UPROPERTY() uint8 Lit=0;
    // What the dock pays for it. Zero for whatever is not sold there.
    UPROPERTY() int32 Price=0;

    bool operator==(const FPryorsClosedItem& Other) const
    {
        return Id==Other.Id && Cell==Other.Cell && Width==Other.Width && Height==Other.Height &&
            bFalling==Other.bFalling && Lit==Other.Lit && Price==Other.Price;
    }
};

namespace PryorsFieldGrid
{
    inline constexpr uint8 WeaponBase=32, Silk=64, Watch=65, Case=66, Cash=67;
    // Somebody's police file, stolen from the station. Only on our match servers (Online/PryorsProgress.h).
    inline constexpr uint8 PoliceFile=138;
    // The two reusable hacking tools for raiding a house, approved on 2026-12-24.
    inline constexpr uint8 Terminal=139, Firewall=140, GateAlarm=141;
    inline constexpr uint8 LegendaryHouseKey=142, PurpleHouseKey=143;
    inline constexpr uint8 BankFirst=248, BankLast=253;
    inline constexpr bool IsBankContainer(int32 Kind) { return Kind>=BankFirst && Kind<=BankLast; }
    inline constexpr uint8 GroceryFirst=154, GroceryLast=168;
    inline constexpr bool IsGrocery(int32 Kind) { return Kind>=GroceryFirst && Kind<=GroceryLast; }
    inline constexpr uint8 Headphones=144, StereoUnit=145, Loudspeaker=146, Television=147;
    inline constexpr bool IsElectronicsGoods(int32 Kind) { return Kind>=Headphones && Kind<=Television; }
    inline constexpr bool IsPracticeKey(int32 Kind) { return Kind==LegendaryHouseKey || Kind==PurpleHouseKey; }
    inline bool IsHackTool(uint8 K) { return K==Terminal; }
    // What goes in the box beside the gate (PryorsGateBox.h).
    inline bool IsGateItem(uint8 K) { return K==Firewall || K==GateAlarm; }
    // Most cash in one cell. Anything above it opens another stack.
    inline constexpr int32 CashStack=25000;
    // A carried stack assigned to a key has no backpack coordinates.
    inline constexpr uint8 HotbarCell=255;
    // A container. The backpack has the rows of its level: PackCells in PryorsTradeRules.h.
    inline constexpr int32 Columns=6, Rows=5, Capacity=Columns*Rows;
    // Independent address range for vehicle cargo. Backpack and trunk cells start at zero.
    inline constexpr int32 CargoStart=192;
    struct FStorageUpgrades
    {
        int32 ExtraRows=0;
        int32 ExtraCargo=0;
    };
    inline constexpr int32 TrunkCells(int32 Variant,FStorageUpgrades Mods={})
    {
        // Indexed by fleet variant from Sturm through Vektor. Bikes have fixed underseat storage.
        constexpr int32 RowsByModel[]={2,1,1,5,3,5,3,2,3,2,8,7,5,4,6};
        if (Variant<7 || Variant>21) return Capacity;
        if (Variant==8 || Variant==9) return Columns;
        return Columns*(RowsByModel[Variant-7]+FMath::Clamp(Mods.ExtraRows,0,9-RowsByModel[Variant-7]));
    }
    inline constexpr uint8 SpecialCargo=134;
    inline constexpr int32 BaseCargoSlots(int32 Variant)
    {
        switch (Variant)
        {
        case 7: case 14: case 15: case 16: return 1;
        case 11: case 13: return 2;
        case 12: case 20: return 3;
        case 19: case 21: return 4;
        case 10: return 5;
        case 18: return 6;
        case 17: return 8;
        default: return 0;
        }
    }
    inline constexpr int32 CargoSlots(int32 Variant,FStorageUpgrades Mods={})
    {
        const int32 Base=BaseCargoSlots(Variant);
        return Base ? Base+FMath::Clamp(Mods.ExtraCargo,0,54-Base) : 0;
    }
    inline int32 CargoPosition(const TArray<FPryorsFieldItem>& Stock,int32 Slots,int32 Requested,int32 Ignore)
    {
        for (int32 N=CargoStart;N<CargoStart+Slots;++N)
            if ((Requested==INDEX_NONE || Requested==N) && !Stock.ContainsByPredicate([=](const FPryorsFieldItem& P)
                { return P.Id!=Ignore && P.Cell==N; })) return N;
        return INDEX_NONE;
    }
    inline constexpr int32 PackRows=9, PackLimit=Columns*PackRows;

    inline constexpr uint8 UtilityBase=70;
    // Ammunition, one kind per calibre. A reload takes the rounds from these stacks.
    inline constexpr uint8 AmmoBase=80;
    enum EAmmo : uint8 { PistolAmmo, SMGAmmo, RifleAmmo, SniperAmmo, ShotgunShells, AmmoCount };
    inline bool IsAmmo(uint8 K) { return K>=AmmoBase && K<AmmoBase+AmmoCount; }
    // Item kind of the ammunition a weapon design fires.
    uint8 AmmoOf(int32 Design);
    // The pouch, one kind per rarity: Epic, Legendary and Mythic. 80 to 84 are kept for ammunition.
    inline constexpr uint8 PouchBase=85, PouchCount=3;
    inline bool IsPouch(uint8 K) { return K>=PouchBase && K<PouchBase+PouchCount; }
    // Spaces of a worn pouch, one object each: 2, 4 and 6. What is inside, and the pouch worn, survive a knockout.
    inline constexpr int32 PouchCapacity=2*PouchCount;
    inline int32 PouchSpaces(uint8 K) { return IsPouch(K) ? 2*(K-PouchBase+1) : 0; }
    // The mount of the pouch in the equipment, after the two weapons and the vest.
    inline constexpr int32 PouchMount=3;
    // Only consumables go inside: ammunition and the supplies that are used up.
    bool FitsPouch(uint8 Kind);
    int32 PouchSize(uint8 Kind);
    void CompactPouch(TArray<FPryorsFieldItem>& Pouch);
    bool PlaceInPouch(TArray<FPryorsFieldItem>& Pouch,int32 Spaces,FPryorsFieldItem Item,int32 Cell);
    // Ignore positions here: equipping a smaller pouch compacts the remaining stacks.
    bool FitsPouchLimits(const TArray<FPryorsFieldItem>& Pouch,int32 Spaces);
    int32 HotbarSize(int32 Pack);
    bool AcceptsShortcut(int32 Cell,uint8 Kind);
    int32 FreeShortcut(const TArray<int32>& Keys,uint8 Kind);
    bool CanBindShortcut(const TArray<int32>& Keys,const TArray<FPryorsFieldItem>& Pack,
        const TArray<FPryorsFieldItem>& Equipment,const FPryorsFieldItem& Item,int32 Cell);
    // An item still inside an open container: it goes to the backpack first, then takes the key. Weapons must be equipped.
    bool CanTakeToShortcut(const TArray<int32>& Keys,const TArray<FPryorsFieldItem>& Pack,
        const FPryorsFieldItem& Item,int32 Cell,int32 Cells=Capacity);
    inline bool IsUtility(uint8 K) { return Caldera::IsActive(int32(K)-UtilityBase); }

    // Worst to best. Weapons can drop in several rarities; the rarity changes the damage, not the model.
    enum ERarity : uint8 { Uncommon=1, Epic=3, Legendary=4, Mythic=5, RarityCount=6 };
    // Persisted indices 0 and 2 are read only. Iterate Ranks, not the storage slots.
    inline constexpr uint8 Ranks[]={Uncommon,Epic,Legendary,Mythic};
    constexpr uint8 SavedRank(uint8 Grade) { return Grade==0 ? uint8(Uncommon) : Grade==2 ? uint8(Epic) : Grade; }
    // Sentinel for unranked items outside the rank table.
    inline constexpr uint8 Unranked=MAX_uint8;
    bool IsTrialWeapon(uint8 Kind);
    constexpr ERarity LootRarity(int32 Roll)
    {
        return Roll<7500 ? Uncommon : Roll<9950 ? Epic : Roll<9995 ? Legendary : Mythic;
    }

    // Each design has exactly one grade, including TestZone trials.
    uint8 LowestRarity(int32 Design);
    bool AllowsRarity(int32 Design,uint8 Rarity);
    uint8 ClampRarity(int32 Design,uint8 Rarity);

    struct FDefinition
    {
        FString Name;
        FString Detail;
        int32 Value=0;
        uint8 Rarity=0;
        uint8 Width=1;
        uint8 Height=1;
    };

    FDefinition Describe(uint8 Kind);
    inline bool FitsUnderSeat(uint8 Kind,int32 Cell)
    {
        return Cell>=0 && Cell<Columns && Kind!=Case && Describe(Kind).Height==1;
    }
    bool Valid(uint8 Kind);
    bool IsWeapon(uint8 Kind);
    // Pistols (PX9-S, Desert Hawk) go to the secondary mount and hotbar slot 2; every other weapon to slot 1.
    bool IsPistol(uint8 Kind);
    bool IsVest(uint8 Kind);
    // Physical credentials can leave Porto without being sold or protected by the pouch.
    bool IsPortoCredential(uint8 Kind);
    // Loot the thief sells at the dock for credits.
    inline bool IsValuable(uint8 Kind)
    {
        return Kind==Silk || Kind==Watch || Kind==Cash || (Kind>=110 && Kind<=137) ||
            IsElectronicsGoods(Kind) || IsGrocery(Kind) || PryorsPortoFinds::Find(Kind) || PryorsPortoItems::IsGoods(Kind);
    }
    // What the dock pays for the whole stack, without the event bonus. Zero for weapons and supplies.
    inline int32 SaleValue(const FPryorsFieldItem& Item) { return IsValuable(Item.Kind) ? Describe(Item.Kind).Value*Item.Count : 0; }
    int32 FencePrice(const FPryorsFieldItem& Item,int32 Point=INDEX_NONE,int32 Count=INDEX_NONE);

    // Picture of a cash stack: 0 below 10,000, 1 from 10,000 and 2 for a full stack.

    constexpr int32 CashTier(int32 Count) { return Count>=CashStack ? 2 : Count>=10000 ? 1 : 0; }
    // The item keeps its footprint. Internal moves can ignore only the departing item. Cells is the size of the grid,
    // always whole rows: nothing goes in past it, and what is already lying there stays until somebody takes it.
    bool CanPlace(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell,int32 IgnoreId=0,int32 Cells=Capacity);
    int32 FirstFit(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 IgnoreId=0,int32 Cells=Capacity);
    bool Insert(TArray<FPryorsFieldItem>& Items,FPryorsFieldItem Item,int32 Cell=INDEX_NONE,int32 Cells=Capacity);
    // Brings into a smaller grid what lies past it, moving the rest only when it has to. False, with nothing moved, when it does not fit.
    bool Repack(TArray<FPryorsFieldItem>& Items,int32 Cells);
    // One bit for each cell under a footprint. Zero when it leaves the largest backpack.
    constexpr uint64 CellBits(int32 Cell,int32 Width,int32 Height)
    {
        if (Cell<0 || Cell>=PackLimit || Width<1 || Height<1 || Cell%Columns+Width>Columns || Cell/Columns+Height>PackRows) return 0;
        uint64 Bits=0;
        for (int32 Y=0;Y<Height;++Y) Bits|=((uint64(1)<<Width)-1)<<(Cell+Y*Columns);
        return Bits;
    }
    int32 Used(const TArray<FPryorsFieldItem>& Items);
    // Equal supplies with the same owner share a cell up to this many units.
    int32 StackLimit(uint8 Kind);
    // Rounds in one box of ammunition: what a purchase and a new weapon give. A stack holds several boxes.
    int32 BoxUnits(uint8 Kind);
    // The stack with room for this item: the one under its footprint at Cell, or the first one without a cell.
    int32 FindStack(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell=INDEX_NONE);
    // The stack of the pouch with room for this item, at that space or the first one without a space.
    int32 FindPouchStack(const TArray<FPryorsFieldItem>& Pouch,const FPryorsFieldItem& Item,int32 Cell=INDEX_NONE);
    // Whether the pouch takes this object at this space: an empty one, a stack with room or, inside the pouch, a swap.
    bool CanPouch(const TArray<FPryorsFieldItem>& Pouch,int32 Spaces,const FPryorsFieldItem& Item,int32 Cell);
    // The only other object under this footprint, or zero when there is none or more than one.
    int32 Occupant(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell);
    // Under the seat of a motorcycle, in place of the number of cells of a container.
    inline constexpr int32 SeatCells=-1;
    // Whether the object and the only one under its footprint can trade places. From and To may be the same grid.
    bool CanSwap(const TArray<FPryorsFieldItem>& From,int32 FromCells,const TArray<FPryorsFieldItem>& To,int32 ToCells,
        const FPryorsFieldItem& Item,int32 Cell);
    // The same between a grid and the pouch: each one takes the place of the other.
    int32 PouchOccupant(const TArray<FPryorsFieldItem>& Pouch,const FPryorsFieldItem& Item,int32 Cell);
    bool CanSwapPouch(const TArray<FPryorsFieldItem>& Grid,int32 GridCells,const FPryorsFieldItem& Stored,int32 PouchCell,
        const TArray<FPryorsFieldItem>& Pouch,int32 Spaces,const FPryorsFieldItem& Pouched,int32 GridCell);
    // Two weapons of the same mount, two vests or two pouches.
    bool SameMount(uint8 First,uint8 Second);
    // Adds units to the open stacks first and then to new ones. Nothing changes when they do not all fit.
    bool AddUnits(TArray<FPryorsFieldItem>& Items,uint8 Kind,int32 Units,bool bPersonal,TFunctionRef<int32()> NextId,int32 Cells=Capacity);
    int32 Units(const TArray<FPryorsFieldItem>& Items,uint8 Kind);
    // Takes up to this many units, smallest stack first so cells free up. Returns how many there were.
    int32 TakeUnits(TArray<FPryorsFieldItem>& Items,uint8 Kind,int32 Wanted);
}
