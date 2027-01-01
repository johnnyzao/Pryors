#include "PryorsGallery.h"
#include "PryorsWardrobeSet.h"
#include "PryorsGuildEmblem.h"
#include "PryorsNametags.h"
#include "PryorsKeys.h"
#include "PryorsTrade.h"
#include "PryorsPaper.h"
#include "PryorsMenu.h"
#include "PryorsInk.h"
#include "PryorsCave.h"
#include "PryorsMenuScene.h"
#include "PryorsProfile.h"
#include "PryorsPremiumStore.h"
#include "../Commerce/PryorsLocalCommerce.h"
#include "PryorsMenuPen.h"
#include "PryorsKeyArt.h"
#include "PryorsNotice.h"
#include "PryorsSettingsPanel.h"
#include "PryorsCar.h"
#include "PryorsConnection.h"
#include "PryorsPlayTime.h"
#include "PryorsSfx.h"
#include "PryorsWorldMap.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Components/AudioComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "PryorsText.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/PlatformApplicationMisc.h"
#include "HAL/PlatformTime.h"
#include "HAL/FileManager.h"
#include "PryorsIntro.h"
#include "PryorsBooking.h"
#include "Layout/Clipping.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBox.h"

namespace GalleryUI
{
    // Nine rows fit above the Back button. Longer garages use two columns.
    FBox2f GarageTile(int32 Row)
    {
        constexpr int32 Rows=9;
        const bool Pair=APryorsCar::CivilianCount>Rows;
        const FVector2f At(PryorsMenu::Left+(Row/Rows)*192,192+(Row%Rows)*32);
        return FBox2f(At,At+FVector2f(Pair ? 186 : 378,29));
    }
    // The colours stand beside the Back button.
    FBox2f CoatTile(int32 Index)
    {
        const FVector2f At(PryorsMenu::Left+168+Index*43,486);
        return FBox2f(At,At+FVector2f(34,34));
    }
    float Scale(const FGeometry& G)
    {
        const auto Size=G.GetLocalSize();
        return FMath::Max(.01f,float(FMath::Min(Size.X/1280.,Size.Y/720.)));
    }
    // Where each word of the bar starts and how wide it is. The widths change with the language.
    struct FBar
    {
        float X[PryorsMenu::Count],W[PryorsMenu::Count];
        FBar()
        {
            using namespace PryorsMenu;
            float All=BarGap*(Count-1);
            for (int32 I=0;I<Count;++I) All+=W[I]=PryorsMenuPen::FPen::Width(Names[I],I==0 ? FirstPx : RowPx,
                I==0 ? PryorsType::EFace::Title : PryorsType::EFace::Label);
            float At=640-All*.5f;
            for (int32 I=0;I<Count;++I) { X[I]=At; At+=W[I]+BarGap; }
        }
    };
}

