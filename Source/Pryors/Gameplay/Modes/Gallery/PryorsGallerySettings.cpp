#include "PryorsGallery.h"
#include "PryorsMenu.h"
#include "PryorsRecord.h"
#include "PryorsSettingsPanel.h"
#include "PryorsDisplay.h"
#include "PryorsSfx.h"
#include "Engine/World.h"
#include "RHI.h"
#include "PryorsMenuScene.h"
#include "UnrealClient.h"

bool APryorsGallery::FlatSettings() const { return bBase || !Basement || Basement->Missing(); }

void APryorsGallery::OpenSettings()
{
    using namespace PryorsSettingsPanel;
    bSettings=true;
    Prefs=PryorsSettings::FValues();
    Prefs.Load();
    // Turning back on the way out keeps the page where it was.
    if (SettingsWall.View.At<=0) SettingsPanel.Open(FlatSettings() ? EContext::Match : EContext::Menu);
    if (FlatSettings()) PryorsSettingsPanel::Play(this,TEXT("Latch"),.33f);
    else PryorsSettingsWall::Open(SettingsWall);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU settings=1 keys=%d"),PryorsKeys::Count);
}

void APryorsGallery::CloseSettings()
{
    bSettings=SettingsWall.bOpen=false;
    MenuRow=PryorsMenu::Settings;
    // The door on the wall has its own cue.
    if (FlatSettings()) PryorsSettingsPanel::Play(this,TEXT("Shut"),.33f);
}

void APryorsGallery::SettingsTick(float Dt)
{
    if (View!=EGalleryView::Menu || Booking || IsMenuLoading()) return;
    if (FlatSettings())
    {
        if ((bSettings || Flat.Fade>0 || Flat.Veil>0) && !Flat.Tick(bSettings,SettingsPanel,Prefs,Dt)) Flat=PryorsSettingsWall::FScreen();
        return;
    }
    PryorsSettingsWall::Tick(SettingsWall,SettingsPanel,Prefs,Dt);
    for (const auto& Cue : SettingsWall.Cues) PryorsSettingsPanel::Play(this,Cue.Name,Cue.Gain);
    SettingsWall.Cues.Reset();
}

bool APryorsGallery::SettingsStep(int32 StepRow,int32 Direction)
{
    return Prefs.Step(PryorsSettingsPanel::General[StepRow],Direction,GetWorld());
}

void APryorsGallery::SettingsAction(FKey Key)
{
    using PryorsSettingsPanel::EResult;
    // On the way only Esc counts, and turns the camera round.
    if (!FlatSettings() && SettingsWall.View.At<PryorsSettingsWall::HintAt)
    {
        if (Key==EKeys::Escape) CloseSettings();
        return;
    }
    const EResult Result=SettingsPanel.Input(Key,false,Prefs,[this](int32 StepRow,int32 Direction){ return SettingsStep(StepRow,Direction); });
    if (Result==EResult::Back || Result==EResult::ExitToMenu) CloseSettings();
    else PryorsSettingsPanel::Sound(this,SettingsPanel,Result);
}

// Position is in the 1280 by 720 units of the menu.
void APryorsGallery::SettingsPoint(FVector2D Position,bool bClick)
{
    const bool bFlat=FlatSettings();
    if (!SettingsPanel.Dragging() && bClick && (bFlat ? PryorsSettingsWall::OnMatchBack(Position) : PryorsSettingsWall::OnBack(Position)))
    {
        SettingsAction(EKeys::Escape);
        return;
    }
    FVector2D Unit=PryorsSettingsPlane::FromMatch(Position);
    if (!bFlat && (SettingsWall.View.At<PryorsSettingsWall::HintAt || !Basement->OnPanel(Position,Unit))) return;
    SettingsTouch(Unit,bClick);
}

void APryorsGallery::SettingsTouch(FVector2D Unit,bool bClick)
{
    using PryorsSettingsPanel::EResult;
    const EResult Result=SettingsPanel.Point(Unit,bClick,Prefs,[this](int32 StepRow,int32 Direction){ return SettingsStep(StepRow,Direction); },
        [this](int32 StepRow,float Fraction){ return Prefs.Slide(PryorsSettingsPanel::General[StepRow],Fraction,GetWorld()); });
    if (Result==EResult::Back || Result==EResult::ExitToMenu) CloseSettings();
    else PryorsSettingsPanel::Sound(this,SettingsPanel,Result);
}

