#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class APryorsPlayerState;

// Civilian, bandit and police in one place. Owner: B1. The role stays in APryorsPlayerState::Profile:
// Civil without the mask, Thief with it, Police on duty. A change is made on the server only.
namespace PryorsRoles
{
    inline constexpr double MaskSeconds=2.;
    inline constexpr int32 ArrestPay=450, PlayersPerOfficer=4, SalaryPay=5000, SalarySeconds=1800, IdleSeconds=300;
    inline constexpr int32 HarmPenalty=5, KillPenalty=25, HarmCooldown=60;

    constexpr int32 ReputationLoss(bool bKilled,double SinceLastHarm)
    {
        return bKilled ? KillPenalty : SinceLastHarm>=HarmCooldown ? HarmPenalty : 0;
    }

    // The active rules allow every player to join the police.
    constexpr int32 PoliceSlots(int32 Players) { return Players > 0 ? Players : 1; }
    // Fixed payment per arrest.
    constexpr int32 ArrestReward(int64) { return ArrestPay; }
    // Local choice made at the police station of the lobby. The server decides on arrival whether there is a place.
    bool Enlisted();
    void SetEnlisted(bool bEnlisted);

    // The TestZone and the Alpha-Tester rooms: full kit, no mask needed, nothing saved.
    bool FreeRules(const UWorld* World);
    // Firing, throwing, robbing shops and opening loot containers. Always true under free rules.
    bool CanUseWeapons(const APryorsCharacter& Runner);
    bool CanRob(const APryorsCharacter& Runner);
    bool Masked(const APryorsPlayerState& State);
    // Server. False when the runner is police, already masked or outside the Bay.
    bool PutMask(APryorsCharacter& Runner);
    // Server. A player hurt or knocked out another one. Takes reputation when the victim is a civilian.
    void Harmed(APryorsCharacter& Attacker,APryorsCharacter& Victim,bool bKilled);
}