int32 UPryorsGalleryUI::MenuHit(const APryorsGallery& P,const FGeometry& G,const FPointerEvent& E)
{
    const float S=GalleryUI::Scale(G);
    const FVector2D Pos=(G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/S+FVector2D(640,360);
    if (P.View==EGalleryView::Menu && P.ShortMenu()) return P.bOnFoot ? INDEX_NONE : P.ShortHit(Pos);
    if (P.View!=EGalleryView::Menu || FMath::Abs(Pos.Y-PryorsMenu::BarMiddle)>PryorsMenu::BarReach) return INDEX_NONE;
    const GalleryUI::FBar Bar;
    for (int32 I=0;I<PryorsMenu::Count;++I)
        if (Pos.X>=Bar.X[I]-PryorsMenu::BarGap*.5f && Pos.X<Bar.X[I]+Bar.W[I]+PryorsMenu::BarGap*.5f) return I;
    return INDEX_NONE;
}

TSharedRef<SWidget> UPryorsGalleryUI::RebuildWidget() { return SNew(SBox); }

int32 UPryorsGalleryUI::PaintMenu(const APryorsGallery& Player,const FGeometry& G,FSlateWindowElementList& Out,int32 Layer) const
{
    const FVector2f ViewSize(G.GetLocalSize());
    const float S=GalleryUI::Scale(G);
    const FVector2f Origin=(ViewSize-FVector2f(1280,720)*S)*.5f;
    const auto Color=[](uint8 R,uint8 Green,uint8 B,float Alpha=1.f)
    {
        FLinearColor Value=FLinearColor::FromSRGBColor(FColor(R,Green,B));
        Value.A=Alpha;
        return Value;
    };
    const auto Smooth=[](float A,float B,float X)
    {
        const float T=FMath::Clamp((X-A)/FMath::Max(.0001f,B-A),0.f,1.f);
        return T*T*(3.f-2.f*T);
    };
    const auto EaseOut=[](float A,float B,float X)
    {
        const float T=FMath::Clamp((X-A)/FMath::Max(.0001f,B-A),0.f,1.f);
        return 1.f-FMath::Pow(1.f-T,3.f);
    };

    // Approved Sal & Cobalto palette
    const auto Cobalt=Color(12,23,38);
    const auto CobaltDeep=Color(6,13,24);
    const auto Gold=PryorsMenuPen::Gold;
    const auto Lime=Color(184,242,90);
    const auto White=Color(255,255,255);
    const auto Fog=Color(168,189,208);

    const auto Geo=[&](float X,float Y,float W,float H)
    {
        return G.ToPaintGeometry(FVector2f(W,H),FSlateLayoutTransform(S,Origin+FVector2f(X,Y)*S));
    };
    const auto Round=[&](float X,float Y,float W,float H,float Radius,FLinearColor Fill,FLinearColor Outline=FLinearColor::Transparent,float Border=0.f)
    {
        const FSlateRoundedBoxBrush Brush(FLinearColor::White,Radius,Outline,Border);
        FSlateDrawElement::MakeBox(Out,++Layer,Geo(X,Y,W,H),&Brush,ESlateDrawEffect::None,Fill);
    };
    const auto Text=[&](float X,float Y,float Size,const TCHAR* Label,FLinearColor Tint,const FName Typeface=FName("Regular"))
    {
        if (Tint.A<=.005f) return;
        const auto Face=PryorsType::Face(Typeface);
        const auto Font=PryorsType::Font(Face,Size);
        Y-=PryorsType::Lift(Face,Size);
        FSlateDrawElement::MakeText(Out,++Layer,Geo(X,Y,680,165),PryorsText::Show(Label),Font,ESlateDrawEffect::None,Tint);
    };
    const PryorsMenuPen::FPen Pen(G,Out,Layer,S,nullptr);

    const float T=Player.MenuTime;
    const float NormX=HoverPos.X>=0.f ? FMath::Clamp((float(HoverPos.X)-640.f)/640.f,-1.f,1.f) : 0.f;
    const float NormY=HoverPos.Y>=0.f ? FMath::Clamp((float(HoverPos.Y)-360.f)/360.f,-1.f,1.f) : 0.f;

    Out.PushClip(FSlateClippingZone(G));
    const auto WholeView=G.ToPaintGeometry(ViewSize,FSlateLayoutTransform());

    // The opening paints its wall over this panel until its name is complete.
    const bool bShowBoot=Player.Intro && Player.IsMenuLoading();
    const float RevealT=bShowBoot ? FMath::Max(0.f,Player.Intro->Reveal()) : 10.f;
    if (RevealT<=0.f)
    {
        FSlateDrawElement::MakeBox(Out,++Layer,WholeView,FCoreStyle::Get().GetBrush("WhiteBrush"),ESlateDrawEffect::None,FLinearColor::Black);
        Player.Intro->Paint(Out,Layer,G);
        Out.PopClip();
        return Layer;
    }
    const float SceneA=bShowBoot ? Smooth(.02f,.62f,RevealT) : 1.f;

    // 1. The basement is rendered behind this panel. Until it is ready the picture stays black.
    const bool bScene=!Player.bBase;
    if (bScene)
    {
        const bool bReady=Player.Basement && Player.Basement->Shown();
        // Behind the wall of the opening the room is dark, and it lights up as the name leaves.
        const float Black=!bReady ? 1.f : bShowBoot ? Player.Intro->Dark() : 0.f;
        if (Black>.005f) FSlateDrawElement::MakeBox(Out,++Layer,WholeView,FCoreStyle::Get().GetBrush("WhiteBrush"),
            ESlateDrawEffect::None,FLinearColor(0,0,0,Black));
    }
    // The bay stays behind My Base.
    else if (Player.MenuArt)
    {
        FSlateBrush BgBrush;
        BgBrush.SetResourceObject(Player.MenuArt);
        const float ImgW=FMath::Max(1.f,float(Player.MenuArt->GetSizeX()));
        const float ImgH=FMath::Max(1.f,float(Player.MenuArt->GetSizeY()));
        const float Cover=FMath::Max(ViewSize.X/ImgW,ViewSize.Y/ImgH);
        const float Zoom=1.035f+0.008f*FMath::Sin(T*.24f);
        const float DrawW=ImgW*Cover*Zoom, DrawH=ImgH*Cover*Zoom;
        const float SwayX=NormX*12.f*S+FMath::Sin(T*.32f)*6.f*S;
        const float SwayY=NormY*7.f*S+FMath::Cos(T*.23f)*3.5f*S;
        const FVector2f Pos((ViewSize.X-DrawW)*.5f+SwayX,(ViewSize.Y-DrawH)*.5f+SwayY);
        FSlateDrawElement::MakeBox(Out,++Layer,G.ToPaintGeometry(FVector2f(DrawW,DrawH),FSlateLayoutTransform(Pos)),
            &BgBrush,ESlateDrawEffect::None,White.CopyWithNewOpacity(SceneA));
    }
    else
    {
        FSlateDrawElement::MakeBox(Out,++Layer,WholeView,FCoreStyle::Get().GetBrush("WhiteBrush"),ESlateDrawEffect::None,CobaltDeep.CopyWithNewOpacity(SceneA));
    }

    if (const UPryorsGuild* GuildAlert=Player.GetGameInstance()->GetSubsystem<UPryorsGuild>();
        GuildAlert && !Player.GuildPage.bOpen && !GuildAlert->Notice.IsEmpty() && GuildAlert->AlertUntil>FPlatformTime::Seconds())
    {
        // The menu counts 1280 units across and the notices 1600.
        const auto Kind=GuildAlert->bAlertDanger ? PryorsNotice::EKind::Danger : PryorsNotice::EKind::Info;
        PryorsNotice::Show(Pen,Kind,GuildAlert->Notice,PryorsMenu::Right*1.25f-PryorsNotice::Width(GuildAlert->Notice,Kind)*.5f,222);
    }

    // The bar and the title come last, when the name has reached its corner.
    const float BarAt=bShowBoot && Player.Intro->Cut() ? .18f : .6f;
    const float MenuMaster=bShowBoot ? EaseOut(BarAt,BarAt+.3f,RevealT) : 1.f;

    // The menu only darkens the strip under its bar: nothing covers the room.
    const bool bPage=Player.bBase;
    if (const float Bar=MenuMaster*Player.BarRows();!bPage && Bar>.005f && Player.ShortMenu())
        FSlateDrawElement::MakeGradient(Out,++Layer,WholeView,{
            {FVector2f(0,ViewSize.Y*.67f),Color(0,0,0,0)},
            {FVector2f(0,ViewSize.Y*.83f),Color(0,0,0,.66f*Bar)},
            {FVector2f(0,ViewSize.Y),Color(0,0,0,.93f*Bar)}
        },Orient_Horizontal);
    else if (!bPage && Bar>.005f)
        FSlateDrawElement::MakeGradient(Out,++Layer,WholeView,{
            {FVector2f::ZeroVector,Color(4,7,13,.85f*Bar)},
            {FVector2f(0,Origin.Y+65*S),Color(4,7,13,0)},
            {FVector2f(0,ViewSize.Y),Color(4,7,13,0)}
        },Orient_Horizontal);
    if (bPage)
    {
        const auto Shade=[&](float Alpha) { return Color(6,10,18,Alpha); };
        if (bScene) FSlateDrawElement::MakeBox(Out,++Layer,WholeView,FCoreStyle::Get().GetBrush("WhiteBrush"),
            ESlateDrawEffect::None,Shade(.5f));
        FSlateDrawElement::MakeGradient(Out,++Layer,WholeView,{
            {FVector2f::ZeroVector,Shade(.88f)},
            {FVector2f(Origin.X+307*S,0),Shade(.6f)},
            {FVector2f(Origin.X+900*S,0),Shade(0)},
            {FVector2f(ViewSize.X,0),Shade(0)}
        },Orient_Vertical);
        FSlateDrawElement::MakeGradient(Out,++Layer,WholeView,{
            {FVector2f::ZeroVector,Shade(0)},
            {FVector2f(0,ViewSize.Y*.74f),Shade(0)},
            {FVector2f(0,ViewSize.Y),Shade(.7f)}
        },Orient_Horizontal);
    }

    const float X=PryorsMenu::Left;
    if (bPage) Player.Stage.Page=1;
    if (Player.bBase)
    {
        const auto Dark=Color(12,23,38,.92f);
        if (Player.bGarageMenu)
        {
            Pen.Heading(TEXT("Garage"),T*.12f,1,108);
            Text(X,161,13,TEXT("CHANGE VEHICLE"),Lime,FName("Bold"));
            for (int32 GarageRow=0;GarageRow<APryorsCar::CivilianCount;++GarageRow)
            {
                const int32 Variant=APryorsCar::GarageCars[GarageRow];
                const FBox2f Tile=GalleryUI::GarageTile(GarageRow);
                const float Left=Tile.Min.X,Y=Tile.Min.Y,Wide=Tile.Max.X-Left;
                const bool Focus=Player.GarageFocus==Variant,Active=Player.GarageCarIndex==Variant;
                Round(Left,Y,Wide,29,8,Focus ? Gold : Dark,Active ? Lime : Dark,Active ? 2 : 0);
                Text(Left+20,Y+1,16,APryorsCar::FleetName(Variant),Focus ? Cobalt : White,FName("Bold"));
                // A dot fits beside the longest name, the word does not.
                if (Active) Round(Left+Wide-15,Y+11.5f,6,6,3,Focus ? Cobalt : Lime);
            }
            Round(X,483,146,40,6,Dark);
            Text(X+18,491,14,TEXT("Back"),White,FName("Bold"));
            const int32 Coat=Player.GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCoat;
            for (int32 I=0;I<APryorsCar::Coats().Num();++I)
            {
                const auto At=GalleryUI::CoatTile(I).Min;
                const FColor Swatch=APryorsCar::Coats()[I].Swatch;
                Round(At.X,At.Y,34,34,17,Color(Swatch.R,Swatch.G,Swatch.B),I==Coat ? Lime : Color(255,255,255,.3f),I==Coat ? 3.f : 1.f);
            }
            Text(X,530,12,APryorsCar::Coats()[Coat].Name,White,FName("Bold"));
            Text(X,552,12,TEXT("Your selection comes with you to the city."),Fog);
            if (!Player.Status.IsEmpty()) Text(X,582,12,*Player.Status,White);
            Out.PopClip();
            return Layer;
        }
        Pen.Heading(TEXT("My Base"),T*.12f,1,108);
        Text(X,172,13,TEXT("CHOOSE A ROLE"),Fog,FName("Bold"));
        const TCHAR* Descriptions[]={
            TEXT("Search the city for crates and sell at the dock."),
            TEXT("Respond to reports and arrest suspects."),
            TEXT("Deliver packages and report robberies.")
        };
        for (int32 I=0;I<3;++I)
        {
            const float Y=205+I*79;
            const bool Focus=Player.BaseRow==I,Chosen=Player.BaseProfile==I;
            Round(X,Y,474,71,8,Focus ? Gold : Dark,Chosen ? Lime : Color(255,255,255,.14f),Chosen ? 2.f : 1.f);
            Text(X+20,Y+8,17,PryorsCity::Name(I),Focus ? Cobalt : White,FName("Bold"));
            Text(X+20,Y+39,12,Descriptions[I],Focus ? Cobalt : Fog);
            if (Chosen) Text(X+375,Y+11,10,TEXT("ACTIVE"),Focus ? Cobalt : Lime,FName("Bold"));
        }
        const TCHAR* Actions[]={TEXT("Play solo"),*Player.Address,TEXT("Join server"),TEXT("Join as Admin (K)"),TEXT("Back")};
        for (int32 I=0;I<5;++I)
        {
            const float Y=447+I*43;
            const bool Focus=Player.BaseRow==3+I;
            Round(X,Y,474,38,6,Focus ? Gold : Dark,I==3 && !Focus ? Lime : Color(255,255,255,.12f),1.f);
            if (I==1) Text(X+20,Y+10,11,TEXT("IP AND PORT"),Focus ? Cobalt : Fog,FName("Bold"));
            Text(X+(I==1 ? 142 : 20),Y+7,14,Actions[I],Focus ? Cobalt : I==3 ? Lime : White,FName("Bold"));
        }
        Round(810,80,394,270,12,Dark,Gold.CopyWithNewOpacity(.35f),1.f);
        Text(838,103,12,TEXT("VAULT    /    ON THIS PC"),Gold,FName("Bold"));
        Text(836,133,32,*FString::Printf(TEXT("$%d"),Player.Home.Credits),White,FName("Bold"));
        Round(838,201,338,1,0,Color(168,189,208,.28f));
        const int32 Counts[]={Player.Home.Hauls,Player.Home.Arrests,Player.Home.Deliveries};
        const TCHAR* Titles[]={TEXT("Bags extracted"),TEXT("Arrests"),TEXT("Deliveries")};
        for (int32 I=0;I<3;++I)
        {
            Text(838,220+I*36,13,Titles[I],Fog);
            Text(1108,220+I*36,14,*FString::FromInt(Counts[I]),White,FName("Bold"));
        }
        if (const auto* PlayTime=Player.GetGameInstance()->GetSubsystem<UPryorsPlayTime>())
        {
            Text(838,324,13,TEXT("Play time"),Fog);
            Text(1036,324,14,*PlayTime->DisplayTotal(),White,FName("Bold"));
        }
        Round(810,366,394,80,10,Dark,Lime,1.f);
        Text(838,380,16,TEXT("TESTZONE"),Lime,FName("Bold"));
        Text(838,414,12,TEXT("TestZone · Free practice"),White);
        const bool GarageFocus=Player.BaseRow==8;
        Round(810,462,394,65,12,GarageFocus ? Gold : Dark,Lime,1);
        Text(838,470,11,TEXT("GARAGE"),GarageFocus ? Cobalt : Lime,FName("Bold"));
        Text(838,490,18,APryorsCar::FleetName(Player.GarageCarIndex),GarageFocus ? Cobalt : White,FName("Bold"));
        Text(1054,495,12,TEXT("Change vehicle"),GarageFocus ? Cobalt : Fog);
        Round(810,541,394,107,12,Dark);
        Text(838,550,12,TEXT("TIDE HOUSE    /    WEST"),Lime,FName("Bold"));
        Text(838,573,18,*FString::Printf(TEXT("%s   ·   %d/%d slots"),PryorsTrade::ItemName(Player.Home.Pack),
            Player.Home.Used(),Player.Home.Capacity()),White,FName("Bold"));
        Text(838,606,13,Player.Home.Vest ? PryorsTrade::ItemName(Player.Home.Vest) : TEXT("No vest"),Fog);

        Text(X,664,12,Player.Status.IsEmpty() ? TEXT("Your vault stays with you when you change servers.") : *Player.Status,White);
        Out.PopClip();
        return Layer;
    }

    // Workbench and the walkable basement share the right edge of Quit.
    if (!bShowBoot && Player.Basement && Player.Basement->Shown() && !Player.PageOpen() &&
        !Player.Away() && Player.FootCut<0 && !Player.GetWorldTimerManager().IsTimerActive(Player.Leaving))
    {
        const FString Balance=PryorsStoreCase::Price(PryorsSC::Get().Balance());
        constexpr float BalancePx=16;
        // Measure at the final scale so glyph rounding does not move the right edge.
        const float BalanceScale=FMath::Max(.01f,S*float(G.GetAccumulatedLayoutTransform().GetScale()));
        const auto BalanceFont=PryorsType::Font(PryorsType::EFace::Label,BalancePx*.75f);
        const float BalanceWidth=FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Balance,BalanceFont,BalanceScale).X/BalanceScale;
        Pen.Label(PryorsMenu::WorkbenchRight-BalanceWidth,Player.ShortMenu() ? 32.f : 64.f,
            BalancePx,Balance,PryorsInk::Bone,0,false,true);
    }

    // 2. The bar.
    auto& Stage=Player.Stage;
    const float Dt=Stage.Clock.Tick();
    if (Stage.Page!=0) { Stage.Page=0; Stage.Entered=0; }
    // The first entry follows the name.
    Stage.Entered=bShowBoot ? FMath::Max(0.f,RevealT-BarAt) : Stage.Entered+Dt;
    // PLAY: the bar leaves by the top while the camera goes to the map.
    const float FootFade=Player.Basement ? 1.f-FMath::SmoothStep(0.f,.44f,Player.Basement->FootTravel) : 1.f;
    const float Stay=Player.bOnFoot ? 0.f : FootFade*(1.f-PryorsMenuPen::Part((1.f-Player.BarRows())*.31f,0,.2f));
    if (const float A=PryorsMenuPen::Out(Stage.Entered,0,.35f)*Stay;A>.005f)
    {
        const int32 Row=FMath::Clamp(Player.MenuRow,0,PryorsMenu::Count-1);
        const float Drop=42.f*FMath::Square(1.f-A),Middle=PryorsMenu::BarMiddle-Drop;
        const GalleryUI::FBar Bar;
        if (Player.ShortMenu()) Player.PaintShortMenu(Pen,A,Drop);
        else for (int32 I=0;I<PryorsMenu::Count;++I)
        {
            const auto Ink=(I==Row ? Gold : Color(168,172,178)).CopyWithNewOpacity(A);
            if (I==0) Pen.Title(Bar.X[I],Middle,PryorsMenu::FirstPx,PryorsMenu::Names[I],Ink,0,false,true);
            else Pen.Label(Bar.X[I],Middle,PryorsMenu::RowPx,PryorsMenu::Names[I],Ink,0,false,true);
            // Somebody is calling: the lamp of the phone, beside its word.
            if (I==PryorsMenu::Phone && Player.Phone.View.Glow>.005f)
                Pen.Box(Bar.X[I]+Bar.W[I]+5,Middle-9,6,6,Gold.CopyWithNewOpacity(A*Player.Phone.View.Glow),3);
        }
    }

    // 3. The name. The opening brings it here itself, at this same place and size. After a skip it only appears.
    const bool bBrings=bShowBoot && !Player.Intro->Cut();
    if (bShowBoot) Player.Intro->Paint(Out,Layer,G);
    if (Player.NameArt && !bBrings)
    {
        const PryorsMenu::FNamePlace Rest=PryorsMenu::NamePlace();
        const float W=Rest.Wide, H=W*APryorsIntro::ArtHeight/APryorsIntro::ArtWidth;
        const float NameX=Rest.Left, NameY=Rest.Middle-H*.5f;
        const float NameA=bShowBoot ? Smooth(.18f,.38f,RevealT) : Stay;
        FSlateBrush NameBrush;
        NameBrush.SetResourceObject(Player.NameArt);
        if (NameA>.005f)
            FSlateDrawElement::MakeBox(Out,++Layer,Geo(NameX,NameY,W,H),&NameBrush,ESlateDrawEffect::None,White.CopyWithNewOpacity(NameA));
    }

    // 4. On foot the key and what it does sit on the object, like in a match, on the 1280 scale of the menu.
    const auto Caption=[&Pen](float X,float Mid,const FString& Key,const TCHAR* What,bool bCentre,float A)
    {
        PryorsKeyArt::Caption(Pen,X,Mid,Key,What,bCentre,A);
    };
    if (Player.bOnFoot)
    {
        // In the order of APryorsCave::ESpot.
        static const TCHAR* const Uses[]={TEXT("Use the phone"),TEXT("Look at the map"),TEXT("Open the settings"),TEXT("Open the guild cabinet"),
            TEXT("Look at the shelf"),TEXT("Read the police file"),TEXT("Open the store case"),TEXT("Open the wardrobe"),TEXT("Go out"),TEXT("Read the newspaper")};
        static_assert(UE_ARRAY_COUNT(Uses)==APryorsCave::Spots);
        FVector2D At;
        if (const int32 Spot=Player.FootTarget();Spot!=INDEX_NONE && Player.Basement->Where(APryorsCave::At(Spot),At))
            Caption(At.X,FMath::Clamp(float(At.Y),90.f,620.f),PryorsKeys::Name(EPryorsAction::Use),Uses[Spot],true,1);
        if (!Player.PageOpen() && !Player.Away() && Player.FootCut<0)
        {
            Caption(1280-PryorsMenu::NameLeft,PryorsMenu::NameMiddle,TEXT("Esc"),TEXT("Sit down"),false,.9f);
            if (Player.ShortMenu())
                Caption(1280-PryorsMenu::NameLeft,PryorsMenu::NameMiddle-34,PryorsKeys::Name(EPryorsAction::Map),TEXT("Map"),false,.9f);
        }
    }
    else if (const float A=PryorsMenuPen::Out(Stage.Entered,.3f,.8f)*Stay;!Player.ShortMenu() && A>.005f && Player.Basement && Player.Basement->Shown())
        Caption(1280-PryorsMenu::NameLeft,PryorsMenu::NameMiddle,PryorsKeys::Name(EPryorsAction::Forward),TEXT("Walk around"),false,.9f*A);
    if (const float Black=Player.FootBlack();Black>0)
        FSlateDrawElement::MakeBox(Out,++Layer,WholeView,FCoreStyle::Get().GetBrush("WhiteBrush"),ESlateDrawEffect::None,FLinearColor(0,0,0,Black));

    // Leaving for another level: the picture goes dark while the choice is heard.
    if (const float Gone=Player.GetWorldTimerManager().GetTimerElapsed(Player.Leaving);Gone>0.f)
        FSlateDrawElement::MakeBox(Out,++Layer,WholeView,FCoreStyle::Get().GetBrush("WhiteBrush"),
            ESlateDrawEffect::None,FLinearColor(0,0,0,Smooth(0.f,.28f,Gone)));

    Out.PopClip();
    return Layer;
}

