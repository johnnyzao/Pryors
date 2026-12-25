#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace PryorsDoorAudio
{
    inline constexpr float Reach(bool bOpening) { return bOpening ? 2500.f : 4000.f; }
    void Play(UWorld* World, const FVector& Position, bool bOpening = false);
}
