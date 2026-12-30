#pragma once
#include "CoreMinimal.h"

class USkeletalMesh;
namespace PryorsMonstro
{
    bool Apply(const USkeletalMesh& Mesh,TArrayView<FTransform> Pose,bool Raven,float Phase);
    bool Grip(bool Raven,float Phase,FTransform& InHand,float& Tab);
}