int32 UPryorsGalleryUI::NativePaint(const FPaintArgs& Args,const FGeometry& G,const FSlateRect& Cull,
    FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle& Style,bool Enabled) const
{
    using namespace GalleryUI;
    const auto* P=GetOwningPlayer<APryorsGallery>();
    if (!P) return Layer;
    if (P->bFitting) return PaintStreet(*P,G,Out,Layer);
    if (P->Booking) return P->Booking->Paint(G,Out,Layer);
    if (P->View==EGalleryView::Menu)
    {
        if (P->bCollection)
        {
            const PryorsMenuPen::FPen Pen(G,Out,Layer,Scale(G),nullptr);
            P->PaintCollection(Pen,HoverPos);
            return Layer;
        }
        Layer=PaintMenu(*P,G,Out,Layer);
        if (!P->bBase && P->WorldMap.Fly>0)
        {
            const auto& Map=P->WorldMap;
            Map.bSpots=P->Basement!=nullptr;
            for (int32 I=0;I<PryorsWorldMap::PlaceCount && Map.bSpots;++I) Map.bSpots=P->Basement->Where(I,Map.Spot[I]);
#if !UE_BUILD_SHIPPING
            if (FParse::Param(FCommandLine::Get(),TEXT("BakePipasMap")) && Map.bSpots)
            {
                static bool Logged=false;
                if (!Logged && Map.Since>.4f) {
                    for (int32 I=0;I<PryorsWorldMap::PlaceCount;++I)
                    {
                        FVector2D At;
                        P->Basement->Where(I,At);
                        UE_LOG(LogTemp,Display,TEXT("MAP_PIN %d %.3f %.3f"),I,At.X,At.Y);
                    }
                    Logged=true;
                }
                return Layer;
            }
#endif
            Layer=PryorsWorldMap::Paint(Map,G,Out,Layer);
        }
        if (const auto& Phone=P->Phone;Phone.View.Fly>0 && !P->bBase)
        {
            Phone.bSpots=P->Basement!=nullptr;
            for (int32 I=0;I<PryorsPhone::PointCount && Phone.bSpots;++I) Phone.bSpots=P->Basement->Where(PryorsPhone::EPoint(I),Phone.Spot[I]);
            Layer=PryorsPhone::Paint(Phone,G,Out,Layer);
        }
        if (const auto& Dossier=P->Dossier;Dossier.View.Fly>0 && !P->bBase)
        {
            Dossier.bSpot=P->Basement && P->Basement->FileEdge(Dossier.Spot);
            Layer=PryorsPoliceFile::Paint(Dossier,G,Out,Layer);
        }
        if (P->Shelf.View.Fly>0 && !P->bBase) Layer=PryorsShelf::Paint(P->Shelf,G,Out,Layer);
        if (const auto& Cabinet=P->Cabinet;Cabinet.View.Fly>0 && !P->bBase)
        {
            using namespace PryorsGuildCabinet;
            Cabinet.bBoxes=P->Basement!=nullptr;
            for (int32 I=0;I<SpotCount && Cabinet.bBoxes;++I) Cabinet.bBoxes=P->Basement->Where(ESpot(I),Cabinet.Box[I]);
            Layer=PryorsGuildCabinet::Draw(Cabinet,*P->GetGameInstance()->GetSubsystem<UPryorsGuild>(),P->GuildPage,G,Out,Layer);
        }
        if (const auto& Store=P->Store;Store.View.Fly>0 && !P->bBase)
        {
            Store.bSeen=P->Basement && P->Basement->See(Store.Seen);
            Layer=PryorsStoreCase::Draw(Store,G,Out,Layer);
        }
        if (P->FlatSettings()) Layer=PryorsSettingsWall::Draw(P->Flat,P->SettingsPanel,P->Prefs,FString(),TEXT("Back"),G,Out,Layer);
        else Layer=PryorsSettingsWall::Draw(P->SettingsWall,G,Out,Layer);
        return Layer;
    }
    return Layer;
}

