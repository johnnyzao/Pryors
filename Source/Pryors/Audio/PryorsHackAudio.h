#pragma once

#include "CoreMinimal.h"

// Sounds of the hacking screen, only for the player who hacks. Bank Assets/Shared/Audio/Hack, and Gate for the box of a gate.
namespace PryorsHackAudio
{
    enum class ECue : uint8 { Hit, Miss, Break, BoxHit, BoxMiss };
    void Play(const UObject* Owner,ECue Cue);
}
