#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PryorsLoading.generated.h"

class FSlateWindowElementList;
class UTexture2D;
class UWorld;
struct FGeometry;

// The loading page of every map: one painting for each place, the logo, a thin bar and a tip along the bottom.
// The Pipas map draws it while it looks for a place, and the subsystem keeps it on screen while the level loads.
// The menu is not here: its loading page is the painted wall of PryorsIntro.
namespace PryorsLoading
{
    enum class EPlace : uint8 { None, Pipas, Porto, Marina, Home, TestZone, FFA };

    struct FPage
    {
        EPlace Place=EPlace::Pipas;
        // Already in the language of the player: the text table belongs to the game thread and this page is also drawn outside it.
        FString Caption,Tip;
        float Progress=-1;      // 0 to 1, or below zero when nobody knows how long is left
        float TipX=64;
    };

    // The painting of a place, read from disk the first time. Null without a screen.
    UTexture2D* Art(EPlace Place);
    const TCHAR* Caption(EPlace Place);
    const TCHAR* Tip(EPlace Place);
    // Pipas, the base and the menu share one level, so whoever leaves for the first two says it just before.
    void Going(EPlace Place);
    // The place that a trip to this level opens, or None when it has no page.
    EPlace Of(const FString& Level,EPlace Said);

    int32 Paint(const FPage& Page,const FSlateBrush& Picture,const FSlateBrush& Logo,double Seconds,
        const FGeometry& G,FSlateWindowElementList& Out,int32 Layer);
}

// Shows the page during the load itself, when the game thread is busy and no widget of the game can be drawn.
UCLASS()
class UPryorsLoading : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

private:
    void Leave(const struct FWorldContext& Context,const FString& Level);
    // The first level of a run belongs to the opening.
    bool bStarted=false;
};