FReply UPryorsGalleryUI::NativeOnKeyChar(const FGeometry&,const FCharacterEvent& E)
{
    auto* P=GetOwningPlayer<APryorsGallery>();
    if (P && P->Booking && !P->bFitting)
    {
        P->Booking->Type(E.GetCharacter());
        return FReply::Handled();
    }
    if (P && P->GuildPage.bOpen)
    {
        P->GuildType(FString::Chr(E.GetCharacter()));
        return FReply::Handled();
    }
    if (P && P->Store.bOpen)
    {
        PryorsStoreCase::Type(P->Store,E.GetCharacter());
        return FReply::Handled();
    }
    if (P && P->bBase && !P->bGarageMenu && P->BaseRow==4)
    {
        const TCHAR C=E.GetCharacter();
        if (P->Address.Len()<21 && (FChar::IsDigit(C) || C=='.' || C==':')) P->Address.AppendChar(C);
        return FReply::Handled();
    }
    return FReply::Handled();
}

FReply UPryorsGalleryUI::NativeOnPreviewKeyDown(const FGeometry&,const FKeyEvent& E)
{
    auto* P=GetOwningPlayer<APryorsGallery>();
    if (P && P->Booking && !P->bFitting)
    {
        if (!E.IsRepeat() || E.GetKey()==EKeys::BackSpace) P->Booking->Key(E.GetKey());
        return FReply::Handled();
    }
    if (!P || !P->bShowMouseCursor) return FReply::Unhandled();
    if (P->bSettings && E.IsRepeat() && (P->SettingsPanel.Keys.bCapture ||
        (E.GetKey()!=EKeys::Up && E.GetKey()!=EKeys::Down && E.GetKey()!=EKeys::Left && E.GetKey()!=EKeys::Right)))
        return FReply::Handled();
    // The case also answers to a key that stays down.
    if (P->Store.bOpen && P->View==EGalleryView::Menu && !P->IsMenuLoading())
    {
        PryorsStoreCase::Key(P->Store,E.GetKey(),E.IsRepeat());
        return FReply::Handled();
    }
    if (P->GuildPage.bOpen)
    {
        if (E.IsControlDown() && E.GetKey()==EKeys::V && !E.IsRepeat())
        {
            FString Pasted;
            FPlatformApplicationMisc::ClipboardPaste(Pasted);
            P->GuildType(Pasted.TrimStartAndEnd());
            return FReply::Handled();
        }
        if (E.GetKey()==EKeys::BackSpace) { P->Action(E.GetKey()); return FReply::Handled(); }
    }
    if (!E.IsRepeat()) P->Action(E.GetKey());
    return FReply::Handled();
}

