#pragma once

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"

class UAudioComponent;

namespace HeistAudio
{
    using FVoice = TWeakObjectPtr<UAudioComponent>;
    FVoice Play(AActor& Owner, const TCHAR* Id, FVector At, float Fade=0.f);
    void Stop(FVoice& Voice);

    struct FDrill
    {
        FVoice Motor;
        FTimerHandle Start;
        void Run(AActor& Owner, FVector At, bool Restart, bool Initial);
        void Halt(AActor& Owner);
    };
}
