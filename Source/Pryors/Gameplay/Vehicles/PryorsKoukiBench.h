#pragma once
#include "CoreMinimal.h"

class APryorsCar;
class APryorsPlayerController;
class UWorld;

namespace PryorsKoukiBench
{
    inline const TCHAR* Action(bool bParked) { return bParked ? TEXT("Frame car") : TEXT("Park your Kouki here"); }
    bool InCircle(FVector Position,FVector& Target);
    void DrawCircles(UWorld& World,FVector Position);
    bool CanUse(APryorsPlayerController& PC,APryorsCar& Car);
    // The own Kouki that is parked and empty in the workshop, or null.
    APryorsCar* Nearest(APryorsPlayerController& PC);
    bool Open(APryorsPlayerController& PC);
}
