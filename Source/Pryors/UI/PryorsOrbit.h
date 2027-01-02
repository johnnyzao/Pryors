#pragma once

#include "PryorsHUDText.h"
#include "PryorsInk.h"

// Orbit. Times are seconds relative to the action's own clock, never wall time.
namespace PryorsOrbit
{
    namespace Detail
    {
        // Anti-aliased radial arc rendered with sub-pixel feathered inner and outer edges.
        inline void AddFeatheredArc(FCanvasTriangleItem& Item,const FVector2D& Centre,float Inner,float Outer,
            float From,float To,const FLinearColor& Tint,float Feather,int32 FullSteps)
        {
            if (To<=From || Tint.A<=0.002f || Outer<=Inner) return;
            const int32 Steps=FMath::Max(2,FMath::CeilToInt((To-From)*float(FullSteps)));
            const float AA=FMath::Max(0.75f,Feather);
            const FLinearColor Clear=Tint.CopyWithNewOpacity(0.f);
            const auto Add=[&](const FVector2D& A,const FVector2D& D,const FVector2D& C,
                const FLinearColor& CA,const FLinearColor& CD,const FLinearColor& CC)
            {
                auto& Tri=Item.TriangleList.AddDefaulted_GetRef();
                Tri.V0_Pos=A; Tri.V1_Pos=D; Tri.V2_Pos=C;
                Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
                Tri.V0_Color=CA; Tri.V1_Color=CD; Tri.V2_Color=CC;
            };
            const auto Quad=[&](const FVector2D& A0,const FVector2D& B0,const FVector2D& B1,const FVector2D& A1,
                const FLinearColor& C0,const FLinearColor& C1)
            {
                Add(A0,B0,B1,C0,C0,C1);
                Add(A0,B1,A1,C0,C1,C1);
            };
            const auto Dir=[](float Turn)
            {
                const float A=UE_TWO_PI*Turn-UE_HALF_PI;
                return FVector2D(FMath::Cos(A),FMath::Sin(A));
            };
            const float R0=FMath::Max(0.f,Inner-AA);
            const float R1=Inner;
            const float R2=Outer;
            const float R3=Outer+AA;
            FVector2D A=Dir(From);
            for (int32 I=1;I<=Steps;++I)
            {
                const FVector2D D=Dir(FMath::Lerp(From,To,float(I)/float(Steps)));
                Quad(Centre+A*R0,Centre+D*R0,Centre+D*R1,Centre+A*R1,Clear,Tint);
                Quad(Centre+A*R1,Centre+D*R1,Centre+D*R2,Centre+A*R2,Tint,Tint);
                Quad(Centre+A*R2,Centre+D*R2,Centre+D*R3,Centre+A*R3,Tint,Clear);
                A=D;
            }
        }

        // Ink-outlined text straight over the scene, matching PryorsPrompt / PryorsNotice legibility.
        inline void DrawInkLabel(const PryorsHUDCanvas::FHUDText& B,const FString& Value,float X,float Y,float Px,
            const FLinearColor& Color,float MaxWidth,int32 Align,PryorsType::EFace Face,float Alpha,bool bTranslate=true)
        {
            const FLinearColor Edge=PryorsInk::Ink.CopyWithNewOpacity(0.72f*Alpha);
            const FLinearColor Soft=PryorsInk::Ink.CopyWithNewOpacity(0.26f*Alpha);
            B.DrawLabel(Value,X,Y+2.f,Px,Soft,MaxWidth,Align,Face,0,FLinearColor::Transparent,bTranslate);
            for (const FVector2D Offset : {FVector2D(-1.35f,0.f),FVector2D(1.35f,0.f),FVector2D(0.f,-1.35f),FVector2D(0.f,1.35f)})
                B.DrawLabel(Value,X+Offset.X,Y+Offset.Y,Px,Edge,MaxWidth,Align,Face,0,FLinearColor::Transparent,bTranslate);
            B.DrawLabel(Value,X,Y,Px,Color,MaxWidth,Align,Face,0,FLinearColor::Transparent,bTranslate);
        }
    }

