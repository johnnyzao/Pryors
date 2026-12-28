#include "PryorsFlatMap.h"
#include "PryorsConnection.h"
#include "PryorsMenuPen.h"
#include "PryorsKeys.h"
#include "PryorsMapTravel.h"
#include "PryorsOnline.h"
#include "PryorsGuild.h"
#include "PryorsKeyArt.h"
#include "PryorsInk.h"
#include "PryorsMenu.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"

#include "Engine/GameInstance.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/App.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBox.h"

namespace
{
    constexpr float Appear=.65f,Vanish=.24f,Return=.12f;
    constexpr const TCHAR* PipasPath=TEXT("/Game/Pryors/Art/Menu/Travel/T_PipasV4.T_PipasV4");
    constexpr const TCHAR* PortoPath=TEXT("/Game/Pryors/Art/Menu/Travel/T_PortoV4.T_PortoV4");
    // Pixel centres of the basement pins in the 1280 by 720 reference frame.
    const FVector2D Pins[]={{1051,416},{1096,361},{690,280},{854,494},{771,372}};
    static_assert(UE_ARRAY_COUNT(Pins)==PryorsWorldMap::PlaceCount);
    const FLinearColor Glow(1.f,.86f,.62f);
    constexpr float PoolWide=142,PoolHigh=102;

    TWeakObjectPtr<UPryorsFlatMap> Active;

    float Unit(const FGeometry& G)
    {
        const FVector2D Size=G.GetLocalSize();
        return FMath::Max(.01f,float(FMath::Min(Size.X/1280,Size.Y/720)));
    }
    FVector2D Pointer(const FGeometry& G,const FPointerEvent& Event)
    {
        return (G.AbsoluteToLocal(Event.GetScreenSpacePosition())-G.GetLocalSize()*.5)/Unit(G)+FVector2D(640,360);
    }

    // The light of the lamp on the paper: the same picture again, brighter, fading towards the rim.
    void Pool(const PryorsMenuPen::FPen& P,const FSlateBrush& Brush,FVector2D Size,FVector2D Offset,FVector2D At,FLinearColor Tint,float Alpha,bool bPicture)
    {
        constexpr int32 Sides=48,Rings=7;
        const auto Handle=FSlateApplication::Get().GetRenderer()->GetResourceHandle(Brush);
        if ((bPicture && !Handle.IsValid()) || Alpha<=.005f) return;
        TArray<FSlateVertex> Points;
        TArray<SlateIndex> Order;
        const auto Add=[&](double X,double Y,float Part)
        {
            const FVector2f Place(X,Y);
            const FVector2f UV=bPicture ? FVector2f((X-640-Offset.X)/Size.X+.5,(Y-360-Offset.Y)/Size.Y+.5) : FVector2f::ZeroVector;
            Points.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(P.G.GetAccumulatedRenderTransform(),P.Origin+Place*P.S,UV,
                Tint.CopyWithNewOpacity(Alpha*Part).ToFColor(true)));
        };
        Add(At.X,At.Y,1);
        for (int32 Ring=1;Ring<=Rings;++Ring)
        {
            // Even up to the first ring, and from there a soft rim.
            const float Reach=.56f+.44f*(Ring-1)/(Rings-1),Part=1-PryorsMenuPen::Smooth(Reach,.56f,1.f);
            for (int32 Side=0;Side<Sides;++Side)
            {
                const float Turn=UE_TWO_PI*Side/Sides;
                Add(At.X+FMath::Cos(Turn)*PoolWide*Reach,At.Y+FMath::Sin(Turn)*PoolHigh*Reach,Part);
            }
        }
        for (int32 Side=0;Side<Sides;++Side)
        {
            const int32 Next=(Side+1)%Sides;
            Order.Append({SlateIndex(0),SlateIndex(1+Side),SlateIndex(1+Next)});
            for (int32 Ring=0;Ring+1<Rings;++Ring)
            {
                const int32 In=1+Ring*Sides,Out=In+Sides;
                Order.Append({SlateIndex(In+Side),SlateIndex(Out+Side),SlateIndex(Out+Next),SlateIndex(In+Side),SlateIndex(Out+Next),SlateIndex(In+Next)});
            }
        }
        FSlateDrawElement::MakeCustomVerts(P.Out,++P.L,Handle,Points,Order,nullptr,0,0);
    }
}

