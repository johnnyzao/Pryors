#pragma once
#include "CoreMinimal.h"

namespace PryorsFieldGrid
{
    // Inventory texture IDs. Gold already belongs to the heist economy.
    inline constexpr uint8 GoldBar=130, SilverBar=254;
    inline constexpr uint8 BankKinds[]={88,89,90,91,92,93,94,95,96,97,98,99,148,149,150,151,152,153,68,69,77,78};
    inline constexpr int32 BankIndex(int32 Kind)
    {
        for (int32 I=0; I<int32(UE_ARRAY_COUNT(BankKinds)); ++I)
            if (BankKinds[I]==Kind) return I;
        return INDEX_NONE;
    }
    inline constexpr bool IsBankCollectible(int32 Kind) { return BankIndex(Kind)!=INDEX_NONE; }
    inline constexpr bool IsUnpricedBankItem(int32 Kind)
    {
        return Kind==SilverBar || IsBankCollectible(Kind);
    }
    inline constexpr bool IsBullion(int32 Kind) { return Kind==GoldBar || Kind==SilverBar; }
}
