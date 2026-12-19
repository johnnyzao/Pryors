#pragma once
#include "CoreMinimal.h"

class USkeletalMesh;
class APryorsCharacter;

namespace PryorsMedkit
{
    bool Apply(const USkeletalMesh& Mesh,TArrayView<FTransform> Pose,double Phase,double Speed);
    bool Props(APryorsCharacter& Owner,bool Active,double Phase);
}