void APryorsGallery::SettingsRelease() { PryorsSettingsPanel::Sound(this,SettingsPanel,SettingsPanel.Release()); }

#if !UE_BUILD_SHIPPING
#include "TimerManager.h"
#include "UnrealClient.h"
#include "Misc/Paths.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetSystemLibrary.h"

// -PryorsMenuProbe=<folder>: walks the menu, Settings and the map, with its way back and a turn half way, and saves a frame every 50 ms, then quits.
// Use it with -UseFixedTimeStep -FPS=60 to review the movement.
void APryorsGallery::MenuProbe(const FString& Folder)
{
    struct FStep { float At; TFunction<void(APryorsGallery&)> Run; };
    const auto Press=[](FKey Key) { return [Key](APryorsGallery& G) { G.Action(Key); }; };
    const auto Tab=[](PryorsSettingsPanel::EPage Page)
    {
        return [Page](APryorsGallery& G)
        {
            G.SettingsTouch(PryorsSettingsPanel::SectionArea(Page).GetCenter(),true);
        };
    };
    using PryorsSettingsPanel::EPage;
    const TArray<FStep> Steps={
        {1.2f,Press(EKeys::Down)},{1.6f,Press(EKeys::Down)},{2.f,Press(EKeys::Down)},{2.15f,Press(EKeys::Down)},
        {2.7f,Press(EKeys::Enter)},{3.8f,Press(EKeys::Down)},{4.2f,Tab(EPage::Graphics)},{4.8f,Tab(EPage::Controls)},
        {5.4f,Tab(EPage::Audio)},{6.f,Tab(EPage::Keys)},{6.6f,Tab(EPage::Crosshair)},{7.2f,Tab(EPage::General)},
        {7.6f,Press(EKeys::Escape)},{8.9f,[](APryorsGallery& G){ G.MenuRow=PryorsMenu::Map; }},
        {9.6f,Press(EKeys::Enter)},{12.2f,Press(EKeys::Tab)},{12.9f,Press(EKeys::Left)},{13.6f,Press(EKeys::Four)},
        {14.4f,Press(EKeys::Escape)},{16.6f,Press(EKeys::Enter)},{17.6f,Press(EKeys::Escape)},{17.8f,Press(EKeys::Enter)},
        {19.4f,[](APryorsGallery& G)
        {
            // With -PryorsAudioProbe the recording goes on here, so the level cannot change.
            FString Audio;
            G.Action(FParse::Value(FCommandLine::Get(),TEXT("PryorsAudioProbe="),Audio) ? EKeys::Escape : EKeys::Enter);
        }},
        {20.5f,[](APryorsGallery&)
        {
            FString Audio;
            if (!FParse::Value(FCommandLine::Get(),TEXT("PryorsAudioProbe="),Audio)) FPlatformMisc::RequestExit(false);
        }}
    };
    for (const FStep& Step : Steps)
    {
        FTimerHandle Timer;
        GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(this,[this,Run=Step.Run]{ Run(*this); }),Step.At,false);
    }
    FTimerHandle Frames;
    GetWorldTimerManager().SetTimer(Frames,FTimerDelegate::CreateWeakLambda(this,[this,Folder]
    {
        FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,FString::Printf(TEXT("%05d.png"),
            FMath::RoundToInt32(GetWorld()->GetTimeSeconds()*1000))),true,false);
    }),.05f,true);
}

// -PryorsBasementProbe=<folder>: the five scenes behind the menu, three frames of each, then Settings, Guild, the map
// and the Wardrobe. It also writes the average frame time of each scene, then quits.
void APryorsGallery::BasementProbe(const FString& Folder)
{
    constexpr float First=6,Each=7;
    const auto At=[this](float Time,TFunction<void(APryorsGallery&)> Run)
    {
        FTimerHandle Timer;
        GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(this,[this,Run]{ Run(*this); }),Time,false);
    };
    const auto Shot=[Folder](const FString& Name)
    {
        return [File=FPaths::Combine(Folder,Name+TEXT(".png"))](APryorsGallery&) { FScreenshotRequest::RequestScreenshot(File,true,false); };
    };
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("NewspaperProbe")))
    {
        At(First,[](APryorsGallery& G) { G.MenuRow=PryorsMenu::Newspaper; G.Action(EKeys::Enter); });
        At(First+4,Shot(TEXT("newspaper")));
        At(First+5,[](APryorsGallery& G) { G.Action(EKeys::Escape); });
        At(First+8,[](APryorsGallery& G) { G.MenuRow=PryorsMenu::File; G.Action(EKeys::Enter); });
        At(First+12,Shot(TEXT("file")));
        At(First+13,[](APryorsGallery& G) { G.Action(EKeys::Escape); });
        At(First+16,[](APryorsGallery&) { FPlatformMisc::RequestExit(false); });
        return;
    }
