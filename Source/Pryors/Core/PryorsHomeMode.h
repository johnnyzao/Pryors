#pragma once

#include "CoreMinimal.h"
#include "PryorsCity.h"
#include "PryorsGameMode.h"
#include "Plantation/PryorsPlantationFloor.h"
#include "PryorsRaid.h"
#include "PryorsHomeAudio.h"
#include "PryorsHomeMode.generated.h"

// My Base plays with the kit and the rules of the TestZone (FPryorsBlock with bHome), on the street of walled plots.
UCLASS()
class APryorsHomeMode : public APryorsGameMode
{
    GENERATED_BODY()
public:
    FPryorsPlantationFloor PlantationFloor;
    // Practice only: an empty test plot of the street.
    FPryorsRaid Raid;
    // Guards hired for the plot of the player.
    FPryorsGuards Guards;
    APryorsHomeMode();
    static void Travel(UObject* Context);
    // Nobody dies in My Base: the raid says what happens to whoever runs out of health. False in every other mode.
    static bool Fell(class APryorsCharacter& Body);
    // A trial raid is running: it lends its own two weapons, and the kit of the visit waits.
    static bool Raiding(const UWorld* World);
    // Where the free practice kit exists: the TestZone and My Base.
    static bool Practice(const UWorld* World);
    // Lowest height a car stands on. The street of My Base goes below zero, because the own yard is the zero.
    static double LowestRoad(const UWorld* World);
    // The profile saved on this computer. The wallet of the controller only holds the practice kit.
    PryorsCity::FBase HomeAccount;
    virtual void InitGameState() override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    bool UseFurnishings();
    virtual void RestartPlayer(AController* Player) override;
    virtual void Tick(float Dt) override;
    virtual void ResetRunner(APryorsCharacter* Player,bool bNewLife=false) override;
    virtual void Eliminate(APryorsCharacter* Victim,bool bArrest=false) override;
    virtual void Fall(APryorsCharacter* Victim) override;

private:
    void TickBills(class APryorsPlayerController& PC);
    FPryorsHomeAudio Audio;
    bool bFurnishingsReady=false;
    bool bWalletRead=false;
    double NextPay=0;
};
