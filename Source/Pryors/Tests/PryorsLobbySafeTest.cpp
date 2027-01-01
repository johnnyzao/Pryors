#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PryorsCaldera.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFlatMap.h"
#include "PryorsGameState.h"
#include "PryorsLobbyMode.h"
#include "PryorsKeys.h"
#include "InputKeyEventArgs.h"
#include "UnrealClient.h"
#include "PryorsMapTravel.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "PryorsWorldMap.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"

// The lobby: nobody shoots, throws or gets hurt, and every side of the yard opens the flat map and lets the player come back.
struct FPryorsLobbySafeProbe
{
    int32 Step=0,Side=0,Loaded=0;
    double ShotAt=0,Since=0;
    bool bDriving=false;
    FVector Expected=FVector::ZeroVector;
    TWeakObjectPtr<APryorsCharacter> Other;
    TWeakObjectPtr<APryorsCar> Car;

    static bool Finish(bool bPassed,const FString& Why)
    {
        if (bPassed) { UE_LOG(LogTemp,Display,TEXT("LOBBY_SAFE PASS %s"),*Why); }
        else { UE_LOG(LogTemp,Error,TEXT("LOBBY_SAFE FAIL %s"),*Why); }
        FPlatformMisc::RequestExit(false);
        return false;
    }
    static int32 Thrown(UWorld& World)
    {
        int32 Count=0;
        for (TActorIterator<APryorsCloud> It(&World);It;++It) ++Count;
        return Count;
    }
    static void Arm(APryorsCharacter& P)
    {
        P.Utility=0;
        P.PrimaryDesign=0;
        P.bCompact=false;
        P.Charge=P.Capacity();
        P.SelectDesign(P.DesignIndex(),true);
        P.bHolstered=false;
        P.ServerReady=P.EquipUntil=P.ReloadUntil=0;
    }
    bool Unharmed(const APryorsCharacter& P,const FString& Path,FString& Why) const
    {
        if (P.HP==100 && !P.Downed() && !P.Out()) return true;
        Why=Path+TEXT(" hurt a player");
        return false;
    }

