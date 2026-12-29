#pragma once
#include "CoreMinimal.h"
#include "PryorsHUDViews.h"

namespace PryorsPaperMap
{
    void Reset(const APryorsPlayerController& PC);
    void Input(APryorsPlayerController& PC, APryorsCharacter& Player, FKey Key, EInputEvent Event, bool Ping);
    void Draw(const PryorsHUDCanvas::FHUDShapes& B, const APryorsCharacter& Player, APryorsPlayerController& PC,
        const PryorsHUDCanvas::FObjective& Target, const PryorsHUDCanvas::FTeamOverlay& Team);
    FVector2D Probe(int32 W,int32 H,double U,double V);
}
