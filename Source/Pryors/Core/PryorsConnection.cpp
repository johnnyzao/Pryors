#include "PryorsConnection.h"
#include "PryorsArena.h"
#include "PryorsProgress.h"
#include "../Commerce/PryorsPryorsBundle.h"
#include "PryorsSCView.h"
#include "Heists/Missions/HeistMissions.h"
#include "Heists/PryorsCaseWatch.h"
#include "PryorsChatComponent.h"
#include "PryorsVoiceComponent.h"
#include "PryorsText.h"
#include "PryorsAdminMenu.h"
#include "PryorsAlpha.h"
#include "PryorsAlphaNet.h"
#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "PryorsHelicopter.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsNotice.h"
#include "PryorsSettings.h"
#include "Misc/ConfigCacheIni.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
    constexpr TCHAR CarSkinSection[]=TEXT("Pryors.CarSkins");
    constexpr TCHAR NoCarSkin[]=TEXT("none");
}

int32 UPryorsConnection::CarSkin(int32 Variant)
{
    FString Worn;
    if (!GConfig || GGameUserSettingsIni.IsEmpty() ||
        !GConfig->GetString(CarSkinSection,*FString::Printf(TEXT("Car%d"),Variant),Worn,GGameUserSettingsIni))
        return APryorsCar::FitSkin(APryorsCar::StarterSkin,Variant);
    // Saved by name: a new skin never changes what a car already wears.
    const auto Skins=APryorsCar::Skins();
    for (int32 I=1;I<Skins.Num();++I) if (Worn==Skins[I].Asset) return PryorsSC::WearableSkin(I,Variant);
    return 0;
}

void UPryorsConnection::WearCarSkin(int32 Variant,int32 Skin)
{
    if (!GConfig || GGameUserSettingsIni.IsEmpty() || Skin==CarSkin(Variant)) return;
    const int32 Own=PryorsSC::WearableSkin(Skin,Variant);
    if (Own!=Skin) return;
    GConfig->SetString(CarSkinSection,*FString::Printf(TEXT("Car%d"),Variant),Own ? APryorsCar::Skins()[Own].Asset : NoCarSkin,GGameUserSettingsIni);
    PryorsSettings::Commit();
}

void UPryorsConnection::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
#if !UE_BUILD_SHIPPING
    FPryorsAlphaNet::Start(*this);
#endif
    GEngine->OnNetworkFailure().AddWeakLambda(this,[this](UWorld* World,UNetDriver* Driver,
        ENetworkFailure::Type Type,const FString& Error)
    {
        if (World && World->GetGameInstance()!=GetGameInstance()) return;
        if (Driver && Driver->NetDriverName!=NAME_GameNetDriver && Driver->NetDriverName!=NAME_PendingNetDriver) return;
        if (World && World->GetNetMode()==NM_ListenServer) return;
        // AGameSession also checks MaxPlayers between PreLogin and InitNewPlayer.
        const bool bVersion=Type==ENetworkFailure::OutdatedClient || Type==ENetworkFailure::OutdatedServer;
        const bool bFull=Error.Contains(PryorsConnection::Full) || Error.Contains(TEXT("Server full."));
        if (!bFull && Notice==PryorsConnection::Full) return;
        if (!bVersion && Notice==PryorsConnection::Version) return;
        Notice=bFull ? PryorsConnection::Full : bVersion ? PryorsConnection::Version :
            Type==ENetworkFailure::PendingConnectionFailure ? TEXT("Could not join the match") :
            PryorsConnection::HostLost;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_CONNECTION %s %s"),bFull ? TEXT("FULL") : bVersion ? TEXT("VERSION") : TEXT("LOST"),*Notice);
    });
    // Other default maps may have no gameplay HUD. Keep the notice above their UI.
    FCoreUObjectDelegates::PostLoadMapWithWorld.AddWeakLambda(this,[this](UWorld* World)
    {
        if (Notice.IsEmpty() || !World || World->GetGameInstance()!=GetGameInstance() ||
            World->GetNetMode()!=NM_Standalone || World->GetAuthGameMode<APryorsGameMode>()) return;
#if !UE_BUILD_SHIPPING
        UE_LOG(LogTemp,Display,TEXT("PRYORS_CONNECTION RETURN map=%s"),*World->GetOutermost()->GetName());
#endif
        if (!FApp::CanEverRender()) return;
        auto* Viewport=World->GetGameViewport();
        if (!Viewport) return;
        const auto Banner=PryorsNotice::Banner(PryorsNotice::EKind::Danger,Notice==TEXT("Could not join the match") ?
            TEXT("Could not join the match / Check the address and try again") : Notice);
        Viewport->AddViewportWidgetContent(Banner,100);
        const bool bHostLost=Notice==PryorsConnection::HostLost;
        if (bHostLost) HostNotice=Banner;
        Notice.Reset();
        FTimerHandle Expire;
        World->GetTimerManager().SetTimer(Expire,FTimerDelegate::CreateWeakLambda(Viewport,[Viewport,Banner](){
            Viewport->RemoveViewportWidgetContent(Banner);
        }),bHostLost ? 5.f : 20.f,false);
    });
}

