#pragma once

struct FPryorsChart;
class APryorsCharacter;
class APryorsPlayerController;

namespace PryorsHUDCanvas
{
    struct FHUDShapes;
    void ResetHeistMap(const APryorsPlayerController& PC);
    bool ClickHeistMap(const FPryorsChart& Chart,const APryorsCharacter& Player,
        APryorsPlayerController& PC,float MouseX,float MouseY);
    void DrawHeistMap(const FHUDShapes& B,const FPryorsChart& Chart,
        const APryorsCharacter& Player,const APryorsPlayerController& PC);
}
