#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "PryorsWorldMap.h"
#include "PryorsFlatMap.generated.h"

class APryorsPlayerController;
class UTexture2D;
struct FStreamableHandle;

// Lobby map: a still of the basement table with interactive lighting and live labels.
// The chart, the names, the keys, the lamp and the trips are the ones of PryorsWorldMap and PryorsMapTravel.
namespace PryorsFlatMap
{
    TSharedPtr<FStreamableHandle> PreloadArt();
    void Open(APryorsPlayerController& PC);
    bool IsOpen();
    // A key that reached the game because the page had lost the focus.
    void Press(const FKey& Key);

    // Width and height of the printed sheet, and each destination on it from its upper left corner.
    // In the order of PryorsWorldMap::EPlace. Tests/flat_map.py compares them with Tools/Menu/build_menu_basement.py.
    constexpr float SheetWide=3580,SheetHigh=2365;
    constexpr float Marks[PryorsWorldMap::PlaceCount][2]={{.70536f,.52703f},{.77679f,.37162f},{.18750f,.27027f},{.44643f,.77027f},{.32143f,.50000f}};
}

UCLASS()
class UPryorsFlatMap : public UUserWidget
{
    GENERATED_BODY()
public:
    void Begin();
    void Press(const FKey& Key);
    virtual TSharedRef<SWidget> RebuildWidget() override;
    virtual void NativeDestruct() override;
    virtual void NativeTick(const FGeometry& Geometry,float Dt) override;
    virtual int32 NativePaint(const FPaintArgs& Args,const FGeometry& Geometry,const FSlateRect& Cull,
        FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle& Style,bool bEnabled) const override;
    virtual FReply NativeOnKeyDown(const FGeometry& Geometry,const FKeyEvent& Event) override;
    virtual FReply NativeOnKeyUp(const FGeometry& Geometry,const FKeyEvent& Event) override;
    virtual FReply NativeOnMouseButtonDown(const FGeometry& Geometry,const FPointerEvent& Event) override;
    virtual FReply NativeOnMouseButtonUp(const FGeometry& Geometry,const FPointerEvent& Event) override;
    virtual FReply NativeOnMouseButtonDoubleClick(const FGeometry& Geometry,const FPointerEvent& Event) override;
    virtual FReply NativeOnMouseWheel(const FGeometry& Geometry,const FPointerEvent& Event) override;
    virtual FReply NativeOnMouseMove(const FGeometry& Geometry,const FPointerEvent& Event) override;

private:
    friend struct FPryorsLobbySafeProbe;
    friend struct FPryorsLobbyTravelProbe;
    FString Availability[PryorsWorldMap::PlaceCount];
    int32 PendingCities=0;
    double StatusDeadline=0;
    float LoadingTime=0;
    void Take(PryorsWorldMap::EResult Result);

    UPROPERTY(Transient) TObjectPtr<UTexture2D> Paper;
    UPROPERTY(Transient) TObjectPtr<UTexture2D> PipasArt;
    UPROPERTY(Transient) TObjectPtr<UTexture2D> PlaceArt;
    int32 ArtFocus=INDEX_NONE;     // destination of PlaceArt
    PryorsWorldMap::FMap Map;
    TSharedPtr<struct FStreamableHandle> Loading;
    FVector2D Pan=FVector2D::ZeroVector;
    float Zoom=1;
    bool bSelected=false;
    void ClampPan();
    float Shown=0;      // 0 the yard, 1 the map
    float Wait=0;       // seconds before the yard shows again, while the player is put back in it
    bool bClosing=false;
};
