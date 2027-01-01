#include "PryorsGallery.h"
#include "PryorsOnline.h"
#include "PryorsGuild.h"
#include "PryorsTrust.h"
#include "PryorsFitting.h"
#include "PryorsCar.h"
#include "UnrealClient.h"
#include "TimerManager.h"
#include "PryorsMenu.h"
#include "PryorsPremiumStore.h"
#include "../../../Commerce/PryorsSCOutfits.h"
#include "PryorsIntro.h"
#include "PryorsMenuMusic.h"
#include "PryorsCave.h"
#include "PlacesPhone.h"
#include "PryorsMenuScene.h"
#include "PryorsWardrobeSet.h"
#include "PryorsBooking.h"
#include "PryorsConnection.h"
#include "Engine/GameInstance.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "PryorsSfx.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

APryorsGalleryMode::APryorsGalleryMode()
{
    PlayerControllerClass=APryorsGallery::StaticClass();
    DefaultPawnClass=nullptr;
    HUDClass=nullptr;
}

void APryorsGallery::BeginPlay()
{
    Super::BeginPlay();
    // Disconnected headless clients also travel here. Skip the gallery's
    // render resources in a cooked game running with NullRHI.
    if (!IsLocalController() || !FApp::CanEverRender()) return;
    bAutoManageActiveCameraTarget=false;
    Lens=GetWorld()->SpawnActor<ACameraActor>();
    Lens->GetCameraComponent()->bConstrainAspectRatio=false;
    SetViewTarget(Lens);
    Catalog();
    PryorsMenuPen::Warm();
    PryorsSfx::WarmMenu(GetWorld());
    NameArt=LoadObject<UTexture2D>(nullptr, TEXT("/Game/Pryors/Art/Menu/Ink/T_InkLogo.T_InkLogo"), nullptr, LOAD_NoWarn);
    Panel=CreateWidget<UPryorsGalleryUI>(this,UPryorsGalleryUI::StaticClass());
    Panel->SetIsFocusable(true);
    Panel->AddToViewport();
    SwitchView(EGalleryView::Menu);
    auto* Link=GetGameInstance()->GetSubsystem<UPryorsConnection>();
    Address=Link->LastAddress;
    BaseProfile=Link->LastProfile;
    const int32 City=Link->City;
    Link->City=INDEX_NONE;
    if (City!=INDEX_NONE && !Link->Notice.IsEmpty())
    {
        OpenMap(true);
        PryorsWorldMap::Fail(WorldMap,City,Link->Notice==PryorsConnection::Full ? TEXT("The city is full") :
            Link->Notice==PryorsConnection::Version ? TEXT("Update the game to enter") :
            Link->Notice==PryorsConnection::HostLost ? PryorsConnection::HostLost : TEXT("The city is not answering"));
        Link->Notice.Reset();
    }
    else if (GetWorld()->URL.HasOption(TEXT("WorldMap"))) OpenMap(true);
    else if (GetWorld()->URL.HasOption(TEXT("Alpha")) || (Link->bAlpha && !Link->Notice.IsEmpty())) { MenuRow=PryorsMenu::Map; Link->bAlpha=false; }
    else if (GetWorld()->URL.HasOption(TEXT("Base")) || !Link->Notice.IsEmpty())
    {
        FString Probe;
        int32 GarageProbe=0;
        if (!Link->Notice.IsEmpty() || FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),Probe) ||
            FParse::Value(FCommandLine::Get(),TEXT("PryorsGarageTest="),GarageProbe)) EnterBase();
        else MapResult(PryorsWorldMap::EResult::EnterHome);
    }
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("BayMenuTest")))
    {
        FTimerHandle PlayBay;
        GetWorldTimerManager().SetTimer(PlayBay,FTimerDelegate::CreateWeakLambda(this,[this](){
            MenuRow=PryorsMenu::Map;
            UE_LOG(LogTemp,Display,TEXT("BAY_MENU row=%d"),MenuRow);
            Action(EKeys::Enter);
            if (bMap)
            {
                Action(EKeys::Two);
                // The first one skips the camera move.
                Action(EKeys::Enter);
                Action(EKeys::Enter);
            }
        }),4.f,false);
    }
    int32 GarageTest=0;
    if (bBase && FParse::Value(FCommandLine::Get(),TEXT("PryorsGarageTest="),GarageTest))
    {
        FTimerHandle GarageTimer;
        GetWorldTimerManager().SetTimer(GarageTimer,FTimerDelegate::CreateWeakLambda(this,[this,GarageTest]()
        {
            const FKey Down=EKeys::Down, Enter=EKeys::Enter;
            const auto Check=[this](int32 Variant)
            {
                return GarageCar.IsValid() && GarageCarIndex==Variant && GarageCar->FleetIndex()==Variant &&
                    FString(GarageCar->FleetName())==APryorsCar::FleetName(Variant);
            };
            constexpr int32 First=APryorsCar::FirstGarageCar, Start=APryorsCar::DefaultCar;
            bool OK=Check(Start) && !GarageCar->SelectFleetCar(0) && Check(Start) && !*APryorsCar::FleetName(0);
            BaseRow=8;
            Action(Enter);
            OK=OK && bGarageMenu;
            Action(Down);
            Action(EKeys::Escape);
            OK=OK && Check(Start) && !bGarageMenu;
            Action(Enter);
            for (int32 Step=Start;Step>First;--Step) Action(EKeys::Up);
            Action(Enter);
            OK=OK && Check(First) && !bGarageMenu;
            for (int32 Variant:APryorsCar::GarageCars)
            {
                if (!APryorsCar::IsCivilianCar(Variant)) continue;
                if (!OK || Variant==First) continue;
                Action(Enter);
                Action(Down);
                Action(Enter);
                OK=!bGarageMenu && Check(Variant);
            }
            if (GarageTest!=GarageCarIndex)
            {
                Action(Enter);
                for (int32 Step=GarageCarIndex;Step>GarageTest;--Step) if (APryorsCar::IsCivilianCar(Step)) Action(EKeys::Up);
                Action(Enter);
                OK=OK && Check(GarageTest);
            }
            UE_LOG(LogTemp,Display,TEXT("PRYORS_GARAGE_TEST menu=%d selected=%d"),int32(OK),GarageTest);
            if (!OK) { FPlatformMisc::RequestExit(false); return; }
            FString Shot;
            if (FParse::Value(FCommandLine::Get(),TEXT("PryorsGarageShot="),Shot))
            {
                BaseRow=8;
                Action(Enter);
                FTimerHandle Photo, Leave;
                GetWorldTimerManager().SetTimer(Photo,FTimerDelegate::CreateLambda([Shot]{ FScreenshotRequest::RequestScreenshot(Shot,true,false); }),4.f,false);
                GetWorldTimerManager().SetTimer(Leave,FTimerDelegate::CreateLambda([]{ FPlatformMisc::RequestExit(false); }),6.f,false);
                return;
            }
            BaseRow=3;
            Action(Enter);
        }),1.2f,false);
    }