void UPryorsConnection::Deinitialize()
{
    if (GEngine) GEngine->OnNetworkFailure().RemoveAll(this);
    FCoreUObjectDelegates::PostLoadMapWithWorld.RemoveAll(this);
    Super::Deinitialize();
}

void APryorsPlayerController::PawnLeavingGame()
{
    // The engine destroys the pawn before AController::Destroyed calls Logout.
    if (auto* Mode=GetWorld()->GetAuthGameMode<APryorsGameMode>()) Mode->LeavePlay(this);
    Super::PawnLeavingGame();
}

bool APryorsPlayerController::AdminMode() const
{
    return !PryorsArena::Active(GetWorld()) && (bAdminMode || PryorsAlpha::Active(GetWorld()));
}

bool APryorsPlayerController::SavedAdminSession() const
{
    const auto* World=GetWorld();
    const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
    // The local vault protocol can also persist a network city without the dedicated service.
    return UPryorsProgress::Of(World) || (GetNetMode()!=NM_Standalone && State && State->bCity &&
        !State->Block && !PryorsAlpha::Equips(World));
}

FPryorsAdminMenu& APryorsPlayerController::AdminMenu()
{
    if (!Admin) Admin=MakeShared<FPryorsAdminMenu>();
    return *Admin;
}

static float FlightCm(uint8 Step)
{
    constexpr float Cm[]={500,2000,6000,13000,25000};
    return Cm[FMath::Min<int32>(Step,UE_ARRAY_COUNT(Cm)-1)];
}

void APryorsPlayerController::SetFlightSpeed(int32 Step)
{
    FlightSpeed=uint8(FMath::Clamp(Step,0,4));
    if (const auto* Runner=Cast<APryorsCharacter>(GetPawn())) Runner->GetCharacterMovement()->MaxFlySpeed=FlightCm(FlightSpeed);
    if (!HasAuthority()) ServerAdminSpeed(FlightSpeed);
}

void APryorsPlayerController::ServerAdminSpeed_Implementation(uint8 Step)
{
    if (AdminMode()) SetFlightSpeed(Step);
}

void APryorsPlayerController::ApplyAdminFlight(APryorsCharacter& Runner,bool bFly)
{
    auto* Move=Runner.GetCharacterMovement();
    if (!Move || bFly==Move->IsFlying()) return;
    Move->StopMovementImmediately();
    if (bFly) FlightWalkAcceleration=Move->MaxAcceleration;
    Move->MaxFlySpeed=FlightCm(FlightSpeed);
    Move->BrakingDecelerationFlying=240000.f;
    if (bFly) Move->MaxAcceleration=95000.f;
    else if (!bFly && FlightWalkAcceleration>0.f) Move->MaxAcceleration=FlightWalkAcceleration;
    if (!bFly && !Runner.CanExitNoclip())
        Runner.SetActorLocation(Runner.LastClearPosition,false,nullptr,ETeleportType::TeleportPhysics);
    Move->SetMovementMode(bFly ? MOVE_Flying : MOVE_Falling);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_ADMIN flight=%d server=%d"),int32(bFly),int32(HasAuthority()));
}

