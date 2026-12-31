#include "PryorsCar.h"
#include "LotFourAudio.h"
#include "PryorsAdminMenu.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "PryorsSeats.h"
#include "PryorsArc.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

void APryorsCharacter::ServerVehicleHorn_Implementation(APryorsCar* Vehicle,bool bHeld)
{
    if (IsValid(Vehicle) && Ride==Vehicle && RideSeat==0 && Vehicle->Driver==this)
        Vehicle->SetVehicleHorn(*this,bHeld);
}

void APryorsCharacter::ServerVehicleSiren_Implementation(APryorsCar* Vehicle)
{
    if (IsValid(Vehicle) && Ride==Vehicle && RideSeat==0 && Vehicle->Driver==this) Vehicle->ToggleSiren(*this);
}

void APryorsCar::ToggleSiren(APryorsCharacter& Source)
{
    if (!HasAuthority() || Driver!=&Source || !IsGarageCar(FleetVariant) || IsCivilianCar(FleetVariant)) return;
    const double Now=GetWorld()->GetTimeSeconds();
    if (Now<SirenNext || !Running() || Source.Out() || Source.Downed() || !AllowsOccupant(Source)) return;
    SirenNext=Now+.2;
    bSiren=!bSiren;
    ForceNetUpdate();
}

void APryorsCar::ReleaseHorn()
{
    HornDriver.Reset();
    bLocalHorn=false;
    if (!bHornActive) return;
    bHornActive=false;
    ForceNetUpdate();
}

void APryorsCar::SetVehicleHorn(APryorsCharacter& Source,bool bHeld)
{
    if (!HasAuthority() || Driver!=&Source) return;
    if (!bHeld) { ReleaseHorn(); return; }
    if (!Running() || Source.Out() || Source.Downed() || !AllowsOccupant(Source)) return;
    const double Now=GetWorld()->GetTimeSeconds();
    if (!bHornActive)
    {
        if (Now<HornNextStart) return;
        HornNextStart=Now+.12;
        HornDriver=&Source;
        bHornActive=true;
        ForceNetUpdate();
    }
    HornExpires=Now+1.5;
}

void APryorsCar::UpdateVehicleAudio()
{
    const double Now=GetWorld()->GetTimeSeconds();
    const bool bAtWheel=IsValid(Driver) && Driver->Ride==this && Driver->RideSeat==0 &&
        Running() && !Driver->Out() && !Driver->Downed();
    if (HasAuthority() && bHornActive && (!bAtWheel || Driver!=HornDriver.Get() ||
        Now>=HornExpires || !AllowsOccupant(*Driver))) ReleaseHorn();
    // Without a driver, or on another model, the car goes quiet and dark.
    if (HasAuthority() && bSiren && (!bAtWheel || IsCivilianCar(FleetVariant)))
    {
        bSiren=false;
        ForceNetUpdate();
    }
    if (GetNetMode()==NM_DedicatedServer) return;

    // Sample the driver's own key map. Keep these messages independent of the driving replay queue.
    auto* PC=bAtWheel && Driver->IsLocallyControlled() ? Cast<APryorsPlayerController>(Driver->GetController()) : nullptr;
    const bool bKeys=PC && !PC->SettingsOpen() && !PC->MapOpen() && !PC->FieldOpen() && !PC->Trading() &&
        !PC->bRoomOpen && !(PC->Admin && PC->Admin->bOpen) && !PryorsSeats::IsOpen(*Driver);
    const bool bHeld=bKeys && PryorsKeys::Down(PC,EPryorsAction::Horn);
    const bool bSirenHeld=bKeys && LightBar && LightBar->GetStaticMesh() && PryorsKeys::Down(PC,EPryorsAction::Siren);
    if (bSirenHeld && !bSirenKey) Driver->ServerVehicleSiren(this);
    bSirenKey=bSirenHeld;
    if (PC && (bHeld!=bLocalHorn || (bHeld && Now>=HornRefreshAt)))
    {
        Driver->ServerVehicleHorn(this,bHeld);
        HornRefreshAt=Now+.4;
    }
    bLocalHorn=bHeld;

    auto Voice=[this,Now](TWeakObjectPtr<UAudioComponent>& Component,double& Retry,bool bWanted,
                           LotFourAudio::ECue Event,const FVector& Offset)
    {
        if (!bWanted)
        {
            if (Component.IsValid()) LotFourAudio::Stop(Component.Get());
            Component.Reset();
            Retry=0.;
        }
        else if (!Component.IsValid() && Now>=Retry)
        {
            Component=LotFourAudio::Loop(*CabinFrame(),Event,Offset);
            Retry=Now+.25;
        }
    };
    const bool bSoundHorn=PC ? bHeld : bHornActive && Running();
    if (bSoundHorn || HornVoice.IsValid())
        Voice(HornVoice,RetryHornAt,bSoundHorn,IsMotorcycle() ? LotFourAudio::BikeHorn : LotFourAudio::CarHorn,
            FVector(CollisionExtent().X*.8,0.,IsMotorcycle() ? 70. : 53.));
    if (bSiren || SirenVoice.IsValid())
        Voice(SirenVoice,RetrySirenAt,bSiren && Running(),LotFourAudio::PoliceSiren,FVector(-12.,0.,80.));
    if (bSiren) FPryorsArc::Emit(*this,EPryorsCue::Siren,GetActorLocation(),20000.f);
    bool bLit=bSiren;
#if !UE_BUILD_SHIPPING
    static const bool bShow=FParse::Param(FCommandLine::Get(),TEXT("InspectSiren"));
    bLit|=bShow;
#endif
    // The material flashes by itself. Here it only learns that the bar is on.
    if (LightBar && bLit!=bBarLit)
    {
        bBarLit=bLit;
        LightBar->SetCustomPrimitiveDataFloat(0,bLit ? 1.f : 0.f);
    }
    if (bBurnt || FireVoice.IsValid())
        Voice(FireVoice,RetryFireAt,bBurnt && !IsMotorcycle(),LotFourAudio::Fire,FVector(128.*EngineEnd(),0.,75.));
}

void APryorsCar::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (HornVoice.IsValid()) LotFourAudio::Stop(HornVoice.Get());
    if (FireVoice.IsValid()) LotFourAudio::Stop(FireVoice.Get());
    if (SirenVoice.IsValid()) LotFourAudio::Stop(SirenVoice.Get());
    Super::EndPlay(EndPlayReason);
}

void APryorsCar::VehicleContactSound_Implementation(uint8 Event,FVector_NetQuantize10 At)
{
    if (GetNetMode()!=NM_DedicatedServer) LotFourAudio::Play(*this,Event,At);
}
