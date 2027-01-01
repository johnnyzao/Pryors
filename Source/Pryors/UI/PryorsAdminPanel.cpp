#include "PryorsAdminMenu.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHUDText.h"
#include "PryorsInk.h"
#include "PryorsKeyArt.h"
#include "PryorsKeys.h"
#include "PryorsMenuPen.h"
#include "PryorsText.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "GameFramework/HUD.h"

// The menu in ink over the live world. Units are 1280 by 720. A light wash of ink on the left keeps the words legible
// over snow and over night, and only the chosen row is painted.
namespace
{
    using FMenu=FPryorsAdminMenu;
    using FNode=FMenu::FNode;
    using EFace=PryorsType::EFace;
    using PryorsMenuPen::FPen;
    constexpr int32 Lines=12;
    constexpr float Left=36,Top=44,Wide=350,High=31,Pad=14;
    constexpr int32 Speeds[]={5,20,60,130,250};

    struct FInk
    {
        const PryorsHUDCanvas::FHUDText& B;
        float W,H;
        float Alpha=1;

        FLinearColor Of(FLinearColor Color,float A=1) const { return Color.CopyWithNewOpacity(A*Alpha); }
        void Write(const FString& Line,float X,float Mid,float Px,EFace Face,float A=1,int32 Align=0,float Limit=0,bool bTranslate=true) const
        {
            B.DrawLabel(Line,X,Mid,Px,Of(PryorsInk::Bone,A),Limit,Align,Face,0,FLinearColor(PryorsInk::Ink).CopyWithNewOpacity(.85f*Alpha),bTranslate);
        }
        // Key and action. Returns the width it took.
        float Key(float X,float Mid,const FString& Name,const FString& What,bool bDraw=true) const
        {
            const float Cap=FMath::Max(24.f,FPen::Width(Name,14)+14),Total=Cap+7+FPen::Width(PryorsText::Show(What),15);
            if (bDraw)
            {
                PryorsKeyArt::Key(B,X,Mid,Cap,24,14,Name,Alpha);
                Write(What,X+Cap+7,Mid,15,EFace::Label);
            }
            return Total;
        }
        // Keys in lines that wrap. Returns the height.
        float Keys(float X,float Y,float Limit,TConstArrayView<TPair<FString,FString>> List,bool bColumn=false) const
        {
            float At=X,Line=Y+13;
            for (const auto& Each : List)
            {
                const float Took=Key(At,Line,Each.Key,Each.Value,false);
                if (At>X && (bColumn || At+Took>X+Limit)) { At=X; Line+=36; }
                Key(At,Line,Each.Key,Each.Value);
                At+=Took+16;
            }
            return Line+13-Y;
        }
        // Sentences, in lines of the given width.
        float Note(const FString& Source,float X,float Y,float Limit) const
        {
            TArray<FString> Words;
            PryorsText::Show(Source).ParseIntoArrayWS(Words);
            FString Line;
            const auto Flush=[&]
            {
                if (Line.IsEmpty()) return;
                Write(Line,X,Y+10,14.5f,EFace::Text,1,0,0,false);
                Y+=20;
                Line.Reset();
            };
            for (const FString& Word : Words)
            {
                const FString Next=Line.IsEmpty() ? Word : Line+TEXT(" ")+Word;
                if (!Line.IsEmpty() && FPen::Width(Next,14.5f,EFace::Text)>Limit) { Flush(); Line=Word; }
                else Line=Next;
            }
            Flush();
            return Y;
        }
        // Darkest at the edge of the screen, gone before the middle.
        void Wash() const
        {
            constexpr float Stops[][2]={{0,.45f},{.4f,.387f},{.65f,.225f},{.88f,.063f},{1,0}};
            FCanvasTriangleItem Item(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture);
            Item.TriangleList.Reset();
            Item.BlendMode=SE_BLEND_Translucent;
            for (int32 I=0;I+1<UE_ARRAY_COUNT(Stops);++I)
            {
                const float X0=Stops[I][0]*520*B.Scale,X1=Stops[I+1][0]*520*B.Scale,Y1=B.Canvas.SizeY;
                const FLinearColor C0=Of(PryorsInk::Ink,Stops[I][1]),C1=Of(PryorsInk::Ink,Stops[I+1][1]);
                const auto Tri=[&](FVector2D P0,FLinearColor K0,FVector2D P1,FLinearColor K1,FVector2D P2,FLinearColor K2)
                {
                    FCanvasUVTri& T=Item.TriangleList.AddDefaulted_GetRef();
                    T.V0_Pos=P0; T.V1_Pos=P1; T.V2_Pos=P2;
                    T.V0_Color=K0; T.V1_Color=K1; T.V2_Color=K2;
                    T.V0_UV=T.V1_UV=T.V2_UV=FVector2D::ZeroVector;
                };
                Tri({X0,0},C0,{X1,0},C1,{X1,Y1},C1);
                Tri({X0,0},C0,{X1,Y1},C1,{X0,Y1},C0);
            }
            B.Canvas.DrawItem(Item);
        }
        // Paint that arrives from the left.
        void Paint(float X,float Y,float Width,float Height,FLinearColor Color,float Across) const
        {
            if (UTexture2D* Art=PryorsInk::Texture(PryorsInk::EMark::Paint); Art && Across>0)
                B.HUD.DrawTexture(Art,X*B.Scale,Y*B.Scale,Width*Across*B.Scale,Height*B.Scale,0,0,Across,1,Of(Color),BLEND_Translucent);
        }
    };