bool APryorsPlayerController::ToggleAdminFlight(APryorsCharacter& Runner)
{
    if (!AdminMode() || Runner.Ride || Runner.Out() || GetPawn()!=&Runner) return false;
    const bool bFly=!Runner.GetCharacterMovement()->IsFlying();
    ApplyAdminFlight(Runner,bFly);
    if (!HasAuthority()) ServerAdminFlight(bFly);
    return bFly;
}

void APryorsPlayerController::ServerAdminFlight_Implementation(bool bFly)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!AdminMode() || !Runner || Runner->Ride || Runner->Out()) return;
    ApplyAdminFlight(*Runner,bFly);
}

void APryorsPlayerController::ServerAdminItem_Implementation(uint8 Kind,int32 Index,const FString& Path,const FString& Name,bool bGround)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    // Only the project's own assets, the same ones the catalogue lists.
    if (!AdminMode() || !Runner || Kind>FPryorsAdminMenu::SpecialFinish ||
        (!Path.IsEmpty() && !Path.StartsWith(TEXT("/Game/Pryors/")))) return;
    FPryorsAdminMenu::FEntry Entry;
    Entry.Kind=FPryorsAdminMenu::EKind(Kind);
    Entry.Index=Index;
    Entry.AssetPath=Path;
    Entry.Name=Name.Left(80);
    auto& Menu=AdminMenu();
    Menu.Apply(*this,*Runner,Entry,bGround);
    ClientAdminStatus(Menu.Status,Menu.SpawnedCount());
}

void APryorsPlayerController::ServerAdminSite_Implementation(int32 Model,FVector AimPoint,float Yaw,int32 Serial)
{
    if (!AdminMode() || !GetPawn() || Serial<=0 || AimPoint.ContainsNaN() || !FMath::IsFinite(Yaw) ||
        FVector::Dist(AimPoint,GetPawn()->GetActorLocation())>8000) return;
    AdminMenu().PreviewVehicle(*this,Model,AimPoint,Yaw,Serial);
}

void APryorsPlayerController::ClientAdminSite_Implementation(int32 Serial,FTransform Pose,float Distance)
{
    AdminMenu().ReceiveSite(Serial,Pose,Distance);
}

void APryorsPlayerController::ServerAdminPlace_Implementation(uint8 Kind,int32 Index,const FString& Path,const FString& Name,FVector At,float Yaw)
{
    const APawn* Runner=GetPawn();
    FPryorsAdminMenu::FEntry Entry;
    Entry.Kind=FPryorsAdminMenu::EKind(Kind);
    Entry.Index=Index;
    Entry.AssetPath=Path;
    Entry.Name=Name.Left(80);
    if (!AdminMode() || !Runner || At.ContainsNaN() || !FMath::IsFinite(Yaw) || Kind>FPryorsAdminMenu::Helicopter ||
        !FPryorsAdminMenu::Placeable(Entry) || FVector::Dist(At,Runner->GetActorLocation())>8000) return;
    auto& Menu=AdminMenu();
    Menu.Place(*this,Entry,At,Yaw);
    ClientAdminStatus(Menu.Status,Menu.SpawnedCount());
}

void APryorsPlayerController::ServerAdminEdit_Implementation(AActor* Actor,uint8 Action,FVector At,float Yaw)
{
    const APawn* Runner=GetPawn();
    if (!AdminMode() || !Runner || !Actor || At.ContainsNaN() || !FMath::IsFinite(Yaw)) return;
    // A fallback site can be beyond aim range. Only rotate or duplicate at
    // the existing vehicle there. Edit still checks membership and occupancy.
    if (Action!=FPryorsAdminMenu::Remove && FVector::Dist(At,Runner->GetActorLocation())>8000 &&
        !((Cast<APryorsCar>(Actor) || Cast<APryorsHelicopter>(Actor)) && FVector::Dist(At,Actor->GetActorLocation())<200)) return;
    auto& Menu=AdminMenu();
    Menu.Status.Reset();
    Menu.Edit(*this,Actor,Action,At,Yaw);
    if (!Menu.Status.IsEmpty()) ClientAdminStatus(Menu.Status,Menu.SpawnedCount());
}