    // PRYORS Ink & Bone compact interaction bar (03 · Traço Curto, approved 2027-01-02).
    inline void Draw(const PryorsHUDCanvas::FHUDText& B,float X,float Y,const FString& Name,
        double Age,double Duration,FLinearColor Accent,UTexture2D* Icon=nullptr,bool ShowTime=true,float Size=1.f,bool bDecaying=false)
    {
        if (Duration<=0 || Age<0 || Age>=Duration+.25) return;
        const float Finish=bDecaying ? -1.f : float(Age-Duration);
        const float Exit=FMath::SmoothStep(.105f,.25f,Finish);
        const float Alpha=FMath::Min(1.f,float(Age)/.16f)*(1-Exit);
        const float Pulse=Finish>0 && Finish<.19f ? FMath::Sin(UE_PI*Finish/.19f) : 0.f;
        const float Fraction=FMath::Clamp(float(Age/Duration),0.f,1.f);
        const float S=Size*(1-.10f*Exit);
        Y+=Size*5.f*FMath::Square(1.f-FMath::Min(1.f,float(Age)/.16f));

        const auto Color=[Alpha](const FLinearColor& C){ return C.CopyWithNewOpacity(C.A*Alpha); };
        const bool bDanger=Accent.R>Accent.B+.15f;
        const FLinearColor BaseFill=bDanger ? Accent : PryorsInk::Bone;
        const FLinearColor Bone=Color(PryorsInk::Bone);
        const FLinearColor White=Color(FLinearColor::White);
        const FLinearColor Ink=Color(PryorsInk::Ink.CopyWithNewOpacity(.85f));
        const FLinearColor Track=Color(PryorsInk::Wet.CopyWithNewOpacity(.78f));
        const FLinearColor Focus=Color(FMath::Lerp(BaseFill,FLinearColor::White,bDanger ? .35f*Pulse : .16f+.60f*Pulse));
        const FLinearColor TimerColor=Color(bDanger ? Accent : PryorsInk::Steel);

        const FString Display=PryorsInk::Calm(PryorsText::Show(Name));
        const float Width=(Display.Len()>16 ? 176.f : 138.f)*S;
        const float Left=X-Width*.5f+(Icon ? 18.f*S : 0.f);
        if (Icon)
        {
            const float Mid=Left-22.f*S;
            const FVector2D Centre(Mid*B.Scale,Y*B.Scale);
            const float Outer=17.f*S*B.Scale,Inner=14.8f*S*B.Scale;
            const float Feather=FMath::Max(0.75f,0.85f*B.Scale);
            FCanvasTriangleItem Item(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture);
            Item.BlendMode=SE_BLEND_Translucent;
            Item.TriangleList.Reset(900);
            Detail::AddFeatheredArc(Item,Centre,Inner-.75f*S*B.Scale,Outer+.75f*S*B.Scale,0.f,1.f,Ink,Feather,96);
            Detail::AddFeatheredArc(Item,Centre,Inner,Outer,0.f,1.f,Track,Feather,96);
            if (Fraction>0.001f) Detail::AddFeatheredArc(Item,Centre,Inner,Outer,0.f,Fraction,Focus,Feather,96);
            if (Pulse>0.f)
            {
                const float Head=FMath::Min(1.f,Finish/.17f);
                Detail::AddFeatheredArc(Item,Centre,Inner-.55f*S*B.Scale,Outer+.55f*S*B.Scale,
                    FMath::Max(0.f,Head-.14f),Head,White.CopyWithNewOpacity(Alpha*Pulse),Feather,96);
            }
            B.Canvas.DrawItem(Item);
            B.HUD.DrawTexture(Icon,(Mid-12.f*S)*B.Scale,(Y-12.f*S)*B.Scale,24.f*S*B.Scale,24.f*S*B.Scale,0,0,1,1,White,BLEND_Translucent);
        }

        // Compact Grenze Gotisch Bold action label + Barlow Condensed Bold seconds.
        Detail::DrawInkLabel(B,Display,Left,Y-6.f*S,16.5f*S,Bone,Width-(ShowTime ? 38.f*S : 0.f),0,PryorsType::EFace::Name,Alpha,false);
        if (ShowTime)
        {
            // Rounding up a value just past the end gives negative zero, which prints as "-0.0".
            const float Seconds=Finish<0.f ? FMath::CeilToFloat(-Finish*10.f)/10.f : 0.f;
            Detail::DrawInkLabel(B,FString::Printf(TEXT("%.1fs"),Seconds),Left+Width,Y-5.5f*S,13.5f*S,TimerColor,36.f*S,2,PryorsType::EFace::Label,Alpha,false);
        }

        // Tight dry-ink stroke bar (falls back cleanly to a sharp ink bar if the texture is unavailable).
        const float BarY=Y+5.5f*S;
        const float BarH=5.f*S;
        if (UTexture2D* StrokeArt=PryorsInk::Texture(PryorsInk::EMark::Stroke))
        {
            B.HUD.DrawTexture(StrokeArt,(Left-3.f*S)*B.Scale,(BarY-2.f*S)*B.Scale,(Width+6.f*S)*B.Scale,(BarH+4.f*S)*B.Scale,
                0.f,0.f,1.f,1.f,Ink,BLEND_Translucent);
            B.HUD.DrawTexture(StrokeArt,Left*B.Scale,BarY*B.Scale,Width*B.Scale,BarH*B.Scale,
                0.f,0.f,1.f,1.f,Track,BLEND_Translucent);
            if (Fraction>0.001f)
            {
                B.HUD.DrawTexture(StrokeArt,Left*B.Scale,BarY*B.Scale,(Width*Fraction)*B.Scale,BarH*B.Scale,
                    0.f,0.f,Fraction,1.f,Focus,BLEND_Translucent);
            }
            if (Pulse>0.f)
            {
                B.HUD.DrawTexture(StrokeArt,(Left-1.5f*S)*B.Scale,(BarY-.8f*S)*B.Scale,(Width+3.f*S)*B.Scale,(BarH+1.6f*S)*B.Scale,
                    0.f,0.f,1.f,1.f,White.CopyWithNewOpacity(Alpha*Pulse*.50f),BLEND_Translucent);
            }
        }
        else
        {
            B.Panel(Left-1.5f*S,BarY-1.5f*S,Width+3.f*S,BarH+3.f*S,Ink,1.f*S);
            B.Panel(Left,BarY,Width,BarH,Track,.5f*S);
            if (Fraction>0.001f) B.Panel(Left,BarY,Width*Fraction,BarH,Focus,.5f*S);
        }
    }