TSharedPtr<FStreamableHandle> PryorsFlatMap::PreloadArt()
{
    if (!FApp::CanEverRender()) return nullptr;
    return UAssetManager::GetStreamableManager().RequestAsyncLoad(
        TArray<FSoftObjectPath>{FSoftObjectPath(PipasPath),FSoftObjectPath(PortoPath)});
}

bool PryorsFlatMap::IsOpen() { return Active.IsValid() && Active->IsInViewport(); }

void PryorsFlatMap::Open(APryorsPlayerController& PC)
{
    if (IsOpen() || !PC.IsLocalController() || !FApp::CanEverRender()) return;
    Active=CreateWidget<UPryorsFlatMap>(&PC,UPryorsFlatMap::StaticClass());
    if (Active.IsValid()) Active->Begin();
}

void PryorsFlatMap::Press(const FKey& Key) { if (IsOpen()) Active->Press(Key); }

TSharedRef<SWidget> UPryorsFlatMap::RebuildWidget() { return SNew(SBox); }

void UPryorsFlatMap::Begin()
{
    auto* PC=GetOwningPlayer<APryorsPlayerController>();
    PipasArt=LoadObject<UTexture2D>(nullptr,PipasPath);
    PortoArt=LoadObject<UTexture2D>(nullptr,PortoPath);
    PryorsInk::Texture(PryorsInk::EMark::Logo);
    Loading=UAssetManager::GetStreamableManager().RequestAsyncLoad(
        FSoftObjectPath(TEXT("/Game/Pryors/Environments/Pipas/PipasTable.PipasTable")));
    PryorsMenuPen::Warm();
    PryorsWorldMap::Open(Map,true);
    Map.bOnline=PryorsOnline::On();
    if (Map.bOnline)
    {
        StatusDeadline=FPlatformTime::Seconds()+8.5;
        for (const int32 Place : {PryorsWorldMap::Twin,PryorsWorldMap::Marina})
        {
            if (!PryorsWorldMap::Shown(Place)) continue;
            ++PendingCities;
            PC->GetGameInstance()->GetSubsystem<UPryorsGuild>()->CityStatus(
                Place==PryorsWorldMap::Twin ? TEXT("portogaia") : TEXT("marina"),
                [Self=TWeakObjectPtr<UPryorsFlatMap>(this),Place](int32 Players,int32 Room,const FString& Code)
                {
                    if (!Self.IsValid() || Self->bClosing || !Self->PendingCities) return;
                    --Self->PendingCities;
                    if (Room>0)
                    {
                        const TCHAR* State=Players>=Room ? TEXT("The city is full") : TEXT("Online city");
                        Self->Availability[Place]=FString::Printf(TEXT("%s   %d / %d"),*PryorsText::Show(State),Players,Room);
                    }
                    else Self->Availability[Place]=Code==TEXT("city_version") ? TEXT("Update the game to enter") :
                        Code==TEXT("in_match") ? TEXT("Your last match is still closing") :
                        Code==TEXT("city_closed") ? TEXT("No servers available") : TEXT("Availability unknown");
                });
        }
    }
    // What was held when the map opened must not go on in the yard.
    PC->FlushPressedKeys();
    PC->bShowMouseCursor=true;
    SetIsFocusable(true);
    SetVisibility(ESlateVisibility::Visible);
    AddToViewport(500);
    PC->SetInputMode(FInputModeGameAndUI().SetWidgetToFocus(TakeWidget())
        .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock).SetHideCursorDuringCapture(false));
    SetKeyboardFocus();
    PryorsSfx::Menu(PC,PryorsSfx::EMenu::Place,true);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_MAP flat open"));
}

void UPryorsFlatMap::NativeDestruct()
{
    if (const UWorld* World=GetWorld())
        if (UGameViewportClient* Screen=World->GetGameViewport()) Screen->bDisableWorldRendering=false;
    if (auto* PC=GetOwningPlayer())
    {
        PC->bShowMouseCursor=false;
        PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    }
    if (Active.Get()==this) Active.Reset();
    Super::NativeDestruct();
}

