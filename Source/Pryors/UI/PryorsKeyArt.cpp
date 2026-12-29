#include "PryorsKeyArt.h"
#include "PryorsMenu.h"
#include "UObject/StrongObjectPtr.h"

namespace PryorsKeyArt
{
    namespace
    {
        // Measures of Tools/build_key_art.py, in units of a key 38 high.
        constexpr float KeyHigh=38,Pad=16,LineWide=72,LineHigh=4,PerUnit=2,ArtWide=512,ArtHigh=256;

        FBox2f Part(float X,float Y,float W,float H)
        {
            const FVector2f Size(ArtWide/PerUnit,ArtHigh/PerUnit);
            return {FVector2f(X,Y)/Size,FVector2f(X+W,Y+H)/Size};
        }
    }

    UTexture2D* Art()
    {
        static TStrongObjectPtr<UTexture2D> Loaded;
        if (!Loaded.IsValid())
            Loaded.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/Keys/T_KeyInk.T_KeyInk"),nullptr,LOAD_NoWarn));
        return Loaded.Get();
    }

    // Fixed ends with the paint that runs, a middle that stretches, and the stroke of a held key.
    TArray<FSlice,TInlineAllocator<4>> Slices(float X,float Mid,float W,float H,bool bHeld)
    {
        const float K=H/KeyHigh,End=Pad+KeyHigh*.5f,High=KeyHigh+2*Pad,Top=Mid-H*.5f-Pad*K,From=bHeld ? 2*End+KeyHigh : 0;
        W=FMath::Max(W,H);
        TArray<FSlice,TInlineAllocator<4>> Out;
        Out.Add({X-Pad*K,Top,End*K,High*K,Part(From,0,End,High)});
        if (W-H>.01f)
        {
            // A narrow centre must not minify the whole strip into a coarse atlas mip.
            const float SampleWidth=FMath::Min(KeyHigh,(W-H)/K);
            Out.Add({X+H*.5f,Top,W-H,High*K,Part(From+End,0,SampleWidth,High)});
        }
        Out.Add({X+W-H*.5f,Top,End*K,High*K,Part(From+End+KeyHigh,0,End,High)});
        if (bHeld)
        {
            const float Wide=(W-4*K)/LineWide;
            Out.Add({X+2*K-Pad*Wide,Mid+H*.5f+(5-Pad)*K,(LineWide+2*Pad)*Wide,(LineHigh+2*Pad)*K,
                Part(0,High,LineWide+2*Pad,LineHigh+2*Pad)});
        }
        return Out;
    }

    void Key(const PryorsHUDCanvas::FHUDText& B,float X,float Mid,float W,float H,float Px,const FString& Name,float Alpha,bool bHeld)
    {
        if (Alpha<=.005f) return;
        if (UTexture2D* Texture=Art())
        {
            for (const FSlice& S : Slices(X,Mid,W,H,bHeld))
            {
                // Both edges on whole pixels, so the pieces meet.
                const float Left=FMath::RoundToFloat(S.X*B.Scale),Right=FMath::RoundToFloat((S.X+S.W)*B.Scale);
                const float Top=FMath::RoundToFloat(S.Y*B.Scale),Bottom=FMath::RoundToFloat((S.Y+S.H)*B.Scale);
                if (Right<=Left || Bottom<=Top) continue;
                const FVector2f Size=S.UV.GetSize();
                B.HUD.DrawTexture(Texture,Left,Top,Right-Left,Bottom-Top,S.UV.Min.X,S.UV.Min.Y,Size.X,Size.Y,
                    FLinearColor(1,1,1,Alpha),BLEND_Translucent);
            }
        }
        B.DrawLabel(Name,X+W*.5f,Mid,Px,PryorsInk::Ink.CopyWithNewOpacity(Alpha),0,1,PryorsType::EFace::Label,0);
    }

    void Key(const PryorsPaper::FPaper& P,float X,float Mid,float W,float H,float Px,const FString& Name,float Alpha,bool bHeld)
    {
        if (Alpha<=.005f) return;
        if (UTexture2D* Texture=Art())
        {
            // The pieces overlap in nothing, so they share a layer.
            ++P.L;
            for (const FSlice& S : Slices(X,Mid,W,H,bHeld))
            {
                FSlateBrush Brush;
                Brush.SetResourceObject(Texture);
                Brush.SetUVRegion(S.UV);
                FSlateDrawElement::MakeBox(P.Out,P.L,P.At(S.X,S.Y,S.W,S.H),&Brush,ESlateDrawEffect::None,FLinearColor(1,1,1,Alpha));
            }
        }
        P.Label(X+W*.5f,Mid,Px,Name,PryorsInk::Ink.CopyWithNewOpacity(Alpha),0,true);
    }

    void Caption(const PryorsMenuPen::FPen& Pen,float X,float Mid,const FString& Name,const TCHAR* What,bool bCentre,float Alpha)
    {
        using PryorsMenuPen::FPen;
        constexpr float Px=16,High=25.6f,Gap=8;
        const FString Text=PryorsText::Show(What);
        const float Cap=FMath::Max(High,FPen::Width(Name,Px)+Px*.7f),Total=Cap+Gap+FPen::Width(Text,Px);
        X=bCentre ? FMath::Clamp(X-Total*.5f,PryorsMenu::NameLeft,1280-PryorsMenu::NameLeft-Total) : X-Total;
        Key(Pen,X,Mid,Cap,High,Px,Name,Alpha);
        for (const FVector2f Edge : {FVector2f(-1.1f,0),FVector2f(1.1f,0),FVector2f(0,-1.1f),FVector2f(0,1.2f)})
            Pen.Label(X+Cap+Gap+Edge.X,Mid+Edge.Y,Px,Text,PryorsInk::Ink.CopyWithNewOpacity(.68f*Alpha));
        Pen.Label(X+Cap+Gap,Mid,Px,Text,PryorsInk::Bone.CopyWithNewOpacity(Alpha));
    }
}