FReply UPryorsGalleryUI::NativeOnKeyUp(const FGeometry&,const FKeyEvent& E)
{
    auto* P=GetOwningPlayer<APryorsGallery>();
    if (P && P->bCollection) P->CollectionRelease(E.GetKey());
    // A quick tap ends before the picture changes hands.
    if (P && E.GetKey()==P->FootKeyHeld) P->FootKeyHeld=FKey();
    if (P && P->Shelf.bOpen) { PryorsShelf::KeyUp(P->Shelf,E.GetKey()); return FReply::Handled(); }
    if (P && P->Dossier.bOpen) { PryorsPoliceFile::KeyUp(P->Dossier,E.GetKey()); return FReply::Handled(); }
    if (!P || !P->Store.bOpen) return FReply::Unhandled();
    PryorsStoreCase::KeyUp(P->Store,E.GetKey());
    return FReply::Handled();
}

void UPryorsGalleryUI::NativeOnFocusLost(const FFocusEvent& E)
{
    Super::NativeOnFocusLost(E);
    if (auto* P=GetOwningPlayer<APryorsGallery>()) { if (P->bCollection) { P->DragCollection({},false); P->CollectionRelease(FKey()); } PryorsStoreCase::Release(P->Store); PryorsShelf::Release(P->Shelf); PryorsPoliceFile::Release(P->Dossier); }
}