    bool Tick(UWorld& World,APryorsLobbyMode& Lobby,APryorsGameState& State,APryorsPlayerController& PC,APryorsCharacter& P)
    {
        const double Now=World.GetTimeSeconds();
        FString Why;
        switch (Step)
        {
        case 0:
            if (!State.bPeaceful || !State.bLobby) return Finish(false,TEXT("the yard is not peaceful"));
            if (Now<8)
            {
                const double Height=P.GetActorLocation().Z;
                const double Camera=PC.PlayerCameraManager ? PC.PlayerCameraManager->GetCameraLocation().Z : 0.;
                if (Height<40 || Height>220 || (FApp::CanEverRender() && Camera<10))
                    return Finish(false,FString::Printf(TEXT("unstable arrival at %.2fs: player %.1f camera %.1f cm"),Now,Height,Camera));
                return true;
            }
            {
                const FTransform Start=P.GetActorTransform();
                const FRotator Facing=PC.GetControlRotation();
                using namespace PryorsMatinePlan;
                const auto Front=At(Bar,3.9,-3.9);
                P.SetActorLocation(PryorsMatine::Point(Front.X,Front.Y,1.2));
                PC.SetControlRotation(FRotator(0,-FMath::RadiansToDegrees(Bar.Turn),0));
                for (const FKey& Exit : {EKeys::Escape,PryorsKeys::Get(EPryorsAction::Use),PryorsKeys::Get(EPryorsAction::Inventory)})
                {
                    if (Lobby.Spot(PC)!=Cans || !Lobby.Use(PC) || !Lobby.Modal()) return Finish(false,TEXT("film cans failed to open"));
                    PC.InputKey(FInputKeyEventArgs::CreateSimulated(Exit,IE_Pressed,1.f));
                    PC.InputKey(FInputKeyEventArgs::CreateSimulated(Exit,IE_Released,0.f));
                    if (Lobby.Modal() || PC.SettingsOpen() || PC.bShowMouseCursor || !P.InputEnabled() ||
                        PC.IsMoveInputIgnored() || PC.IsLookInputIgnored()) return Finish(false,TEXT("locker did not restore input"));
                }
                P.SetActorTransform(Start);
                PC.SetControlRotation(Facing);
                UE_LOG(LogTemp,Display,TEXT("LOBBY_SAFE locker PASS escape use inventory"));
            }
            // A fresh lobby profile has no weapon. Give the probe a temporary entry
            // so the positive control and the blocked shot use the same owned gun.
            if (!PC.FieldOwnsDesign(0))
                PC.FieldEquipment.AddDefaulted_GetRef().Kind=PryorsFieldGrid::WeaponBase;
            Arm(P);
            Loaded=P.Ammo();
            ShotAt=P.LastShotAt;
            if (Loaded<=0) return Finish(false,TEXT("no loaded weapon to test"));
            P.StartFire();
            if (P.bFiring || P.bPressPending) return Finish(false,TEXT("the trigger was accepted"));
            // Even a press that got past the trigger stops at the clock of the owner.
            P.PressModel=P.DesignIndex();
            P.bFiring=P.bPressPending=true;
            break;
        case 1:
            if (P.bFiring || P.Ammo()!=Loaded || P.LastShotAt!=ShotAt) return Finish(false,TEXT("a held press fired"));
            P.ResolveAttempt(P.GetControlRotation(),1,0,1);
            if (P.Ammo()!=Loaded) return Finish(false,TEXT("the server accepted a shot"));
            {
                // The same weapon at the same moment fires as soon as the rule is off, so the checks above mean something.
                TGuardValue<bool> Open(State.bPeaceful,false);
                P.ServerReady=P.EquipUntil=P.ReloadUntil=0;
                P.ResolveAttempt(P.GetControlRotation(),1,0,1);
                if (P.Ammo()!=Loaded-1) return Finish(false,TEXT("the control shot did not leave"));
            }
            break;
        case 2:
        {
            const int32 Before=Thrown(World);
            for (uint8 Slot=1;Slot<=4;++Slot)
            {
                P.Utility=Slot;
                P.EquipUntil=0;
                P.StartFire();
                P.PrepareThrow();
                P.ServerHoldUtility(Slot);
                P.ServerPrepareThrow(Slot);
                if (P.HoldingThrow() || P.PreparingThrow()) return Finish(false,FString::Printf(TEXT("grenade %d was raised"),Slot));
                P.HeldUtility=Slot;
                P.ServerCast(Slot);
                P.ReleaseUtility(Slot);
                P.HeldUtility=0;
                if (P.WindingUp()) return Finish(false,FString::Printf(TEXT("grenade %d was thrown"),Slot));
            }
            P.Utility=0;
            if (Thrown(World)!=Before) return Finish(false,TEXT("a grenade left the hand"));
            break;
        }
        case 3:
        {
            Other=World.SpawnActor<APryorsCharacter>(P.GetActorLocation()+FVector(300,0,0),FRotator::ZeroRotator);
            if (!Other.IsValid()) return Finish(false,TEXT("no second player"));
            Other->BotNumber=1;
            Other->StartLife(Other->GetActorLocation(),FRotator::ZeroRotator);
            Other->HP=P.HP=100;
            const FVector Point=Other->GetActorLocation();
            P.HitRunner(Other.Get(),MakeArrayView(&Point,1));
            if (!Unharmed(*Other,TEXT("a shot"),Why)) return Finish(false,Why);
            P.UtilityDamage(60,Other.Get(),Point);
            if (!Unharmed(P,TEXT("a grenade"),Why)) return Finish(false,Why);
            P.ApplyImpactLoss(60);
            if (!Unharmed(P,TEXT("a fall"),Why)) return Finish(false,Why);
            Other->Destroy();
            break;
        }
        case 4:
        {
            const auto* Link=World.GetGameInstance()->GetSubsystem<UPryorsConnection>();
            Lobby.RequestCar(PC,APryorsCar::GarageSelection(Link->LastGarageCar),0,0);
            Car=PC.GarageVehicle;
            if (!Car.IsValid()) return true;    // still loading
            const uint8 Before=Car->Integrity;
            Car->DamageBody(FVector::ForwardVector,60,false,0);
            if (Car->Integrity!=Before) return Finish(false,TEXT("a car was damaged"));
            break;
        }
        case 5:
        {
            // From the middle of the yard to a step beyond each side.
            using namespace PryorsMatinePlan;
            const double ClearY=(Hill::CarTop+Far)/2;
            const auto Upper=Hill::Upper[0];
            const auto AtDeck=Hill::FLevel{Upper.X,Upper.Y,Hill::SandZ};
            const auto A=Hill::Edge[Hill::UpperJoin-2],B=Hill::Edge[Hill::UpperJoin-1];
            const FVector Normal=FVector(A.X-B.X,B.Y-A.Y,0).GetSafeNormal();
            const FSpot Outside{(A.X+B.X)/2+Normal.Y,(A.Y+B.Y)/2+Normal.X};
            const FSpot Beyond[]={{Left-Margin-1,8},{Right+Margin+1,ClearY},{0,Near-Margin-1},{0,Far+Margin+1},
                Outside,Outside,Outside};
            if (Side==(bDriving ? 5 : int32(UE_ARRAY_COUNT(Beyond))))
            {
                if (bDriving)
                {
                    P.Dismount(true);
                    P.SetActorLocation(PryorsMatine::Point(Ring.X,Ring.Y,Hill::SandZ-10));
                    Lobby.Tick(0);
                    return Finish(!P.Ride && FVector::Dist2D(P.GetActorLocation(),PryorsMatine::Start().GetLocation())<100,
                        TEXT("five vehicle exits, foot exits, both floors, manual cancellation and fall rescue"));
                }
                bDriving=true;
                Side=0;
                P.SetActorLocation(Car->GetActorLocation()+FVector(0,-200,25),false,nullptr,ETeleportType::TeleportPhysics);
                Car->TakeWheel(&P);
                P.Ride=Car.Get();
            }
            AActor& Mover=bDriving ? static_cast<AActor&>(*Car) : P;
            const double Height=bDriving ? 73 : 100;
            const auto Middle=!bDriving && Side==4 ? AtDeck : Side==5 ? Upper : Hill::FLevel{0,8,0};
            Expected=PryorsMatine::Point(Middle.X,Middle.Y,Middle.Z)+FVector(0,0,Height);
            Mover.SetActorLocation(Expected,false,nullptr,ETeleportType::TeleportPhysics);
            if (bDriving) Car->ResetMotion();
            else P.GetCharacterMovement()->SetMovementMode(MOVE_Walking);
            Lobby.Tick(0);
            const auto* Saved=Lobby.Inside.Find(&PC);
            if (Lobby.Away.Contains(&PC) || !Saved || !Saved->At.Equals(Expected,1.) ||
                FMath::Abs(Saved->FloorZ-Middle.Z*100)>6) return Finish(false,TEXT("missing safe floor"));
            if (Side==6)
            {
                // In the outer margin, M and Escape must not invoke automatic return.
                Expected=PryorsMatine::Point(0,Near-Margin/2,1);
                P.SetActorLocation(Expected);
                Lobby.OpenMap(PC);
                Since=Now;
                break;
            }
            if (!bDriving && Side>=4)
            {
                // A jump over the old corner must neither open the map nor overwrite the save.
                P.SetActorLocation(PryorsMatine::Point(Right+Margin,0,5));
                P.GetCharacterMovement()->SetMovementMode(MOVE_Falling);
                Lobby.Tick(0);
                if (Lobby.Away.Contains(&PC) || !Lobby.Inside.FindChecked(&PC).At.Equals(Expected,1.))
                    return Finish(false,TEXT("old edge or airborne save"));
            }
            Mover.SetActorLocation(PryorsMatine::Point(Beyond[Side].X,Beyond[Side].Y)+FVector(0,0,Height),false,nullptr,ETeleportType::TeleportPhysics);
            if (bDriving) Car->ResetMotion();
            Lobby.Tick(0);
            if (!Lobby.Away.Contains(&PC)) return Finish(false,FString::Printf(TEXT("side %d did not open the map"),Side));
            if (bDriving && Side==3)
            {
                Other=World.SpawnActor<APryorsCharacter>(Lobby.Inside.FindChecked(&PC).At+FVector(0,0,30),FRotator::ZeroRotator);
                if (!Other.IsValid()) return Finish(false,TEXT("no blocker at the return point"));
                Other->BotNumber=1;
                Other->StartLife(Other->GetActorLocation(),FRotator::ZeroRotator);
            }
            Since=Now;
            break;
        }
        case 6:
            if (Now-Since<(PryorsFlatMap::IsOpen() ? 1.6 : .6)) return true;
            if (FApp::CanEverRender() && !PryorsFlatMap::IsOpen()) return Finish(false,TEXT("the flat map did not show"));
            if (PryorsFlatMap::IsOpen())
            {
                UPryorsFlatMap* Page=nullptr;
                for (TObjectIterator<UPryorsFlatMap> It;It;++It)
                    if (It->GetWorld()==&World && It->IsInViewport()) { Page=*It; break; }
                if (!Page || !Page->Paper || Page->Shown<1 || !Page->Map.bSpots)
                    return Now-Since<8 || Finish(false,TEXT("destination map did not finish loading"));
                Page->Press(EKeys::Enter);
                if (Page->bSelected || Page->Map.Entering!=INDEX_NONE || Page->Map.Search!=PryorsWorldMap::ESearch::Calm)
                    return Finish(false,TEXT("travel started before selecting a destination"));
                const FGeometry& Geo=Page->GetCachedGeometry();
                const FVector2D Size=Geo.GetLocalSize();
                const FVector2D Pin=Page->Map.Spot[PryorsWorldMap::Twin];
                const FVector2D Point=Geo.LocalToAbsolute(Size*.5+(Pin-FVector2D(640,360))*FMath::Min(Size.X/1280,Size.Y/720));
                const TSet<FKey> Buttons;
                const FPointerEvent Click(0,Point,Point,Buttons,EKeys::LeftMouseButton,0,FModifierKeysState());
                Page->NativeOnMouseButtonDown(Geo,Click);
                Page->NativeOnMouseButtonDown(Geo,Click);
                if (!Page->bSelected || Page->Map.Focus!=PryorsWorldMap::Twin || Page->Map.Entering!=INDEX_NONE ||
                    Page->Map.Search!=PryorsWorldMap::ESearch::Calm)
                    return Finish(false,TEXT("destination click bypassed the separate entry action"));
                Page->NativeOnMouseWheel(Geo,FPointerEvent(0,Point,Point,Buttons,EKeys::Invalid,1,FModifierKeysState()));
                if (Page->Zoom<=1) return Finish(false,TEXT("map zoom did not respond"));
                Page->Press(EKeys::Three);
                if (Page->Map.Focus!=PryorsWorldMap::Home) return Finish(false,TEXT("map keyboard selection failed"));
                UE_LOG(LogTemp,Display,TEXT("LOBBY_MAP selection and zoom PASS side=%d"),Side);
                FString Folder;
                if (!bDriving && FParse::Value(FCommandLine::Get(),TEXT("LobbyMapShots="),Folder))
                    FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("map%d.png"),Side),true,false);
                PryorsFlatMap::Press(EKeys::Escape);
            }
            else PC.ServerLobbyReturn();
            Since=Now;
            break;
        case 7:
            // Slate uses wall time even when the game clock is accelerated.
            if (Now-Since<.8 || (PryorsFlatMap::IsOpen() && Now-Since<5)) return true;
            if (PryorsFlatMap::IsOpen() || Lobby.Away.Contains(&PC)) return Finish(false,TEXT("the map did not close"));
            if (!bDriving && Side>=4 && (!P.GetActorLocation().Equals(Expected,20.) || !P.GetCharacterMovement()->IsMovingOnGround()))
                return Finish(false,TEXT("returned to a different floor or moved on manual cancel"));
            if (Side!=6 && APryorsLobbyMode::Left(PC)<PryorsMatinePlan::Margin)
                return Finish(false,FString::Printf(TEXT("side %d left the player outside, driving=%d"),Side,int32(bDriving)));
            if (bDriving && (P.Ride!=Car.Get() || Car->Driver!=&P || FMath::Abs(Car->Speed)>1)) return Finish(false,TEXT("the car came back without its driver or still moving"));
            if (bDriving && Side==3)
            {
                if (!Other.IsValid() || FVector::Dist2D(Car->GetActorLocation(),Other->GetActorLocation())<200)
                    return Finish(false,TEXT("the returning car overlapped a pedestrian"));
                Other->Destroy();
            }
            ++Side;
            Step=5;
            return true;
        }
        ++Step;
        return true;
    }
};

