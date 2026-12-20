#include "PryorsSettingsWidget.h"
#include "PryorsMaps.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsHUDViews.h"
#include "PryorsSettingsPanel.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/Layout/SBox.h"

TSharedRef<SWidget> UPryorsSettingsWidget::RebuildWidget() { return SNew(SBox); }

void UPryorsSettingsWidget::NativeTick(const FGeometry& Geometry,float DeltaTime)
{
    Super::NativeTick(Geometry,DeltaTime);
    auto* PC=GetOwningPlayer<APryorsPlayerController>();
    if (!PC || !PC->SettingsOpen()) return;
    // The release never reaches the game when the window loses focus during a drag.
    if (PC->Settings().Dragging() && !FSlateApplication::Get().GetPressedMouseButtons().Contains(EKeys::LeftMouseButton))
        PC->SettingsRelease();
    FVector2D Mouse;
    if (!PC->SettingsMouse(Mouse)) return;
    if (Mouse.Equals(LastMouse,.5)) return;
    // Hover follows the pointer like in the main menu (no click).
    if (LastMouse.X>=0) PC->SettingsPoint(Mouse,false);
    LastMouse=Mouse;
}

int32 UPryorsSettingsWidget::NativePaint(const FPaintArgs& Args,const FGeometry& Geometry,const FSlateRect& Cull,
    FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle& Style,bool bEnabled) const
{
    Layer=Super::NativePaint(Args,Geometry,Cull,Out,Layer,Style,bEnabled);
    const auto* PC=GetOwningPlayer<APryorsPlayerController>();
    if (!PC || !PC->SettingsOpen()) return Layer;
    const auto Prefs=PC->MatchPrefs();
    const auto* State=GetWorld() ? GetWorld()->GetGameState<APryorsGameState>() : nullptr;
    const FString Status=State && State->Block ? FString(TEXT("Rivermouth Yard")) :
        FString(TEXT("Open city"));
    Out.PushClip(FSlateClippingZone(Geometry));
    Layer=PryorsSettingsPanel::Paint({PC->Settings(),Prefs,Status,true},Geometry,Out,Layer);
    Out.PopClip();
    return Layer;
}