void UPryorsFlatMap::Take(PryorsWorldMap::EResult Result)
{
    auto* PC=GetOwningPlayer<APryorsPlayerController>();
    if (!PC || bClosing || Result==PryorsWorldMap::EResult::None) return;
    if (Result==PryorsWorldMap::EResult::Close)
    {
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MAP flat close"));
        bClosing=true;
        Wait=Return;
        PC->ServerLobbyReturn();
        return;
    }
    PryorsMapTravel::Carry(*PC,Map,Result,PC->GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastProfile,
        [Self=TWeakObjectPtr<UPryorsFlatMap>(this)] { return Self.IsValid() && !Self->bClosing ? &Self->Map : nullptr; });
}

void UPryorsFlatMap::NativeTick(const FGeometry& Geometry,float Dt)
{
    Super::NativeTick(Geometry,Dt);
    Dt=FMath::Min(Dt,.05f);
    LoadingTime+=Dt;
    if (PendingCities && FPlatformTime::Seconds()>=StatusDeadline) PendingCities=0;
    if (!bClosing && !Paper)
    {
        if (Loading && !Loading->HasLoadCompleted()) return;
        Paper=Loading ? Cast<UTexture2D>(Loading->GetLoadedAsset()) : nullptr;
        Loading.Reset();
        if (!Paper)
        {
            UE_LOG(LogTemp,Error,TEXT("PRYORS_MAP missing Pipas table"));
            Take(PryorsWorldMap::EResult::Close);
            return;
        }
        Paper->SetForceMipLevelsToBeResident(60.f);
    }
    if (!bClosing && PendingCities) return;
    if (!bClosing) Shown=FMath::Min(1.f,Shown+Dt/Appear);
    else if ((Wait-=Dt)<=0) Shown=FMath::Max(0.f,Shown-Dt/Vanish);
    // Nothing of the yard shows behind the paper, so it is not drawn.
    if (UGameViewportClient* Screen=GetWorld()->GetGameViewport()) Screen->bDisableWorldRendering=Shown>=1 && !bClosing;
    if (bClosing && Shown<=0) { RemoveFromParent(); return; }
    Map.bOnline=PryorsOnline::On();
    Take(PryorsWorldMap::Tick(Map,true,Dt));
    // As over the table, moving from one place to another makes no sound.
    if (const auto Cue=Map.TakeCue();Cue!=PryorsSfx::EMenu::Move) PryorsSfx::Menu(GetOwningPlayer(),Cue,true);
}