#endif
    for (int32 I=0;I<APryorsMenuScene::Scenes;++I)
    {
        const float Start=First+I*Each;
        const auto Clock=MakeShared<TPair<double,uint64>>();
        At(Start,[I](APryorsGallery& G) { G.Basement->Enter(I); G.MenuRow=I; });
        At(Start+1.2f,Shot(FString::Printf(TEXT("%d-a"),I)));
        At(Start+1.8f,[Clock](APryorsGallery&) { *Clock={FPlatformTime::Seconds(),GFrameCounter}; });
        At(Start+4.2f,[Clock,I](APryorsGallery&)
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_BASEMENT scene=%d ms=%.2f gpu=%.2f"),I,
                (FPlatformTime::Seconds()-Clock->Key)*1000./FMath::Max<uint64>(1,GFrameCounter-Clock->Value),
                FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
        });
        At(Start+4.6f,Shot(FString::Printf(TEXT("%d-b"),I)));
        At(Start+6.4f,Shot(FString::Printf(TEXT("%d-c"),I)));
    }
    At(First+2*Each+5,[](APryorsGallery& G) { G.ConsoleCommand(TEXT("ProfileGPU")); });
    float Time=First+APryorsMenuScene::Scenes*Each;
    const auto Page=[&](const TCHAR* Name,int32 Row)
    {
        At(Time,[Row](APryorsGallery& G) { G.MenuRow=Row; G.Action(EKeys::Enter); });
        At(Time+2.2f,Shot(Name));
        At(Time+2.6f,[](APryorsGallery& G) { G.Action(EKeys::Escape); });
        Time+=3.4f;
    };
    Page(TEXT("settings"),PryorsMenu::Settings);
    Page(TEXT("guild"),PryorsMenu::Guild);
    // The store: open, over the tag of an offer, and the weapon in the hand.
    At(Time,[](APryorsGallery& G) { G.MenuRow=PryorsMenu::Premium; G.Action(EKeys::Enter); });
    const auto StoreClock=MakeShared<TPair<double,uint64>>();
    At(Time+3.4f,[StoreClock](APryorsGallery&) { *StoreClock={FPlatformTime::Seconds(),GFrameCounter}; });
    At(Time+5.4f,[StoreClock](APryorsGallery&)
    {
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BASEMENT store ms=%.2f gpu=%.2f"),(FPlatformTime::Seconds()-StoreClock->Key)*1000./
            FMath::Max<uint64>(1,GFrameCounter-StoreClock->Value),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
    });
    At(Time+5.5f,Shot(TEXT("store")));
    At(Time+5.8f,[](APryorsGallery& G) { G.Action(EKeys::I); });
    At(Time+7.f,Shot(TEXT("store-hand")));
    At(Time+7.3f,[](APryorsGallery& G) { G.Action(EKeys::Escape); });
    for (int32 I=1;I<PryorsStoreCase::TabCount;++I)
    {
        At(Time+7.4f+I*.9f,[](APryorsGallery& G) { G.Action(EKeys::E); });
        At(Time+8.f+I*.9f,Shot(FString::Printf(TEXT("store-%d"),I)));
    }
    At(Time+12.2f,[](APryorsGallery& G) { G.Action(EKeys::Escape); });
    Time+=15.f;
    Time+=1.2f;
    const auto MapClock=MakeShared<TPair<double,uint64>>();
    At(Time+2.8f,[MapClock](APryorsGallery&) { *MapClock={FPlatformTime::Seconds(),GFrameCounter}; });
    At(Time+5.2f,[MapClock](APryorsGallery&)
    {
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BASEMENT map ms=%.2f gpu=%.2f"),(FPlatformTime::Seconds()-MapClock->Key)*1000./
            FMath::Max<uint64>(1,GFrameCounter-MapClock->Value),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
    });
    At(Time,[](APryorsGallery& G) { G.MenuRow=PryorsMenu::Map; G.Action(EKeys::Enter); });
    At(Time+2.6f,Shot(TEXT("map")));
    for (int32 I=1;I<PryorsWorldMap::PlaceCount;++I)
    {
        At(Time+5.4f+(I-1)*.8f,[](APryorsGallery& G) { G.Action(EKeys::Tab); });
        At(Time+6.f+(I-1)*.8f,Shot(FString::Printf(TEXT("map-%d"),I)));
    }
    At(Time+8.f,[](APryorsGallery& G) { G.Action(EKeys::Escape); });
    Time+=10.4f;
    // The phone: over the desk, the message, the offer, taken, and back. Automatic runs never write the player's trust.
    const auto Press=[&](float Later,FKey Key) { At(Time+Later,[Key](APryorsGallery& G) { G.Action(Key); }); };
    At(Time,[](APryorsGallery& G) { G.MenuRow=PryorsMenu::Phone; G.Action(EKeys::Enter); });
    const auto PhoneClock=MakeShared<TPair<double,uint64>>();
    At(Time+2.4f,[PhoneClock](APryorsGallery&) { *PhoneClock={FPlatformTime::Seconds(),GFrameCounter}; });
    At(Time+4.4f,[PhoneClock](APryorsGallery&)
    {
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BASEMENT phone ms=%.2f gpu=%.2f"),(FPlatformTime::Seconds()-PhoneClock->Key)*1000./
            FMath::Max<uint64>(1,GFrameCounter-PhoneClock->Value),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
    });
    At(Time+4.5f,Shot(TEXT("phone")));
    Press(4.8f,EKeys::Enter);
    At(Time+5.5f,Shot(TEXT("phone-lift")));
    At(Time+7.4f,Shot(TEXT("phone-talk")));
    Press(8.6f,EKeys::SpaceBar);
    At(Time+9.4f,Shot(TEXT("phone-offer")));
    Press(9.7f,EKeys::Enter);
    At(Time+10.4f,Shot(TEXT("phone-taken")));
    Press(10.7f,EKeys::Escape);
    Press(12.6f,EKeys::Escape);
    Time+=14.6f;
    // The police file: open, half way through a turn, the last sheet, the cover falling, and back.
    At(Time,[](APryorsGallery& G) { G.MenuRow=PryorsMenu::File; G.Action(EKeys::Enter); });
    const auto FileClock=MakeShared<TPair<double,uint64>>();
    At(Time+3.4f,Shot(TEXT("file")));
    At(Time+3.6f,[FileClock](APryorsGallery&) { *FileClock={FPlatformTime::Seconds(),GFrameCounter}; });
    At(Time+5.6f,[FileClock](APryorsGallery&)
    {
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BASEMENT file ms=%.2f gpu=%.2f"),(FPlatformTime::Seconds()-FileClock->Key)*1000./
            FMath::Max<uint64>(1,GFrameCounter-FileClock->Value),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
    });
    Press(5.8f,EKeys::E);
    At(Time+6.15f,Shot(TEXT("file-turn")));
    Press(7.2f,EKeys::E);
    At(Time+8.4f,Shot(TEXT("file-last")));
    Press(8.6f,EKeys::Escape);
    At(Time+8.95f,Shot(TEXT("file-shut")));
    Time+=12.f;
    // The shelf: as it is, with everything on it, one in the hand, and the choice before the fire.
    At(Time,[](APryorsGallery& G) { G.MenuRow=PryorsMenu::Shelf; G.Action(EKeys::Enter); });
    At(Time+3.f,Shot(TEXT("shelf-bare")));
    At(Time+3.2f,[](APryorsGallery& G)
    {
        PryorsRecord::Change([](PryorsRecord::FFile& File)
        {
            File.Number=3;
            for (int32 I=0;I<PryorsRecord::TrophyCount;++I) File.Shelf[I]={1201+I,I==PryorsRecord::Lighthouse ? 1 : 0};
            return true;
        });
        PryorsShelf::Open(G.Shelf);
        G.Shelf.Fresh=0;
        G.Shelf.Pad.Reset();
        PryorsShelf::Open(G.Shelf,true);
    });
    At(Time+4.6f,Shot(TEXT("shelf-keep")));
    Press(4.8f,EKeys::Escape);
    Press(5.f,EKeys::E);
    At(Time+6.4f,Shot(TEXT("shelf-hand")));
    Press(6.6f,EKeys::E);
    At(Time+7.8f,Shot(TEXT("shelf")));
    Press(8.f,EKeys::Escape);
    Time+=10.4f;
    Page(TEXT("wardrobe"),PryorsMenu::Outfit);
    At(Time+1.f,Shot(TEXT("back")));
    At(Time+2.f,[](APryorsGallery&) { FPlatformMisc::RequestExit(false); });
}