void APryorsPlayerController::ServerAdminDrag_Implementation(AActor* Actor,FVector At,float Yaw)
{
    ServerAdminEdit_Implementation(Actor,FPryorsAdminMenu::Move,At,Yaw);
}

void APryorsPlayerController::ServerAdminGo_Implementation(FVector At,float Yaw,bool bExact)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!AdminMode() || !Runner || Runner->Ride || Runner->Out() || At.ContainsNaN() || !FMath::IsFinite(Yaw)) return;
    const bool bFly=Runner->GetCharacterMovement()->IsFlying();
    if (bExact && !bFly) return;
    if (!bExact)
    {
        FHitResult Hit;
        if (!GetWorld()->LineTraceSingleByChannel(Hit,At,At-FVector(0,0,60000),ECC_WorldStatic,
            FCollisionQueryParams(SCENE_QUERY_STAT(PryorsAdminGo),false,Runner)))
        {
            ClientAdminStatus(TEXT("No ground there"),AdminMenu().SpawnedCount());
            return;
        }
        At=Hit.ImpactPoint+FVector(0,0,bFly ? 300 : Runner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4);
    }
    Runner->GetCharacterMovement()->StopMovementImmediately();
    if (!Runner->TeleportTo(At,FRotator(0,Yaw,0),false,bFly))
    {
        ClientAdminStatus(TEXT("No room here"),AdminMenu().SpawnedCount());
        return;
    }
    Runner->ForceNetUpdate();
    if (!bExact) ClientSetRotation(FRotator(0,Yaw,0));
}

void APryorsPlayerController::ServerAdminClear_Implementation()
{
    if (!AdminMode()) return;
    auto& Menu=AdminMenu();
    Menu.ClearSpawned(*this);
    ClientAdminStatus(Menu.Status,0);
}

void APryorsPlayerController::ClientAdminStatus_Implementation(const FString& Status,int32 Spawned)
{
    auto& Menu=AdminMenu();
    Menu.Status=Status;
    Menu.RemoteSpawned=Spawned;
    if (Status.StartsWith(TEXT("Open spot ")) || Status.StartsWith(TEXT("Placed:"))) Menu.PlacedUntil=FPlatformTime::Seconds()+2;
}

void APryorsPlayerController::ServerTestZoneEquip_Implementation(int32 Design,int32 Rarity,int32 Level)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Runner || !FPryorsBlockShop::Available(*Runner)) return;
    // The admin menu and the TestZone shop choose a rarity; the server ignores it from anyone else.
    if (!EquipTestZoneItem(*Runner,Design,AdminMode() ? Rarity : INDEX_NONE,Level)) CityNotice(TEXT("Backpack full"),true);
}

void APryorsPlayerController::ServerTestZoneAmmo_Implementation(int32 Ammo)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Runner || !FPryorsBlockShop::Available(*Runner)) return;
    if (!BuyTestZoneAmmo(Ammo)) CityNotice(TEXT("Backpack full"),true);
}

void APryorsPlayerController::ServerTestZoneGrenades_Implementation(int32 Type)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Runner || !FPryorsBlockShop::Available(*Runner)) return;
    if (!BuyTestZoneGrenades(Type)) CityNotice(TEXT("Backpack full"),true);
}

void APryorsPlayerController::ServerTestZoneCar_Implementation(int32 Model,int32 Coat,bool bStartDriving,int32 Skin)
{
    auto* State=GetWorld()->GetGameState<APryorsGameState>();
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!AdminMode() || !State || !State->Block || !Runner || !FPryorsBlockShop::Available(*Runner)) return;
    State->Block->Shop.DeliverCar(*this,Model,Coat,bStartDriving,Skin);
}