int32 UPryorsFlatMap::NativePaint(const FPaintArgs& Args,const FGeometry& G,const FSlateRect& Cull,
    FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle& Style,bool bEnabled) const
{
    using namespace PryorsWorldMap;
    Layer=Super::NativePaint(Args,G,Cull,Out,Layer,Style,bEnabled);
    const float A=PryorsMenuPen::Smooth(Shown,0,1);
    if (bClosing && A<=.005f) return Layer;
    const FVector2f View(G.GetLocalSize());
    const FVector2D Centre(640,360);
    const double Scale=Zoom+(bClosing ? 0. : .65*(1.-A));
    const FVector2D Size=Centre*(2.*Scale);
    const float Opacity=bClosing ? A : 1.f;
    const PryorsMenuPen::FPen P(G,Out,Layer,Unit(G),nullptr);
    FSlateDrawElement::MakeBox(Out,++Layer,G.ToPaintGeometry(View,FSlateLayoutTransform()),FCoreStyle::Get().GetBrush("WhiteBrush"),
        ESlateDrawEffect::None,PryorsInk::Ink.CopyWithNewOpacity(Opacity));
    const bool bFinding=Map.Search==ESearch::Finding;
    if (!bClosing && (Shown<1 || bFinding || Map.Entering!=INDEX_NONE))
    {
        const TCHAR* Caption=PendingCities ? TEXT("Checking servers") : TEXT("Loading map");
        if (bFinding) Caption=TEXT("Finding a place…");
        else if (Map.Entering!=INDEX_NONE)
        {
            Caption=Map.Entering==Home ? TEXT("Entering base") : Map.Entering==TestZone ? TEXT("Entering TestZone") :
                Map.Entering==FFA ? TEXT("Entering FFA") : Map.Entering==Marina ? TEXT("Entering the Marina") : TEXT("Entering Porto");
            if (Map.bSent && !Map.Address.IsEmpty()) Caption=TEXT("Connecting to the city…");
        }
        const bool bDeparting=bFinding || Map.Entering!=INDEX_NONE;
        const bool bPorto=bDeparting && Map.Focus==Twin;
        UTexture2D* Art=bPorto && PortoArt ? PortoArt.Get() : PipasArt.Get();
        if (Art)
        {
            const FVector2f Pixels(Art->GetSizeX(),Art->GetSizeY());
            const FVector2f DrawSize=Pixels*FMath::Min(View.X/Pixels.X,View.Y/Pixels.Y);
            FSlateBrush Brush;
            Brush.SetResourceObject(Art);
            FSlateDrawElement::MakeBox(Out,++Layer,G.ToPaintGeometry(DrawSize,FSlateLayoutTransform((View-DrawSize)*.5f)),
                &Brush,ESlateDrawEffect::None,FLinearColor::White);
        }
        const auto Ink=PryorsInk::Ink;
        const auto Bone=PryorsInk::Bone;
        PryorsInk::Stamp(P,PryorsInk::EMark::Logo,65,608-194*PryorsInk::LogoRatio,194,194*PryorsInk::LogoRatio,Ink.CopyWithNewOpacity(.82f));
        PryorsInk::Logo(P,63,605,194);
        const TCHAR* Tip=!bDeparting ? TEXT("Use the wheel to zoom. Hold the right mouse button to move the map.") :
            bPorto ? TEXT("Drive out of Pipas to bring your car into the city.") :
            Map.Focus==Home ? TEXT("Keep spare gear in your home storage.") :
            Map.Focus==FFA ? TEXT("After a death, you can reuse your last kit.") : TEXT("Practice does not affect your vault.");
        constexpr float Left=64,Wide=1152,Track=632;
        const float LabelWidth=FMath::Min(500.f,PryorsMenuPen::FPen::Width(Caption,32,PryorsType::EFace::Name));
        P.Gothic(Left+Wide-LabelWidth,598,32,Caption,Bone,500,false,true);
        P.Box(Left,Track-1,Wide,6,Ink.CopyWithNewOpacity(.78f));
        P.Box(Left,Track,Wide,3,Bone.CopyWithNewOpacity(.28f));
        // Only the two local transitions have a known duration. Network waits have no percentage.
        if (PendingCities || bFinding || Map.bSent || !Paper)
        {
            const float Phase=.5f-.5f*FMath::Cos(LoadingTime*4.f);
            P.Box(Left+Phase*(Wide-180),Track,180,3,Bone);
        }
        else
        {
            const float Progress=bDeparting ? FMath::Clamp(Map.Enter/Confirm,0.f,1.f) : Shown;
            if (Progress>0) P.Box(Left,Track,Wide*Progress,3,Bone);
        }
        const float TipX=bFinding || PendingCities ? 218.f : Left;
        P.Note(TipX,665,19,Tip,Bone,Left+Wide-TipX,false,true);
        if (bFinding || PendingCities)
        {
            PryorsKeyArt::Key(P,PryorsMenu::Edge,665,34,21,13,TEXT("Esc"),1.f);
            P.Gothic(PryorsMenu::Edge+41,665,22,TEXT("Cancel"),PryorsInk::Bone,108,false,true);
        }
        return Layer;
    }
    for (int32 I=0;I<PlaceCount;++I)
        Map.Spot[I]=Centre+Pan+(Pins[I]-Centre)*Scale;
    Map.bSpots=true;

    // Entering: only the destination stays lit, as over the table.
    const float Rest=Map.Entering==INDEX_NONE ? 1.f : 1.f-.92f*(1.f-FMath::Exp(-4.f*Map.Enter));
    if (Paper)
    {
        FSlateBrush Brush;
        Brush.SetResourceObject(Paper);
        FSlateDrawElement::MakeBox(Out,++Layer,P.At(640+Pan.X-Size.X/2,360+Pan.Y-Size.Y/2,Size.X,Size.Y),&Brush,ESlateDrawEffect::None,
            FLinearColor(Rest,Rest,Rest,Opacity));
        const float Power=(bSelected ? A : 0.f)*FMath::Min(1.f,Strike(Map.Since));
        Pool(P,Brush,Size,Pan,Map.Spot[Map.Focus],FLinearColor(2.35f,2.18f,1.9f),Power,true);
        Pool(P,*FCoreStyle::Get().GetBrush("WhiteBrush"),Size,Pan,Map.Spot[Map.Focus],Glow,.56f*Power,false);
        // The original still has four destinations. Reuse its upright round over the fifth spot.
        FSlateBrush Round=Brush;
        Round.SetUVRegion(FBox2f(FVector2f(686.f/1280,266.f/720),FVector2f(694.f/1280,288.f/720)));
        const FVector2D At=Map.Spot[FFA];
        FSlateDrawElement::MakeBox(Out,++Layer,P.At(At.X-4*Scale,At.Y-14*Scale,8*Scale,22*Scale),&Round,ESlateDrawEffect::None,
            FLinearColor(Rest,Rest,Rest,Opacity));
    }
    if (bSelected && !bClosing && Map.Search==ESearch::Calm && Map.Entering==INDEX_NONE)
    {
        const TCHAR* Detail=Map.Focus==Home ? TEXT("Private base") :
            Map.Focus==FFA ? TEXT("Free for all") :
            Map.Focus==TestZone ? TEXT("Free practice") :
            Map.bOnline ? TEXT("Online city") : TEXT("Offline city");
        const TCHAR* Destination=Map.Focus==FFA ? TEXT("FFA") : Map.Focus==Home ? TEXT("My Base") : Map.Focus==TestZone ? TEXT("TestZone") :
            Map.Focus==Marina ? TEXT("Marina") : TEXT("Porto");
        P.Gothic(640,604,26,Destination,PryorsInk::Bone,370,true,true);
        FString Info=Detail;
        if (Map.bOnline && (Map.Focus==Twin || Map.Focus==Marina))
            Info=Availability[Map.Focus].IsEmpty() ? FString(TEXT("Availability unknown")) : Availability[Map.Focus];
        P.Note(640,634,19,Info,PryorsInk::Bone,480,true,true);
        PryorsInk::Stamp(P,PryorsInk::EMark::Brush,550,651,180,48,PryorsInk::Bone);
        P.Gothic(640,675,25,TEXT("Enter"),PryorsInk::Ink,145,true);
    }
    if (!bSelected)
    {
        FMap Idle=Map;
        Idle.Focus=INDEX_NONE;
        return PryorsWorldMap::Paint(Idle,G,Out,Layer);
    }
    if (A<1)
    {
        // The names and the key wait for the paper, and leave before it.
        const float Names=PryorsMenuPen::Smooth(A,.6f,1.f);
        FMap Fading=Map;
        Fading.Names*=Names;
        Fading.Back*=Names;
        return PryorsWorldMap::Paint(Fading,G,Out,Layer);
    }
    return PryorsWorldMap::Paint(Map,G,Out,Layer);
}