#endif
    if (bBase && Status.IsEmpty() && !Link->LastSale.IsEmpty())
        Status=MoveTemp(Link->LastSale);
#if !UE_BUILD_SHIPPING
    FString BayProbe;
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBlockTest")) &&
        FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),BayProbe) && !BayProbe.IsEmpty())
    {
        if (Link->LastProbeCommand.IsEmpty())
        {
            FTimerHandle SelectBlock;
            Link->LastProbeCommand=TEXT("starting");
            GetWorldTimerManager().SetTimer(SelectBlock,FTimerDelegate::CreateWeakLambda(this,[this,BayProbe](){
                MenuRow=0;
                Action(EKeys::Enter);
                Action(EKeys::Four);
                // The camera goes to the bench first.
                FTimerHandle Picture,EnterBlock;
                GetWorldTimerManager().SetTimer(Picture,FTimerDelegate::CreateWeakLambda(this,[BayProbe](){
                    FScreenshotRequest::RequestScreenshot(BayProbe+TEXT(".menu.png"),true,false);
                }),2.6f,false);
                GetWorldTimerManager().SetTimer(EnterBlock,FTimerDelegate::CreateWeakLambda(this,[this](){
                    // On a busy machine the camera is still moving: the first one skips the move.
                    if (!WorldMap.There()) Action(EKeys::Enter);
                    Action(EKeys::Enter);
                }),3.f,false);
            }),1.2f,false);
        }
        else UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK menu_return=1"));
    }
    if (bBase && FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),BayProbe) && !BayProbe.IsEmpty())
    {
        FTimerHandle Capture;
        int32 ProbePort=0;
        if (Link->LastProbeCommand.IsEmpty() && FParse::Value(FCommandLine::Get(),TEXT("PryorsBayFirst="),ProbePort)
            && ProbePort>0 && ProbePort<65536)
        {
            Link->LastProbeCommand=TEXT("starting");
            GetWorldTimerManager().SetTimer(Capture,FTimerDelegate::CreateWeakLambda(this,[this,ProbePort](){
                Address=FString::Printf(TEXT("127.0.0.1:%d"),ProbePort);
                int32 FleetTestCar=0;
                if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBayGarage="),FleetTestCar))
                    ChooseGarageCar(FleetTestCar);
                FParse::Value(FCommandLine::Get(),TEXT("PryorsBayCoat="),GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCoat);
                Action(EKeys::Enter);
                Action(EKeys::Down);
                Action(EKeys::Down);
                Action(EKeys::Enter);
            }),1.2f,false);
        }
        else GetWorldTimerManager().SetTimer(Capture,FTimerDelegate::CreateWeakLambda(this,[BayProbe](){
            FScreenshotRequest::RequestScreenshot(BayProbe+TEXT(".home.png"),true,false);
        }),1.2f,false);
    }
