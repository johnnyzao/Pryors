#pragma once

#include "PryorsConnection.h"
#include "PryorsDownRules.h"
#include "PryorsHUDPen.h"
#include "PryorsKeyArt.h"
#include "PryorsKeys.h"
#include "PryorsNotice.h"
#include "PryorsSettings.h"
#include "PryorsText.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

// Approved proposal 03 "At the object" (2026-12-21): the key and what it does sit on the object, without a band.
// Drawn on the 1600x900 scale of the HUD. Keys and captions are bone and ink since 2026-12-26 (PryorsKeyArt).
namespace PryorsPrompt
{
    using namespace PryorsHUDCanvas;

    inline FHUDPen Pen(const FHUDText& B)
    {
        FHUDPen Result{{B}};
        Result.Scale=FMath::Min(B.Canvas.SizeX/1600.f,B.Canvas.SizeY/900.f);
        return Result;
    }

    // Kept clear of the minimap, the health and the hotbar. An object outside the view uses the space under the crosshair.
    inline FVector2D Place(const FHUDPen& B,const APryorsPlayerController& PC,const FVector& Where,float Half)
    {
        const float W=B.Canvas.SizeX/B.Scale,H=B.Canvas.SizeY/B.Scale;
        FVector2D Pixel;
        if (!PC.ProjectWorldLocationToScreen(Where,Pixel)) return {W*.5f,H*.5f+70};
        const FVector2D At=Pixel/B.Scale;
        if (At.X<0 || At.Y<0 || At.X>W || At.Y>H) return {W*.5f,H*.5f+70};
        return {FMath::Clamp(At.X,Half+40.,W-Half-40.),FMath::Clamp(At.Y,240.,H-190.)};
    }

    // Same width as DrawLabel, which enlarges the condensed face.
    inline float Wide(const FHUDPen& B,const FString& Value,float Pixels,PryorsType::EFace Face=PryorsType::EFace::Label)
    {
        return B.Wide(Value,Pixels*PryorsType::Fit(Face),Face);
    }

    // Without a band the text needs a dark edge to stay readable over pale walls.
    inline void Ink(const FHUDPen& B,const FString& Value,float X,float Y,float Size,FLinearColor Color,float Limit=0,int32 Align=0,
        PryorsType::EFace Face=PryorsType::EFace::Label)
    {
        const FLinearColor Edge=PryorsInk::Ink.CopyWithNewOpacity(.68f*Color.A);
        for (const FVector2D Offset : {FVector2D(-1.5,0),FVector2D(1.5,0),FVector2D(0,-1.5),FVector2D(0,1.5)})
            B.DrawLabel(Value,X+Offset.X,Y+Offset.Y,Size,Edge,Limit,Align,Face,0);
        B.DrawLabel(Value,X,Y,Size,Color,Limit,Align,Face,0);
    }

    // Middle of what is visible. The origin of the furniture is on the floor.
    inline FVector Middle(const AActor& Object)
    {
        FBox Bounds(ForceInit);
        Object.ForEachComponent<UStaticMeshComponent>(false,[&](const UStaticMeshComponent* Part)
        {
            if (Part->IsRegistered() && Part->IsVisible()) Bounds+=Part->Bounds.GetBox();
        });
        return Bounds.IsValid ? Bounds.GetCenter() : Object.GetActorLocation();
    }

    inline bool Refused(const APryorsPlayerController& PC)
    {
        return PC.bMessageRefused && PC.GetWorld()->GetTimeSeconds()<PC.MessageUntil;
    }

    // A key that does nothing now: what the caption says is missing.
    inline const FString Locked=TEXT("—");

    // A refusal takes the place of the last object that was looked at. For objects with no caption of their own.
    inline void Mark(const APryorsPlayerController& PC,const FVector& Where)
    {
        PC.PromptAt=Where;
        PC.PromptSeen=PC.GetWorld()->GetTimeSeconds();
    }

