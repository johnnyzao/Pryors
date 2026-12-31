#if !UE_BUILD_SHIPPING
#include "CoreMinimal.h"
#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

// Real input on the guest, ordinary car replication and an independent listener on the host.
struct FLotFourVehicleTest
{
    TWeakObjectPtr<APryorsCar> Car;
    TWeakObjectPtr<AActor> Ramp;
    int32 Step=0;
    double Since=0.;
    bool bPressed=false,bSirenPressed=false;
    int32 LastModel=0;
    const FVector Spot=FPryorsBlock::Origin+FVector(2094.,8175.,73.);

    void Client(APryorsPlayerController& PC,APryorsCharacter& Me,double Now)
    {
        auto* Vehicle=Me.Ride.Get();
        const int32 Model=Vehicle && Vehicle->Driver==&Me ? Vehicle->FleetIndex() : 0;
        if (LastModel!=Model) { LastModel=Model; Since=Now; }
        const bool bSiren=Model==APryorsCar::KarsenVariant && Now-Since>2.2 && Now-Since<2.5;
        if (bSiren!=bSirenPressed)
        {
            bSirenPressed=bSiren;
            PC.InputKey(FInputKeyEventArgs::CreateSimulated(PryorsKeys::Get(EPryorsAction::Siren),
                bSiren ? IE_Pressed : IE_Released,bSiren ? 1.f : 0.f));
        }
        const bool bWanted=Now-Since>.5 && ((Model==APryorsCar::ProxityVariant && Now-Since<2.6) || Model==8);
        if (bWanted==bPressed) return;
        bPressed=bWanted;
        PC.InputKey(FInputKeyEventArgs::CreateSimulated(PryorsKeys::Get(EPryorsAction::Horn),
            bWanted ? IE_Pressed : IE_Released,bWanted ? 1.f : 0.f));
        UE_LOG(LogTemp,Display,TEXT("LOT4_VEHICLE input model=%d pressed=%d"),Model,int32(bWanted));
    }

    void Fail(const TCHAR* What)
    {
        UE_LOG(LogTemp,Error,TEXT("LOT4_VEHICLE FAIL step=%d %s"),Step,What);
        Step=-1;
    }

