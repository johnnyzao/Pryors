#pragma once

#include "CoreMinimal.h"

enum class EPryorsCue : uint8 { Steps, Car, Motorcycle, Gunfire, Frag, Flash, Smoke, Gas, Explosion,
    Glass, Door, Drawer, Crash, Tyre, Siren, Count };

struct FPryorsArc
{
    TWeakObjectPtr<const AActor> Source;
    EPryorsCue Kind;
    FVector Point;
    double Start, Last;
    float Range;

    static void Emit(const AActor& Source, EPryorsCue Kind, FVector Point, float Range);
};