#endif
#if !UE_BUILD_SHIPPING
    FString SettingsShots;
    if (FParse::Value(FCommandLine::Get(),TEXT("PryorsSettingsProbe="),SettingsShots) && !SettingsShots.IsEmpty())
        SettingsProbe(SettingsShots);
    if (FParse::Value(FCommandLine::Get(),TEXT("PryorsMenuProbe="),SettingsShots) && !SettingsShots.IsEmpty())
        MenuProbe(SettingsShots);
    if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBasementProbe="),SettingsShots) && !SettingsShots.IsEmpty())
        BasementProbe(SettingsShots);
    if (FParse::Value(FCommandLine::Get(),TEXT("PryorsDisplayProbe="),SettingsShots) && !SettingsShots.IsEmpty())
        DisplayProbe(SettingsShots);
    if (FParse::Value(FCommandLine::Get(),TEXT("PryorsCrosshairProbe="),SettingsShots) && !SettingsShots.IsEmpty())
        CrosshairProbe(SettingsShots);
    // The garage with the Lambo in one of the colours, reached with the same keys as the player.
    int32 GarageCoat=0;
    if (FParse::Value(FCommandLine::Get(),TEXT("GarageCoatProbe="),GarageCoat))
    {
        FTimerHandle Enter,Shot;
        GetWorldTimerManager().SetTimer(Enter,FTimerDelegate::CreateWeakLambda(this,[this,GarageCoat]()
        {
            EnterBase();
            ChooseGarageCar(APryorsCar::LamboVariant);
            BaseRow=8;
            BaseAction(EKeys::Enter);
            for (int32 I=0;I<GarageCoat;++I) BaseAction(EKeys::Right);
            UE_LOG(LogTemp,Display,TEXT("GARAGE_COAT %d on the car %d"),GarageCoat,GarageCar.IsValid() ? GarageCar->CoatIndex() : -1);
        }),3.f,false);
        GetWorldTimerManager().SetTimer(Shot,FTimerDelegate::CreateWeakLambda(this,[]()
        {
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("output/lt-garage/garage.png"),true,false);
        }),20.f,false);
    }
#endif
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsWardrobe")))
    {
        MenuRow=PryorsMenu::Outfit;
        Action(EKeys::Enter);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_WARDROBE ready=%d"),int32(View==EGalleryView::Inspect && bFitting));
    }
#if !UE_BUILD_SHIPPING
    if (View==EGalleryView::Inspect)
    {
        FString Capture;
        if (FParse::Value(FCommandLine::Get(),TEXT("PryorsInspectCapture="),Capture) && !Capture.IsEmpty())
        {
            FTimerHandle Timer;
            GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(this,[Capture]()
            {
                FScreenshotRequest::RequestScreenshot(Capture,true,false);
            }),8.f,false);
        }
    }
#endif
    auto& Looks=PryorsSC::Outfits();
    Looks.Restore(Looks.CurrentProfession());
#if !UE_BUILD_SHIPPING
    extern void RunPryorsSCProbe(APlayerController&);
    RunPryorsSCProbe(*this);
#endif
    if (GetWorld()->URL.HasOption(TEXT("SCBack")))
    {
        MenuRow=PryorsMenu::Premium;
        const int32 Id=FCString::Atoi(GetWorld()->URL.GetOption(TEXT("SCBack="),TEXT("0")));
        OpenStore(FMath::Clamp(Id,0,5),true);
    }
    UpdateCamera(0);
}

void APryorsGallery::SetMenuIdleLimit(bool Enable)
{
    if (Enable==bMenuIdleLimit) return;
    static IConsoleVariable* const Limit=IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
    static const FName Tag(TEXT("Pryors.IdleMenu"));
    if (!Limit) return;
    if (Enable)
    {
        // Keep explicit player, project, console and benchmark limits intact.
        if (Limit->GetFloat()!=0.f || (Limit->GetFlags() & ECVF_SetByMask)>ECVF_SetByGameSetting) return;
        Limit->Set(60.f,ECVF_SetByPluginLowPriority,Tag);
    }
    else Limit->Unset(ECVF_SetByPluginLowPriority,Tag);
    bMenuIdleLimit=Enable;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_MENU idle=%d limit=%.1f"),int32(Enable),Limit->GetFloat());
}

void APryorsGallery::EndPlay(const EEndPlayReason::Type Reason)
{
    ReleaseCollection();
    SetMenuIdleLimit(false);
    if (MenuAmbience) { MenuAmbience->Stop(); MenuAmbience=nullptr; }
    if (Music) Music->Stop();
    PryorsSfx::SetBasement(false);
    if (UGameViewportClient* Screen=GetWorld()->GetGameViewport()) Screen->bDisableWorldRendering=false;
    Super::EndPlay(Reason);
}

