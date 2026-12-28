#pragma once

#include "PryorsMenuPen.h"
#include "PryorsHUDText.h"
#include "PryorsInk.h"

// The key of every prompt, direction Ink, chosen by the player on 26 December 2026: a dab of bone paint that runs, with the
// letter in ink. A held key has a stroke under it instead of the running paint. Tools/build_key_art.py paints the texture.
namespace PryorsKeyArt
{
    // The pieces of a key, for a page with its own pen. They overlap in nothing. On paper the key is inverted: tint the
    // pieces with ink and write the letter in bone.
    struct FSlice { float X,Y,W,H; FBox2f UV; };
    UTexture2D* Art();
    TArray<FSlice,TInlineAllocator<4>> Slices(float X,float Mid,float W,float H,bool bHeld=false);

    // X is the left edge of the key and Mid its middle. Alpha also fades the letter.
    void Key(const PryorsHUDCanvas::FHUDText& B,float X,float Mid,float W,float H,float Px,const FString& Name,float Alpha=1,bool bHeld=false);
    void Key(const PryorsPaper::FPaper& P,float X,float Mid,float W,float H,float Px,const FString& Name,float Alpha=1,bool bHeld=false);

    // Key and action over the menu room, on its 1280 scale. Centred on X inside the margins, or ending at X.
    void Caption(const PryorsMenuPen::FPen& Pen,float X,float Mid,const FString& Name,const TCHAR* What,bool bCentre,float Alpha);
}
