#pragma once

#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "PryorsHUDPen.h"
#include "PryorsHUDText.h"
#include "PryorsPrompt.h"

// The clean look: pieces of the open inventory (inventory study 01, approved on 18 December 2026),
// copied from PryorsFieldInventoryUI.cpp. S is the size of one pixel of the study.
namespace PryorsClean
{
    using PryorsHUDCanvas::FHUDText;
    using PryorsHUDCanvas::FHUDPen;
    using PryorsHUDCanvas::Paint;
    using PryorsType::EFace;

    struct FArea
    {
        float X=0,Y=0,W=0,H=0;
        float CX() const { return X+.5f*W; }
        float CY() const { return Y+.5f*H; }
        bool Contains(FVector2D P) const { return P.X>=X && P.Y>=Y && P.X<X+W && P.Y<Y+H; }
    };

    inline FString Caps(const FString& Text) { return PryorsText::Show(Text).ToUpper(); }

    // Rough width of a Barlow Condensed caption, to place right-aligned key captions.
    inline float Measure(const FString& Text,float Pixels) { return PryorsText::Show(Text).Len()*Pixels*.6f; }

    inline void Fill(const FHUDText& B,const FArea& A,FLinearColor C,float Radius=7)
    {
        B.Panel(A.X,A.Y,A.W,A.H,C,Radius);
    }

    inline void Frame(const FHUDText& B,const FArea& A,FLinearColor Edge,FLinearColor Face,float Thickness=1,float Radius=7)
    {
        Fill(B,A,Edge,Radius);
        B.Panel(A.X+Thickness,A.Y+Thickness,A.W-2*Thickness,A.H-2*Thickness,Face,Radius-Thickness);
    }

