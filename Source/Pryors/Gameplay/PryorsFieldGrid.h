#pragma once

#include "CoreMinimal.h"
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
    UPROPERTY() uint8 Count=1;

    bool operator==(const FPryorsFieldItem& Other) const
    {
        return Id==Other.Id && Kind==Other.Kind && Cell==Other.Cell && bPersonal==Other.bPersonal &&
            StoredArmor==Other.StoredArmor && Rarity==Other.Rarity && Count==Other.Count;
    }
};

namespace PryorsFieldGrid
{
    inline constexpr uint8 WeaponBase=32, Silk=64, Watch=65, Case=66;
    inline constexpr int32 Columns=6, Rows=5, Capacity=Columns*Rows;

    inline constexpr uint8 UtilityBase=70;
    int32 HotbarSize(int32 Pack);
    bool AcceptsShortcut(int32 Cell,uint8 Kind);
    int32 FreeShortcut(const TArray<int32>& Keys,uint8 Kind);
    bool CanBindShortcut(const TArray<int32>& Keys,const TArray<FPryorsFieldItem>& Pack,
        const TArray<FPryorsFieldItem>& Equipment,const FPryorsFieldItem& Item,int32 Cell);
    // An item still inside an open container: it goes to the backpack first, then takes the key. Weapons must be equipped.
    bool CanTakeToShortcut(const TArray<int32>& Keys,const TArray<FPryorsFieldItem>& Pack,
        const FPryorsFieldItem& Item,int32 Cell);
    inline bool IsUtility(uint8 K) { return K>=UtilityBase && K<UtilityBase+7; }

    // Worst to best. Weapons can drop in several rarities; the rarity changes the damage, not the model.
    enum ERarity : uint8 { Common, Uncommon, Rare, Epic, Covert, Legendary, RarityCount };
    // Lowest rarity a weapon design can have: the sniper (Crag) starts at Covert, the rifles (Dune, Breaker)
    // at Epic and every other weapon at Common. All reach Legendary.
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
    bool Valid(uint8 Kind);
    bool IsWeapon(uint8 Kind);
    // Pistols (Ember, Anchor) go to the secondary mount and hotbar slot 2; every other weapon to slot 1.
    bool IsPistol(uint8 Kind);
    bool IsVest(uint8 Kind);
    // The item keeps its footprint. Internal moves can ignore only the departing item.
    bool CanPlace(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell,int32 IgnoreId=0);
    int32 FirstFit(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 IgnoreId=0);
    bool Insert(TArray<FPryorsFieldItem>& Items,FPryorsFieldItem Item,int32 Cell=INDEX_NONE);
    int32 Used(const TArray<FPryorsFieldItem>& Items);
    // Equal supplies with the same owner share a cell up to this many units.
    int32 StackLimit(uint8 Kind);
    // The stack with room for this item: the one under its footprint at Cell, or the first one without a cell.
    int32 FindStack(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell=INDEX_NONE);
}