void APryorsGallery::SwitchView(EGalleryView Next)
{
    SetMenuIdleLimit(false);
    View=Next;
    if (View==EGalleryView::Menu)
    {
        MenuOpenedAt=FSlateApplication::Get().GetCurrentTime();
        NewMenu();
        const bool bAutoSkip=bMenuBootDone || GetWorld()->URL.HasOption(TEXT("WorldMap")) || GetWorld()->URL.HasOption(TEXT("SCBack")) || bBase ||
            FParse::Param(FCommandLine::Get(),TEXT("PryorsBlockTest")) ||
            FParse::Param(FCommandLine::Get(),TEXT("GalleryTest")) ||
            FParse::Param(FCommandLine::Get(),TEXT("BayMenuTest")) ||
            FParse::Param(FCommandLine::Get(),TEXT("TideProbe")) ||
            FParse::Param(FCommandLine::Get(),TEXT("PryorsWardrobe")) ||
            FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsSettingsProbe=")) ||
            FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsMenuProbe=")) ||
            FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsBasementProbe=")) ||
            FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsCrosshairProbe="));
        bMenuBootDone=bAutoSkip;
        // A new profile chooses a name before the painted wall.
        if (!bMenuBootDone && !Intro && !Booking && FPryorsBooking::Wanted()) Booking=MakeShared<FPryorsBooking>();
        if (!Booking) StartOpening();
        if (!bBase)
        {
            // Another scene on every entry, with the look the player has now.
            if (!Basement) Basement=GetWorld()->SpawnActor<APryorsMenuScene>();
            if (!bMap) WorldMap=PryorsWorldMap::FMap();
            Phone=PryorsPhone::FPhone();
            Dossier=PryorsPoliceFile::FDossier();
            Shelf=PryorsShelf::FShelf();
            Cabinet=PryorsGuildCabinet::FCabinet();
            if (!Store.bOpen) Store=PryorsStoreCase::FCase();
            SettingsWall=PryorsSettingsWall::FWall();
            GuildPage=PryorsGuildPage::FPage();
            PryorsTrust::Reload();
            // The opening shows the character loading and brings the player in. Without it that happens here.
            if (Intro && !bMenuBootDone) Intro->Await(Basement,false);
            else Basement->Enter();
        }
    }
    if (View==EGalleryView::Menu && Booking && FPryorsBooking::NeedsLook())
    {
        if (PryorsStreet::Available()) OpenWardrobe();
        if (!StreetRig || !StreetRig->GetSkeletalMeshAsset() || !WardrobeSet)
        {
            ClearStage();
            View=EGalleryView::Menu;
            Booking->bFallback=true;
        }
    }
    UpdateBasement();
    SetCursorMode(View==EGalleryView::Menu || bFitting);
}

// On screen behind the menu, Settings, Guild and the map, which lies on its bench. The other places have their own light.
void APryorsGallery::UpdateBasement()
{
    if (!Basement) return;
    const bool bOpened=!IsMenuLoading() || (Intro && Intro->Reveal()>=Intro->SceneAt());
    Basement->Map=WorldMap;
    Basement->Phone=Phone.View;
    Basement->Paper(Phone.Paper());
    Basement->Guild=Cabinet.View;
    Basement->GuildPaper(Cabinet.Paper());
    Basement->Store=Store.View;
    Basement->StorePaper(Store.Paper());
    Basement->Settings=SettingsWall.View;
    Basement->SettingsPaper(SettingsWall.Paper());
    Basement->Dossier=Dossier.View;
    Basement->FilePapers(Dossier);
    Basement->Shelf=Shelf.View;
    Basement->ShelfPapers(Shelf.Paper(),Shelf.Fresh);
    // A late basement load would take the camera and switch off the workbench lights.
    if (!bCollection || Basement->Shown())
        Basement->Show(View==EGalleryView::Menu && !bBase && !Booking && bOpened);
    if (Cave) Cave->Present(bOnFoot && Basement->Shown());
    if (Intro && Basement->Shown()) Intro->Behind(Basement->View());
}

void APryorsGallery::StartOpening()
{
    if (View!=EGalleryView::Menu) return;
    if (!bMenuBootDone && !Intro)
    {
        Intro=GetWorld()->SpawnActor<APryorsIntro>(FVector(-40000,0,12000),FRotator::ZeroRotator);
        Intro->Frame(Lens->GetCameraComponent(),FVector2D(1280,720));
        Intro->Beat=[this]{ return Music ? Music->ToSixteenth() : -1.f; };
        // The basement can already be loading while the player types.
        if (Basement) Intro->Await(Basement,true);
    }
    if (!MenuAmbience && PryorsSfx::CanPlay(GetWorld())) PryorsSfx::ApplyStoredMaster(GetWorld());
}