    // HD anti-aliased crosshair radial ring (used for exiting a vehicle): exact original thin dimensions (R 13.5, HalfStroke 1.15, Pad 0.75).
    inline void DrawRing(const PryorsHUDCanvas::FHUDText& B,float X,float Y,
        double Age,double Duration,FLinearColor Accent,float Size=1.f,bool bDecaying=false)
    {
        if (Duration<=0 || Age<0 || Age>=Duration+.25) return;
        const float Finish=bDecaying ? -1.f : float(Age-Duration);
        const float Exit=FMath::SmoothStep(.105f,.25f,Finish);
        const float Alpha=FMath::Min(1.f,float(Age)/.14f)*(1-Exit);
        const float Pulse=Finish>0 && Finish<.19f ? FMath::Sin(UE_PI*Finish/.19f) : 0.f;
        const float Fraction=FMath::Clamp(float(Age/Duration),0.f,1.f);
        const float Pop=.92f+.08f*FMath::SmoothStep(0.f,.14f,float(Age));
        const float S=Size*Pop*(1-.12f*Exit);
        const auto Color=[Alpha](const FLinearColor& C){ return C.CopyWithNewOpacity(C.A*Alpha); };
        const bool bDanger=Accent.R>Accent.B+.15f;
        const FLinearColor BaseFill=bDanger ? Accent : FLinearColor::White;
        const FLinearColor White=Color(FLinearColor::White);
        const FLinearColor Casing=Color(PryorsInk::Ink.CopyWithNewOpacity(.80f));
        const FLinearColor Neutral=Color(PryorsHUDCanvas::Paint(0x3a3438,.70f));
        const FLinearColor Focus=Color(FMath::Lerp(BaseFill,FLinearColor::White,.48f*Pulse));
        const FVector2D Centre(X*B.Scale,Y*B.Scale);
        const float Radius=13.5f*S*B.Scale;
        const float HalfStroke=1.15f*S*B.Scale;
        const float Inner=Radius-HalfStroke,Outer=Radius+HalfStroke;
        const float Pad=.75f*S*B.Scale;
        const float Feather=FMath::Max(0.70f,0.80f*B.Scale);
        FCanvasTriangleItem Item(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture);
        Item.BlendMode=SE_BLEND_Translucent;
        Item.TriangleList.Reset(2000);
        Detail::AddFeatheredArc(Item,Centre,Inner-Pad,Outer+Pad,0.f,1.f,Casing,Feather,128);
        Detail::AddFeatheredArc(Item,Centre,Inner,Outer,0.f,1.f,Neutral,Feather,128);
        if (Fraction>0.001f) Detail::AddFeatheredArc(Item,Centre,Inner,Outer,0.f,Fraction,Focus,Feather,128);
        if (Pulse>0.f)
        {
            const float Head=FMath::Min(1.f,Finish/.17f);
            Detail::AddFeatheredArc(Item,Centre,Inner-.65f*S*B.Scale,Outer+.65f*S*B.Scale,
                FMath::Max(0.f,Head-.14f),Head,White.CopyWithNewOpacity(Alpha*Pulse),Feather,128);
        }
        B.Canvas.DrawItem(Item);
    }
}