void UPryorsFlatMap::Press(const FKey& Key)
{
    if (bClosing) return;
    // The key that opened the map also puts it away.
    const bool bAway=Key!=EKeys::Escape && PryorsKeys::Is(EPryorsAction::Map,Key);
    if (bAway || Key==EKeys::Escape) { Take(PryorsWorldMap::Key(Map,EKeys::Escape)); return; }
    if (Shown<1 || Map.Entering!=INDEX_NONE || Map.Search==PryorsWorldMap::ESearch::Finding) return;
    if (Key==EKeys::Enter || Key==EKeys::SpaceBar)
    {
        if (bSelected) Take(PryorsWorldMap::Key(Map,Key));
        return;
    }
    const bool bMove=Key==EKeys::Left || Key==EKeys::Right || Key==EKeys::Up || Key==EKeys::Down || Key==EKeys::Tab;
    if (!bMove && Key!=EKeys::One && Key!=EKeys::NumPadOne && Key!=EKeys::Three && Key!=EKeys::NumPadThree &&
        Key!=EKeys::Four && Key!=EKeys::NumPadFour && Key!=EKeys::Five && Key!=EKeys::NumPadFive &&
        !((Key==EKeys::Two || Key==EKeys::NumPadTwo) && PryorsWorldMap::Shown(PryorsWorldMap::Marina))) return;
    if (bSelected || !bMove) PryorsWorldMap::Key(Map,Key);
    bSelected=true;
    Pan=(FVector2D(640,360)-Pins[Map.Focus])*Zoom;
    ClampPan();
}