// Every page of the menu is the same basement, so its background never changes: it only steps back inside a page.
// My Base is outside and silent.
void APryorsGallery::MenuSound(float Dt)
{
    if (!PryorsSfx::CanPlay(GetWorld())) return;
    const EPlaceSound Place=(Booking || View!=EGalleryView::Menu) && !bFitting ? EPlaceSound::None : bBase ? EPlaceSound::Base : EPlaceSound::Basement;
    const bool bNear=!bFitting && !bSettings && !bMap && !Phone.bOpen && !Dossier.bOpen && !Shelf.bOpen && !GuildPage.bOpen && !Store.bOpen && !PryorsPremiumStore::IsOpen();
    PryorsSfx::SetBasement(Place==EPlaceSound::Basement);
    if (!Music) Music=MakeShared<FPryorsMenuMusic>();
    if (Booking || Place!=EPlaceSound::Basement) Music->Stop();
    else if (Music->Playing()) { if (Music->Opening() && (!Intro || Intro->Seated())) Music->Arrive(); }
    else if (Intro && !Intro->Seated()) Music->Open(this);
    else Music->Theme(this);
    Music->Tick(this,Dt,bNear);
    if (Place!=PlaceSound)
    {
        PlaceSound=Place;
        if (MenuAmbience) MenuAmbience->FadeOut(.6f,0.f);
        MenuAmbience=nullptr;
        if (auto* Wave=Place==EPlaceSound::Basement ? PryorsSfx::Load(TEXT("Cave_Room")) : nullptr)
        {
            MenuAmbience=UGameplayStatics::CreateSound2D(this,Wave,1.68f);
            if (MenuAmbience) MenuAmbience->FadeIn(1.6f,bNear ? 1.f : .8f);
        }
    }
    else if (bNear!=bPlaceNear && MenuAmbience && Place==EPlaceSound::Basement) MenuAmbience->AdjustVolume(1.3f,bNear ? 1.f : .8f);
    bPlaceNear=bNear;
    if (Booking || Place!=EPlaceSound::Basement || (NextAbove-=Dt)>0) return;
    // These follow the Environment volume, whose default is a sixth of the Interface one.
    struct FAbove { const TCHAR* Name; float Gain; };
    static constexpr FAbove Building[]={{TEXT("Cave_Steps"),1.32f},{TEXT("Cave_Door"),1.14f},{TEXT("Cave_Street"),1.62f}};
    constexpr int32 Many=UE_ARRAY_COUNT(Building);
    LastAbove=LastAbove==INDEX_NONE ? FMath::RandHelper(Many) : (LastAbove+FMath::RandRange(1,Many-1))%Many;
    NextAbove=FMath::FRandRange(22.f,48.f);
    if (auto* Wave=PryorsSfx::Load(Building[LastAbove].Name)) UGameplayStatics::PlaySound2D(this,Wave,Building[LastAbove].Gain*FMath::FRandRange(.75f,1.f));
}

void APryorsGallery::OpenPhone()
{
    PryorsPhone::Open(Phone);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_PHONE open trust=%d taken=%d"),PryorsTrust::Ksum().Trust,PryorsTrust::Ksum().Taken);
}

void APryorsGallery::PhoneTick(float Dt)
{
    if (bBase || View!=EGalleryView::Menu || Booking || IsMenuLoading()) { PhoneVoice(nullptr); return; }
    const bool bNear=!bSettings && !bMap && !GuildPage.bOpen && !Store.bOpen && !PryorsPremiumStore::IsOpen() && !Away();
    Phone.ToBar=Music ? Music->ToBar() : -1.f;
    PryorsPhone::Tick(Phone,bNear,Dt);
    for (const auto& Cue : Phone.Cues)
    {
        if (LampLit(Cue.Name,Phone.View.Fly)) continue;
        FVector Contact;
        if (Basement && Basement->PhoneContact(Contact) && PlacesPhone::Phone(*Basement,Cue.Name,Contact,Cue.Gain)) continue;
        PryorsSfx::PlayMenu(this,Cue.Name,Cue.Gain);
    }
    Phone.Cues.Reset();
    PhoneVoice(Phone.Voice ? Phone.Voice->Sound : nullptr);
}

void APryorsGallery::PhoneVoice(const TCHAR* Sound)
{
    if (Sound) FPryorsMenuMusic::GiveWay();
    if (Sound==KsumSound && (!Sound || Phone.Calls==KsumCall)) return;
    KsumSound=Sound;
    KsumCall=Phone.Calls;
    if (KsumVoice) KsumVoice->FadeOut(.05f,0.f);
    KsumVoice=nullptr;
    if (!Sound || !PryorsSfx::CanPlay(GetWorld())) return;
    if (auto* Wave=PryorsSfx::Load(Sound)) KsumVoice=UGameplayStatics::SpawnSound2D(this,Wave);
}

void APryorsGallery::OpenNewspaper()
{
    const auto* Reader=GetGameInstance()->GetSubsystem<UPryorsGuild>();
    PryorsPoliceFile::OpenNewspaper(Dossier,Reader ? Reader->Alias : FString(),Reader ? Reader->Tag : FString());
}

void APryorsGallery::OpenFile()
{
    PryorsPoliceFile::Open(Dossier);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_FILE open proven=%d fame=%d"),Dossier.File.ProvenCount(),Dossier.File.Fame);
}

void APryorsGallery::FileTick(float Dt)
{
    if (bBase || View!=EGalleryView::Menu || Booking || IsMenuLoading()) return;
    PryorsPoliceFile::Tick(Dossier,Dt);
    for (const auto& Cue : Dossier.Cues) if (!LampLit(Cue.Name,Dossier.View.Fly)) PryorsSfx::PlayMenu(this,Cue.Name,Cue.Gain);
    Dossier.Cues.Reset();
    if (Dossier.bBurn) { Dossier.bBurn=false; OpenShelf(true); }
}

