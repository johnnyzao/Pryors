#include "PryorsIntro.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponentBase.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/AssetManager.h"
#include "Engine/GameInstance.h"
#include "Engine/SkinnedAsset.h"
#include "Engine/StaticMesh.h"
#include "Engine/StreamableManager.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Layout/Geometry.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Rendering/DrawElements.h"
#include "../Audio/PryorsMenuMusic.h"
#include "PryorsConnection.h"
#include "PryorsMenu.h"
#include "PryorsMenuScene.h"
#include "PryorsSfx.h"
#include "PryorsWeaponDesigns.h"

// The study with the same numbers is .runtime/previews/pryors-entrada-01 (percurso.js, cena.js and app.js).
namespace
{
#include "PryorsIntroPaint.inl"
    static_assert(UE_ARRAY_COUNT(PaintRuns) == 60);

    constexpr double StepTime = 1. / 240., LampAt = .12;
    // The wall picture is 1670 x 942 points, with the logo at 77, 214. One unit is half its height and the wall is the plane Z = 0.
    constexpr double PerPoint = 2. / 942., Distance = 4.1, Thick = .046, Small = (Distance - Thick) / Distance;
    constexpr double LogoLeft = 77, LogoTop = 214;
    // The brush kept the springs of the coin before it, so the opening takes the same time. This turns its path into 0 to 1.
    constexpr double PathLong = 1.137;
    // Seconds the finished name stays, and the zoom of the picture while painting and at the end.
    constexpr double Hold = .72, Near = 1.09, Far = 1.025;
    constexpr float CanGainFull = .20f, BarGain = .485f, LampGain = .23f;

    double Smooth(double U) { U = FMath::Clamp(U, 0., 1.); return U * U * (3 - 2 * U); }
    double Ease(double U) { U = FMath::Clamp(U, 0., 1.); return U < .5 ? 4 * U * U * U : 1 - FMath::Cube(2 - 2 * U) / 2; }
    // A run of paint: quick at first, then slower and slower.
    double Flow(double U) { return (1 - FMath::Exp(-3 * FMath::Clamp(U, 0., 1.))) / (1 - FMath::Exp(-3.)); }
    double WallX(double X) { return (X - 835) * PerPoint; }
    double WallY(double Y) { return (471 - Y) * PerPoint; }
    double Chance(int32 I) { const double V = FMath::Sin(I * 127.1 + 3.7) * 43758.5453; return V - FMath::FloorToDouble(V); }
}

APryorsIntro::APryorsIntro()
{
    PrimaryActorTick.bCanEverTick = false;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Place"));
    for (int32 I = 0; I < Runs; ++I) { Born[I] = -1; Before[I] = 0; }
}

void APryorsIntro::BeginPlay()
{
    Super::BeginPlay();
    // Behind the wall nothing has to be drawn: no sky, no fog and no light of the studio.
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
        if (*It != this) It->ForEachComponent<USceneComponent>(false, [this](USceneComponent* Item)
        {
            if (!Item->IsVisible() || !(Item->IsA<ULightComponentBase>() || Item->IsA<UExponentialHeightFogComponent>() ||
                Item->IsA<USkyAtmosphereComponent>() || Item->IsA<UVolumetricCloudComponent>())) return;
            Item->SetVisibility(false);
            Outside.Add(Item);
        });

    Logo = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Pryors/Art/Menu/Ink/T_InkLogo"));
    Dust = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Pryors/Art/Menu/Entry/T_EntryDust"));
    LogoBrush.SetResourceObject(Logo);
    DustBrush.SetResourceObject(Dust);
    if (auto* Look = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Pryors/Art/Menu/Entry/M_EntryCell")))
    {
        Drips = UTexture2D::CreateTransient(128, 1, PF_A32B32G32R32F);
        Drips->SRGB = false;
        Drips->Filter = TF_Nearest;
        Drips->NeverStream = true;
        Drips->UpdateResource();
        Cell = UMaterialInstanceDynamic::Create(Look, this);
        Cell->SetTextureParameterValue(TEXT("Drips"), Drips);
        CellBrush.SetResourceObject(Cell);
    }

    // The session keeps these, so the wardrobe and the first match find them ready.
    auto* Link = GetGameInstance()->GetSubsystem<UPryorsConnection>();
    if (Link->Arsenal.IsEmpty())
    {
        auto& Loader = UAssetManager::GetStreamableManager();
        for (const auto& Design : WeaponDesigns::Designs) Link->Arsenal.Add(Loader.RequestAsyncLoad(FSoftObjectPath(Design.MeshPath())));
        Link->Arsenal.Add(Loader.RequestAsyncLoad(TArray<FSoftObjectPath>{
            FSoftObjectPath(TEXT("/Game/Pryors/Equipment/Weapons/Shared/SM_TagLighthouse")), FSoftObjectPath(TEXT("/Game/Pryors/Equipment/Weapons/Shared/SM_TagTide"))}));
    }
    // Loaded ahead, so the first sound does not wait for the disk.
    if (PryorsSfx::CanPlay(GetWorld()))
        for (const TCHAR* Sound : {TEXT("Cave_Lamp"), TEXT("Cave_Spray"), TEXT("Cave_Bar")}) Sounds.Add(Sound, PryorsSfx::Load(Sound));
    if (USoundWave* Hiss = Sounds.FindRef(TEXT("Cave_Spray")))
    {
        Can = UGameplayStatics::CreateSound2D(this, Hiss);
        if (Can) Can->bAutoDestroy = false;
    }
    Pose();
}

void APryorsIntro::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Can) Can->Stop();
    Restore();
    if (Scene.IsValid()) Scene->Sharpen(false);
    Super::EndPlay(Reason);
}

