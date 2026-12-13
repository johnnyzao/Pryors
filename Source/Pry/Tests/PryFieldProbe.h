#pragma once

#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryPlayerController;

namespace PryFieldProbe
{
    void Run(APryPlayerController& Controller,const FString& Command);
}
#endif