void APryorsGallery::OpenShelf(bool bKeep)
{
    PryorsShelf::Open(Shelf,bKeep);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_SHELF open has=%d new=%d burning=%d"),FMath::CountBits(Shelf.View.On),FMath::CountBits(Shelf.Fresh),int32(bKeep));
}

void APryorsGallery::ShelfTick(float Dt)
{
    if (bBase || View!=EGalleryView::Menu || Booking || IsMenuLoading()) return;
    PryorsShelf::Tick(Shelf,Dt);
    for (const auto& Cue : Shelf.Cues) if (!LampLit(Cue.Name,Shelf.View.Fly)) PryorsSfx::PlayMenu(this,Cue.Name,Cue.Gain);
    Shelf.Cues.Reset();
    if (Shelf.bMoved) PryorsSfx::Menu(this,PryorsSfx::EMenu::Move);
    Shelf.bMoved=false;
}

void APryorsGallery::SetCursorMode(bool bEnable)
{
    bShowMouseCursor=bEnable;
    if (!Panel) return;
    Panel->SetVisibility(bShowMouseCursor ? ESlateVisibility::Visible : ESlateVisibility::HitTestInvisible);
    if (bShowMouseCursor)
        SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Panel->TakeWidget()).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    else SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    FlushPressedKeys();
}

bool APryorsGallery::InputKey(const FInputKeyEventArgs& Args)
{
    if (PryorsPremiumStore::IsOpen()) return true;
    const bool Handled=Super::InputKey(Args);
    if (Args.Event==IE_Pressed || (Args.Event==IE_Released && Args.Key==FootKeyHeld)) FootKeyHeld=FKey();
    if (Panel && !bShowMouseCursor && Args.Event==IE_Pressed) Action(Args.Key);
    return Handled;
}

// The choice is heard before the level changes or the game closes.
void APryorsGallery::LeaveMenu(TFunction<void(APryorsGallery&)> Go)
{
    GetWorldTimerManager().SetTimer(Leaving,FTimerDelegate::CreateWeakLambda(this,[this,Go]{ Go(*this); }),.34f,false);
}

void APryorsGallery::Action(FKey K)
{
    if (bCollection) { CollectionKey(K); return; }
    if (PryorsPremiumStore::IsOpen()) return;
    if (GetWorldTimerManager().IsTimerActive(Leaving)) return;
    if (IsMenuLoading())
    {
        if (Intro) Intro->Skip();
        return;
    }
    if (bSettings && View==EGalleryView::Menu) { SettingsAction(K); return; }
    if (Store.bOpen && View==EGalleryView::Menu) { PryorsStoreCase::Key(Store,K,false); return; }
    if (bFitting)
    {
        if (!StreetKey(K) && K==EKeys::SpaceBar) Play();
        return;
    }
    if (View==EGalleryView::Menu)
    {
        if (GuildPage.bOpen) { GuildAction(K); return; }
        if (bBase)
        {
            const int32 Row=BaseRow,Car=GarageFocus;
            const bool bGarage=bGarageMenu;
            const auto& Coat=GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCoat;
            const int32 Shown=Coat;
            BaseAction(K);
            if (BaseRow!=Row || GarageFocus!=Car || Coat!=Shown) PryorsSfx::Menu(this,PryorsSfx::EMenu::Move);
            else if (bGarage!=bGarageMenu || !bBase) PryorsSfx::Menu(this,PryorsSfx::EMenu::Back);
            return;
        }
        if (bMap) { MapResult(PryorsWorldMap::Key(WorldMap,K)); return; }
        if (Phone.bOpen) { PryorsPhone::Key(Phone,K); return; }
        if (Dossier.bOpen) { PryorsPoliceFile::Key(Dossier,K); return; }
        if (Shelf.bOpen) { PryorsShelf::Key(Shelf,K); return; }
        if (bOnFoot || FootCut>=0) { FootAction(K); return; }
        // The camera is still coming back: only Enter counts, and turns it round.
        if (Away())
        {
            if (K==EKeys::Enter && SettingsWall.View.Fly>0) OpenSettings();
            else if (K==EKeys::Enter && Store.View.Fly>0) OpenStore(INDEX_NONE,false,Store.Tab);
            else if (K==EKeys::Enter && Cabinet.View.Fly>0) OpenGuild();
            else if (K==EKeys::Enter && Phone.View.Fly>0) OpenPhone();
            else if (K==EKeys::Enter && Dossier.View.Fly>0) { if (Dossier.View.bNewspaper) OpenNewspaper(); else OpenFile(); }
            else if (K==EKeys::Enter && Shelf.View.Fly>0) OpenShelf();
            else if (K==EKeys::Enter) OpenMap();
            return;
        }
        if (StandUp(K)) return;
        // The bar is a line: left and right. Up and down still work.
        const bool bNext=K==EKeys::Right || K==EKeys::Down;
        if (bNext || K==EKeys::Left || K==EKeys::Up)
        {
            StepMenu(bNext);
            PryorsSfx::Menu(this,PryorsSfx::EMenu::Move);
        }
        if (K==EKeys::Enter)
        {
            PryorsSfx::Menu(this,MenuRow==PryorsMenu::Enter || (MenuRow==PryorsMenu::Map && !ShortMenu()) ? PryorsSfx::EMenu::Fire : PryorsSfx::EMenu::Latch,true);
            if (MenuRow==PryorsMenu::Enter) EnterCave();
            else if (MenuRow==PryorsMenu::Offer) OpenStore(INDEX_NONE,false,PryorsStoreCase::TabOffers);
            else if (MenuRow==PryorsMenu::Outfit) OpenWardrobe();
            else if (MenuRow==PryorsMenu::Collection || (MenuRow==PryorsMenu::Premium && ShortMenu())) BrowseCollection(0);
            else if (MenuRow==PryorsMenu::Premium) OpenStore();
            else if (MenuRow==PryorsMenu::Settings) OpenSettings();
            else if (MenuRow==PryorsMenu::Guild) OpenGuild();
            else if (MenuRow==PryorsMenu::Map) OpenMap();
            else if (MenuRow==PryorsMenu::Phone) OpenPhone();
            else if (MenuRow==PryorsMenu::File) OpenFile();
            else if (MenuRow==PryorsMenu::Newspaper) OpenNewspaper();
            else if (MenuRow==PryorsMenu::Shelf) OpenShelf();
            else LeaveMenu([](APryorsGallery& G) { UKismetSystemLibrary::QuitGame(&G,&G,EQuitPreference::Quit,false); });
        }
    }
}

