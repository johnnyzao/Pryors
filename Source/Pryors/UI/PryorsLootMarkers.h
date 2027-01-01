#pragma once

#include "CoreMinimal.h"
#include "PryorsHUDShapes.h"

class APryorsCharacter;
class APryorsGameState;
class APryorsPlayerController;

namespace PryorsLootMarkers
{
    void Draw(const PryorsHUDCanvas::FHUDShapes& Board, const APryorsPlayerController& PC,
        const APryorsCharacter& Runner, const APryorsGameState& GS);
}