// -PryorsSettingsProbe=<path>: opens Settings from the menu row, binds a side button and
// the wheel, rejects a gamepad key, swaps two actions, captures both states and restores the defaults. The probe never
// writes the player's key map (automated switches use the default map).
void APryorsGallery::SettingsProbe(const FString& Path)
{
    struct FStep { float At; TFunction<void(APryorsGallery&)> Run; };
    const TArray<FStep> Steps={
        {1.5f,[](APryorsGallery& G){
            G.MenuRow=0;
            for (int32 I=0;I<PryorsMenu::Count && G.MenuRow!=PryorsMenu::Settings;++I) G.Action(EKeys::Down);
            G.Action(EKeys::Enter);
            G.SettingsWall.View.At=.99f;
        }},
        {2.2f,[Path](APryorsGallery& G){
            G.Action(EKeys::Down);
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".geral.png"),true,false);
        }},
        {2.45f,[Path](APryorsGallery& G){
            using namespace PryorsSettingsPanel;
            G.SettingsTouch(SectionArea(EPage::Graphics).GetCenter(),true);
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".graficos.png"),true,false);
        }},
        {2.7f,[Path](APryorsGallery& G){
            G.Action(EKeys::Tab);
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".controls.png"),true,false);
        }},
        {2.85f,[Path](APryorsGallery& G){
            G.Action(EKeys::Tab);
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".audio.png"),true,false);
        }},
        {2.92f,[](APryorsGallery& G){
            // Drags Volume geral through the real widget handlers: press at 80 %, move to 35 %, far past the end, then 60 %.
            using namespace PryorsSettingsPanel;
            const TSharedRef<SWidget> Widget=G.Panel->TakeWidget();
            const FGeometry Geo=Widget->GetCachedGeometry();
            const FVector2D Size(Geo.GetLocalSize());
            const double Scale=FMath::Min(Size.X/1280.,Size.Y/720.);
            const TSet<FKey> Held={EKeys::LeftMouseButton};
            const auto Event=[&](float Fraction,float Y)
            {
                FVector2D Place=PryorsSettingsPlane::ToMatch(FVector2D(PryorsSettingsPlane::TrackLeft+PryorsSettingsPlane::TrackWide*Fraction,Y));
                if (!G.FlatSettings()) G.Basement->FromPanel(FVector2D(PryorsSettingsPlane::TrackLeft+PryorsSettingsPlane::TrackWide*Fraction,Y),Place);
                const FVector2D Local=(Place-FVector2D(640,360))*Scale+Size*.5;
                const FVector2D At(Geo.LocalToAbsolute(Local));
                return FPointerEvent(0,At,At,Held,EKeys::LeftMouseButton,0,FModifierKeysState());
            };
            const float Y=G.SettingsPanel.RowY(0);
            FString Values;
            Widget->OnMouseButtonDown(Geo,Event(.8f,Y));
            Values+=FString::FromInt(G.Prefs.Volume);
            for (const FVector2f Move : {FVector2f(.35f,Y),FVector2f(1.6f,Y+200),FVector2f(-1.f,Y),FVector2f(.6f,Y+90)})
            {
                Widget->OnMouseMove(Geo,Event(Move.X,Move.Y));
                Values+=FString::Printf(TEXT(",%d"),G.Prefs.Volume);
            }
            Widget->OnMouseButtonUp(Geo,Event(.6f,Y+90));
            Widget->OnMouseMove(Geo,Event(.1f,Y));
            UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU_SLIDER %s values=%s after=%d row=%d"),
                Values==TEXT("80,35,100,0,60") && G.Prefs.Volume==60 && !G.SettingsPanel.Dragging() ? TEXT("PASS") : TEXT("FAIL"),
                *Values,G.Prefs.Volume,G.SettingsPanel.Row);
        }},
        {3.0f,[Path](APryorsGallery& G){
            G.Action(EKeys::Tab);
            // Mouse buttons and the wheel go through the same widget handlers as the player's input.
            const TSharedRef<SWidget> Widget=G.Panel->TakeWidget();
            const FGeometry Geo=Widget->GetCachedGeometry();
            const auto Pointer=[](const FKey& Button,float Wheel)
            {
                return FPointerEvent(0,FVector2D::ZeroVector,FVector2D::ZeroVector,TSet<FKey>(),Button,Wheel,FModifierKeysState());
            };
            const auto Edit=[&](EPryorsAction Action) { G.SettingsPanel.Keys.Row=int32(Action); G.Action(EKeys::Enter); };
            Edit(EPryorsAction::Slow);
            Widget->OnMouseButtonDown(Geo,Pointer(EKeys::ThumbMouseButton2,0));
            if (G.SettingsPanel.Keys.bConfirm) G.Action(EKeys::Enter);
            Edit(EPryorsAction::Reload);
            Widget->OnMouseWheel(Geo,Pointer(EKeys::Invalid,-1));
            if (G.SettingsPanel.Keys.bConfirm) G.Action(EKeys::Enter);
            Edit(EPryorsAction::Map);
            G.Action(EKeys::One);
            if (G.SettingsPanel.Keys.bConfirm) G.Action(EKeys::Enter);
            Edit(EPryorsAction::Menu);
            G.Action(EKeys::F10);
            if (G.SettingsPanel.Keys.bConfirm) G.Action(EKeys::Enter);
            const bool bPass=PryorsKeys::Get(EPryorsAction::Slow)==EKeys::ThumbMouseButton2 &&
                PryorsKeys::Get(EPryorsAction::Crouch)==EKeys::LeftControl &&
                PryorsKeys::Get(EPryorsAction::Reload)==EKeys::MouseScrollDown && PryorsKeys::Get(EPryorsAction::NextItem)==EKeys::R &&
                PryorsKeys::Get(EPryorsAction::Map)==EKeys::One && PryorsKeys::Get(EPryorsAction::Slot1)==EKeys::M &&
                PryorsKeys::Get(EPryorsAction::Menu)==EKeys::F10;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU_KEYS any=%s"),bPass ? TEXT("PASS") : TEXT("FAIL"));
            Edit(EPryorsAction::Forward);
            G.Action(EKeys::Gamepad_FaceButton_Bottom);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU_KEYS reserved=%d capture=%d"),int32(G.SettingsPanel.Keys.bWarning),int32(G.SettingsPanel.Keys.bCapture));
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".reservada.png"),true,false);
        }},
        {3.8f,[Path](APryorsGallery& G){
            G.Action(EKeys::S);
            if (G.SettingsPanel.Keys.bConfirm) G.Action(EKeys::Enter);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU_KEYS forward=%s backward=%s capture=%d"),
                *PryorsKeys::Get(EPryorsAction::Forward).ToString(),*PryorsKeys::Get(EPryorsAction::Backward).ToString(),int32(G.SettingsPanel.Keys.bCapture));
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".swap.png"),true,false);
        }},
        {4.6f,[](APryorsGallery& G){
            G.SettingsPanel.Keys.ResetAll();
            const bool bPass=PryorsKeys::IsDefault();
            G.Action(EKeys::Escape);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU_KEYS reset=%d settings=%d row=%d"),int32(bPass),int32(G.bSettings),G.MenuRow);
        }},
        {5.0f,[](APryorsGallery& G){
            G.Action(EKeys::Enter);
            G.SettingsWall.View.At=.99f;
            const bool bRemembered=G.SettingsPanel.Page==PryorsSettingsPanel::EPage::Keys;
            G.SettingsTouch(FVector2D(40,20),true);
            const bool bTitleIgnored=G.bSettings;
            G.SettingsPoint(FVector2D(PryorsMenu::Edge+8,676),true);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU_BACK titleIgnored=%d closed=%d row=%d remembered=%d"),
                int32(bTitleIgnored),int32(!G.bSettings),G.MenuRow,int32(bRemembered));
        }},
        {5.4f,[Path](APryorsGallery& G){
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".menu.png"),true,false);
        }},
        {6.4f,[](APryorsGallery& G){ UKismetSystemLibrary::QuitGame(&G,&G,EQuitPreference::Quit,false); }},
    };
    for (const FStep& Step : Steps)
    {
        FTimerHandle Handle;
        GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,[this,Run=Step.Run](){ Run(*this); }),Step.At,false);
    }
}

