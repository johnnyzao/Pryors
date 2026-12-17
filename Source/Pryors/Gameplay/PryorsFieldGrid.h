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

    bool operator==(const FPryorsFieldItem& Other) const
    {
        return Id==Other.Id && Kind==Other.Kind && Cell==Other.Cell && bPersonal==Other.bPersonal &&
            StoredArmor==Other.StoredArmor;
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
    inline bool IsUtility(uint8 K) { return K>=UtilityBase && K<UtilityBase+7; }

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
    bool IsVest(uint8 Kind);
    // The item keeps its footprint. Internal moves can ignore only the departing item.
    bool CanPlace(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 Cell,int32 IgnoreId=0);
    int32 FirstFit(const TArray<FPryorsFieldItem>& Items,const FPryorsFieldItem& Item,int32 IgnoreId=0);
    bool Insert(TArray<FPryorsFieldItem>& Items,FPryorsFieldItem Item,int32 Cell=INDEX_NONE);
    int32 Used(const TArray<FPryorsFieldItem>& Items);
}
