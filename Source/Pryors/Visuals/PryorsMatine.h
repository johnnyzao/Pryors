#pragma once

#include "CoreMinimal.h"

class UWorld;

// The closed drive-in cinema of the lobby, in plain shapes, town surfaces and models the game already has.
// Everything is placed by PryorsMatinePlan.h.
namespace PryorsMatine
{
    // The name on the roof, provisional. Change it here, and its Portuguese in PryorsPortuguese.inl.
    inline const TCHAR* Name() { return TEXT("PIPAS"); }
    // Centimetres in the world: its X runs towards the screen and its Y to the right.
    FVector Point(double X,double Y,double High=0);
    // Paired Development captures use the same executable and camera.
    bool HillBaseline();
    // Owner is written on one of the film cans.
    void Build(UWorld& World,const FString& Owner);
    // Feet of whoever arrives from the basement, facing the screen.
    FTransform Start();
    // Ground under the middle of a parked car, facing the screen.
    FTransform Bay(int32 Index);
}
