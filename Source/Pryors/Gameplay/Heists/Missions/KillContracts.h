#pragma once

#include "CoreMinimal.h"

// Server-side kill contracts for the thief's PvP missions.
// IDs are kept in the same range as UHeistMissions.
class APryorsCharacter;
class UHeistMissions;
struct FPryorsKillCredit;

namespace PryorsKillContracts
{
    enum class EMethod : unsigned char { Headshot, ThroughSmoke, WhileBlinded };

    struct FDefinition
    {
        int Id;
        EMethod Method;
        int Goal;
        const TCHAR* Title;
        const TCHAR* Description;
    };

    inline constexpr FDefinition Definitions[]={
        {19,EMethod::Headshot,3,TEXT("Clean Work"),
            TEXT("Eliminate three distinct human players with headshots.")},
        {20,EMethod::ThroughSmoke,2,TEXT("Smoke and Silence"),
            TEXT("Eliminate two distinct human players through smoke.")},
        {21,EMethod::WhileBlinded,1,TEXT("Fight in the Fog"),
            TEXT("While blinded, eliminate one distinct human player.")}
    };

    constexpr const FDefinition* Find(int Id)
    {
        for (const auto& Definition:Definitions)
            if (Definition.Id==Id) return &Definition;
        return nullptr;
    }

    constexpr int Goal(int Id)
    {
        const auto* Definition=Find(Id);
        return Definition ? Definition->Goal : 0;
    }

    constexpr bool Matches(int Id,bool bHeadshot,bool bThroughSmoke,bool bWhileBlinded)
    {
        const auto* Definition=Find(Id);
        if (!Definition) return false;
        switch (Definition->Method)
        {
        case EMethod::Headshot: return bHeadshot;
        case EMethod::ThroughSmoke: return bThroughSmoke;
        case EMethod::WhileBlinded: return bWhileBlinded;
        }
        return false;
    }

    const TCHAR* Name(int Id);
    const TCHAR* Detail(int Id);

    // Called only for a server-confirmed final elimination. The active run owns the victim list.
    void Record(UHeistMissions* Board,const APryorsCharacter& Killer,
        const APryorsCharacter& Victim,const FPryorsKillCredit& Credit);
}

namespace KillContracts=PryorsKillContracts;

