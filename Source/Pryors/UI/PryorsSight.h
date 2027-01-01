#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;

namespace PryorsSight
{
    // Transparent effects submit their live layers in world centimetres.
    void Puff(UWorld* World,FVector Center,double Radius,double Opacity);
    bool Clear(const APryorsCharacter& Observer,const APryorsCharacter& Target,FVector Eye,FVector Point);
    bool OnScreen(const APryorsCharacter& Target,FVector Eye,FVector Point,int32 Sample);
    bool Body(const APryorsCharacter& Observer,const APryorsCharacter& Target,FVector Eye);
    bool Aimed(const APryorsCharacter& Observer,const APryorsCharacter& Target,FVector Eye,FVector Hit,bool bLocal);
}
