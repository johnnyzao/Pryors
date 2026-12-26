#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING && __has_include("PryorsLobbyMode.h") && __has_include("PryorsYardGames.h")
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "UnrealClient.h"

struct FPryorsLobbyCarProbe
{
    static void Release(APryorsLobbyMode& Mode,APryorsPlayerController& PC) { Mode.ReleasePlayer(PC); }
    static int32 Bay(const APryorsLobbyMode& Mode,APryorsPlayerController& PC)
    {
        return Mode.ReservedBays.FindRef(TWeakObjectPtr<APryorsPlayerController>(&PC));
    }
    static int32 CarsOwned(UWorld& World,const APryorsPlayerController& PC,APryorsCar** Found=nullptr)
    {
        int32 Count=0;
        for (TActorIterator<APryorsCar> It(&World);It;++It)
            if (It->GetOwner()==&PC) { ++Count; if (Found) *Found=*It; }
        return Count;
    }
    static void Finish(bool bPassed,const TCHAR* Why)
    {
        if (bPassed) { UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR PASS %s"),Why); }
        else { UE_LOG(LogTemp,Error,TEXT("LOBBY_CAR FAIL %s"),Why); }
        FPlatformMisc::RequestExit(false);
    }
};

namespace
{
FAutoConsoleCommand LobbyCarTest(TEXT("Pryors.TestLobbyCar"),TEXT("Exercise the Pipas car machine in a temporary lobby world."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([ShotStep=0](float) mutable
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay()) return true;
            auto* Lobby=World->GetAuthGameMode<APryorsLobbyMode>();
            auto* State=World->GetGameState<APryorsGameState>();
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Lobby || !State || !State->bLobby || !PC || !Runner) return true;

            if (ShotStep>0)
            {
                FString Folder;
                FParse::Value(FCommandLine::Get(),TEXT("LobbyChevronShots="),Folder);
                if (ShotStep==1 || ShotStep==25 || ShotStep==38)
                {
                    Runner->SetActorLocation(FVector(580,750,100),false,nullptr,ETeleportType::TeleportPhysics);
                    PC->SetControlRotation(FRotator(-6,ShotStep==1 ? 0 : ShotStep==25 ? 103 : -106,0));
                }
                if (ShotStep==23 || ShotStep==36 || ShotStep==49)
                    FScreenshotRequest::RequestScreenshot(Folder/(ShotStep==23 ? TEXT("parked.png") : ShotStep==36 ? TEXT("left.png") : TEXT("right.png")),true,false);
                if (++ShotStep<53) return true;
                FPryorsLobbyCarProbe::Finish(true,TEXT("distinct bays, repeat, occupancy, release and marker views"));
                return false;
            }
            const FVector Machine=PryorsMatine::Point(PryorsMatinePlan::CarMachine.X,
                PryorsMatinePlan::CarMachine.Y,1.0);
            Runner->SetActorLocation(Machine-FVector(120,0,0),false,nullptr,ETeleportType::TeleportPhysics);
            PC->SetControlRotation((Machine-Runner->GetActorLocation()).Rotation());
            const auto* Link=World->GetGameInstance()->GetSubsystem<UPryorsConnection>();
            const int32 Model=APryorsCar::GarageSelection(Link ? Link->LastGarageCar : APryorsCar::DefaultCar);
            const int32 Coat=Link ? Link->LastGarageCoat : 0;
            const int32 Skin=UPryorsConnection::CarSkin(Model);
            PC->ServerLobbyUse(Model,Coat,Skin);
            APryorsCar* First=nullptr;
            if (FPryorsLobbyCarProbe::CarsOwned(*World,*PC,&First)!=1 || !First)
            { return true; }
            if (First->FleetIndex()!=Model)
            { FPryorsLobbyCarProbe::Finish(false,TEXT("machine delivered the wrong selected car")); return false; }
            const int32 FirstBay=FPryorsLobbyCarProbe::Bay(*Lobby,*PC);

            PC->ServerLobbyUse(Model,Coat,Skin);
            APryorsCar* Repeated=nullptr;
            if (FPryorsLobbyCarProbe::CarsOwned(*World,*PC,&Repeated)!=1 || Repeated!=First ||
                FPryorsLobbyCarProbe::Bay(*Lobby,*PC)!=FirstBay)
            { FPryorsLobbyCarProbe::Finish(false,TEXT("repeat request replaced the player car or bay")); return false; }

            First->TakeWheel(Runner);
            Runner->Ride=First;
            Lobby->RequestCar(*PC,Model,Coat,Skin);
            const bool bOccupied=PC->CityMessage==TEXT("Your car is occupied") &&
                FPryorsLobbyCarProbe::CarsOwned(*World,*PC)==1;
            First->TakeWheel(nullptr);
            Runner->Ride=nullptr;
            if (!bOccupied)
            { FPryorsLobbyCarProbe::Finish(false,TEXT("occupied car accepted a repeat request")); return false; }

            auto* SecondPC=World->SpawnActor<APryorsPlayerController>();
            auto* ThirdPC=World->SpawnActor<APryorsPlayerController>();
            auto* FourthPC=World->SpawnActor<APryorsPlayerController>();
            if (!SecondPC || !ThirdPC || !FourthPC)
            { FPryorsLobbyCarProbe::Finish(false,TEXT("could not create temporary server controllers")); return false; }
            Lobby->RequestCar(*SecondPC,Model,Coat,Skin);
            const int32 SecondBay=FPryorsLobbyCarProbe::Bay(*Lobby,*SecondPC);
            if (SecondBay<0 || SecondBay==FirstBay)
            { FPryorsLobbyCarProbe::Finish(false,TEXT("two players shared a bay")); return false; }

            const FTransform Blocked=PryorsMatine::Bay(2);
            Runner->SetActorLocation(Blocked.GetLocation()+FVector(0,0,100),false,nullptr,ETeleportType::TeleportPhysics);
            Lobby->RequestCar(*ThirdPC,Model,Coat,Skin);
            const int32 ThirdBay=FPryorsLobbyCarProbe::Bay(*Lobby,*ThirdPC);
            if (ThirdBay==2 || ThirdBay<0)
            { FPryorsLobbyCarProbe::Finish(false,TEXT("delivery selected a bay occupied by a player")); return false; }

            FPryorsLobbyCarProbe::Release(*Lobby,*SecondPC);
            Lobby->RequestCar(*FourthPC,Model,Coat,Skin);
            const bool bReleased=FPryorsLobbyCarProbe::Bay(*Lobby,*FourthPC)==SecondBay;
            FString CaptureFolder;
            if (bReleased && FParse::Value(FCommandLine::Get(),TEXT("LobbyChevronShots="),CaptureFolder))
            {
                ShotStep=1;
                return true;
            }
            FPryorsLobbyCarProbe::Finish(bReleased,bReleased ? TEXT("distinct bays, repeat, occupancy and release") :
                TEXT("released bay was not available to the next player"));
            return false;
        }),0.1f);
    }));
}
#endif
