#pragma once
#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryorsCharacter;
struct FPryorsDamageNet
{
    static bool Enabled();
    static void Tick(APryorsCharacter& Runner);
    static void ObserveTile(bool Mare,int Tile,double HitAt);
};
#endif
