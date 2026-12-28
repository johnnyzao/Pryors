#pragma once
#include "CoreMinimal.h"
#include "PryorsFFAScene.h"

class APryorsCharacter;
class APryorsGameMode;

namespace PryorsArena
{
    enum EAction : int32 { Kit, Drive, Walk, Repeat, Vendor, Loot, Sell, Deposit, None };
    int32 Spot(const APryorsCharacter& Runner);
    bool Active(const UWorld* World);
    bool Protected(const APryorsCharacter& Runner);
    EAction Near(const APryorsCharacter& Runner);
    FTransform ShopStart(int32 Index);
    void Step(APryorsGameMode& Game);
}
