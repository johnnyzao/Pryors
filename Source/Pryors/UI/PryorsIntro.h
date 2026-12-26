#pragma once

#include "CoreMinimal.h"
#include "Engine/Scene.h"
#include "GameFramework/Actor.h"
#include "Styling/SlateBrush.h"
#include "PryorsIntro.generated.h"

class APryorsMenuScene;
class FSlateWindowElementList;
class UAudioComponent;
class UCameraComponent;
class UMaterialInstanceDynamic;
class USoundWave;
class UTexture2D;
struct FGeometry;

// Menu opening of PRYORS, approved on 26 December 2026: under the lamp of a cell the letters of the logo are painted as things load.
// With everything ready the crowbar strikes and stays as the leg of the Y. Then the lamp goes out and the name goes to its corner of the menu.
// It is one picture that the menu panel draws with M_EntryCell. There is no stage, no light and no mesh.
UCLASS(Transient, NotPlaceable)
class APryorsIntro : public AActor
{
    GENERATED_BODY()
public:
    APryorsIntro();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    // The basement that loads meanwhile. It enters as soon as the character is in memory, unless it already has.
    void Await(APryorsMenuScene* Scene,bool bEntered);
    void Advance(float Dt);
    void Frame(UCameraComponent* Camera, FVector2D View);
    // The basement took the view.
    void Behind(UCameraComponent* Camera);
    // Draws the wall over everything and, as the lamp goes out, the logo on its way to the menu.
    void Paint(FSlateWindowElementList& Out, int32& Layer, const FGeometry& Panel) const;
    // Straight to the menu as soon as everything has loaded.
    void Skip() { bSkip = true; }
    // Seconds since the opening started to leave. Negative until then.
    float Reveal() const { return LeaveAt < 0 ? -1.f : Time - LeaveAt; }
    bool Cut() const { return bCut; }
    // Seconds of Reveal at which the basement takes over and at which the menu is complete.
    float SceneAt() const { return bCut ? .14f : .30f; }
    float EndAt() const { return bCut ? .45f : .95f; }
    // How dark the basement still is, 1 to 0.
    float Dark() const;
    // The crowbar has struck, or the opening was cut short.
    bool Seated() const { return StruckAt >= 0 || LeaveAt >= 0; }
    // Seconds to the next sixteenth of the music. Negative without it.
    TFunction<float()> Beat;
    float Elapsed() const { return Time; }
    float Progress() const { return Done; }
    int32 Percent() const { return Count; }

    // The logo picture, in its own points.
    static constexpr float ArtWidth = 1572, ArtHeight = 672;

private:
    static constexpr double Swing0 = .52;
    static constexpr int32 Runs = 60;
    enum class EStage : uint8 { Paint, Swing, Hold };

    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Cell;
    UPROPERTY() TObjectPtr<UTexture2D> Drips;
    UPROPERTY() TObjectPtr<UTexture2D> Logo;
    UPROPERTY() TObjectPtr<UTexture2D> Dust;
    UPROPERTY() TMap<FName, TObjectPtr<USoundWave>> Sounds;
    UPROPERTY() TObjectPtr<UAudioComponent> Can;
    FSlateBrush CellBrush, LogoBrush, DustBrush;
    float CanGain = 0;

    TWeakObjectPtr<APryorsMenuScene> Scene;
    // Strand hair loads its simulation in one go and stops the picture, so that comes in first, a little per frame.
    void Fetch();
    static bool Settled(const TSharedPtr<struct FStreamableHandle>& Item);
    TSharedPtr<struct FStreamableHandle> Character;
    TArray<FSoftObjectPath> Wants;
    bool bEntered = false;

    TArray<TWeakObjectPtr<USceneComponent>> Outside;
    TWeakObjectPtr<UCameraComponent> Lens, Eye;

    // The movement, in fixed steps. The brush goes from 0 to 1 and never passes what has loaded.
    EStage Stage = EStage::Paint;
    double Clock = 0, Place = -.02, Speed = 0, Top = 0, Dry = 0, Left = 0;
    double Swing = Swing0;  // seconds the crowbar takes to come in and strike
    double SwingAt = -1, StruckAt = -1, LeaveAt = -1;
    double Born[Runs], Before[Runs];    // when each run of paint started, and how far it was when the crowbar came in
    double Time = 0;
    float Done = 0;
    int32 Count = 0;        // the number on the wall
    double Quiet = 0;       // seconds since something arrived from the disk
    bool bSkip = false, bCut = false, bLit = false, bKnocked = false, bClicked = false;

    float Measure();
    double ToBeat() const;
    void Step(double Dt);
    void Leave();
    void Restore();
    double Pace(int32 Run) const;
    double Down(int32 Run) const;
    float Lamp() const;
    // Eye of the picture: place, distance and roll.
    FVector4 View() const;
    void Pose();
    void Hear(float Dt);
    void Cue(FName Sound, float Gain, float Pitch = 1.f);
};
