#pragma once
#include "PryBrumaCanvas.h"
#include "PryPings.h"

class APryCharacter;
class APryGameState;
class APryPlayerController;
namespace PryHUDCanvas
{
    const TCHAR* District(const FVector& Position);
    FString RoundClock(const APryGameState& State);
    struct FObjective
    {
        FVector Point;
        FString Mode,Task,Detail;
        EBrumaIcon Icon=EBrumaIcon::None;
    };
    // One draw only. The minimap, status list and world labels see the same players.
    struct FTeamOverlay
    {
        TArray<const APryCharacter*,TInlineAllocator<5>> Allies;
        TArray<PryPings::FMarker> Markers;
        FTeamOverlay(const APryCharacter& Player,const APryGameState& State,bool IncludeAllies=true);
    };
    void DrawChart(const FBruma& B,UTexture2D* Map,const APryCharacter& Player,
        const APryPlayerController& PC,const APryGameState& State,const FObjective& Target,
        const FTeamOverlay& Team,bool Mini);
    void DrawRanking(const FBruma& B,const APryCharacter& Player,const APryPlayerController& PC,const APryGameState& State);
    void DrawBruma(const FBruma& B,UTexture2D* Map,const APryCharacter& Player,
        const APryPlayerController& PC,const APryGameState& State,const FObjective& Target);
}
