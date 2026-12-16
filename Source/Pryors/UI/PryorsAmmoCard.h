#pragma once
#include "CoreMinimal.h"

class APryorsCharacter;
namespace PryorsHUDCanvas { struct FClay; }

struct FPryorsAmmoCard
{
    int32 Loaded=0,Capacity=0;
    float Reload=-1.f;

    static FPryorsAmmoCard For(const APryorsCharacter& Player,int32 Design);
    void Draw(const PryorsHUDCanvas::FClay& Board,const FString& Name,float X,float Bottom,
        float Width,bool Active,float Scale=1.f) const;
};
