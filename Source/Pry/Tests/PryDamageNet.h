#pragma once
#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryCharacter;
struct FPryDamageNet
{
    static bool Enabled();
    static void Tick(APryCharacter& Runner);
    static void ObserveTile(bool Mare,int Tile,double HitAt);
};
#endif
