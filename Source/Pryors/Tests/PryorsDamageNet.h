#pragma once
#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryorsCharacter;
struct FPryorsDamageNet
{
    static bool Enabled();
    static void Tick(APryorsCharacter& Runner);
    static void TickTyres(APryorsCharacter& Runner);
    static void TickRespawn(APryorsCharacter& Runner);
    static void ProbeRims(UWorld* World);
    static void ObserveTile(float Share,int Tile,double HitAt);
};
#endif
