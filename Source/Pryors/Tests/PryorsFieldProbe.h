#pragma once

#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryorsPlayerController;
class APryorsCharacter;
class APryorsFieldCache;

namespace PryorsFieldProbe
{
    int32 OpenBag(APryorsPlayerController& Controller,APryorsFieldCache* Bag);
    bool PrepareCombatKit(APryorsPlayerController& Controller,APryorsCharacter& Runner,int32 Choice);
    bool ExerciseSafe(APryorsPlayerController& Controller);
    bool SafeStroke(APryorsPlayerController& Controller,int32 Step);
    void Run(APryorsPlayerController& Controller,const FString& Command);
}
#endif
