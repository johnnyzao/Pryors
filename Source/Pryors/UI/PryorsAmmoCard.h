#pragma once
#include "CoreMinimal.h"

class APryorsCharacter;

struct FPryorsAmmoCard
{
    int32 Loaded=0,Capacity=0;
    float Reload=-1.f,ReloadRemaining=0.f;
    // Rounds in the backpack. INDEX_NONE where reloading is free.
    int32 Reserve=INDEX_NONE;

    bool Low() const { return Loaded<=FMath::Min(3,Capacity/4); }
    int32 Behind() const { return Reserve<0 ? Capacity : Reserve; }

    static FPryorsAmmoCard For(const APryorsCharacter& Player,int32 Design);
};
