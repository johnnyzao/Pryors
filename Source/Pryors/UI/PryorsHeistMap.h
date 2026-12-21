#pragma once

struct FPryorsChart;
class APryorsCharacter;
class APryorsPlayerController;

namespace PryorsHUDCanvas
{
    struct FHaze;
    void ResetHeistMap(const APryorsPlayerController& PC);
    bool ClickHeistMap(const FPryorsChart& Chart,const APryorsCharacter& Player,
        APryorsPlayerController& PC,float MouseX,float MouseY);
    void DrawHeistMap(const FHaze& B,const FPryorsChart& Chart,
        const APryorsCharacter& Player,const APryorsPlayerController& PC);
}