void APryorsIntro::Restore()
{
    for (const auto& Item : Outside) if (Item.IsValid()) Item->SetVisibility(true);
    Outside.Reset();
}

void APryorsIntro::Await(APryorsMenuScene* Set, bool bAlready)
{
    Scene = Set;
    bEntered = bAlready;
    if (bEntered) return;
    Wants = APryorsMenuScene::Needs();
    Fetch();
}

void APryorsIntro::Fetch()
{
    if (Wants.IsEmpty()) return;
    Character = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Wants));
    Wants.Reset();
}

// Loaded and, in the editor, finished building. Using a mesh before that waits for it with the picture stopped.
bool APryorsIntro::Settled(const TSharedPtr<FStreamableHandle>& Item)
{
    if (!Item.IsValid()) return true;
    if (Item->IsLoadingInProgress()) return false;
#if WITH_EDITOR
    TArray<UObject*> Assets;
    Item->GetLoadedAssets(Assets);
    for (const UObject* Asset : Assets)
    {
        if (const auto* Skin = Cast<USkinnedAsset>(Asset); Skin && Skin->IsCompiling()) return false;
        if (const auto* Mesh = Cast<UStaticMesh>(Asset); Mesh && Mesh->IsCompiling()) return false;
    }
#endif
    return true;
}

// What the first picture of the menu and the first match need: the weapons, the character and the basement.
float APryorsIntro::Measure()
{
    const auto& Arsenal = GetGameInstance()->GetSubsystem<UPryorsConnection>()->Arsenal;
    int32 Ready = 0;
    for (const auto& Item : Arsenal) Ready += Settled(Item);
    // Dressing waits two frames, so the wall is on screen before it.
    if (!bEntered) Fetch();
    if (!bEntered && Scene.IsValid() && Time > .05 && Wants.IsEmpty() && Settled(Character))
    {
        bEntered = true;
        Scene->Enter();
    }
    const bool bSet = !Scene.IsValid() || Scene->Ready() || Scene->Missing(), bDressed = !Scene.IsValid() || bEntered;
    if (Ready == Arsenal.Num() && bSet && bDressed) return 1;
    const float Dressing = bDressed ? 1.f : Character.IsValid() ? .8f * Character->GetProgress() : 0.f;
    return FMath::Min(.98f, .45f * Ready / FMath::Max(1, Arsenal.Num()) + .30f * Dressing + .25f * bSet);
}

// The crowbar strikes on the nearest sixteenth of the guitar, at most a tenth of a second away. The hold after it takes up the
// difference, so the opening never gets longer.
double APryorsIntro::ToBeat() const
{
    constexpr double Sixteenth = 12.632 / 64;
    const double Next = Beat ? Beat() : -1;
    if (Next < 0) return Swing0;
    // The steps still to do in this frame bring the picture up to the music.
    return Next + FMath::RoundToDouble((Swing0 - Next) / Sixteenth) * Sixteenth + Left - StepTime;
}