void APryorsGallery::UpdateCamera(float Dt)
{
    auto* Cam=Lens->GetCameraComponent();
    if (Booking && !bFitting)
    {
        Booking->Tick(Dt,Cam);
        if (Booking->Finished())
        {
            const bool FromRoom=FPryorsBooking::Enabled() && !Booking->bFallback;
            Booking.Reset();
            StartOpening();
            if (FromRoom && Intro) Intro->Advance(0.f);
#if !UE_BUILD_SHIPPING
            // Capture the handover to the painted wall.
            FString Folder;
            if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBookingProbe="),Folder))
            {
                FTimerHandle Shot,Quit;
                if (!FParse::Param(FCommandLine::Get(),TEXT("PryorsBookingRecord"))) GetWorldTimerManager().SetTimer(Shot,FTimerDelegate::CreateLambda([Folder]{ FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,TEXT("wall.png")),true,false); }),1.5f,false);
                GetWorldTimerManager().SetTimer(Quit,FTimerDelegate::CreateLambda([]{ FPlatformMisc::RequestExit(false); }),3.f,false);
            }
#endif
        }
        return;
    }
    if (Intro && IsMenuLoading())
    {
        int32 W=0,H=0;
        GetViewportSize(W,H);
        Intro->Advance(Dt);
        Intro->Frame(Cam,FVector2D(W,H));
        MenuTime+=Dt;
        bMenuBootDone=Intro->Reveal()>=Intro->EndAt();
#if !UE_BUILD_SHIPPING
        // -PryorsIntroProbe=<folder> saves ten frames of the opening each second and the finished menu.
        FString Folder;
        if (FParse::Value(FCommandLine::Get(),TEXT("PryorsIntroProbe="),Folder))
        {
            static int32 Shot=0;
            if (!bMenuBootDone && FParse::Param(FCommandLine::Get(),TEXT("PryorsIntroSkip")) && Intro->Elapsed()>.5f) Action(EKeys::Enter);
            if (bMenuBootDone || Intro->Elapsed()>=Shot*.1f)
                FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,FString::Printf(TEXT("%03d.png"),Shot++)),true,false);
            if (bMenuBootDone)
            {
                UE_LOG(LogTemp,Display,TEXT("PRYORS_INTRO done time=%.2f loaded=%.2f"),Intro->Elapsed(),Intro->Progress());
                FTimerHandle Quit;
                GetWorldTimerManager().SetTimer(Quit,FTimerDelegate::CreateLambda([]{ FPlatformMisc::RequestExit(false); }),1.5f,false);
            }
        }
