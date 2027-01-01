#pragma once
#include "PryorsHUDCanvas.h"
#include "CanvasTypes.h"
#include "Engine/Texture2D.h"
#include "PryorsFonts.h"
#include "Fonts/FontMeasure.h"
#include "PryorsText.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"

namespace PryorsHUDCanvas
{
    // Row-major order in the 4 × 2 MapIcons texture.
    enum class EMapIcon : uint8 { Luggage, Car, Ferry, Lighthouse, Compass, None };

    struct FHUDText : FBoard
    {
        UTexture2D* MapAtlas=nullptr;

        void DrawAtlasTile(UTexture2D* Texture,float X,float Y,float W,float H,
            float U,float V,float UW,float VH,float Angle) const
        {
            float Left=X*Scale,Top=Y*Scale,Right=(X+W)*Scale,Bottom=(Y+H)*Scale;
            if (FMath::IsNearlyZero(Angle))
            {
                // Snap both edges so adjacent atlas patches share the same pixel boundary.
                Left=FMath::RoundToFloat(Left);
                Top=FMath::RoundToFloat(Top);
                Right=FMath::RoundToFloat(Right);
                Bottom=FMath::RoundToFloat(Bottom);
            }
            if (Right<=Left || Bottom<=Top) return;
            HUD.DrawTexture(Texture,Left,Top,Right-Left,Bottom-Top,U,V,UW,VH,
                FLinearColor::White,BLEND_Translucent,1,false,Angle,FVector2D(.5,.5));
        }

        bool MapIcon(EMapIcon Icon,float X,float Y,float Size,bool bBacked=false,float Angle=0) const
        {
            if (!MapAtlas || Icon==EMapIcon::None || Size<=0) return false;
            if (bBacked)
            {
                const float Plate=Size+4;
                Panel(X-Plate*.5f,Y-Plate*.5f,Plate,Plate,Paint(0x0C1726,.94f),Plate*.22f);
            }
            const int32 Cell=static_cast<int32>(Icon);
            DrawAtlasTile(MapAtlas,X-Size*.5f,Y-Size*.5f,Size,Size,
                (Cell%4)*.25f,(Cell/4)*.5f,.25f,.5f,Angle);
            return true;
        }

        float DrawLabel(const FString& Source,float X,float MidY,float Pixels,const FLinearColor& Color,
            float MaxWidth,int32 Align,PryorsType::EFace Face,int32 Spacing,
            const FLinearColor& Shadow=FLinearColor::Transparent,bool bTranslate=true) const
        {
            if (Source.IsEmpty() || !Canvas.Canvas) return 0.f;
            const FString Value=bTranslate ? PryorsText::Show(Source) : Source;
            const float DPI=Canvas.Canvas->GetDPIScale();
            const float PointsPerPixel=.75f/DPI;
            int32 RasterPixels=FMath::Max(10,FMath::RoundToInt(Pixels*Scale*PryorsType::Fit(Face)));
            FSlateFontInfo Font=PryorsType::Font(Face,1.f);
            Font.Size=RasterPixels*PointsPerPixel;
            Font.LetterSpacing=Spacing;
            const auto Measure=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
            FVector2D Extent=Measure->Measure(Value,Font,DPI);
            const float WidthLimit=MaxWidth*Scale;
            if (WidthLimit>0.f && Extent.X>WidthLimit)
            {
                // Fit at the final raster size so Canvas only rescales exceptionally narrow labels.
                RasterPixels=FMath::Max(8,FMath::FloorToInt(RasterPixels*WidthLimit/float(Extent.X)));
                Font.Size=RasterPixels*PointsPerPixel;
                Extent=Measure->Measure(Value,Font,DPI);
                while (RasterPixels>8 && Extent.X>WidthLimit)
                {
                    Font.Size=(--RasterPixels)*PointsPerPixel;
                    Extent=Measure->Measure(Value,Font,DPI);
                }
            }
            const float FitScale=WidthLimit>0.f && Extent.X>WidthLimit ? WidthLimit/Extent.X : 1.f;
            const FVector2D Pos(FMath::RoundToFloat(X*Scale-Align*.5f*Extent.X*FitScale)/DPI,
                FMath::RoundToFloat(MidY*Scale-Extent.Y*.5f*FitScale)/DPI);
            // UE 5.9 checks UFont for validity/cache type even with a custom Slate face.
            FCanvasTextStringViewItem Item(Pos,FStringView(Value),UEngine::GetMediumFont(),Color);
            Item.SlateFontInfo=Font;
            Item.Scale=FVector2D(FitScale,FitScale);
            if (Shadow.A>0.f)
            {
                Item.EnableShadow(Shadow,FVector2D(0,FMath::Max(1.f,FMath::RoundToFloat(1.8f*Scale))/DPI));
            }
            Canvas.DrawItem(Item);
            return float(Extent.X)*FitScale/Scale;
        }

        void Label(const FString& Value,float X,float MidY,float Pixels,FLinearColor Color=Ivory,
            float MaxWidth=0,bool Center=false) const
        {
            DrawLabel(Value,X,MidY,Pixels,Color,MaxWidth,Center ? 1 : 0,PryorsType::EFace::Label,0);
        }
        void Title(const FString& Value,float X,float MidY,float Pixels,FLinearColor Color=Ivory,
            float MaxWidth=0,bool Center=false) const
        {
            DrawLabel(Value,X,MidY,Pixels,Color,MaxWidth,Center ? 1 : 0,PryorsType::EFace::Title,0);
        }
        // Sentences and explanations.
        void Note(const FString& Value,float X,float MidY,float Pixels,FLinearColor Color=Ivory,
            float MaxWidth=0,bool Center=false) const
        {
            DrawLabel(Value,X,MidY,Pixels,Color,MaxWidth,Center ? 1 : 0,PryorsType::EFace::Text,0);
        }
        void Text(const FString& Value,float X,float Y,FLinearColor Color=Ivory,float Size=1.f,
            float MaxWidth=0.f,bool Center=false) const
        {
            Note(Value,X,Y+11*Size,17*Size,Color,MaxWidth,Center);
        }
        void Shade() const
        {
            HUD.DrawRect(Paint(0x071923,.68f),0,0,Canvas.SizeX,Canvas.SizeY);
        }
    };
}
