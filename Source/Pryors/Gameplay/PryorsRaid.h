#pragma once

#include "CoreMinimal.h"
#include "Plantation/PryorsPlantationStations.h"
#include "PryorsGuards.h"
#include "PryorsHack.h"
#include "PryorsOwner.h"
#include "PryorsRaidLoot.h"
#include "PryorsRaidRules.h"

class AHUD;
class APryorsPlayerController;
class APawn;
class UCanvas;
class UAudioComponent;

// The trial raid of My Base: one player against a test plot and its guards. Nothing is won and nothing is lost.
struct FPryorsRaid
{
    using ESpot=PryorsRaidRules::ESpot;

    bool IsOn() const { return bOn; }
    // The hacking panel takes the keys.
    bool Modal() const { return bHacking; }
    // The reload key has something to do here.
    bool HoldsReload() const { return bOn && bFocus && Extra(Focus).How!=PryorsRaidRules::EHow::None; }
    // A guard falls for good. The raider only loses the raid.
    void Fell(APryorsCharacter& Body);
    FPryorsGuards Guards;
    FPryorsOwner Owner;
    void Start(APryorsPlayerController& PC,int32 Phase,int32 Late=0,int32 Box=0);
    void Stop(APryorsPlayerController& PC);
    void Tick(APryorsPlayerController& PC,float Dt,bool bBusy);
    // The path of a bullet, in the world. True when it broke a camera.
    bool Shot(const APryorsCharacter& Runner,const FVector& From,const FVector& To);
    void Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;

    // A place of the plot that can be used, in metres of the plot.
    struct FSpotAt { ESpot Spot=ESpot::Gate; int32 Index=0; FVector At=FVector::ZeroVector; };
    static TArray<FSpotAt> Spots(const PryorsRaidRules::FRaid& State,const PryorsRaidLoot::FHaul& Taken);
    // The same for the plantation under the plot, where the room is the one of My Base.
    static TArray<FSpotAt> Under(const PryorsRaidLoot::FHaul& Taken,const PryorsPlantation::FStations& Room,const FTransform& Plot);
    // Where a raider stands after climbing out, in metres of the plot: hatch and grate.
    static FVector Out(int32 Kind,bool bGrate);

private:
    friend struct FPryorsHomeKitProbe;
    friend struct FPryorsHouseAudioProbe;
    // What each key does here: the quiet way, and the cables or leaving.
    PryorsRaidRules::FWay Main(const FSpotAt& At) const;
    PryorsRaidRules::FWay Extra(const FSpotAt& At) const;
    void Refill(APryorsPlayerController& PC);
    void Look(APryorsPlayerController& PC,const FVector& Feet);
    void Pick(APryorsPlayerController& PC,const FVector& Feet);
    void OpenHack(APryorsPlayerController& PC);
    void CloseHack(APryorsPlayerController& PC);
    void DropHack(APryorsPlayerController& PC);
    void TickHack(APryorsPlayerController& PC,float Dt);
    void Work(APryorsPlayerController& PC,float Dt);
    void Redraw(UWorld& World);

    PryorsRaidRules::FRaid Raid;
    PryorsRaidLoot::FHaul Haul;
    FVector Boot=FVector::ZeroVector;
    PryorsHack::FDial Dial;
    // When the next firewall can be hacked.
    double NextDial=0;
    // Last press on the gate box, for its lights.
    double FlashUntil=0;
    bool bFlashHit=false;
    // The gate that is heard running, and whether it already stopped.
    TWeakObjectPtr<UAudioComponent> GateSound;
    int32 GateStep=0;
    void TickGate(UWorld& World);
    FTransform Frame;
    FSpotAt Focus;
    bool bOn=false,bFocus=false,bHacking=false,bSecond=false,bBelow=false,bCar=false,bAway=false,bBeaten=false;
    // Active timed/continuous raid interaction started by a single press.
    bool bWorking=false;
    ESpot WorkSpot=ESpot::Gate;
    int32 WorkIndex=0;
    // Both keys have to be let go before the next action.
    bool bSpent=false;
    float Held=0;
    uint64 HackFrame=0;
    // Mistakes of a hack that was left halfway, and until when they are remembered.
    TMap<int32,TPair<double,int32>> Left;
    uint32 Drawn=0;
    double LastLook=0,NextLook=0,DoneUntil=0;
    int32 DoneWarnings=0;
    double DoneSeconds=0,DoneFirst=-1;
    int32 DoneMoney=0,DoneObjects=0,DoneBehind=0;
    int32 DoneGuards=0;
    bool bDoneAway=false,bDoneKey=false,bDoneBeaten=false,bDoneFree=false;
    FPryorsOwner::EState DoneOwner=FPryorsOwner::EState::Away;
    TWeakObjectPtr<APawn> Suspended;
};
