#pragma once

class APryCharacter;
class APryGameState;
class APlayerController;
namespace PryWalkthrough
{
    void Tick(APryCharacter& Runner);
    void TickLocomotion(APryCharacter& Runner,APlayerController& PC,const APryGameState& GS);
}