// -PryorsDisplayProbe=<path>: changes the resolution and the window mode with the real rows of
// Video and logs the window after each step. Needs a visible window and its own -UserDir.
// Rows are set directly because the pointer may hover another one after the window changes.
void APryorsGallery::DisplayProbe(const FString& Path)
{
    const auto Report=[](const TCHAR* Step)
    {
        const auto* View=GEngine->GameViewport->Viewport;
        const FIntPoint Size=View ? View->GetSizeXY() : FIntPoint::ZeroValue,Choice=PryorsDisplay::Resolution();
        const auto* Scale=IConsoleManager::Get().FindConsoleVariable(TEXT("r.SecondaryScreenPercentage.GameViewport"));
        UE_LOG(LogTemp,Display,TEXT("PRYORS_DISPLAY_PROBE %s borderless=%d viewport=%dx%d choice=%dx%d scale=%.2f"),Step,
            int32(PryorsDisplay::Borderless()),Size.X,Size.Y,Choice.X,Choice.Y,Scale ? Scale->GetFloat() : -1.f);
    };
    struct FStep { float At; TFunction<void(APryorsGallery&)> Run; };
    const TArray<FStep> Steps={
        {2.f,[Report](APryorsGallery& G){
            Report(TEXT("start"));
            G.ProbeSettings();
            G.SettingsPanel.Select(PryorsSettingsPanel::EPage::Graphics);
        }},
        {2.5f,[Path](APryorsGallery&){ FScreenshotRequest::RequestScreenshot(Path+TEXT(".native.png"),true,false); }},
        {3.f,[](APryorsGallery& G){ G.SettingsPanel.Row=0; G.Action(EKeys::Left); }},
        {4.f,[Report,Path](APryorsGallery&){
            Report(TEXT("lower"));
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".lower.png"),true,false);
        }},
        {4.5f,[](APryorsGallery& G){ G.SettingsPanel.Row=1; G.Action(EKeys::Enter); }},
        {6.f,[Report,Path](APryorsGallery&){
            Report(TEXT("window"));
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".window.png"),true,false);
        }},
        {6.5f,[](APryorsGallery& G){ G.SettingsPanel.Row=0; G.Action(EKeys::Left); }},
        {7.5f,[Report](APryorsGallery&){ Report(TEXT("window-lower")); }},
        {8.f,[](APryorsGallery& G){ G.SettingsPanel.Row=1; G.Action(EKeys::Enter); }},
        {9.5f,[Report](APryorsGallery&){ Report(TEXT("borderless")); }},
        {10.f,[](APryorsGallery& G){
            G.SettingsPanel.Row=2;
            G.SettingsAction(EKeys::Enter);
            G.SettingsPanel.Row=3;
            G.SettingsAction(EKeys::Right);
            G.SettingsPanel.Row=4;
            G.SettingsAction(EKeys::Left);
            G.SettingsAction(EKeys::PageDown);
            G.SettingsAction(EKeys::Left);
        }},
        {11.f,[Path](APryorsGallery& G){
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".quality.png"),true,false);
        }},
        {11.5f,[](APryorsGallery& G){
            G.SettingsTouch(G.SettingsPanel.GroupArea(1).GetCenter(),true);
            G.SettingsAction(EKeys::Left);
            G.SettingsPanel.Row=5;
            G.SettingsAction(EKeys::Right);
        }},
        {12.f,[Path](APryorsGallery&){
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".image.png"),true,false);
        }},
        {12.5f,[](APryorsGallery& G){
            G.SettingsAction(EKeys::PageDown);
            G.SettingsAction(EKeys::Right);
            for (const TCHAR* Name : {TEXT("r.VSync"),TEXT("t.MaxFPS"),TEXT("r.ScreenPercentage"),
                TEXT("sg.TextureQuality"),TEXT("r.AntiAliasingMethod"),TEXT("r.MotionBlur.Amount")})
                if (auto* Var=IConsoleManager::Get().FindConsoleVariable(Name))
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_VIDEO_PROBE %s=%g"),Name,Var->GetFloat());
        }},
        {13.f,[Path](APryorsGallery&){
            FScreenshotRequest::RequestScreenshot(Path+TEXT(".hud.png"),true,false);
        }},
        {14.f,[](APryorsGallery& G){ UKismetSystemLibrary::QuitGame(&G,&G,EQuitPreference::Quit,false); }},
    };
    for (const FStep& Step : Steps)
    {
        FTimerHandle Handle;
        GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,[this,Run=Step.Run](){ Run(*this); }),Step.At,false);
    }
}
#endif