// End-to-end local journey: the player drives out of Pipas, chooses Porto/Gaia on the world map,
// and reaches the city already seated in the same model, coat and skin.
struct FPryorsLobbyTravelProbe
{
    PryorsWorldMap::FMap Map;
    double Started=FPlatformTime::Seconds();
    int32 Model=INDEX_NONE,Coat=0,Skin=0;
    bool bRequested=false,bBoarded=false,bTraveling=false;
    bool bSawLoading=false,bPicked=false,bEntryShot=false;

    static bool Finish(bool bPassed,const FString& Why)
    {
        if (bPassed) { UE_LOG(LogTemp,Display,TEXT("LOBBY_TRAVEL PASS %s"),*Why); }
        else { UE_LOG(LogTemp,Error,TEXT("LOBBY_TRAVEL FAIL %s"),*Why); }
        FPlatformMisc::RequestExit(false);
        return false;
    }

    bool Tick(UWorld& World,float Dt)
    {
        if (FPlatformTime::Seconds()-Started>75.) return Finish(false,TEXT("journey timed out"));
        auto* PC=Cast<APryorsPlayerController>(World.GetFirstPlayerController());
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        const auto* State=World.GetGameState<APryorsGameState>();
        if (bTraveling)
        {
            if (!bEntryShot && State && State->bLobby && FApp::CanEverRender())
            {
                FString Folder;
                if (FParse::Value(FCommandLine::Get(),TEXT("LobbyMapShots="),Folder))
                    for (TObjectIterator<UPryorsFlatMap> It;It;++It)
                        if (It->GetWorld()==&World && It->IsInViewport() && It->Map.Enter>=PryorsWorldMap::Confirm*.5f)
                        {
                            if (!It->PlaceArt) return Finish(false,TEXT("missing painting of the destination"));
                            FScreenshotRequest::RequestScreenshot(Folder/TEXT("entering.png"),true,false);
                            bEntryShot=true;
                            break;
                        }
            }
            if (!State || State->bLobby || !State->bCity || !PC || !Runner) return true;
            auto* Car=PC->GarageVehicle.Get();
            if (!Car || Car->Driver!=Runner || Runner->Ride!=Car) return true;
            if (!World.GetMapName().EndsWith(TEXT("PortoGaia"))) return Finish(false,TEXT("the chosen destination was not Porto/Gaia"));
            if (Car->FleetIndex()!=Model || Car->CoatIndex()!=Coat || Car->SkinIndex()!=Skin)
                return Finish(false,FString::Printf(TEXT("appearance changed model=%d/%d coat=%d/%d skin=%d/%d"),
                    Car->FleetIndex(),Model,Car->CoatIndex(),Coat,Car->SkinIndex(),Skin));
            FCollisionQueryParams Query(SCENE_QUERY_STAT(LobbyTravelArrival),false,Car);
            if (APryorsCar::IsParkingBlocked(World,Model,Car->GetActorLocation(),Query))
                return Finish(false,TEXT("arrival bay is blocked"));
            return Finish(true,FString::Printf(TEXT("Porto/Gaia car=%d coat=%d skin=%d seated=1 bay=clear"),Model,Coat,Skin));
        }
        auto* Lobby=World.GetAuthGameMode<APryorsLobbyMode>();
        if (!Lobby || !PC || !Runner || !State || !State->bLobby || World.GetTimeSeconds()<2) return true;
        if (!bRequested)
        {
            const auto Skins=APryorsCar::Skins();
            for (const int32 Candidate:APryorsCar::GarageCars)
                for (int32 Choice=1;Choice<Skins.Num();++Choice)
                    if (APryorsCar::FitSkin(Choice,Candidate)==Choice)
                    {
                        Model=Candidate;
                        Skin=Choice;
                        break;
                    }
            if (Model==INDEX_NONE) return Finish(false,TEXT("no compatible test skin"));
            Coat=APryorsCar::Coats().Num()>1 ? 1 : 0;
            Lobby->RequestCar(*PC,Model,Coat,Skin);
            bRequested=true;
            return true;
        }
        auto* Car=PC->GarageVehicle.Get();
        if (!Car || Car->FleetIndex()!=Model || Car->CoatIndex()!=Coat || Car->SkinIndex()!=Skin) return true;
        if (!bBoarded)
        {
            Runner->Ride=Car;
            Runner->RideSeat=0;
            Car->TakeWheel(Runner);
            Car->UseSideDoor(0,Runner->GetActorLocation(),false);
            Car->ForceNetUpdate();
            Runner->ForceNetUpdate();
            if (FApp::CanEverRender())
            {
                Lobby->OpenMap(*PC);
                bBoarded=true;
                return true;
            }
            PryorsWorldMap::Open(Map,true);
            PryorsWorldMap::Key(Map,EKeys::Enter);
            UE_LOG(LogTemp,Display,TEXT("LOBBY_TRAVEL depart destination=PortoGaia car=%d coat=%d skin=%d"),Model,Coat,Skin);
            bBoarded=true;
        }
        if (FApp::CanEverRender())
        {
            UPryorsFlatMap* Page=nullptr;
            for (TObjectIterator<UPryorsFlatMap> It;It;++It)
                if (It->GetWorld()==&World && It->IsInViewport()) { Page=*It; break; }
            if (!Page) return true;
            FString Folder;
            const bool bShots=FParse::Value(FCommandLine::Get(),TEXT("LobbyMapShots="),Folder);
            if (Page->Shown<1)
            {
                if (!Page->PipasArt) return Finish(false,TEXT("missing travel paintings"));
                if (Page->Shown<.4f) return true;
                if (!bSawLoading && bShots) FScreenshotRequest::RequestScreenshot(Folder/TEXT("loading.png"),true,false);
                bSawLoading=true;
                return true;
            }
            if (!bSawLoading) return Finish(false,TEXT("map loading screen skipped"));
            if (!Page->Map.bSpots) return true;
            if (!bPicked)
            {
                Page->Press(EKeys::One);
                bPicked=true;
                if (bShots) FScreenshotRequest::RequestScreenshot(Folder/TEXT("choice.png"),true,false);
                return true;
            }
            const FGeometry& Geo=Page->GetCachedGeometry();
            const FVector2D Size=Geo.GetLocalSize();
            const FVector2D Point=Geo.LocalToAbsolute(Size*.5+FVector2D(0,315)*FMath::Min(Size.X/1280,Size.Y/720));
            const TSet<FKey> Buttons;
            Page->NativeOnMouseButtonDown(Geo,FPointerEvent(0,Point,Point,Buttons,EKeys::LeftMouseButton,0,FModifierKeysState()));
            if (Page->Map.Entering!=PryorsWorldMap::Twin) return Finish(false,TEXT("entry button failed"));
            UE_LOG(LogTemp,Display,TEXT("LOBBY_TRAVEL loading and entry button PASS"));
            bTraveling=true;
            return true;
        }
        const auto Result=PryorsWorldMap::Tick(Map,true,Dt);
        if (Result!=PryorsWorldMap::EResult::None)
        {
            bTraveling=true;
            PryorsMapTravel::Carry(*PC,Map,Result,0,[] { return static_cast<PryorsWorldMap::FMap*>(nullptr); });
        }
        return true;
    }
};

namespace
{
FAutoConsoleCommand LobbySafeTest(TEXT("Pryors.TestLobbySafe"),TEXT("Shots, damage and the way out of the Pipas yard."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe=FPryorsLobbySafeProbe()](float) mutable
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay()) return true;
            auto* Lobby=World->GetAuthGameMode<APryorsLobbyMode>();
            auto* State=World->GetGameState<APryorsGameState>();
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Lobby || !State || !PC || !Runner || World->GetTimeSeconds()<2) return true;
            return Probe.Tick(*World,*Lobby,*State,*PC,*Runner);
        }),0.1f);
    }));
FAutoConsoleCommand LobbyTravelTest(TEXT("Pryors.TestLobbyTravel"),TEXT("Drive from Pipas to Porto/Gaia and check the same car and its appearance."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe=FPryorsLobbyTravelProbe()](float Dt) mutable
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay()) return true;
            // The map consumes frame delta, so dispatch every frame even at uncapped test rates.
            return Probe.Tick(*World,Dt);
        }));
    }));
}
#endif
