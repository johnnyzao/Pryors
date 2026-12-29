#pragma once
#include "CoreMinimal.h"
#include "PryorsFFAScene.h"

class APryorsCharacter;
class APryorsGameMode;

namespace PryorsArena
{
    constexpr int32 BuyerPriceList=1;
    enum EAction : int32 { Kit, Drive, Walk, Repeat, Vendor, Collect, Sell, Deposit, None };
    void StartRefills(UWorld& World);
    int32 BuyerAt(const APryorsCharacter& Runner);
    bool Active(const UWorld* World);
    bool Protected(const APryorsCharacter& Runner);
    EAction Near(const APryorsCharacter& Runner);
    FTransform ShopStart(int32 Index);
    void Step(APryorsGameMode& Game);
}
