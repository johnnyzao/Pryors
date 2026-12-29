#pragma once
#include "CoreMinimal.h"
#include "PryorsHUDViews.h"

namespace PryorsPaperMap
{
    UTexture2D* MiniChart(const APryorsPlayerController& PC);
    void MiniPaper(const PryorsHUDCanvas::FHUDShapes& B,const APryorsPlayerController& PC,
        float L,float T,float W,float H,float Opacity);
    void DrawMiniLocations(const PryorsHUDCanvas::FHUDShapes& B,const APryorsCharacter& Player,
        const APryorsPlayerController& PC,TFunctionRef<FVector2D(const FVector&)> Project,
        TFunctionRef<bool(const FVector2D&)> Inside,float Rotation,float Opacity);
    void Reset(const APryorsPlayerController& PC);
    void Input(APryorsPlayerController& PC, APryorsCharacter& Player, FKey Key, EInputEvent Event, bool Ping);
    void Draw(const PryorsHUDCanvas::FHUDShapes& B, const APryorsCharacter& Player, APryorsPlayerController& PC,
        const PryorsHUDCanvas::FObjective& Target, const PryorsHUDCanvas::FTeamOverlay& Team);
    FVector2D Probe(int32 W,int32 H,double U,double V);
}
