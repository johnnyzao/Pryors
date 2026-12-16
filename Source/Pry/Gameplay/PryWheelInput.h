#pragma once

#include "PryKeys.h"

// Contextual cycling only owns an unassigned wheel direction. Fast move
// is contextual too and is already consumed by the open inventory.
inline bool PryCanCycleWithWheel(const FKey& Key)
{
    for (int32 I=0;I<PryKeys::Count;++I)
    {
        const auto Action=EPryAction(I);
        if (Action!=EPryAction::FastMove && Action!=EPryAction::NextItem && Action!=EPryAction::PreviousItem && PryKeys::Is(Action,Key)) return false;
    }
    return true;
}