    void Server(UWorld& World,APryorsCharacter& Host,APryorsCharacter& Guest)
    {
        const double Now=World.GetTimeSeconds();
        if (!Since) Since=Now;
        const double Age=Now-Since;
        if (Age>15.) return Fail(TEXT("timeout"));
        if (Step==0)
        {
            if (Age<4.) return;
            Car=World.SpawnActor<APryorsCar>(Spot,FRotator::ZeroRotator);
            if (!Car.IsValid() || !Car->SelectFleetCar(APryorsCar::ProxityVariant)) return Fail(TEXT("spawn"));
            Car->SetGarageHome(Spot);
            Car->Park();
            Host.SetActorLocation(Spot+FVector(0,320,25),false,nullptr,ETeleportType::TeleportPhysics);
            Guest.SetActorLocation(Spot+FVector(0,-320,25),false,nullptr,ETeleportType::TeleportPhysics);
            UE_LOG(LogTemp,Display,TEXT("LOT4_VEHICLE ready at=%s"),*Spot.ToString());
        }
        auto* V=Car.Get();
        if (!V) return Fail(TEXT("car lost"));
        const auto Seat=[&](APryorsCharacter& Rider,uint8 Index)
        {
            Rider.Ride=V;
            Rider.RideSeat=Index;
            if (!Index) V->TakeWheel(&Rider);
            Rider.ForceNetUpdate();
            V->ForceNetUpdate();
        };
        const auto Change=[&](int32 Model)
        {
            if (Guest.Ride) Guest.Dismount(true);
            V->Park();
            return V->SelectFleetCar(Model);
        };
        switch (Step)
        {
        case 0: break;
        case 1:
            if (Age<1.) return;
            Seat(Guest,0);
            Seat(Host,1);
            Host.ServerVehicleHorn(V,true);
            if (V->bHornActive) return Fail(TEXT("passenger horn"));
            break;
        case 2:
            if (!V->bHornActive) return;
            Host.ServerVehicleHorn(V,false);
            if (!V->bHornActive) return Fail(TEXT("passenger muted driver"));
            break;
        case 3:
            if (V->bHornActive) return;
            if (Age<1.6) return Fail(TEXT("hold expired"));
            Guest.ServerHatch();
            break;
        case 4:
        case 7:
            if (V->OpenAngle<67.9f || Age<1.25) return;
            Guest.ServerHatch();
            break;
        case 5:
            if (V->OpenAngle>0 || Age<1.1) return;
            Host.Dismount(true);
            if (!Change(APryorsCar::IronhornVariant)) return Fail(TEXT("truck"));
            Seat(Guest,0);
            break;
        case 6:
            if (Age<1.) return;
            Guest.ServerHatch();
            break;
        case 8:
            if (V->OpenAngle>0 || Age<1.1) return;
            if (!Change(8)) return Fail(TEXT("bike"));
            Seat(Guest,0);
            break;
        case 9:
            if (!V->bHornActive) return;
            break;
        case 10:
            if (Age<1.) return;
            Guest.Dismount(false);
            if (Guest.Ride || V->bHornActive) return Fail(TEXT("parked exit"));
            break;
        case 11:
            if (Age<1.) return;
            // The first drop is upright and quiet. The second meets a bank, fairing first.
            V->Stand(Spot+FVector(0,0,85),0.);
            V->StartBankedFlightForTest();
            break;
        case 12:
        {
            if (Age<1.4 || V->IsAirborne()) return;
            auto* Fixture=World.SpawnActor<AActor>();
            if (!Fixture) return Fail(TEXT("road"));
            Ramp=Fixture;
            auto* Surface=NewObject<UBoxComponent>(Fixture);
            Fixture->SetRootComponent(Surface);
            Surface->SetBoxExtent(FVector(300,140,10));
            Surface->SetCollisionProfileName(TEXT("BlockAll"));
            Surface->SetWorldLocationAndRotation(Spot+FVector(0,0,165),FRotator(0,0,32));
            Surface->RegisterComponent();
            V->Stand(Spot+FVector(0,0,310),0.);
            V->StartBankedFlightForTest();
            break;
        }
        case 13:
        {
            if (Age<1.3 || V->IsAirborne()) return;
            if (V->GetActorLocation().Z<Spot.Z+180.) return Fail(TEXT("missed bank"));
            if (Ramp.IsValid()) Ramp->Destroy();
            if (!Change(APryorsCar::KoukiVariant)) return Fail(TEXT("workshop car"));
            V->SetOwner(Host.GetController());
            FKoukiBuild Saved;
            Saved.Preset(1);
            if (!V->InstallWorkshop(Saved)) return Fail(TEXT("save restore"));
            V->HoldForWorkshop(Host.GetController());
            if (!V->WorkshopOperator.IsValid() || !V->InstallWorkshop(Saved)) return Fail(TEXT("unchanged build"));
            Saved.Preset(2);
            if (!V->PreviewWorkshop(Saved)) return Fail(TEXT("paint preview"));
            Saved.Rim=99;
            if (V->InstallWorkshop(Saved)) return Fail(TEXT("invalid build"));
            break;
        }
        case 14:
        {
            if (Age<1.) return;
            auto Build=V->InstalledWorkshop;
            Build.Preset(2);
            if (!V->InstallWorkshop(Build)) return Fail(TEXT("paint"));
            break;
        }
        case 15:
        {
            if (Age<.8) return;
            auto Build=V->InstalledWorkshop;
            Build.Rim=1;
            if (!V->InstallWorkshop(Build)) return Fail(TEXT("wheels"));
            V->HoldForWorkshop(nullptr);
            break;
        }
        case 16:
            if (Age<.8) return;
            V->ApplyIntegrity(0,false);
            break;
        case 17:
            if (Age<.8) return;
            if (V->bBurnt || V->FireVoice.IsValid()) return Fail(TEXT("smoke only"));
            V->ApplyIntegrity(0,true);
            break;
        case 18:
            if (Age<1.7) return;
            if (!V->FireVoice.IsValid()) return Fail(TEXT("burning"));
            V->Park();
            break;
        case 19:
            if (Age<1.) return;
            if (V->FireVoice.IsValid() || V->HornVoice.IsValid()) return Fail(TEXT("stuck loop"));
            if (!Change(APryorsCar::KarsenVariant)) return Fail(TEXT("police car"));
            V->SetOwner(nullptr); // The workshop left it with the host.
            Seat(Guest,0);
            Seat(Host,1);
            Host.ServerVehicleSiren(V);
            if (V->bSiren) return Fail(TEXT("passenger siren"));
            break;
        case 20:
            // One press of the guest turns on the bar and the sound, and they stay without the key.
            if (Age<4.) return;
            if (V->Driver!=&Guest) return Fail(TEXT("police driver"));
            if (!V->bSiren || !V->bBarLit || !V->SirenVoice.IsValid()) return Fail(TEXT("siren"));
            Guest.Dismount(false);
            Host.Dismount(true);
            break;
        case 21:
            if (Age<1.) return;
            if (V->bSiren || V->bBarLit || V->SirenVoice.IsValid()) return Fail(TEXT("siren without driver"));
            UE_LOG(LogTemp,Display,TEXT("LOT4_VEHICLE PASS"));
            Step=-1;
            return;
        }
        UE_LOG(LogTemp,Display,TEXT("LOT4_VEHICLE step=%d model=%d at=%s"),Step,V->FleetIndex(),*V->GetActorLocation().ToString());
        ++Step;
        Since=Now;
    }

    static void Tick(UWorld* W,ELevelTick,float)
    {
        static FLotFourVehicleTest Test;
        if (!W || Test.Step<0 || !W->IsGameWorld() || !W->GetMapName().EndsWith(TEXT("TestZone"))) return;
        auto* PC=Cast<APryorsPlayerController>(W->GetFirstPlayerController());
        auto* Me=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Me || !PC->FieldReady()) return;
        if (W->GetNetMode()==NM_Client) return Test.Client(*PC,*Me,W->GetTimeSeconds());
        if (W->GetNetMode()!=NM_ListenServer) return;
        for (auto It=W->GetPlayerControllerIterator();It;++It)
        {
            auto* Other=Cast<APryorsPlayerController>(It->Get());
            auto* Guest=Other && Other!=PC && Other->FieldReady() ? Cast<APryorsCharacter>(Other->GetPawn()) : nullptr;
            if (Guest) return Test.Server(*W,*Me,*Guest);
        }
    }
};

static FDelayedAutoRegisterHelper RegisterLotFourVehicles(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
{
    if (FParse::Param(FCommandLine::Get(),TEXT("LotFourVehicles")))
        FWorldDelegates::OnWorldPostActorTick.AddStatic(&FLotFourVehicleTest::Tick);
});
#endif