FReply UPryorsGalleryUI::NativeOnMouseMove(const FGeometry& G,const FPointerEvent& E)
{
    auto* P=GetOwningPlayer<APryorsGallery>();
    HoverPos=(G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/GalleryUI::Scale(G)+FVector2D(640,360);
    if (P && P->bCollection)
    {
        P->DragCollection(HoverPos,E.IsMouseButtonDown(EKeys::LeftMouseButton));
        return FReply::Handled();
    }
    if (P && P->IsMenuLoading()) return FReply::Handled();
    if (P && P->bFitting && bSpinning && E.IsMouseButtonDown(EKeys::LeftMouseButton))
    {
        P->Yaw+=E.GetCursorDelta().X*.34;
    }
    else if (P && P->bFitting) StreetPoint(*P);
    else if (P && P->bSettings && P->View==EGalleryView::Menu)
    {
        if (!E.IsMouseButtonDown(EKeys::LeftMouseButton)) P->SettingsRelease();
        P->SettingsPoint(HoverPos,false);
    }
    else if (P && P->bMap && !P->bBase && P->View==EGalleryView::Menu)
        PryorsWorldMap::MouseMove(P->WorldMap,HoverPos);
    else if (P && P->Phone.bOpen) PryorsPhone::MouseMove(P->Phone,HoverPos);
    else if (P && P->Shelf.bOpen)
    {
        if (!E.IsMouseButtonDown(EKeys::LeftMouseButton) && P->Shelf.Drag>=0) PryorsShelf::MouseUp(P->Shelf);
        PryorsShelf::MouseMove(P->Shelf,HoverPos);
    }
    else if (P && P->GuildPage.bOpen) P->GuildPoint(HoverPos,FKey());
    else if (P && P->Store.bOpen)
    {
        if (!E.IsMouseButtonDown(EKeys::LeftMouseButton) && P->Store.Down.X>=0) PryorsStoreCase::MouseUp(P->Store);
        PryorsStoreCase::MouseMove(P->Store,HoverPos);
    }
    else if (P && !P->bBase && !P->GuildPage.bOpen && P->View==EGalleryView::Menu && !P->Away())
    {
        const int32 I=MenuHit(*P,G,E);
        if (I>=0 && I!=P->MenuRow)
        {
            P->MenuRow=I;
            PryorsSfx::Menu(P,PryorsSfx::EMenu::Move);
        }
    }
    return FReply::Handled();
}

FReply UPryorsGalleryUI::NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& E)
{
    auto* P=GetOwningPlayer<APryorsGallery>();
    // Reveal the menu without consuming the click that selected a control.
    if (P && E.GetEffectingButton()==EKeys::LeftMouseButton)
        if (auto Banner=P->GetGameInstance()->GetSubsystem<UPryorsConnection>()->HostNotice.Pin())
            Banner->SetVisibility(EVisibility::Collapsed);
    if (P && P->Booking && !P->bFitting)
    {
        if (E.GetEffectingButton()==EKeys::LeftMouseButton)
            P->Booking->Click((G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/GalleryUI::Scale(G)+FVector2D(640,360));
        return FReply::Handled();
    }
    if (P && P->bCollection)
    {
        if (E.GetEffectingButton()==EKeys::LeftMouseButton)
        {
            P->CollectionClick((G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/GalleryUI::Scale(G)+FVector2D(640,360));
            return FReply::Handled().CaptureMouse(TakeWidget());
        }
        return FReply::Handled();
    }
    if (P && P->IsMenuLoading()) { P->Action(E.GetEffectingButton()); return FReply::Handled(); }
    if (P && P->bSettings && P->View==EGalleryView::Menu)
    {
        // While a key is being captured any mouse button becomes the new key.
        if (P->SettingsPanel.Keys.bCapture && !P->SettingsPanel.Keys.bConfirm) P->SettingsAction(E.GetEffectingButton());
        else if (E.GetEffectingButton()==EKeys::LeftMouseButton)
            P->SettingsPoint((G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/GalleryUI::Scale(G)+FVector2D(640,360),true);
        // The drag continues outside the bar and the window.
        return P->SettingsPanel.Dragging() ? FReply::Handled().CaptureMouse(TakeWidget()) : FReply::Handled();
    }
    if (P && P->GuildPage.bOpen && P->View==EGalleryView::Menu)
    {
        P->GuildPoint((G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/GalleryUI::Scale(G)+FVector2D(640,360),E.GetEffectingButton());
        return FReply::Handled();
    }
    if (!P || E.GetEffectingButton()!=EKeys::LeftMouseButton) return FReply::Unhandled();
    const FVector2D V=(G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/GalleryUI::Scale(G)+FVector2D(640,360);
    if (P->bBase)
    {
        if (P->bGarageMenu)
        {
            for (int32 GarageRow=0;GarageRow<APryorsCar::CivilianCount;++GarageRow)
            {
                const int32 Variant=APryorsCar::GarageCars[GarageRow];
                const FBox2f Tile=GalleryUI::GarageTile(GarageRow);
                if (!PryorsPaper::In(V,Tile.Min.X,Tile.Min.Y,Tile.Max.X-Tile.Min.X,29)) continue;
                P->GarageFocus=Variant;
                P->BaseAction(EKeys::Enter);
                return FReply::Handled();
            }
            const int32 Coat=P->GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCoat,Coats=APryorsCar::Coats().Num();
            for (int32 I=0;I<Coats;++I)
            {
                const FBox2f Tile=GalleryUI::CoatTile(I);
                if (!PryorsPaper::In(V,Tile.Min.X,Tile.Min.Y,34,34)) continue;
                for (int32 Step=(I-Coat+Coats)%Coats;Step>0;--Step) P->BaseAction(EKeys::Right);
                return FReply::Handled();
            }
            if (PryorsPaper::In(V,PryorsMenu::Left,483,146,40)) P->BaseAction(EKeys::Escape);
            return FReply::Handled();
        }
        if (PryorsPaper::In(V,810,462,394,65))
        {
            P->BaseRow=8;
            P->BaseAction(EKeys::Enter);
            return FReply::Handled();
        }
        if (V.X>=810 && V.X<1204 && V.Y>=366 && V.Y<446)
        {
            P->LeaveGarage();
            P->bMap=false;
            P->MapResult(PryorsWorldMap::EResult::EnterTestZone);
            return FReply::Handled();
        }
        if (V.X>=PryorsMenu::Left && V.X<PryorsMenu::Left+474)
        {
            for (int32 Row=0;Row<8;++Row)
            {
                const float Top=Row<3 ? 205+79*Row : 447+43*(Row-3);
                if (V.Y<Top || V.Y>=Top+(Row<3 ? 71 : 38)) continue;
                P->BaseRow=Row;
                if (Row!=4) P->Action(EKeys::Enter);
                break;
            }
        }
        return FReply::Handled();
    }
    if (P->bMap && P->View==EGalleryView::Menu)
    {
        P->MapResult(PryorsWorldMap::MouseDown(P->WorldMap,V));
        return FReply::Handled();
    }
    if (P->bFitting)
    {
        bSpinning=!StreetClick(*P,V);
        return FReply::Handled();
    }
    if (P->Phone.bOpen && P->View==EGalleryView::Menu)
    {
        PryorsPhone::MouseDown(P->Phone,V);
        return FReply::Handled();
    }
    if (P->Dossier.bOpen && P->View==EGalleryView::Menu)
    {
        PryorsPoliceFile::MouseDown(P->Dossier,V);
        return FReply::Handled();
    }
    if (P->Shelf.bOpen && P->View==EGalleryView::Menu)
    {
        PryorsShelf::MouseDown(P->Shelf,V);
        // Turning the object continues outside the window.
        return FReply::Handled().CaptureMouse(TakeWidget());
    }
    if (P->Store.bOpen && P->View==EGalleryView::Menu)
    {
        PryorsStoreCase::MouseDown(P->Store,V);
        // Turning the weapon continues outside the window.
        return FReply::Handled().CaptureMouse(TakeWidget());
    }
    if (P->View==EGalleryView::Menu && P->Away()) return FReply::Handled();
    const int32 I=MenuHit(*P,G,E);
    if (I<0 || P->View!=EGalleryView::Menu) return FReply::Handled();
    P->MenuRow=I;
    P->Action(EKeys::Enter);
    return FReply::Handled();
}

FReply UPryorsGalleryUI::NativeOnMouseButtonUp(const FGeometry& G,const FPointerEvent& E)
{
    auto* P=GetOwningPlayer<APryorsGallery>();
    if (P && P->bCollection) P->DragCollection({},false);
    if (P && E.GetEffectingButton()==EKeys::LeftMouseButton) { P->SettingsRelease(); PryorsStoreCase::MouseUp(P->Store); PryorsShelf::MouseUp(P->Shelf); PryorsPoliceFile::Release(P->Dossier); }
    return FReply::Handled().ReleaseMouseCapture();
}

FReply UPryorsGalleryUI::NativeOnMouseWheel(const FGeometry&,const FPointerEvent& E)
{
    if (auto* P=GetOwningPlayer<APryorsGallery>(); P && (!(P->bSettings && P->View==EGalleryView::Menu) || P->SettingsPanel.OnKeys()))
    {
        if (P->Store.bOpen && P->View==EGalleryView::Menu) PryorsStoreCase::Wheel(P->Store,E.GetWheelDelta());
        else if (P->GuildPage.bOpen && P->View==EGalleryView::Menu) P->GuildAction(E.GetWheelDelta()>0 ? EKeys::MouseScrollUp : EKeys::MouseScrollDown);
        else P->Action(E.GetWheelDelta()>0 ? EKeys::MouseScrollUp : EKeys::MouseScrollDown);
    }
    return FReply::Handled();
}
