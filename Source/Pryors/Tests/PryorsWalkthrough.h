#pragma once

class APryorsCharacter;
class APryorsGameState;
class APlayerController;
namespace PryorsWalkthrough
{
    void Tick(APryorsCharacter& Runner);
    void TickLocomotion(APryorsCharacter& Runner,APlayerController& PC,const APryorsGameState& GS);
}