#endif
        return;
    }
    if (Intro)
    {
        Cam->bOverrideAspectRatioAxisConstraint=false;
        Intro->Destroy();
        Intro=nullptr;
    }
    if (View==EGalleryView::Menu)
    {
        if (FPlatformProperties::RequiresCookedData() && !FApp::IsBenchmarking())
        {
            const auto& Slate=FSlateApplication::Get();
            const double LastActivity=FMath::Max(MenuOpenedAt,Slate.GetLastUserInteractionTime());
            SetMenuIdleLimit(Slate.GetCurrentTime()-LastActivity>=12.);
        }
        MenuTime+=Dt;
        bMenuBootDone=true;
        const double Orbit=FMath::Sin(MenuTime*.19);
        const FVector Eye(-525+34*Orbit,-124-59*Orbit,161+11*Orbit);
        const FVector Centre(0,-430,93);
        auto Aim=(Centre-Eye).Rotation();
        Aim.Yaw-=13;
        if (bBase && GarageCar.IsValid())
        {
            const FVector CarAt=GarageCar->GetActorLocation();
            const double Frame=GarageCar->IsMotorcycle() ? .64 : FMath::Max(1.,GarageCar->GetComponentsBoundingBox(true).GetSize().Size2D()/570.);
            const FVector GarageEye=CarAt+(Eye-Centre)*Frame+FVector(0,0,85);
            const FVector GarageTarget=CarAt+FVector(0,0,GarageCar->IsMotorcycle() ? -8. : 32.);
            auto GarageAim=(GarageTarget-GarageEye).Rotation();
            GarageAim.Yaw-=11;
            Cam->SetFieldOfView(61);
            Lens->SetActorLocationAndRotation(GarageEye,GarageAim);
            return;
        }
        Cam->SetFieldOfView(61);
        Lens->SetActorLocationAndRotation(Eye,Aim);
        return;
    }
    // Raven uses the Blender bind pose for static portraits only. The idle tilts the jaw.
    const bool bStudyPose=Street[PryorsStreet::Sex]==1 && RavenCloseUp() && ClipIndex<0;
    if (StreetRig && StreetRig->bForceRefpose!=bStudyPose)
        StreetRig->SetForceRefPose(bStudyPose);
    // The idle clip is barefoot. Hush stands on his soles, not through the floor.
    if (StreetRig && bFitting)
        StreetRig->SetRelativeLocation(FVector(0,0,!Street[PryorsStreet::Sex] && PryorsStreet::HushAvailable() ? 2.4 : 0));
    if (!WardrobeSet) return;
    WardrobeSet->Light(StreetChosen,WardrobeSet->Settled() ? StreetHover : INDEX_NONE,
        StreetSection==7 || StreetSection==9 || (StreetSection==2 && Street[PryorsStreet::Sex]==1));
    int32 W=0,H=0;
    GetViewportSize(W,H);
    WardrobeSet->Advance(Dt,*Lens,Basement,FVector2D(W,H),Yaw);
}

void APryorsGallery::PlayerTick(float Dt)
{
    Super::PlayerTick(Dt);
    if (!Panel || !Lens) return;
#if !UE_BUILD_SHIPPING
    FString BookingFolder;
    if ((Booking || Intro) && FParse::Value(FCommandLine::Get(),TEXT("PryorsBookingProbe="),BookingFolder))
    {
        if (Booking && bFitting)
        {
            const float Age=WardrobeSet ? WardrobeSet->Age() : (Booking->FittingTime+=Dt);
            if (Booking->FittingStep==0 && Age>1.3f)
            {
                StreetKey(EKeys::Escape);
                ensureAlways(bFitting);
                if (bStreetPair) EnterStreet(FParse::Param(FCommandLine::Get(),TEXT("PryorsBookingHush")) ? 0 : 1);
                ++Booking->FittingStep;
            }
            else if (Booking->FittingStep==1 && Age>2.6f)
            {
                ChooseStreet(PryorsStreet::Cut,2);
                ChooseStreet(PryorsStreet::Hair,3);
                ++Booking->FittingStep;
            }
            else if (Booking->FittingStep==2 && Age>4.5f)
            {
                StreetKey(EKeys::Enter);
                ensureAlways(!bFitting);
                ++Booking->FittingStep;
            }
        }
        if ((!bFitting || !WardrobeSet || WardrobeSet->Age()>.36f) && FParse::Param(FCommandLine::Get(),TEXT("PryorsBookingRecord")))
        {
            static int32 Recorded=0;
            FScreenshotRequest::RequestScreenshot(BookingFolder/FString::Printf(TEXT("frame%05d.png"),Recorded++),true,false);
        }
    }
#endif
    if (bCollection) TickCollection(Dt);
    else UpdateCamera(Dt);
    // Value is the click of the lamp over the chart, already lit on foot.
    if (const auto Cue=WorldMap.TakeCue();!bOnFoot || Cue!=PryorsSfx::EMenu::Value) PryorsSfx::Menu(this,Cue,true);
    WorldMap.bOnline=PryorsOnline::On();
    if (!bBase && View==EGalleryView::Menu && !IsMenuLoading()) MapResult(PryorsWorldMap::Tick(WorldMap,bMap,Dt));
    PhoneTick(Dt);
    FileTick(Dt);
    ShelfTick(Dt);
    GuildTick(Dt);
    StoreTick(Dt);
    SettingsTick(Dt);
    FootTick(Dt);
    SettleMenu();
    UpdateBasement();
    MenuSound(Dt);
    // The Store covers the whole screen: the room behind it is neither drawn nor moved.
    const bool bCovered=PryorsPremiumStore::IsOpen();
    if (UGameViewportClient* Screen=GetWorld()->GetGameViewport()) Screen->bDisableWorldRendering=bCovered;
    if (Basement && Basement->IsActorTickEnabled()==bCovered) Basement->SetActorTickEnabled(!bCovered);
    // The full-screen panel paints into a fixed SBox. Animation does not change its layout.
    if (const auto Widget=Panel->GetCachedWidget()) Widget->Invalidate(EInvalidateWidgetReason::Paint);
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("GalleryTest"))) Test();
    else StreetProbe();
#endif
}
