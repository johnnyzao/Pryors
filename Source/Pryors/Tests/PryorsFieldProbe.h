#pragma once

#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryorsPlayerController;
class APryorsCharacter;

namespace PryorsFieldProbe
{
    bool PrepareCombatKit(APryorsPlayerController& Controller,APryorsCharacter& Runner,int32 Choice);
    bool ExerciseSafe(APryorsPlayerController& Controller);
    bool SafeStroke(APryorsPlayerController& Controller,int32 Step);
    void Run(APryorsPlayerController& Controller,const FString& Command);
}
#endif
