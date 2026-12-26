#pragma once

#include "CoreMinimal.h"
#include "PryorsHaze.h"

// PRYORS colours, direction Ink, chosen on 26 December 2026.
namespace PryorsInk
{
    // Ink: background and the letters on bone. Wet: paint nobody chose. Bone: text and choice. Steel: secondary text.
    // Danger is only for loss and errors.
    inline const FLinearColor Ink=PryorsHaze::RGB(0x0F0D0C), Wet=PryorsHaze::RGB(0x1B1816), Bone=PryorsHaze::RGB(0xE2DCD0),
        Steel=PryorsHaze::RGB(0xA39F96), Danger=PryorsHaze::RGB(0xC24A38);
}
