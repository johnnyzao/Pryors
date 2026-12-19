#pragma once
#include "CoreMinimal.h"

class APryorsCharacter;

// The empty case each shot throws out of the weapon. Cosmetic and local to each screen: nothing here is replicated.
namespace PryorsCasings
{
    // Port: where the weapon throws the case. Right: the side it leaves by.
    void Eject(const APryorsCharacter& Shooter,const FVector& Port,const FVector& Right,int32 Design);
    // Cases of this runner still on screen.
    int32 Count(const APryorsCharacter& Shooter);
}