    // Stroke only, following the same rounded corners as Panel, so a translucent face stays clean. Drawn as a band of
    // triangles: canvas lines ignore the colour's opacity, and the study's edges are faint.
    inline void Outline(const FHUDText& B,const FArea& A,FLinearColor C,float Thickness=2,float Radius=7)
    {
        if (A.W<=Thickness*2 || A.H<=Thickness*2 || Thickness<=0) return;
        const auto Ring=[&](float Inset)
        {
            const float X=A.X+Inset,Y=A.Y+Inset,W=A.W-2*Inset,H=A.H-2*Inset;
            const float R=FMath::Min3(FMath::Max(Radius-Inset,0.f),W*.5f,H*.5f);
            const FVector2D Centers[]={{X+W-R,Y+R},{X+W-R,Y+H-R},{X+R,Y+H-R},{X+R,Y+R}};
            constexpr int32 Steps=5;
            TArray<FVector2D,TInlineAllocator<4*(Steps+1)>> Points;
            for (int32 Corner=0;Corner<4;++Corner)
                for (int32 Step=0;Step<=Steps;++Step)
                {
                    const float Angle=(Corner-1+float(Step)/Steps)*(UE_PI*.5f);
                    Points.Add((Centers[Corner]+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*R)*B.Scale);
                }
            return Points;
        };
        const auto Outer=Ring(0), Inner=Ring(Thickness);
        const int32 N=Outer.Num();
        FCanvasTriangleItem Band(Outer[0],Outer[1],Inner[0],GWhiteTexture);
        Band.TriangleList.SetNum(2*N);
        Band.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<N;++I)
        {
            const int32 J=(I+1)%N;
            FCanvasUVTri& First=Band.TriangleList[2*I];
            First.V0_Pos=Outer[I]; First.V1_Pos=Outer[J]; First.V2_Pos=Inner[I];
            FCanvasUVTri& Second=Band.TriangleList[2*I+1];
            Second.V0_Pos=Outer[J]; Second.V1_Pos=Inner[J]; Second.V2_Pos=Inner[I];
            for (FCanvasUVTri* Tri : TArray<FCanvasUVTri*,TInlineAllocator<2>>{&First,&Second})
            {
                Tri->V0_UV=Tri->V1_UV=Tri->V2_UV=FVector2D::ZeroVector;
                Tri->V0_Color=Tri->V1_Color=Tri->V2_Color=C;
            }
        }
        B.Canvas.DrawItem(Band);
    }

    // Rounded box whose colour runs from Top to Bottom. The fan vertices take the colour of their height, so the
    // vertical gradient is exact inside each triangle.
    inline void FadePanel(const FHUDText& B,const FArea& A,FLinearColor Top,FLinearColor Bottom,float Radius)
    {
        if (A.W<=0.f || A.H<=0.f) return;
        const float R=FMath::Min3(Radius,A.W*.5f,A.H*.5f);
        const FVector2D Centers[]={{A.X+A.W-R,A.Y+R},{A.X+A.W-R,A.Y+A.H-R},{A.X+R,A.Y+A.H-R},{A.X+R,A.Y+R}};
        constexpr int32 Steps=4, Sides=4*(Steps+1);
        FVector2D Points[Sides];
        for (int32 Corner=0;Corner<4;++Corner)
            for (int32 Step=0;Step<=Steps;++Step)
            {
                const float Angle=(Corner-1+float(Step)/Steps)*(UE_PI*.5f);
                Points[Corner*(Steps+1)+Step]=Centers[Corner]+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*R;
            }
        const auto At=[&](const FVector2D& P){ return Top+(Bottom-Top)*FMath::Clamp((P.Y-A.Y)/A.H,0.f,1.f); };
        const FVector2D Center(A.CX(),A.CY());
        FCanvasTriangleItem Fan(Points[0]*B.Scale,Points[1]*B.Scale,Points[2]*B.Scale,GWhiteTexture);
        Fan.TriangleList.SetNum(Sides);
        Fan.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<Sides;++I)
        {
            FCanvasUVTri& Tri=Fan.TriangleList[I];
            const FVector2D& P=Points[I];
            const FVector2D& Q=Points[(I+1)%Sides];
            Tri.V0_Pos=Center*B.Scale; Tri.V1_Pos=P*B.Scale; Tri.V2_Pos=Q*B.Scale;
            Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
            Tri.V0_Color=At(Center); Tri.V1_Color=At(P); Tri.V2_Color=At(Q);
        }
        B.Canvas.DrawItem(Fan);
    }

    // Plain polygon (convex, clockwise) in one colour.
    inline void Polygon(const FHUDText& B,TConstArrayView<FVector2D> Points,FLinearColor C)
    {
        if (Points.Num()<3) return;
        FCanvasTriangleItem Fan(Points[0]*B.Scale,Points[1]*B.Scale,Points[2]*B.Scale,GWhiteTexture);
        Fan.TriangleList.SetNum(Points.Num()-2);
        Fan.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<Points.Num()-2;++I)
        {
            FCanvasUVTri& Tri=Fan.TriangleList[I];
            Tri.V0_Pos=Points[0]*B.Scale; Tri.V1_Pos=Points[I+1]*B.Scale; Tri.V2_Pos=Points[I+2]*B.Scale;
            Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
            Tri.V0_Color=Tri.V1_Color=Tri.V2_Color=C;
        }
        B.Canvas.DrawItem(Fan);
    }

    // The translucent veil behind a panel, with its fine inner edge.
    inline void Veil(const FHUDText& B,const FArea& A,float S)
    {
        FadePanel(B,A,Paint(0x0c1726,.70f),Paint(0x060d18,.80f),5*S);
        Outline(B,A,Paint(0xffffff,.07f),1,5*S);
    }

    // The slanted tab above the contents of a panel: white while open, with a value on the right.
    inline void Tab(const FHUDText& B,const FArea& A,float S,const FString& Name,const FString& Value,bool bOpen=true)
    {
        const float Cut=9*S;
        const FVector2D Corners[]={{A.X+Cut,A.Y},{A.X+A.W,A.Y},{A.X+A.W-Cut,A.Y+A.H},{A.X,A.Y+A.H}};
        const auto Letters=bOpen ? Paint(0x0c1726) : Paint(0xa8bdd0);
        Polygon(B,Corners,bOpen ? Paint(0xffffff) : Paint(0xffffff,.08f));
        B.DrawLabel(Caps(Name),A.X+18*S,A.CY(),20*S,Letters,A.W*.7f,0,EFace::Label,40);
        if (!Value.IsEmpty()) B.DrawLabel(Value,A.X+A.W-16*S,A.CY(),22*S,Letters,0,2,EFace::Label,0);
    }

    inline float KeyWide(const FString& Key,float S) { return FMath::Max(26.f,10.f+Measure(Key,15))*S; }
    // A key cap. Returns its right edge.
    inline float Key(const FHUDText& B,float X,float MidY,float S,const FString& Name)
    {
        const float W=KeyWide(Name,S);
        PryorsKeyArt::Key(B,X,MidY,W,26*S,15*S,Name);
        return X+W;
    }

    // Part of a ring between two radii, clockwise from the top. From and Share are parts of a turn. The colour goes from
    // Inner to Outer. Canvas lines ignore opacity, so faint rings need triangles.
    inline void Arc(const FHUDText& B,FVector2D Middle,float Low,float High,float From,float Share,FLinearColor Inner,FLinearColor Outer)
    {
        const int32 Sides=FMath::Max(1,FMath::CeilToInt32(96*Share));
        const auto At=[&](int32 I,float Far)
        {
            const float Angle=(From+Share*I/Sides)*UE_TWO_PI;
            return (Middle+FVector2D(FMath::Sin(Angle),-FMath::Cos(Angle))*Far)*B.Scale;
        };
        FCanvasTriangleItem Band(At(0,High),At(1,High),At(0,Low),GWhiteTexture);
        Band.TriangleList.SetNum(2*Sides);
        Band.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<Sides;++I)
        {
            FCanvasUVTri& First=Band.TriangleList[2*I];
            First.V0_Pos=At(I,High); First.V1_Pos=At(I+1,High); First.V2_Pos=At(I,Low);
            First.V0_Color=First.V1_Color=Outer; First.V2_Color=Inner;
            FCanvasUVTri& Second=Band.TriangleList[2*I+1];
            Second.V0_Pos=At(I+1,High); Second.V1_Pos=At(I+1,Low); Second.V2_Pos=At(I,Low);
            Second.V0_Color=Outer; Second.V1_Color=Second.V2_Color=Inner;
            for (FCanvasUVTri* Tri : {&First,&Second}) Tri->V0_UV=Tri->V1_UV=Tri->V2_UV=FVector2D::ZeroVector;
        }
        B.Canvas.DrawItem(Band);
    }

    // A straight stroke that keeps the opacity of its colour.
    inline void Stroke(const FHUDText& B,FVector2D From,FVector2D To,FLinearColor Color,float Width)
    {
        const FVector2D Along=(To-From).GetSafeNormal()*(Width*.5f),Side(Along.Y,-Along.X);
        const FVector2D Points[]={From+Side,To+Side,To-Side,From-Side};
        Polygon(B,Points,Color);
    }

    // Shade over the street behind a panel in the middle of the screen, gone at the corners.
    inline void Shade(const FHUDText& B,float Width,float Height)
    {
        const FVector2D Middle(Width*.5f,Height*.5f);
        const float Far=Middle.Size();
        const auto Ink=[](float Alpha){ return Paint(0x060d18,Alpha); };
        Arc(B,Middle,0,Far*.6f,0,1,Ink(.35f),Ink(.15f));
        Arc(B,Middle,Far*.6f,Far,0,1,Ink(.15f),Ink(0));
    }

    // ---------- The panels at home, in pixels of the study: a canvas whose scale already includes the 82 % ----------

    inline constexpr float Pad=14, Side=72, Pitch=76, TabTop=56, TabTall=40, GridTop=106, Tall=794, Foot=54;
    inline constexpr int32 Across=6;
    // The approved plan of a house, in a panel this wide: 13 pixels for each metre, seen from 30 degrees off the vertical.
    inline constexpr float PlanWide=1120, PlanMetre=13;

    // The canvas of these panels, with the pointer and the corner of the first one.
    struct FPage
    {
        float Scale=1,Width=0,Height=0,Left=0,Top=0;
        FPage(float SizeX,float SizeY)
        {
            Scale=FMath::Max(.01f,FMath::Min(SizeX/1600.f,SizeY/900.f)*.82f);
            Width=SizeX/Scale; Height=SizeY/Scale;
            Left=22/.82f; Top=110.4f/.82f+.5f*(Height-900/.82f);
        }
    };

    inline FArea Space(const FArea& Grid,int32 I) { return {Grid.X+I%Across*Pitch,Grid.Y+I/Across*Pitch,Side,Side}; }
    // A place of the plot, in metres, on the plan inside that panel.
    inline FVector2D OnPlan(const FArea& Panel,FVector2f Metres)
    {
        return {Panel.X+Pad+(Metres.X+58)*PlanMetre,Panel.Y+GridTop+320+Metres.Y*PlanMetre*.8660254f};
    }
    inline FString Thousands(int32 Value)
    {
        FString Text=FString::FromInt(Value);
        for (int32 I=Text.Len()-3;I>0;I-=3) Text.InsertAt(I,TEXT(' '));
        return Text;
    }

    // The street stays in sight on the right.
    inline void Dusk(const FHUDText& B,float Width,float Height)
    {
        const auto Ink=[](float Alpha){ return Paint(0x060d18,Alpha); };
        const auto Sweep=[&](float From,float To,FLinearColor Left,FLinearColor Right)
        {
            const FVector2D A(From*Width*B.Scale,0),C(To*Width*B.Scale,Height*B.Scale);
            FCanvasTriangleItem Item(A,FVector2D(C.X,A.Y),C,GWhiteTexture);
            Item.TriangleList.SetNum(2);
            Item.BlendMode=SE_BLEND_Translucent;
            FCanvasUVTri& First=Item.TriangleList[0];
            FCanvasUVTri& Second=Item.TriangleList[1];
            First.V0_Pos=A; First.V1_Pos=FVector2D(C.X,A.Y); First.V2_Pos=C;
            Second.V0_Pos=A; Second.V1_Pos=C; Second.V2_Pos=FVector2D(A.X,C.Y);
            First.V0_Color=Left; First.V1_Color=First.V2_Color=Right;
            Second.V0_Color=Second.V2_Color=Left; Second.V1_Color=Right;
            for (FCanvasUVTri* Tri : {&First,&Second}) Tri->V0_UV=Tri->V1_UV=Tri->V2_UV=FVector2D::ZeroVector;
            B.Canvas.DrawItem(Item);
        };
        Sweep(0,.40f,Ink(.45f),Ink(.40f));
        Sweep(.40f,.82f,Ink(.40f),Ink(.20f));
        Sweep(.82f,1,Ink(.20f),Ink(0));
    }

    // A panel with its title and, on the right, an amount of credits.
    inline void Panel(const FHUDText& B,const FArea& A,const FString& Title,const FString& Credits=FString())
    {
        Veil(B,A,1);
        B.DrawLabel(Caps(Title),A.X+Pad,A.Y+28,22,Paint(0xffffff),A.W*.62f,0,EFace::Title,0,Paint(0x060d18,.5f));
        if (Credits.IsEmpty()) return;
        B.DrawLabel(TEXT("cr"),A.X+A.W-Pad,A.Y+28,19,Paint(0xa8bdd0),0,2,EFace::Label,0);
        B.DrawLabel(Credits,A.X+A.W-Pad-22,A.Y+28,19,Paint(0xffffff),0,2,EFace::Label,0);
    }

    // Part of a texture, in its own pixels, over an area. What falls outside Window is cut.
    inline void Picture(const FHUDText& B,UTexture2D* Texture,FArea From,FArea To,FLinearColor Tint=FLinearColor::White,const FArea* Window=nullptr)
    {
        if (!Texture || To.W<=0 || To.H<=0) return;
        if (Window)
        {
            const float X0=FMath::Max(To.X,Window->X),Y0=FMath::Max(To.Y,Window->Y);
            const float X1=FMath::Min(To.X+To.W,Window->X+Window->W),Y1=FMath::Min(To.Y+To.H,Window->Y+Window->H);
            if (X1<=X0 || Y1<=Y0) return;
            const float KX=From.W/To.W,KY=From.H/To.H;
            From={From.X+(X0-To.X)*KX,From.Y+(Y0-To.Y)*KY,(X1-X0)*KX,(Y1-Y0)*KY};
            To={X0,Y0,X1-X0,Y1-Y0};
        }
        const float W=Texture->GetSurfaceWidth(),H=Texture->GetSurfaceHeight();
        if (W<=0 || H<=0) return;
        B.HUD.DrawTexture(Texture,To.X*B.Scale,To.Y*B.Scale,To.W*B.Scale,To.H*B.Scale,From.X/W,From.Y/H,From.W/W,From.H/H,Tint,BLEND_Translucent);
    }
    // A whole texture inside a square, with its own proportions.
    inline void Icon(const FHUDText& B,UTexture* Texture,float MidX,float MidY,float Size,float Alpha=1)
    {
        if (!Texture || Texture->GetSurfaceWidth()<=0 || Texture->GetSurfaceHeight()<=0) return;
        const float K=Size/FMath::Max(Texture->GetSurfaceWidth(),Texture->GetSurfaceHeight());
        const float W=K*Texture->GetSurfaceWidth(),H=K*Texture->GetSurfaceHeight();
        B.HUD.DrawTexture(Texture,(MidX-.5f*W)*B.Scale,(MidY-.5f*H)*B.Scale,W*B.Scale,H*B.Scale,0,0,1,1,FLinearColor(1,1,1,Alpha),BLEND_Translucent);
    }

    inline void Empty(const FHUDText& B,const FArea& A)
    {
        Fill(B,A,Paint(0xffffff,.043f),3);
        Outline(B,A,Paint(0xffffff,.05f),1,3);
    }
    // A space that does not exist yet.
    inline void Closed(const FHUDText& B,const FArea& A)
    {
        Fill(B,A,Paint(0x060d18,.22f),3);
        const auto Cross=Paint(0xa8bdd0,.30f);
        Stroke(B,{A.CX()-5,A.CY()-5},{A.CX()+5,A.CY()+5},Cross,1.4f);
        Stroke(B,{A.CX()+5,A.CY()-5},{A.CX()-5,A.CY()+5},Cross,1.4f);
    }
    // An object of the inventory. Pulse goes from 1 to 0 after it arrives and from -1 to 0 after it is refused.
    inline void Tile(const FHUDText& B,FArea A,UTexture* Texture,FLinearColor C,const FString& Corner,bool bOver,float Pulse=0,float Size=46,float Lift=0,float Alpha=1)
    {
        if (Pulse<0) A.X+=FMath::Sin(Pulse*25)*Pulse*3;
        const auto Dim=[Alpha](FLinearColor Color){ return Color.CopyWithNewOpacity(Color.A*Alpha); };
        Fill(B,A,Dim(Paint(0x262525,.90f)),3);
        FadePanel(B,A,C.CopyWithNewOpacity(0),Dim(C.CopyWithNewOpacity(.20f)),3);
        Outline(B,A,Dim(C.CopyWithNewOpacity(.22f)),1,3);
        B.Panel(A.X+1.5f,A.Y+A.H-2,A.W-3,2,Dim(C.CopyWithNewOpacity(.80f)),1);
        Icon(B,Texture,A.CX(),A.CY()-Lift,Size,Alpha);
        B.DrawLabel(Corner,A.X+A.W-6,A.Y+A.H-12,17,Dim(Paint(0xffffff)),A.W-10,2,EFace::Label,0,Dim(Paint(0x060d18,.9f)));
        if (bOver) { Fill(B,A,Paint(0xffffff,.07f),3); Outline(B,A,Paint(0xffffff),2,3); }
        else if (Pulse!=0) Outline(B,A,(Pulse>0 ? Paint(0xb8f25a) : Paint(0xff6b3d)).CopyWithNewOpacity(FMath::Abs(Pulse)),2,3);
    }

    // Pins over the plan. A guard, 28 pixels wide.
    inline void Person(const FHUDText& B,float X,float Y,float Alpha)
    {
        constexpr float K=28/46.f;
        const auto At=[&](float U,float V) { return FVector2D(X+(U-23)*K,Y+(V-26)*K); };
        const auto Skin=Paint(0xd9e3ec,Alpha);
        Arc(B,At(23,14),0,10*K,0,1,Skin,Skin);
        TArray<FVector2D,TInlineAllocator<16>> Body;
        for (int32 I=0;I<=12;++I) { const float A=UE_PI*(1-I/12.f); Body.Add(At(23+19*FMath::Cos(A),50-22*FMath::Sin(A))); }
        Polygon(B,Body,Skin);
        const FVector2D Vest[]={At(23,38),At(33,32),At(33,50),At(13,50),At(13,32)};
        Polygon(B,Vest,Paint(0x0c1726,.7f*Alpha));
    }
    inline void Pin(const FHUDText& B,const FArea& A,FLinearColor C,bool bOver,float Alpha=1)
    {
        Fill(B,{A.X,A.Y+3,A.W,A.H},Paint(0x000000,.4f*Alpha),4);
        Fill(B,A,Paint(0x10192a,.93f*Alpha),4);
        FadePanel(B,A,C.CopyWithNewOpacity(0),C.CopyWithNewOpacity(.26f*Alpha),4);
        Outline(B,A,bOver ? Paint(0xffffff) : C.CopyWithNewOpacity(Alpha),2,4);
    }

    // The rows of a text that fits a width.
    template<class TBoard>
    TArray<FString> Rows(const TBoard& B,const FString& Text,float Pixels,float Limit)
    {
        TArray<FString> Words,Lines;
        PryorsText::Show(Text).ParseIntoArray(Words,TEXT(" "));
        for (const auto& Word : Words)
        {
            if (!Lines.IsEmpty() && PryorsPrompt::Wide(B,Lines.Last()+TEXT(" ")+Word,Pixels,EFace::Text)<=Limit) Lines.Last()+=TEXT(" ")+Word;
            else Lines.Add(Word);
        }
        return Lines;
    }

    // What the pointer is on: name, a figure, what it does and, in orange, what stops it.
    struct FTip { FString Name,Figure,Stop; TArray<FString> Notes; };
    template<class TBoard>
    void Tip(const TBoard& B,const FTip& T,const FArea& At,const FPage& Page)
    {
        if (T.Name.IsEmpty()) return;
        constexpr float W=262,In=16,Line=19;
        TArray<FString> Notes;
        for (const auto& Note : T.Notes) Notes.Append(Rows(B,Note,14,W-2*In));
        const auto Stops=T.Stop.IsEmpty() ? TArray<FString>() : Rows(B,T.Stop,14,W-2*In);
        const int32 Many=Notes.Num()+Stops.Num();
        const float H=14+24+(T.Figure.IsEmpty() ? 0 : 22)+(Many ? 8+Many*Line : 0)+12;
        float X=At.X+At.W+10;
        if (X+W>Page.Width-6) X=At.X-W-10;
        const float Y=FMath::Clamp(At.Y,6.f,FMath::Max(6.f,Page.Height-H-6));
        const FArea A{X,Y,W,H};
        const auto Pale=Paint(0xa8bdd0);
        Fill(B,A,Paint(0x060d18,.91f),5);
        Outline(B,A,Pale,1,5);
        float Mid=Y+14+12;
        B.DrawLabel(Caps(T.Name),X+In,Mid,24,Paint(0xffffff),W-2*In,0,EFace::Label,0);
        Mid+=12;
        if (!T.Figure.IsEmpty()) { B.DrawLabel(T.Figure,X+In,Mid+13,16,Pale,W-2*In,0,EFace::Label,40); Mid+=22; }
        Mid+=8+Line*.5f;
        const auto Write=[&](const TArray<FString>& Lines,FLinearColor Color)
        {
            for (const auto& Each : Lines) { B.DrawLabel(Each,X+In,Mid,14,Color,W-2*In+2,0,EFace::Text,0); Mid+=Line; }
        };
        Write(Notes,Paint(0xd9e3ec));
        Write(Stops,Paint(0xff6b3d));
    }

    // A key and what it does, at the foot of a panel. Align 2 ends at X.
    template<class TBoard>
    void Hint(const TBoard& B,const FArea& A,const FString& Name,const FString& Text,int32 Align=0)
    {
        const float Mid=A.Y+A.H-Foot*.5f;
        const float X=Align==2 ? A.X+A.W-Pad-PryorsPrompt::Wide(B,Caps(Text),16)*1.08f-9-KeyWide(Name,1) : A.X+Pad;
        B.DrawLabel(Caps(Text),Key(B,X,Mid,1,Name)+9,Mid,16,Paint(0xffffff),A.W*.6f,0,EFace::Label,60);
    }
}
