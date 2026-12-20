#include "PryorsRoles.h"
#include "PryorsAlpha.h"
#include "PryorsCharacter.h"
#include "PryorsCity.h"
#include "PryorsPlayerState.h"
#include "Engine/World.h"

static_assert(PryorsRoles::PoliceSlots(24)==24 && PryorsRoles::ArrestReward(50000)==450 && PryorsRoles::SalaryPay==5000);

namespace { bool bWantsPolice=false; }
bool PryorsRoles::Enlisted() { return bWantsPolice; }
void PryorsRoles::SetEnlisted(bool bEnlisted) { bWantsPolice=bEnlisted; }

// Contract only. B1 replaces these bodies and keeps the signatures.
bool PryorsRoles::FreeRules(const UWorld* World)
{
    static const FName TestZone(TEXT("/Game/Pryors/Maps/TestZone"));
    return World && World->GetOutermost()->GetFName()==TestZone;
}

bool PryorsRoles::CanUseWeapons(const APryorsCharacter& Runner)
{
    const auto* State=Runner.GetPlayerState<APryorsPlayerState>();
    return FreeRules(Runner.GetWorld()) || (State && State->Profile!=PryorsCity::Civil);
}

bool PryorsRoles::CanRob(const APryorsCharacter& Runner)
{
    const auto* State=Runner.GetPlayerState<APryorsPlayerState>();
    return FreeRules(Runner.GetWorld()) || (State && Masked(*State));
}

bool PryorsRoles::Masked(const APryorsPlayerState& State) { return State.Profile==PryorsCity::Thief; }
bool PryorsRoles::PutMask(APryorsCharacter&) { return false; }
void PryorsRoles::Harmed(APryorsCharacter&,APryorsCharacter&,bool) {}
