#pragma once

#include "CoreMinimal.h"

class APryorsPlayerController;
class UTexture2D;

namespace PryorsLobbyMedia
{
    // Only the explicit interaction key starts a take. The tape never leaves this process.
    void Photograph(APryorsPlayerController& PC);
    void Tape(APryorsPlayerController& PC);
    FString TapePrompt();
    float PhotoSeconds();
    float RecordingSeconds();
    bool Playing();
    UTexture2D* RecentPhoto();
    UTexture2D* WallPhoto();
    void Tick(APryorsPlayerController& PC,float Dt);
    void Stop();
}
