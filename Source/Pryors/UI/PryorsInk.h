#pragma once

#include "CoreMinimal.h"
#include "PryorsPaper.h"

// PRYORS menus, direction Ink, chosen on 26 December 2026: black and bone, and whatever is chosen gets painted.
// Units are 1280 by 720.
namespace PryorsInk
{
    // Ink: background and the letters on bone. Wet: paint nobody chose. Bone: text and choice. Steel: secondary text.
    // Danger is only for loss and errors.
    inline const FLinearColor Ink=PryorsPaper::RGB(0x0F0D0C), Wet=PryorsPaper::RGB(0x1B1816), Bone=PryorsPaper::RGB(0xE2DCD0),
        Steel=PryorsPaper::RGB(0xA39F96), Danger=PryorsPaper::RGB(0xC24A38);

    // Paint runs below its button, Stroke underlines a word, Dab marks a small thing, Key lies behind the letter of a key.
    // Brush is one dry pass over a whole name, on paper and on tape. Star and Loop are the symbols of the store.
    enum class EMark : int32 { Paint, Stroke, Dab, Key, Logo, Brush, Star, Loop };

    // The finished PRYORS lettering keeps its own colours. Height for a width.
    constexpr float LogoRatio=672.f/1572.f;

    // White mask of a mark, for the match canvas. Null when the game has no texture for it.
    UTexture2D* Texture(EMark Mark);
    // The same mark for a page with its own pen.
    FSlateBrush Picture(EMark Mark);
    // Text of the game written in capitals, back to a capital at the start of each sentence. Never for names of players.
    FString Calm(const FString& Text);
    // Loads the textures ahead of the first frame that draws them.
    void Warm();
    // White masks take the colour. Across and Down, 0 to 1, let the paint arrive from the left or from the top.
    void Stamp(const PryorsPaper::FPaper& Paper,EMark Mark,float X,float Y,float W,float H,FLinearColor Color,float Across=1,float Down=1);
    // The logo by its lower left corner.
    void Logo(const PryorsPaper::FPaper& Paper,float X,float Bottom,float W,float Alpha=1);
}