void APryorsIntro::Step(double Dt)
{
    const bool bFull = Done >= 1;
    if (Stage == EStage::Paint)
    {
        const double Goal = Clock < .35 ? -.02 : Done, Pull = bFull ? 9 : 5.2, Most = (bFull ? 2.1 : 1.05) / PathLong;
        Speed = FMath::Clamp(Speed + FMath::Clamp(Pull * Pull * (Goal - Place) - 2 * Pull * Speed, -9., bFull ? 9. : 5.) * Dt, 0., Most);
        Place = FMath::Min(Place + Speed * Dt, Done + .004);
        if (bFull && 1 - Place < .012)
        {
            Stage = EStage::Swing;
            SwingAt = Clock;
            Speed = 0;
            Swing = ToBeat();
            for (int32 I = 0; I < Runs; ++I) Before[I] = FMath::Max(0., Pace(I));
        }
    }
    else
    {
        Place = FMath::Min(1., Place + Dt * .12);
        if (Stage == EStage::Swing && Clock - SwingAt >= Swing) { Stage = EStage::Hold; StruckAt = Clock; }
    }
    Top = FMath::Max(Top, Place);
    // Those that hide behind the crowbar only start with its blow.
    for (int32 I = 0; I < Runs; ++I)
        if (Born[I] < 0 && (PaintRuns[I].Born >= 1 ? StruckAt >= 0 : Top >= PaintRuns[I].Born)) Born[I] = Clock;
    if (Speed <= .02) Dry += Dt;
    // Never more than what has loaded, never ahead of the brush and never back. 100 is for when the painting is complete.
    Count = Stage != EStage::Paint ? 100 : FMath::Max(Count, FMath::Min(99, FMath::FloorToInt32(100 * FMath::Min<double>(Done, FMath::Clamp(Top, 0., 1.) + .006) + 1e-3)));
    Clock += Dt;
}

// How far a run of paint has come by itself, 0 to 1. Negative before it starts.
double APryorsIntro::Pace(int32 Run) const
{
    return Born[Run] < 0 ? -1 : Flow((Clock - Born[Run]) / (.7 + PaintRuns[Run].Long / 75));
}

// From the crowbar on, all of them arrive before the lamp goes out.
double APryorsIntro::Down(int32 Run) const
{
    const double Own = Pace(Run);
    if (Own < 0 || SwingAt < 0 || bCut) return Own;
    const double From = FMath::Max(Born[Run], SwingAt), To = SwingAt + Swing0 + Hold * .86;
    return FMath::Max(Own, Before[Run] + (1 - Before[Run]) * Flow((Clock - From) / FMath::Max(.05, To - From)));
}

void APryorsIntro::Advance(float Dt)
{
    // A slow frame holds the action instead of jumping over it.
    const double Slice = FMath::Min(Dt, .05f);
    Time += Slice;
    const float Was = Done;
    Done = FMath::Max(Done, Measure());
    Quiet = Done > Was ? 0 : Quiet + Slice;
    if (LeaveAt < 0)
    {
        for (Left += Slice; Left >= StepTime; Left -= StepTime) Step(StepTime);
        if (bSkip && Done >= 1 && Time > .05) { bCut = true; Count = 100; Leave(); }
        else if (StruckAt >= 0 && Clock >= StruckAt + Hold + Swing0 - Swing) Leave();
    }
    // The basement counts what it turns off, so it finds the studio as it was.
    if (Reveal() >= SceneAt()) Restore();
    Hear(Slice);
    Pose();
}

void APryorsIntro::Leave()
{
    LeaveAt = Time;
    UE_LOG(LogTemp, Display, TEXT("PRYORS_INTRO loaded=%.2f time=%.2f cut=%d"), Done, Time, bCut);
}

void APryorsIntro::Behind(UCameraComponent* Camera)
{
    if (!Camera || Eye == Camera) return;
    Eye = Camera;
    if (Scene.IsValid()) Scene->Sharpen(!bCut);
}

void APryorsIntro::Frame(UCameraComponent* Camera, FVector2D)
{
    // The wall covers the picture, so the camera only waits in an empty place.
    if (Lens == Camera) return;
    Lens = Camera;
    if (!Eye.IsValid()) Eye = Camera;
    Camera->GetOwner()->SetActorLocationAndRotation(GetActorLocation(), FRotator::ZeroRotator);
}

void APryorsIntro::Cue(FName Sound, float Gain, float Pitch)
{
    if (USoundWave* Wave = Sounds.FindRef(Sound)) UGameplayStatics::PlaySound2D(this, Wave, Gain, Pitch);
}

