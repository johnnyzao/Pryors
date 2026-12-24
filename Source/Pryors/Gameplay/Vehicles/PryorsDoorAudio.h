#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace PryorsDoorAudio
{
    inline constexpr float Reach = 2500.f;
    void Play(UWorld* World, const FVector& Position, bool bOpening = false);
}