    // Seconds above zero mean that the key is held, and from three on the wait is written. Line stacks a second key under the first.
    inline void Action(const FHUDText& Base,const APryorsPlayerController& PC,const FVector& Where,const FString& Key,
        const FString& What,float Seconds=0,int32 Line=0)
    {
        const double Now=PC.GetWorld()->GetTimeSeconds();
        // The caption rises into place when the object changes or comes back into reach.
        const double Gap=FMath::Max(.25,2.*PC.GetWorld()->GetDeltaSeconds());
        if (Now-PC.PromptSeen>Gap || (!Line && FVector::DistSquared(PC.PromptAt,Where)>2500)) PC.PromptStart=Now;
        PC.PromptAt=Where;
        PC.PromptSeen=Now;
        if (Refused(PC)) return;
        const FHUDPen B=Pen(Base);
        constexpr float Px=20;
        const float Shown=FMath::Clamp(float(Now-PC.PromptStart)/.16f,0.f,1.f);
        const FString Text=PryorsText::Show(What);
        const bool bLong=Seconds>=3;
        const FString Time=bLong ? FString::Printf(TEXT("·  %d s"),FMath::RoundToInt32(Seconds)) : FString();
        const float Cap=FMath::Max(Px*1.6f,Wide(B,Key,Px)+Px*.7f),High=Px*1.6f,Words=Wide(B,Text,Px);
        const float Total=Cap+10+Words+(bLong ? 10+Wide(B,Time,Px) : 0);
        FVector2D At=Place(B,PC,Where,Total*.5f);
        At.Y+=Line*42+6*(1-Shown);
        const float X=At.X-Total*.5f;
        const bool bLocked=Key==Locked;
        PryorsKeyArt::Key(B,X,At.Y,Cap,High,Px,Key,bLocked ? .5f*Shown : Shown,
            Seconds>0 && Key!=PryorsKeys::Name(EPryorsAction::Use));
        Ink(B,Text,X+Cap+10,At.Y,Px,PryorsInk::Bone.CopyWithNewOpacity(Shown));
        if (bLong) Ink(B,Time,X+Cap+20+Words,At.Y,Px,PryorsInk::Steel.CopyWithNewOpacity(Shown));
    }

    inline void Action(const FHUDText& Base,const APryorsPlayerController& PC,const FVector& Where,const FString& What,float Seconds=0)
    {
        Action(Base,PC,Where,PryorsKeys::Name(EPryorsAction::Use),What,Seconds);
    }

    // Key held for an action, with its stroke. Draws from X and returns the width; without bDraw it only measures.
    inline float Held(const FHUDPen& B,float X,float Y,const FString& Key,const FString& What,bool bDraw,bool bHold=true)
    {
        constexpr float Px=20,High=Px*1.6f;
        const float Cap=FMath::Max(High,Wide(B,Key,Px)+Px*.7f);
        if (bDraw)
        {
            PryorsKeyArt::Key(B,X,Y,Cap,High,Px,Key,1,bHold);
            Ink(B,What,X+Cap+10,Y,Px,PryorsInk::Bone);
        }
        return Cap+10+Wide(B,What,Px);
    }

    // Approved proposal 01 "Linha" (2026-12-23): name, seconds left and a thin bar under the crosshair, then the keys.
    // UseKey is empty without a syringe. Bleeding pauses during a revive or an injection, so the bar goes pale.
    inline void Knocked(const FHUDText& Base,int32 Health,const FString& UseKey,bool bPaused,bool bGivingUp,double Now)
    {
        constexpr float Width=340,Gap=30;
        const FHUDPen B=Pen(Base);
        const float X=B.Canvas.SizeX/B.Scale*.5f,Y=B.Canvas.SizeY/B.Scale*.5f,Left=X-Width*.5f;
        const float Share=FMath::Clamp(float(Health)/PryorsDown::Health,0.f,1.f);
        const int32 Seconds=FMath::CeilToInt32(FMath::Max(0,Health)/PryorsDown::BleedRate);
        const FLinearColor Tint=bPaused ? Paint(0xD3A698) : Alarm;
        const float Blink=!bPaused && Seconds<=8 ? .72f+.28f*FMath::Cos(float(FMath::Fmod(Now,.8)/.8)*UE_TWO_PI) : 1.f;
        Ink(B,PryorsType::Upper(PryorsText::Show(TEXT("Knocked"))),Left,Y+77,24,Paper,250,0,PryorsType::EFace::Title);
        Ink(B,FString::Printf(TEXT("%d s"),Seconds),Left+Width,Y+77,26,Tint.CopyWithNewOpacity(Blink),80,2);
        B.Panel(Left-1.5f,Y+95.5f,Width+3,11,Paint(0x081324,.8f),6);
        B.Panel(Left,Y+97,Width,8,Paint(0x102031),4);
        B.Panel(Left,Y+97,Width*Share,8,Tint,4);
        // The timed action has its own indicator.
        if (bPaused || bGivingUp) return;
        const FString Use=PryorsText::Show(UseKey.IsEmpty() ? TEXT("Wait for your squad") : TEXT("Use syringe"));
        const FString Quit=PryorsText::Show(TEXT("Give up")),Space=PryorsText::Show(TEXT("Space"));
        const float First=UseKey.IsEmpty() ? Wide(B,Use,20) : Held(B,0,0,UseKey,Use,false);
        const float From=X-(First+Gap+Held(B,0,0,Space,Quit,false))*.5f;
        if (UseKey.IsEmpty()) Ink(B,Use,From,Y+141,20,PryorsInk::Bone);
        else Held(B,From,Y+141,UseKey,Use,true,false);
        Held(B,From+First+Gap,Y+141,Space,Quit,true);
    }