void APryorsPlayerController::ServerTestZonePractice_Implementation(EPryorsTestZonePractice Action)
{
    auto* World=GetWorld();
    auto* State=World->GetGameState<APryorsGameState>();
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!AdminMode() || !State || !Runner) return;
    const bool Solo=GetNetMode()==NM_Standalone && !PryorsAlpha::Active(World);
    if (Action!=EPryorsTestZonePractice::ClearCars && (!State->Block || State->bLobby ||
        (Action!=EPryorsTestZonePractice::Restart && !Solo && !PryorsAlpha::Active(World))))
    {
        CityNotice(TEXT("No practice here"),true);
        return;
    }
    switch (Action)
    {
    case EPryorsTestZonePractice::Restart:
        if (auto* Game=World->GetAuthGameMode<APryorsGameMode>())
        {
            if (Runner->GetCharacterMovement()->IsFlying()) ApplyAdminFlight(*Runner,false);
            if (!State->Block->Shop.bLab) { CityNotice(TEXT("No practice here"),true); return; }
            if (Solo && !State->Block->bHome) { State->Block->Reset(*Game,false); return; }
            Game->ResetRunner(Runner,true);
            ResetTestZoneInventory(*Runner);
            State->Block->Shop.ClearDeliveredCars(*this);
            CityNotice(TEXT("Restart practice"));
        }
        break;
    case EPryorsTestZonePractice::ClearCars:
        if (Runner->Ride) CityNotice(TEXT("Exit the car first"),true);
        else
        {
            int32 Cleared=State->Block ? State->Block->Shop.ClearDeliveredCars(*this) : 0;
            if (Admin)
            {
                for (auto& Ref:Admin->Spawned)
                    if (auto* Car=Cast<APryorsCar>(Ref.Get()); Car && !Car->Driver && !Car->Seats() && Car->Destroy()) ++Cleared;
                Admin->Spawned.RemoveAll([](const auto& Ref){ return !Ref.IsValid(); });
                if (!IsLocalController()) ClientAdminStatus(FString(),Admin->SpawnedCount());
            }
            CityNotice(Cleared ? TEXT("Your empty cars were cleared") : TEXT("No empty cars of yours to clear"));
        }
        break;
    case EPryorsTestZonePractice::Targets:
        State->Block->GoToTargets(*this);
        break;
    }
}

APryorsPlayerController::APryorsPlayerController()
{
    CreateDefaultSubobject<UHeistMissions>(TEXT("HeistMissions"));
    CreateDefaultSubobject<UPryorsCaseWatch>(TEXT("CaseWatch"));
    CreateDefaultSubobject<UPryorsVoiceComponent>(TEXT("SquadVoice"));
    Chat=CreateDefaultSubobject<UPryorsChatComponent>(TEXT("MatchChat"));
}

void APryorsPlayerController::BeginPlay()
{
    Super::BeginPlay();
    if (!IsLocalController()) return;
    bShowMouseCursor=false;
    SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
#if !UE_BUILD_SHIPPING
    bAdminMode=GetNetMode()==NM_Standalone;
#else
    bAdminMode=GetNetMode()==NM_Standalone && GetWorld() && GetWorld()->URL.HasOption(TEXT("Admin"));
#endif
    if (AdminMode()) AdminMenu();
    PryorsSCView::BeginTrial(*this);
#if !UE_BUILD_SHIPPING
    extern void RunPryorsSCProbe(APlayerController&);
    RunPryorsSCProbe(*this);
#if WITH_EDITOR
    extern void StartKoukiWorkshopTest(APryorsPlayerController&);
    StartKoukiWorkshopTest(*this);
#endif
#endif
    if (GetNetMode()!=NM_Standalone)
        GetGameInstance()->GetSubsystem<UPryorsConnection>()->Notice.Reset();
#if !UE_BUILD_SHIPPING
    if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),ProbePath) && !ProbePath.IsEmpty())
    {
        // A quarter-second between test inputs forces a full stop before
        // the opposite key arrives. Sample rapid stride tests every frame.
        const float Interval=FParse::Param(FCommandLine::Get(),TEXT("PoseStride")) ? 1.f/60.f : .25f;
        GetWorldTimerManager().SetTimer(ProbeTimer,this,&APryorsPlayerController::Probe,Interval,true);
    }
#endif
}
