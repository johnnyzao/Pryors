#pragma once
#include "CoreMinimal.h"

class APryorsCar;
class APryorsPlayerController;
class UWorld;

struct FPryorsInteractionRay;

namespace PryorsCarBench
{
    bool AtBench(FVector Position,const FPryorsInteractionRay& Ray,FVector& Target);
    bool BehindCar(UWorld& World,const FPryorsInteractionRay& Ray,FVector Target);
    bool CanUse(APryorsPlayerController& PC,APryorsCar& Car);
    // The nearest owned car that is parked and empty in the workshop, or null.
    APryorsCar* Nearest(APryorsPlayerController& PC);
    bool Open(APryorsPlayerController& PC);
}
