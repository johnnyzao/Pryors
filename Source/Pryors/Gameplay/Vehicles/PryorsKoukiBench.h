#pragma once
#include "CoreMinimal.h"

class APryorsCar;
class APryorsPlayerController;
class UWorld;

namespace PryorsKoukiBench
{
    bool InCircle(FVector Position,FVector& Target);
    void DrawCircles(UWorld& World,FVector Position);
    bool CanUse(APryorsPlayerController& PC,APryorsCar& Car);
    // The own Kouki that is parked and empty in the workshop, or null.
    APryorsCar* Nearest(APryorsPlayerController& PC);
    bool Open(APryorsPlayerController& PC);
}
