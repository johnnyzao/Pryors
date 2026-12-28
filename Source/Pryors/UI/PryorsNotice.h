#pragma once

#include "PryorsHUDPen.h"
#include "PryorsInk.h"

class SWidget;

// Every loose notice of the game, proposal 1 "Traço", chosen by the player on 26 December 2026: bone letters straight over the
// scene, with no band, box or plate. A refusal has a rust cross before it and danger a rust stroke of paint under its first line.
// Units are those of the HUD, 1600 by 900, also in Slate, where the 1280 by 720 of the menus is converted here.
namespace PryorsNotice
{
    enum class EKind : uint8 { Info, Refusal, Danger };

    // The lettering of the notices is chosen here and nowhere else.
    inline constexpr PryorsType::EFace Face=PryorsType::EFace::Name;
    // Lighter than the danger of the menus, because it is written straight over the scene.
    inline const FLinearColor Rust=PryorsPaper::RGB(0xDE5C44);
    // Pixels of the first line, of the next step under it and of a refusal.
    inline constexpr float HeadPx=26,NextPx=22,SmallPx=20,Limit=900;

    // Widest line of a message, in HUD units.
    float Width(const FString& Message,EKind Kind=EKind::Info);

    // " / " separates what happened from the next step. X is the centre and Y the middle of the first line.
    void Show(const PryorsHUDCanvas::FHUDText& B,EKind Kind,const FString& Message,float X,float Y,float Alpha=1);
    void Show(const PryorsPaper::FPaper& P,EKind Kind,const FString& Message,float X,float Y,float Alpha=1);

    // The same notice at the top of a screen that has no HUD.
    TSharedRef<SWidget> Banner(EKind Kind,const FString& Message);
}
