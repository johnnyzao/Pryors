#include "KillContracts.h"

#include "HeistMissions.h"
#include "PryorsCharacter.h"
#include "PryorsPlayerState.h"
#include "PryorsAlpha.h"

namespace PryorsKillContracts
{
    namespace
    {
        FString AccountId(const APryorsCharacter& Character)
        {
            const auto* State=Character.GetPlayerState<APryorsPlayerState>();
            if (!State) return {};
            return State->SocialPlayerId.IsEmpty() ? State->ExpectedPlayer : State->SocialPlayerId;
        }

        bool Eligible(const APryorsCharacter& Killer,const APryorsCharacter& Victim,
            const FString& KillerId,const FString& VictimId)
        {
            return Killer.HasAuthority() && Victim.HasAuthority() &&
                !Killer.IsBot() && !Victim.IsBot() &&
                &Killer!=&Victim && !PryorsAlpha::IsPracticeTarget(Victim) &&
                !Killer.SquadMate(Victim) &&
                !KillerId.IsEmpty() && !VictimId.IsEmpty() && KillerId!=VictimId;
        }
    }

    const TCHAR* Name(int Id)
    {
        const auto* Definition=Find(Id);
        return Definition ? Definition->Title : TEXT("");
    }

    const TCHAR* Detail(int Id)
    {
        const auto* Definition=Find(Id);
        return Definition ? Definition->Description : TEXT("");
    }

    void Record(UHeistMissions* Board,const APryorsCharacter& Killer,
        const APryorsCharacter& Victim,const FPryorsKillCredit& Credit)
    {
        if (!Board) return;
        const int32 Id=Board->ContractId();
        const auto* Definition=Find(Id);
        if (!Definition) return;

        const FString KillerId=AccountId(Killer);
        const FString VictimId=AccountId(Victim);
        if (!Eligible(Killer,Victim,KillerId,VictimId) ||
            !Matches(Id,Credit.bHead,Credit.bSmoke,Credit.bBlind)) return;

        Board->ContractProgress(VictimId,Definition->Goal);
    }
}

static_assert(PryorsKillContracts::Goal(19)==3);
static_assert(PryorsKillContracts::Goal(20)==2);
static_assert(PryorsKillContracts::Goal(21)==1);
static_assert(!PryorsKillContracts::Matches(19,false,true,true));
static_assert(PryorsKillContracts::Matches(20,false,true,false));
static_assert(PryorsKillContracts::Matches(21,false,false,true));