// The lamp, the spray can and the crowbar. The can follows the real speed of the paint: it closes between two letters and stays
// silent while the loading is stopped.
void APryorsIntro::Hear(float Dt)
{
    if (!bLit && Time >= LampAt) { bLit = true; Cue(TEXT("Cave_Lamp"), LampGain); }
    if (!bKnocked && StruckAt >= 0 && !bCut) { bKnocked = true; Cue(TEXT("Cave_Bar"), BarGain); FPryorsMenuMusic::GiveWay(); }
    if (!bClicked && Reveal() >= (bCut ? .14f : .02f)) { bClicked = true; Cue(TEXT("Cave_Lamp"), LampGain, .9f); }
    if (!Can) return;
    double Open = 0;
    if (Stage == EStage::Paint && LeaveAt < 0 && Speed >= .02 && Top > 0)
    {
        int32 Letter = 0;
        while (Letter < int32(UE_ARRAY_COUNT(LetterFrom)) - 2 && Top >= LetterFrom[Letter + 1]) ++Letter;
        const double Within = (Top - LetterFrom[Letter]) / (LetterFrom[Letter + 1] - LetterFrom[Letter]);
        Open = FMath::Pow(FMath::Min(1., Speed / .3), .6) * Smooth(Within / .05) * Smooth((1 - Within) / .10);
    }
    CanGain += (CanGainFull * Open - CanGain) * (1 - FMath::Exp(-Dt / (Open > 0 ? .012f : .03f)));
    if (CanGain < .0008f)
    {
        if (Can->IsPlaying()) Can->Stop();
        return;
    }
    Can->SetVolumeMultiplier(CanGain);
    if (!Can->IsPlaying()) Can->Play();
}

float APryorsIntro::Dark() const
{
    const float D = Reveal();
    return D < 0 ? 1.f : 1.f - (bCut ? Smooth((D - .14f) / .28f) : Smooth((D - .32f) / .4f));
}

// On with a flicker, a slow breath after three seconds without news, a dip with the blow, and out at the end.
float APryorsIntro::Lamp() const
{
    const double T = Time - LampAt, D = Reveal(), Since = StruckAt >= 0 ? Clock - StruckAt : 0;
    const double On = T < 0 ? 0 : T < .05 ? .75 : T < .10 ? .18 : Smooth((T - .10) / .12) * .82 + .18;
    const double Breath = Done < 1 && Quiet > 3 ? .5 - .5 * FMath::Cos((Quiet - 3) * 2.2) : 0;
    const double Dip = Since > 0 && FMath::Sin(Since * 95) > -.2 ? 1 - .45 * FMath::Exp(-Since * 13) : 1;
    return On * (D < 0 ? 1 : 1 - Smooth(D / (bCut ? .14 : .15))) * (1 - .16 * Breath) * Dip;
}

// The picture follows the brush a little, and steps back to the whole wall while the crowbar comes in.
FVector4 APryorsIntro::View() const
{
    // The clock goes on by itself once the opening leaves.
    const double Now = Clock + (LeaveAt < 0 ? 0 : Time - LeaveAt);
    const double Back = SwingAt >= 0 ? Ease((Now - SwingAt) / Swing) : 0, Zoom = FMath::Lerp(Near, Far, Back);
    const double Room = 1 - 1 / Near, Since = StruckAt >= 0 ? Now - StruckAt : -1, Hit = Since >= 0 ? FMath::Exp(-Since * 11) : 0;
    return FVector4((-.95 + 1.9 * FMath::Clamp(Top, 0., 1.)) * Room * 1.7 * (1 - Back) + .010 * Hit * FMath::Sin(Since * 83),
        -.35 * Room * (1 - Back) - .016 * Hit * FMath::Cos(Since * 71), Distance / Zoom, .0022 * Hit * FMath::Sin(Since * 64));
}