FReply UPryorsFlatMap::NativeOnKeyDown(const FGeometry&,const FKeyEvent& Event)
{
    if (!Event.IsRepeat()) Press(Event.GetKey());
    return FReply::Handled();
}

FReply UPryorsFlatMap::NativeOnKeyUp(const FGeometry&,const FKeyEvent&) { return FReply::Handled(); }

FReply UPryorsFlatMap::NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& Event)
{
    if (bClosing || Map.Entering!=INDEX_NONE) return FReply::Handled();
    if (Shown<1 || Map.Search==PryorsWorldMap::ESearch::Finding)
    {
        if ((PendingCities || Map.Search==PryorsWorldMap::ESearch::Finding) && Event.GetEffectingButton()==EKeys::LeftMouseButton &&
            PryorsPaper::In(Pointer(G,Event),PryorsMenu::Edge-12,660,110,32)) Press(EKeys::Escape);
        return FReply::Handled();
    }
    if (Event.GetEffectingButton()==EKeys::RightMouseButton)
        return FReply::Handled().CaptureMouse(TakeWidget());
    if (Event.GetEffectingButton()!=EKeys::LeftMouseButton) return FReply::Handled();
    const FVector2D At=Pointer(G,Event);
    if (PryorsPaper::In(At,PryorsMenu::Edge-12,660,110,32)) Press(EKeys::Escape);
    else if (Map.Search!=PryorsWorldMap::ESearch::Calm) Take(PryorsWorldMap::MouseDown(Map,At));
    else if (bSelected && PryorsPaper::In(At,550,651,180,48)) Press(EKeys::Enter);
    else if (const int32 Place=PryorsWorldMap::HitDestination(Map,At); Place!=INDEX_NONE)
    {
        PryorsWorldMap::MouseMove(Map,At);
        bSelected=true;
    }
    return FReply::Handled();
}

FReply UPryorsFlatMap::NativeOnMouseButtonDoubleClick(const FGeometry& G,const FPointerEvent& Event) { return FReply::Handled(); }

FReply UPryorsFlatMap::NativeOnMouseButtonUp(const FGeometry&,const FPointerEvent& Event)
{
    if (Event.GetEffectingButton()==EKeys::RightMouseButton) return FReply::Handled().ReleaseMouseCapture();
    return FReply::Handled();
}

void UPryorsFlatMap::ClampPan()
{
    const FVector2D Limit=FVector2D(640,360)*(Zoom-1);
    Pan.X=FMath::Clamp(Pan.X,-Limit.X,Limit.X);
    Pan.Y=FMath::Clamp(Pan.Y,-Limit.Y,Limit.Y);
}

FReply UPryorsFlatMap::NativeOnMouseWheel(const FGeometry& G,const FPointerEvent& Event)
{
    if (!bClosing && Shown>=1 && Map.Entering==INDEX_NONE && Map.Search==PryorsWorldMap::ESearch::Calm)
    {
        const FVector2D Anchor=Pointer(G,Event)-FVector2D(640,360);
        const float Old=Zoom;
        Zoom=FMath::Clamp(Zoom*FMath::Pow(1.2f,Event.GetWheelDelta()),1.f,3.f);
        Pan=Anchor-(Anchor-Pan)*(Zoom/Old);
        ClampPan();
    }
    return FReply::Handled();
}

FReply UPryorsFlatMap::NativeOnMouseMove(const FGeometry& G,const FPointerEvent& Event)
{
    if (!bClosing && Shown>=1 && Map.Entering==INDEX_NONE && Map.Search==PryorsWorldMap::ESearch::Calm &&
        Event.IsMouseButtonDown(EKeys::RightMouseButton) && HasMouseCapture())
    {
        Pan+=(G.AbsoluteToLocal(Event.GetScreenSpacePosition())-G.AbsoluteToLocal(Event.GetLastScreenSpacePosition()))/Unit(G);
        ClampPan();
    }
    return FReply::Handled();
}
