#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
struct FReferenceSkeleton;

namespace PryorsBoxingPose
{
    void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const APryorsCharacter& Runner,double Weight);
}
