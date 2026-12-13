#pragma once
#include "CoreMinimal.h"

class APryCharacter;
namespace PryHUDCanvas { struct FClay; }

struct FPryAmmoCard
{
    int32 Loaded=0,Capacity=0;
    float Reload=-1.f;

    static FPryAmmoCard For(const APryCharacter& Player,int32 Design);
    void Draw(const PryHUDCanvas::FClay& Board,const FString& Name,float X,float Bottom,
        float Width,bool Active,float Scale=1.f) const;
};
