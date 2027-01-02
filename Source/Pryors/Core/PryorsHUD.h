#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "PryorsArc.h"
#include "PryorsHUD.generated.h"

UCLASS()
class APryorsHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void BeginPlay() override;
    virtual void DrawHUD() override;
private:
    friend struct FPryorsArc;
    TArray<FPryorsArc> SoundArcs;
    UPROPERTY(Transient) TObjectPtr<class UTexture2D> ArcIcons;
    void DrawSoundArcs(const APawn& Listener, float Width, float Height);
    // The server clears a finished action before the HUD's 250 ms exit has played.
    FString OrbitName;
    double OrbitStart=0,OrbitEnd=0;
    int32 OrbitItem=0;
    FLinearColor OrbitTint=FLinearColor::White;
    bool bOrbitTimer=false;
    bool bOrbitRing=false;
    // Remember the active opening target so looking away does not hide the interaction bar.
    TWeakObjectPtr<const class APryorsFieldCache> OpeningCache;
    TWeakObjectPtr<const class APryorsRecords> OpeningCabinet;

    UPROPERTY(Transient) TObjectPtr<class UTexture2D> Chart;
    UPROPERTY(Transient) TObjectPtr<class UTexture2D> MiniChart;
    UPROPERTY(Transient) TObjectPtr<class UTexture2D> HitPoints;
    UPROPERTY(Transient) TObjectPtr<class UTexture2D> MapIcons;
};
