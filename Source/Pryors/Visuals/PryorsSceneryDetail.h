#pragma once

#include "Containers/ArrayView.h"

class AActor;

namespace PryorsSceneryDetail
{
    // Call once after adding the last instance to the scenery actor.
    void Register(AActor& Owner);
    void Register(TConstArrayView<AActor*> Owners);
}