void APryorsIntro::Pose()
{
    if (!Cell) return;
    const double Now = Clock + (LeaveAt < 0 ? 0 : Time - LeaveAt), Since = StruckAt >= 0 ? Now - StruckAt : -1;
    const double Breath = Done < 1 && Quiet > 3 ? .5 - .5 * FMath::Cos((Quiet - 3) * 2.2) : 0;
    const auto Set = [this](const TCHAR* Label, double Value) { Cell->SetScalarParameterValue(Label, Value); };
    const auto Aim = [this](const TCHAR* Label, const FVector& V, double W) { Cell->SetVectorParameterValue(Label, FLinearColor(V.X, V.Y, V.Z, W)); };
    Set(TEXT("On"), Lamp());
    Set(TEXT("Brush"), Top);
    Set(TEXT("Dry"), Since > 0 ? Smooth(Since / .9) : Smooth(Dry / 9) * .6);
    Set(TEXT("Count"), Count);
    Set(TEXT("NumberOn"), Smooth((Time - LampAt) / .25) * (1 - .30 * Breath));
    Set(TEXT("Sway"), Since > 0 ? .10 * FMath::Exp(-Since * 1.5) * FMath::Sin(Since * 9.5) : 0);
    const FVector4 Sight = View();
    Aim(TEXT("Eye"), FVector(Sight.X, Sight.Y, Sight.Z), 0);

    // The crowbar comes from below, rises and falls on the wall. Its foot is the point that turns.
    const FVector2D Foot(WallX(622 + LogoLeft) * Small, WallY(622 + LogoTop) * Small), Head(WallX(782 + LogoLeft) * Small, WallY(80 + LogoTop) * Small);
    const FVector2D Along = (Head - Foot).GetSafeNormal();
    const bool bBar = SwingAt >= 0 && !(bCut && StruckAt < 0);
    if (bBar)
    {
        const double U = StruckAt >= 0 ? 1 : (Now - SwingAt) / Swing;
        const double Away = FMath::Cube(1 - FMath::Clamp(U / .44, 0., 1.)), Fall = FMath::Pow(FMath::Clamp((U - .58) / .42, 0., 1.), 2.6), Up = 1 - Fall;
        double Tilt = (.85 + .45 * Smooth(U / .5)) * Up;
        if (Since > 0) Tilt = .030 * FMath::Exp(-Since * 15) * FMath::Abs(FMath::Cos(Since * 62));
        const FQuat Turn = FQuat(FVector(-Along.Y, Along.X, 0), -Tilt) * FQuat(FVector(0, 0, 1), -.55 * Away - .16 * Up);
        Aim(TEXT("BarAt"), FVector(Foot.X + .55 * Away + .10 * Up, Foot.Y - 1.15 * Away + .04 * Up, .34 * Up + .5 * Away), 0);
        Aim(TEXT("BarX"), Turn.RotateVector(FVector(1, 0, 0)), 1);
        Aim(TEXT("BarY"), Turn.RotateVector(FVector(0, 1, 0)), 0);
    }
    else Aim(TEXT("BarX"), FVector(1, 0, 0), 0);

    if (!Drips) return;
    auto* Texels = new FLinearColor[128];
    for (int32 I = 0; I < 128; ++I) Texels[I] = FLinearColor(0, 0, 0, 0);
    for (int32 I = 0; I < Runs; ++I)
    {
        const FPaintRun& Run = PaintRuns[I];
        const double Far0 = Down(I);
        Texels[I] = FLinearColor(Run.X / ArtWidth, (Run.Top + FMath::Max(0., Far0) * (Run.Long + 1.5)) / ArtHeight, (Run.Half + .4) / 16,
            Far0 < 0 ? 0 : (Far0 + 1) / 2);
    }
    auto* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, 128, 1);
    Drips->UpdateTextureRegions(0, 1, Region, 128 * sizeof(FLinearColor), sizeof(FLinearColor), reinterpret_cast<uint8*>(Texels),
        [](uint8* Data, const FUpdateTextureRegion2D* Regions) { delete[] reinterpret_cast<FLinearColor*>(Data); delete Regions; });
}

