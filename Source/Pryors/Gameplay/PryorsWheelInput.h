#pragma once

#include "PryorsKeys.h"

// Contextual cycling only owns an unassigned wheel direction. Fast move
// is contextual too and is already consumed by the open inventory.
inline bool PryorsCanCycleWithWheel(const FKey& Key)
{
    for (int32 I=0;I<PryorsKeys::Count;++I)
    {
        const auto Action=EPryorsAction(I);
        if (Action!=EPryorsAction::FastMove && Action!=EPryorsAction::NextItem && Action!=EPryorsAction::PreviousItem && PryorsKeys::Is(Action,Key)) return false;
    }
    return true;
}
