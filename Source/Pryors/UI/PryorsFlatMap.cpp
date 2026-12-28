#include "PryorsFlatMap.h"
#include "PryorsConnection.h"
#include "PryorsDrumMenu.h"
#include "PryorsKeys.h"
#include "PryorsMapTravel.h"
#include "PryorsOnline.h"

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
    constexpr float Appear=.28f,Vanish=.24f,Return=.12f;
    // Pixel centres of the basement pins in the 1280 by 720 reference frame.
    const FVector2D Pins[]={{1051,416},{1096,361},{690,280},{854,494}};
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
    void Pool(const PryorsDrumMenu::FPen& P,const FSlateBrush& Brush,FVector2D Size,FVector2D At,FLinearColor Tint,float Alpha,bool bPicture)
    {
        constexpr int32 Sides=48,Rings=7;
        const auto Handle=FSlateApplication::Get().GetRenderer()->GetResourceHandle(Brush);
        if ((bPicture && !Handle.IsValid()) || Alpha<=.005f) return;
        TArray<FSlateVertex> Points;
        TArray<SlateIndex> Order;
        const auto Add=[&](double X,double Y,float Part)
        {
            const FVector2f Place(X,Y);
            const FVector2f UV=bPicture ? FVector2f((X-640)/Size.X+.5,(Y-360)/Size.Y+.5) : FVector2f::ZeroVector;
            Points.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(P.G.GetAccumulatedRenderTransform(),P.Origin+Place*P.S,UV,
                Tint.CopyWithNewOpacity(Alpha*Part).ToFColor(true)));
        };
        Add(At.X,At.Y,1);
        for (int32 Ring=1;Ring<=Rings;++Ring)
        {
            // Even up to the first ring, and from there a soft rim.
            const float Reach=.56f+.44f*(Ring-1)/(Rings-1),Part=1-PryorsDrumMenu::Smooth(Reach,.56f,1.f);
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
    Paper=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Environments/Pipas/PipasTable.PipasTable"));
    if (Paper) Paper->SetForceMipLevelsToBeResident(60.f);
    PryorsDrumMenu::Warm();
    PryorsWorldMap::Open(Map,true);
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
    const float A=PryorsDrumMenu::Smooth(Shown,0,1);
    if (A<=.005f) return Layer;
    const FVector2f View(G.GetLocalSize());
    const FVector2D Size(1280,720);
    const PryorsDrumMenu::FPen P(G,Out,Layer,Unit(G),nullptr);
    FSlateDrawElement::MakeBox(Out,++Layer,G.ToPaintGeometry(View,FSlateLayoutTransform()),FCoreStyle::Get().GetBrush("WhiteBrush"),
        ESlateDrawEffect::None,FLinearColor(0,0,0,A));
    for (int32 I=0;I<PlaceCount;++I)
        Map.Spot[I]=Pins[I];
    Map.bSpots=true;

    // Entering: only the destination stays lit, as over the table.
    const float Rest=Map.Entering==INDEX_NONE ? 1.f : 1.f-.92f*(1.f-FMath::Exp(-4.f*Map.Enter));
    if (Paper)
    {
        FSlateBrush Brush;
        Brush.SetResourceObject(Paper);
        FSlateDrawElement::MakeBox(Out,++Layer,P.At(640-Size.X/2,360-Size.Y/2,Size.X,Size.Y),&Brush,ESlateDrawEffect::None,
            FLinearColor(Rest,Rest,Rest,A));
        const float Power=A*FMath::Min(1.f,Strike(Map.Since));
        Pool(P,Brush,Size,Map.Spot[Map.Focus],FLinearColor(2.35f,2.18f,1.9f),Power,true);
        Pool(P,*FCoreStyle::Get().GetBrush("WhiteBrush"),Size,Map.Spot[Map.Focus],Glow,.56f*Power,false);
    }
    if (A<1)
    {
        // The names and the key wait for the paper, and leave before it.
        const float Names=PryorsDrumMenu::Smooth(A,.6f,1.f);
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
    Take(PryorsWorldMap::Key(Map,bAway ? EKeys::Escape : Key));
}

FReply UPryorsFlatMap::NativeOnKeyDown(const FGeometry&,const FKeyEvent& Event)
{
    if (!Event.IsRepeat()) Press(Event.GetKey());
    return FReply::Handled();
}

FReply UPryorsFlatMap::NativeOnKeyUp(const FGeometry&,const FKeyEvent&) { return FReply::Handled(); }

FReply UPryorsFlatMap::NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& Event)
{
    if (!bClosing && Event.GetEffectingButton()==EKeys::LeftMouseButton) Take(PryorsWorldMap::MouseDown(Map,Pointer(G,Event)));
    return FReply::Handled();
}

FReply UPryorsFlatMap::NativeOnMouseButtonDoubleClick(const FGeometry& G,const FPointerEvent& Event) { return NativeOnMouseButtonDown(G,Event); }

FReply UPryorsFlatMap::NativeOnMouseButtonUp(const FGeometry&,const FPointerEvent&) { return FReply::Handled(); }

FReply UPryorsFlatMap::NativeOnMouseMove(const FGeometry& G,const FPointerEvent& Event)
{
    if (!bClosing) PryorsWorldMap::MouseMove(Map,Pointer(G,Event));
    return FReply::Handled();
}