void APryorsIntro::Paint(FSlateWindowElementList& Out, int32& Layer, const FGeometry& Panel) const
{
    const FVector2f Size(Panel.GetLocalSize());
    if (Size.X < 1 || Size.Y < 1 || !Cell) return;
    // The 1280 x 720 layout of the menu, centred in the window.
    const double S = FMath::Min(Size.X / 1280., Size.Y / 720.), D = Reveal(), Now = Clock + (LeaveAt < 0 ? 0 : D);
    const FVector2D Corner((Size.X - 1280 * S) / 2, (Size.Y - 720 * S) / 2);
    const FVector4 Sight = View();
    // Without an actor to turn, the roll goes with the shape of the window.
    Cell->SetVectorParameterValue(TEXT("Fit"), FLinearColor(Size.X / (720 * S), Size.Y / (720 * S), Sight.W, 0));
    const auto Screen = [&](double X, double Y, double Z = 0)
    {
        const double Reach = Distance / (Sight.Z - Z), A = (X - Sight.X) * Reach, B = (Y - Sight.Y) * Reach;
        double Sin, Cos;
        FMath::SinCos(&Sin, &Cos, Sight.W);
        return FVector2D(Size.X / 2 + (A * Cos + B * Sin) * 360 * S, Size.Y / 2 - (B * Cos - A * Sin) * 360 * S);
    };
    const float Wall = D < 0 ? 1.f : bCut ? 1 - Smooth(D / .14) : 1 - Smooth((D - .24) / .12);
    if (Wall > .002f)
    {
        Cell->SetScalarParameterValue(TEXT("Shown"), Wall);
        FSlateDrawElement::MakeBox(Out, ++Layer, Panel.ToPaintGeometry(), &CellBrush);
        // Dust shaken off the wall: a few clouds and grains, all from the instant of the blow.
        const double Since = StruckAt >= 0 ? Now - StruckAt : -1;
        if (Since > 0 && Since < 1.4 && Dust)
        {
            ++Layer;
            const FLinearColor Tint = FLinearColor::FromSRGBColor(FColor(128, 120, 107));
            const double Light = Lamp(), FootX = WallX(699) * Small, FootY = WallY(836) * Small, HeadX = WallX(859) * Small, HeadY = WallY(294) * Small;
            for (int32 I = 0; I < 130; ++I)
            {
                const bool bCloud = I < 22, bLeg = !bCloud && I % 4 == 0;
                const double Fine = Chance(I * 7), Way = Chance(I * 3 + 1) * 6.283, Fast = Chance(I + 9), Speed0 = bCloud ? .10 + .22 * Fast : .15 + .75 * Fast * Fast;
                const double Share = Chance(I * 5), Out0 = 1 - FMath::Exp(-Since * (bCloud ? 5 : 3.2)), Drop = bCloud ? 0 : .9 * Since * Since;
                const double X = (bLeg ? FMath::Lerp(FootX, HeadX, Share) : WallX(957)) + FMath::Cos(Way) * Speed0 * Out0 * (bCloud ? .9 : .6);
                const double Y = (bLeg ? FMath::Lerp(FootY, HeadY, Share) : WallY(326)) + FMath::Sin(Way) * Speed0 * Out0 * .55 - Drop * (.6 + .7 * Fine);
                const double Z = .03 + (bCloud ? .05 : .16) * Chance(I * 11) * Out0;
                const double Wide = bCloud ? .16 + .30 * Out0 * Fine + .10 * Out0 : .0045 + .0085 * Fine * Fine * Fine;
                const double Shown = (bCloud ? .20 * .5 : .8) * FMath::Min(1., Since / .02) * (1 - Smooth(Since / (bCloud ? .75 + .4 * Fine : .5 + .85 * Fine))) * Light;
                if (Shown < .004) continue;
                const float Px = Wide * Distance / (Sight.Z - Z) * 360 * S * (bCloud ? 1 : 1.5);
                const FVector2f At = FVector2f(Screen(X, Y, Z)) - FVector2f(Px / 2);
                FSlateDrawElement::MakeBox(Out, Layer, Panel.ToPaintGeometry(FVector2f(Px), FSlateLayoutTransform(At)), &DustBrush, ESlateDrawEffect::None,
                    Tint.CopyWithNewOpacity(Shown * Wall));
            }
        }
    }
    if (D < 0 || bCut || !Logo) return;
    // The light logo starts exactly over the painted one and goes in a straight line to its place in the menu.
    const float Shown = Smooth((D - .11) / .13);
    if (Shown < .005f) return;
    const PryorsMenu::FNamePlace Rest = PryorsMenu::NamePlace();
    const double Way = Ease((D - .18) / .70);
    const FVector2D From = Screen(WallX(LogoLeft), WallY(LogoTop)), Right = Screen(WallX(LogoLeft + ArtWidth), WallY(LogoTop));
    const double Wide0 = Right.X - From.X, Wide1 = Rest.Wide * S, Wide = Wide0 * FMath::Pow(Wide1 / Wide0, Way), Gone = (Wide0 - Wide) / (Wide0 - Wide1);
    const FVector2D To = Corner + FVector2D(Rest.Left, Rest.Middle - Rest.Wide * ArtHeight / ArtWidth / 2) * S, At = FMath::Lerp(From, To, Gone);
    FSlateDrawElement::MakeBox(Out, ++Layer, Panel.ToPaintGeometry(FVector2f(Wide, Wide * ArtHeight / ArtWidth), FSlateLayoutTransform(FVector2f(At))),
        &LogoBrush, ESlateDrawEffect::None, FLinearColor(1, 1, 1, Shown));
}
