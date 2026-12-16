#pragma once

#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryorsPlayerController;

namespace PryorsFieldProbe
{
    void Run(APryorsPlayerController& Controller,const FString& Command);
}
#endif
