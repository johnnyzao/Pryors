#pragma once

#include "PryorsLocalCommerce.h"
#include "PryorsCar.h"

namespace PryorsSC
{
    bool CanWearPryors(const FCommerce* Wallet = nullptr);

    // Keep the original asset name and replicated index. A selection is never a grant.
    inline bool BundleSkin(int32 Index)
    {
        const auto Skins = APryorsCar::Skins();
        if (Index <= 0 || !Skins.IsValidIndex(Index)) return false;
        const FName Asset(Skins[Index].Asset);
        return Asset == TEXT("breakout") || Asset == TEXT("pryorssturm");
    }

    // A listen host's local purchase must not be lent to an unverified remote player.
    inline int32 WearableSkin(int32 Index, int32 Variant, bool bLocal = true, const FCommerce* Wallet = nullptr)
    {
        const int32 Fit = APryorsCar::FitSkin(Index, Variant);
        if (BundleSkin(Fit) && (!bLocal || !CanWearPryors(Wallet))) return 0;
        return Fit;
    }
}