    // The three directions of a vault, as keys. Decode from the right: the ones already read fade.
    inline void Code(const FHUDText& Base,int32 Cipher,int32 Decoded)
    {
        constexpr float Px=20,High=Px*1.6f,Gap=18;
        const TCHAR* Names[]={TEXT(""),TEXT("LEFT"),TEXT("UP"),TEXT("RIGHT")};
        const FHUDPen B=Pen(Base);
        const float X=B.Canvas.SizeX/B.Scale*.5f,Y=B.Canvas.SizeY/B.Scale*.5f;
        float Cap=High;
        for (const TCHAR* Name : Names) Cap=FMath::Max(Cap,Wide(B,Name,Px)+Px*.7f);
        PryorsNotice::Show(B,PryorsNotice::EKind::Info,TEXT("Right to left"),X,Y+88);
        for (int32 I=0;I<3;++I)
        {
            const int32 Digit=FMath::Clamp(Cipher/(I==0 ? 1 : I==1 ? 10 : 100)%10,0,3);
            PryorsKeyArt::Key(B,X+(1-I)*(Cap+Gap)-Cap*.5f,Y+134,Cap,High,Px,Names[Digit],Decoded>I ? .4f : 1.f);
        }
    }

    // What happened goes under the compass, with the next step on a second line.
    inline void Event(const FHUDText& Base,const FString& Message,PryorsNotice::EKind Kind=PryorsNotice::EKind::Info,float Alpha=1)
    {
        const FHUDPen B=Pen(Base);
        // Long lines go below the objective, which reaches x=626.
        // The visual sounds take the row under the compass when that style is on.
        const bool bFree=PryorsSettings::SoundStyle()!=PryorsSettings::ESoundStyle::Compass;
        PryorsNotice::Show(B,Kind,Message,B.Canvas.SizeX/B.Scale*.5f,
            bFree && PryorsNotice::Width(Message,Kind)<=340 ? 132 : 225,Alpha);
    }

    // A refusal takes the place of the caption that was just used, or sits under the crosshair.
    inline void Notice(const FHUDText& Base,const APryorsPlayerController& PC)
    {
        using PryorsNotice::EKind;
        const double Now=PC.GetWorld()->GetTimeSeconds();
        if (Now>=PC.MessageUntil) return;
        if (!Refused(PC)) { Event(Base,PC.CityMessage,PC.bMessageDanger ? EKind::Danger : EKind::Info); return; }
        const FHUDPen B=Pen(Base);
        FVector2D At(B.Canvas.SizeX/B.Scale*.5f,B.Canvas.SizeY/B.Scale*.5f+70);
        if (Now-PC.PromptSeen<.5) At=Place(B,PC,PC.PromptAt,PryorsNotice::Width(PC.CityMessage,EKind::Refusal)*.5f);
        PryorsNotice::Show(B,EKind::Refusal,PC.CityMessage,At.X,At.Y);
    }
}
