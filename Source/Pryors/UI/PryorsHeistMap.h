#pragma once

struct FPryorsChart;
class APryorsCharacter;
class APryorsPlayerController;

namespace PryorsHUDCanvas
{
    struct FBruma;
    void ResetHeistMap(const APryorsPlayerController& PC);
    bool ClickHeistMap(const FPryorsChart& Chart,const APryorsCharacter& Player,
        APryorsPlayerController& PC,float MouseX,float MouseY);
    void DrawHeistMap(const FBruma& B,const FPryorsChart& Chart,
        const APryorsCharacter& Player,const APryorsPlayerController& PC);
}
