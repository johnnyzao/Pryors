#pragma once

#include "CoreMinimal.h"
#include "Layout/Geometry.h"
#include "Rendering/DrawElements.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"
#include "PryorsCrosshair.h"
#include "PryorsFonts.h"
#include "PryorsSettings.h"
#include "PryorsSettingsPlane.h"

class UTexture2D;
namespace PryorsSettingsPanel { struct FPanel; }

// Draws the face of the electrical panel, the same for the wall of the basement and for the match.
// Assets/Interface/Menu/Basement/Settings has the pictures and Docs/Identity/Menu.md the page.
namespace PryorsSettingsBoard
{
    enum EPart : uint8
    {
#define PANEL_PART(Name,...) Name,
#include "PryorsSettingsParts.inl"
#undef PANEL_PART
        PartCount
    };
    struct FPart
    {
        uint8 Sheet;
        FBox2D Pixels;
        FBox2D Place;       // on the plane, or around the middle of a loose piece
    };
    const FPart& PartOf(EPart Part);

    inline FLinearColor RGB(uint32 Hex) { return FLinearColor::FromSRGBColor(FColor(uint8(Hex>>16),uint8(Hex>>8),uint8(Hex))); }
    inline const FLinearColor Ink=RGB(0x17140F),Faded=RGB(0x53462C),Cream=RGB(0xEADFCA);

    // Pictures of the page, in memory only while it is in use.
    class FPictures
    {
    public:
        explicit FPictures(bool bInMatch);
        const FSlateBrush* Brush(EPart Part) const { return &Brushes[Part]; }
        // Painted paper with the light of its place on the panel.
        FSlateBrush Paper(const FBox2D& Place) const;
        const bool bMatch;
    private:
        TArray<TStrongObjectPtr<UTexture2D>> Kept;
        FSlateBrush Brushes[PartCount];
        FSlateBrush Sheet;
    };

    // Everything is placed in units of the panel. Pieces on the same Z never lie on each other.
    struct FPen
    {
        FPen(const FGeometry& InGeometry,float InScale,FVector2f InOrigin,FSlateWindowElementList& InOut,int32 InLayer,const FPictures& InPictures);

        void Z(int32 Height) { Layer=Base+Height; Top=FMath::Max(Top,Layer); }
        // Turns what follows around a point, like paper stuck by hand.
        void Tilt(float Degrees,FVector2D Pivot);
        void Flat();

        void Part(EPart Piece,float Light=1,float Alpha=1);
        void PartAt(EPart Piece,double X,double Y,float Light=1,float Alpha=1);
        void PartIn(EPart Piece,const FBox2D& Place,float Light=1,float Alpha=1);
        void Fill(const FBox2D& R,FLinearColor Color,float Round=0,FLinearColor Edge=FLinearColor::Transparent,float EdgeWide=0,float Degrees=0);
        void Gradient(const FBox2D& R,FLinearColor Up,FLinearColor Down);
        // Triangles in units of the panel.
        void Mesh(const TArray<PryorsCrosshair::FVertex>& Points);
        void Clip(const FBox2D& R);
        void EndClip();
        // Text already in the language of the player. Y is the middle of the capitals; Align 0 starts at X and 1 ends there.
        void Word(PryorsType::EFace Face,double X,double Y,float Px,const FString& Text,FLinearColor Color,float Align=0,float Degrees=0);
        // Lines from Y down. Returns the height used.
        float Block(PryorsType::EFace Face,double X,double Y,float Wide,float High,float Px,float LineHigh,const FString& Text,FLinearColor Color,bool bMiddle=false);
        // One dry pass of the brush over a place, and the thin stroke of a chosen frame.
        void Paint(const FBox2D& R,FLinearColor Color,float Degrees=0);
        void Frame(const FBox2D& R,float Gap,float Wide);
        // The key of every prompt, by its left edge. On paper it is inverted: ink paint and a bone letter.
        void Key(double X,double Y,float Wide,float High,float Px,const FString& Text,bool bPaper,float Light=1);
        // Painted paper with a name. The chosen one is covered with ink and its letters are bone.
        void Tag(const FBox2D& R,const FString& Text,float Px,bool bOn,float Degrees=0,float Left=-1);
        void KeyCap(double X,double Y,const FString& Text);

        static float Width(PryorsType::EFace Face,float Px,const FString& Text);
        // The size that keeps the text inside a width.
        static float Fit(PryorsType::EFace Face,float Px,const FString& Text,float Limit);
        // Light of the lamp at a point of the plane, from 0 to 1, as a share of white paper.
        float Light(double X,double Y) const;
        // How a loose piece photographed in one place looks in another.
        float LightOf(EPart Piece,double X,double Y) const;

        const FGeometry& Geometry;
        const float Scale;
        const FVector2f Origin;
        FSlateWindowElementList& Out;
        const FPictures& Pictures;
        const int32 Base;
        int32 Layer,Top;
        bool bAway=false;       // nothing on the sheet is selected
    private:
        FGeometry Plane;
        FVector2D Pivot=FVector2D::ZeroVector;
        float Turned=0;
    };

    // Levers, pointers and cursors on their way, and the lamps coming on line by line.
    struct FMotion
    {
        float Lever[10]={},At[10]={};
        double Power=100;       // seconds since the panel got its power. Negative while it is dark
        bool bMoving=false;
        void Tick(const PryorsSettingsPanel::FPanel& Panel,const PryorsSettings::FValues& Prefs,float Dt);
    private:
        int32 Held=INDEX_NONE;
    };

    struct FView
    {
        const PryorsSettingsPanel::FPanel& Panel;
        const PryorsSettings::FValues& Prefs;
        const FMotion& Motion;
        const FPictures& Pictures;
    };
    // Returns the last layer. Scale and Origin map the plane into the geometry.
    int32 Paint(const FView& View,const FGeometry& Geometry,float Scale,FVector2f Origin,FSlateWindowElementList& Out,int32 Layer);
    // Changes when the drawing does.
    uint32 Stamp(const FView& View);
}
