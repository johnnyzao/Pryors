#pragma once

#include "CoreMinimal.h"
#include "PryorsTownLootRules.h"

namespace PryorsJewellerStock
{
    // Variants share an inventory kind. Keep the display index when placing a specific mesh.
    enum ENames : uint8
    {
        Ring, Watch, Necklace, Diamonds, WindowBust, CashBrick, CashStack, GoldBar, Coins, Statuette,
        ShelfWatch, ShelfNecklace, CaseRing, CaseWatch, CaseNecklace, Perfume, LooseDiamonds, GoodCount
    };

    struct FGood
    {
        int32 Kind;
        const TCHAR* Path;
        // Depth, width, height in cm after the mesh faces +X. Scale is uniform.
        FVector Size;
        double Scale = 1;
        // Add Yaw to the display heading, then rotate Offset by that final angle
        // and add it to the desired bottom centre. Offset already includes Scale.
        FVector Offset{0,0,0};
        double Yaw = 0;
    };

    inline const FGood Goods[] = {
        {PryorsTownLoot::Ring, TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerRing.SM_JewellerRing"),
            {9.3,9.8,8.526}},
        {PryorsTownLoot::Watch, TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerWatch.SM_JewellerWatch"),
            {13,13,11.42}},
        {PryorsTownLoot::Necklace, TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerNecklace.SM_JewellerNecklace"),
            {19.5,19.6,13.422}},
        {PryorsTownLoot::Diamonds, TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerDiamonds.SM_JewellerDiamonds"),
            {13.161,12.42,12.231}},
        {PryorsTownLoot::Necklace, TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerWindowBust.SM_JewellerWindowBust"),
            {20.877,34.44,45.98}},

        {PryorsTownLoot::Cash, TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick.SM_CashBrick"),
            {12.441,7.3355,9}, 1, {-0.0212,-0.0011,0}},
        {PryorsTownLoot::Cash, TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack.SM_CashStack"),
            {12.1935,7.22,1.8}, 1, {0.0065,0,0}},

        // The trophy shelf uses centre pivots and faces +Y.
        {PryorsTownLoot::GoldBar, TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfGold.SM_ShelfGold"),
            {11.4027,25.5008,3.67}, 1, {0,0,1.835}, -90},
        {PryorsTownLoot::Coins, TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfCoins.SM_ShelfCoins"),
            {14.9078,15.2101,4.6741}, 1, {0,0,2.3371}, -90},
        {PryorsTownLoot::Statuette, TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfStatuette.SM_ShelfStatuette"),
            {12.5381,21.9721,24.2095}, 1, {0,0,12.1048}, -90},
        {PryorsTownLoot::Watch, TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfWatch.SM_ShelfWatch"),
            {10.3904,13.0079,10.3578}, 1, {0,0,5.1789}, -90},
        {PryorsTownLoot::Necklace, TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfNecklace.SM_ShelfNecklace"),
            {7.613,18.9,24.2519}, 1, {0,0,12.126}, -90},

        // For a fitted display use the JewelCase transform on all three parts.
        // Their individual offsets below are for loose placement only.
        {PryorsTownLoot::Ring, TEXT("/Game/Pryors/Environments/Interiors/LegendaryValuables/SM_Valuables_Ring.SM_Valuables_Ring"),
            {0.8,2.88,3.195}, 1, {0,-0.17,-2.6}},
        {PryorsTownLoot::Watch, TEXT("/Game/Pryors/Environments/Interiors/LegendaryValuables/SM_Valuables_Watch.SM_Valuables_Watch"),
            {13.476,4.65,6.646}, 1, {0,-9.095,-0.663}},
        {PryorsTownLoot::Necklace, TEXT("/Game/Pryors/Environments/Interiors/LegendaryValuables/SM_Valuables_Necklace.SM_Valuables_Necklace"),
            {14.16,6.648,0.48}, 1, {0.88,9.03,-4.58}},
        {PryorsTownLoot::Perfume, TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Perfume.SM_ShelfGoods_Perfume"),
            {3.4,5.6,10}},
        // Use the DiamondStand transform when fitted to its support.
        {PryorsTownLoot::Diamonds, TEXT("/Game/Pryors/Environments/PurpleJeweller/Goods/SM_PJ_Diamonds.SM_PJ_Diamonds"),
            {8.0369,11.452,3.9562}, 1, {0,-0.3612,-4.5212}, 90}
    };
    static_assert(UE_ARRAY_COUNT(Goods) == GoodCount);

    inline const FGood* Find(int32 Kind)
    {
        for (const FGood& Good : Goods)
            if (Good.Kind == Kind) return &Good;
        return nullptr;
    }

    enum EFixtures : uint8 { ShopShelf, SmallSafe, LargeSafe, JewelCase, DiamondStand, FixtureCount };

    // ShopShelf clear span is X [-20.7,23], Y [-52,52]. Safes here are closed.
    // Interactive ones use furniture models 7 and 8 for the moving lock and door.
    inline constexpr double ShelfTops[] = {11,38,74.3,110.7,147.1};
    inline const FGood Fixtures[] = {
        {INDEX_NONE, TEXT("/Game/Pryors/Environments/Interiors/SM_ShopShelf.SM_ShopShelf"), {48,110,182}},
        {INDEX_NONE, TEXT("/Game/Pryors/Environments/Interiors/SM_SmallSafe.SM_SmallSafe"), {38,48,38}},
        {INDEX_NONE, TEXT("/Game/Pryors/Environments/Interiors/SM_LargeSafe.SM_LargeSafe"), {82,95,148}},
        {INDEX_NONE, TEXT("/Game/Pryors/Environments/Interiors/LegendaryValuables/SM_Valuables_Case.SM_Valuables_Case"),
            {23.1904,30,24.1173}, 1, {2.0102,0,0}},
        {INDEX_NONE, TEXT("/Game/Pryors/Environments/PurpleJeweller/Goods/SM_PJ_DiamondsStand.SM_PJ_DiamondsStand"),
            {16.06,18.06,9.2611}, 1, {0,0,0}, 90}
    };
    static_assert(UE_ARRAY_COUNT(Fixtures) == FixtureCount);
}