    FString Metres(double Cm,bool bFine) { return bFine ? FString::Printf(TEXT("%.1f m"),Cm/100) : FString::Printf(TEXT("%.0f m"),Cm/100); }
    int32 Degrees(double Yaw) { return FMath::RoundToInt(FRotator::ClampAxis(Yaw))%360; }
}

bool FPryorsAdminMenu::Draw(AHUD& HUD,UCanvas& Canvas,APryorsPlayerController& PC)
{
    const double Clock=FPlatformTime::Seconds();
    const float Dt=float(FMath::Clamp(Clock-DrawnAt,0.,.1));
    DrawnAt=Clock;
    const bool bFly=Flying(PC);
    Blend=FMath::Clamp(Blend+(bOpen ? Dt : -Dt)/.14f,0.f,1.f);
    if (!bOpen && !bFly && !Selected.IsValid() && !Grabbed.IsValid() && !bAwaiting)
    {
        if (Ghost.IsValid()) DropGhost();
        if (Blend<=0 || !Root) return false;
    }
    if (Root) FillPlaced(PC);
    Frame(PC);

    const float Scale=FMath::Min(Canvas.SizeX/1280.f,Canvas.SizeY/720.f);
    const PryorsHUDCanvas::FHUDText B{{HUD,Canvas,Scale},nullptr};
    FInk Pen{B,Canvas.SizeX/Scale,Canvas.SizeY/Scale};
    FVector Eye;
    FRotator Look;
    PC.GetPlayerViewPoint(Eye,Look);

    // The object under the point of the camera, or the chosen one.
    AActor* Chosen=Grabbed.IsValid() ? Grabbed.Get() : Selected.Get();
    const auto Entry=[&](const AActor* Actor) { return PC.AdminPlaced.FindByPredicate([&](const FPryorsAdminPlaced& Each) { return Each.Actor==Actor; }); };
    if (AActor* Mark=Grabbed.IsValid() ? Grabbed.Get() : Hovered.IsValid() ? Hovered.Get() : Selected.Get())
        if (const auto* Placed=Entry(Mark))
        {
            FVector Middle,Extent;
            Mark->GetActorBounds(false,Middle,Extent);
            const double Low=Middle.Z-Extent.Z;
            const FVector At(Middle.X,Middle.Y,Low+FMath::Min(240.,Extent.Z*2)+15);
            if (((At-Eye)|Look.Vector())>20)
            {
                const FVector Screen=Canvas.Project(At);
                Pen.Write(Placed->Name,Screen.X/Scale,Screen.Y/Scale-30,21,EFace::Name,1,1);
                Pen.Write(Metres(FVector::Dist(Eye,Mark->GetActorLocation()),true),Screen.X/Scale,Screen.Y/Scale-10,16,EFace::Label,1,1,0,false);
            }
        }
    if (bFly || bOpen)
    {
        B.Shape(Pen.W*.5f,Pen.H*.5f,3.2f,false,FLinearColor(PryorsInk::Ink).CopyWithNewOpacity(.7f));
        B.Shape(Pen.W*.5f,Pen.H*.5f,2.4f,false,FLinearColor::White);
    }
    const float Right=Pen.W-36;
    if (bFly)
    {
        const FVector At=PC.GetPawn()->GetActorLocation();
        Pen.Write(TEXT("Noclip"),Right,56,30,EFace::Name,1,2);
        Pen.Write(FString::Printf(TEXT("X %.0f   Y %.0f   Z %.0f"),At.X,At.Y,At.Z),Right,85,15,EFace::Label,1,2,0,false);
        Pen.Write(FString::Printf(TEXT("%d°"),Degrees(Look.Yaw)),Right,107,15,EFace::Label,1,2,0,false);
        Pen.Write(FString::Printf(TEXT("%d m/s"),Speeds[FMath::Min<int32>(PC.FlightSpeed,4)]),Right,129,15,EFace::Label,1,2,0,false);
    }
    if (const auto* Placed=Chosen ? Entry(Chosen) : nullptr)
    {
        const float X=Right-200;
        const FVector At=Chosen->GetActorLocation();
        Pen.Write(Placed->Name,X,210,26,EFace::Name,1,0,200);
        const TPair<const TCHAR*,FString> Facts[]={{TEXT("X"),FString::Printf(TEXT("%.0f"),At.X)},{TEXT("Y"),FString::Printf(TEXT("%.0f"),At.Y)},
            {TEXT("Turn"),FString::Printf(TEXT("%d°"),Degrees(Chosen->GetActorRotation().Yaw))},{TEXT("Distance"),Metres(FVector::Dist(Eye,At),true)}};
        float Y=241;
        for (const auto& Fact : Facts)
        {
            Pen.Write(Fact.Key,X,Y,15,EFace::Label,.75f);
            Pen.Write(Fact.Value,Right,Y,15,EFace::Label,1,2,0,false);
            Y+=22;
        }
        TArray<TPair<FString,FString>> Keys;
        if (Grabbed.IsValid())
            Keys={{PryorsKeys::Name(EKeys::LeftMouseButton),TEXT("Leave here")},{TEXT("Wheel"),TEXT("Turn")}};
        else if (!bOpen)
            Keys={{TEXT("G"),TEXT("Move")},{TEXT("R"),TEXT("Turn")},{TEXT("C"),TEXT("Copy")},
                {PryorsKeys::Name(EKeys::Delete),TEXT("Remove")},{PryorsKeys::Name(EKeys::Escape),TEXT("Let go")}};
        Pen.Keys(X,Y+4,200,Keys,true);
    }
    if (bFly && !bOpen)
    {
        TPair<FString,FString> Keys[]={{PryorsKeys::Name(EPryorsAction::Admin),TEXT("Admin")},{PryorsKeys::Name(EPryorsAction::Flight),TEXT("Leave noclip")},
            {TEXT("Wheel"),TEXT("Speed")}};
        Pen.Keys(Left,Pen.H-34-26,600,Keys);
    }
    const bool bTakes=bOpen || bFly || Chosen;
    if (Blend<=0 || !Root) return bTakes;

    // -------------------------------------------------------------- menu
    Pen.Alpha=Blend;
    Pen.Wash();
    const float X=Left-14*(1-Blend);
    const auto All=Rows();
    const int32 At=Row(),Count=All.Num();
    const bool bHome=!Query && Stack.Num()==1;
    const auto Now=Current();
    Pen.Write(Title(),X,Top+22,38,EFace::Name);
    FString Path;
    if (Query) Path=Query->IsEmpty() ? FString(TEXT("…")) : *Query;
    else for (int32 I=1;I<Stack.Num()-1;++I) Path+=(Path.IsEmpty() ? TEXT("") : TEXT(" · "))+PryorsText::Show(Stack[I].List->Name);
    if (Count>Lines && !bHome) Path+=FString::Printf(TEXT("%s%d / %d"),Path.IsEmpty() ? TEXT("") : TEXT(" · "),At+1,Count);
    Pen.Write(Path,X+FPen::Width(PryorsText::Show(Title()),38,EFace::Name)+12,Top+29,15,EFace::Label,.8f,0,0,false);

    if (PaintedRow!=Now.Get() || PaintedAt<=0) { PaintedRow=Now.Get(); PaintedAt=Clock; }
    const float Across=FMath::Clamp(float((Clock-PaintedAt)/.11),0.f,1.f);
    const int32 From=bHome ? 0 : FMath::Clamp(At-Lines/2,0,FMath::Max(0,Count-Lines));
    const int32 To=bHome ? Count : FMath::Min(Count,From+Lines);
    // The paint runs over the row below, so it goes last.
    float Y=Top+54,NowY=-1;
    FString NowValue;
    const auto Text=[&](const FNode& Node,const FString& Value,float Y0,bool bNow)
    {
        const bool bCode=Node.Name==Node.Name.ToUpper();
        const EFace Face=bCode ? EFace::Label : EFace::Name;
        const float Px=bCode ? 20 : 21,Mid=Y0+High*.5f;
        const float Took=Value.IsEmpty() ? 0 : FPen::Width(Value,16)+10;
        if (bNow)
        {
            B.DrawLabel(Node.Name,X+Pad,Mid,Px,Pen.Of(PryorsInk::Ink),Wide-2*Pad-Took,0,Face,0);
            B.DrawLabel(Value,X+Wide-Pad,Mid,16,Pen.Of(PryorsInk::Ink),0,2,EFace::Label,0,FLinearColor::Transparent,false);
            return;
        }
        Pen.Write(Node.Name,X+Pad,Mid,Px,Face,1,0,Wide-2*Pad-Took);
        Pen.Write(Value,X+Wide-Pad,Mid,16,EFace::Label,.86f,2,0,false);
    };
    for (int32 I=From;I<To;++I)
    {
        const FNode& Node=*All[I];
        if (bHome && I==Root->Kids.Num())
        {
            Pen.Write(TEXT("Recent"),X+Pad,Y+13,14,EFace::Label,.75f);
            Y+=26;
        }
        else if (bHome && (I==1 || I==9)) Y+=12;
        const bool bNow=I==At;
        const auto Choice=[&](const FString& Value) { return bNow ? TEXT("‹ ")+Value+TEXT(" ›") : Value; };
        FString Value;
        if (Node.Do==FNode::PlacedList) { if (PlacedSeen>0) Value=FString::FromInt(PlacedSeen); }
        else if (Node.Do==FNode::List) Value=bNow ? TEXT("›") : TEXT("");
        else if (Node.Do==FNode::Noclip)
            Value=bNow ? Choice(PryorsText::Show(Node.Values[FMath::Min<int32>(PC.FlightSpeed,Node.Values.Num()-1)])) : PryorsText::Show(bFly ? TEXT("On") : TEXT("Off"));
        else if (Node.Values.IsValidIndex(Node.Value)) Value=Choice(PryorsText::Show(Node.Values[Node.Value]));
        else if (Node.Do==FNode::Select) { if (const AActor* Actor=Node.Actor.Get()) Value=Metres(FVector::Dist(Eye,Actor->GetActorLocation()),false); }
        else if (bNow && Node.Entry() && Placeable(*Node.Entry())) Value=Choice(FString::Printf(TEXT("%d°"),Turn));
        if (bNow) { NowY=Y; NowValue=Value; }
        else Text(Node,Value,Y,false);
        Y+=High;
    }
    if (NowY>=0)
    {
        Pen.Paint(X,NowY-1,Wide,56,Now->bDanger ? PryorsInk::Danger : PryorsInk::Bone,Across);
        Text(*Now,NowValue,NowY,true);
    }
    if (!Count)
    {
        Pen.Write(Query && Query->TrimStartAndEnd().IsEmpty() ? TEXT("Type a name") : TEXT("Nothing here"),X+Pad,Y+High*.5f,21,EFace::Name);
        Y+=High;
    }

    Y+=26;
    const float InfoTop=Y;
    if (Clock<PlacedUntil && !Status.IsEmpty()) Pen.Write(Status,X+Pad,Y+11,19,EFace::Name,1,0,430);
    else if (Ghost.IsValid() && Ghost->IsHidden() && !bSiteReady)
        Pen.Write(TEXT("Finding an open spot"),X+Pad,Y+11,19,EFace::Name,1,0,430);
    else if (bSiteReady && SiteDistance>=1 && Ghost.IsValid() && !Status.StartsWith(TEXT("Too many")))
        Pen.Write(FString::Printf(TEXT("Open spot %.1f m away"),SiteDistance*.01),X+Pad,Y+11,19,EFace::Name,1,0,430);
    else if (!Status.IsEmpty()) Pen.Write(Status,X+Pad,Y+11,19,EFace::Name,1,0,430);
    else if (Now)
    {
        if (Query && !Now->Path.IsEmpty()) { Pen.Write(Now->Path,X+Pad,Y+10,14.5f,EFace::Text,1,0,0,false); Y+=20; }
        Y=Pen.Note(Now->Detail,X+Pad,Y,Wide-2*Pad);
    }
    Y=FMath::Max(Y,InfoTop+42)+8;

    TArray<TPair<FString,FString>> Keys;
    if (Now)
    {
        const bool bTurns=Now->Values.IsEmpty() && Now->Entry() && Placeable(*Now->Entry());
        Keys.Add({PryorsKeys::Name(EKeys::Enter),Now->Do==FNode::Noclip && bFly ? FString(TEXT("Leave")) : Now->Verb});
        if (bTurns || Now->Values.Num()) Keys.Add({TEXT("‹ ›"),bTurns ? FString(TEXT("Turn")) : FString(Now->Label)});
    }
    if (Query || Stack.Num()>1) Keys.Add({PryorsKeys::Name(EKeys::BackSpace),TEXT("Back")});
    if (!Query)
    {
        Keys.Add({TEXT("F"),TEXT("Search")});
        Keys.Add({PryorsKeys::Name(EPryorsAction::Admin),TEXT("Close")});
    }
    Pen.Keys(X+Pad,Y,Wide+60,Keys);

    if (const FEntry* Item=Now ? Now->Entry() : nullptr)
        if (UTexture* Art=Picture(*Item))
        {
            const float ArtW=Art->GetSurfaceWidth(),ArtH=Art->GetSurfaceHeight();
            const float Fit=FMath::Min(210/FMath::Max(1.f,ArtW),130/FMath::Max(1.f,ArtH));
            const float W=ArtW*Fit,H=ArtH*Fit,PX=410,PY=100+(130-H)*.5f;
            HUD.DrawTexture(Art,PX*Scale,(PY+4)*Scale,W*Scale,H*Scale,0,0,1,1,FLinearColor(0,0,0,.45f*Blend),BLEND_Translucent);
            HUD.DrawTexture(Art,PX*Scale,PY*Scale,W*Scale,H*Scale,0,0,1,1,FLinearColor(1,1,1,Blend),BLEND_Translucent);
        }
    return bTakes;
}
