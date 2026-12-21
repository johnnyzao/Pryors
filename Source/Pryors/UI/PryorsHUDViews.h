#pragma once
#include "PryorsHazeCanvas.h"
#include "PryorsPings.h"

class APryorsCharacter;
class APryorsGameState;
class APryorsPlayerController;
namespace PryorsHUDCanvas
{
    const TCHAR* District(const UWorld* World,const FVector& Position);
    struct FObjective
    {
        FVector Point;
        FString Mode,Task,Detail;
        EHazeIcon Icon=EHazeIcon::None;
    };
    // One draw only. The minimap, status list and world labels see the same players.
    struct FTeamOverlay
    {
        TArray<const APryorsCharacter*,TInlineAllocator<5>> Allies;
        TArray<PryorsPings::FMarker> Markers;
        FTeamOverlay(const APryorsCharacter& Player,const APryorsGameState& State,bool IncludeAllies=true);
    };
    void DrawChart(const FHaze& B,UTexture2D* Map,const APryorsCharacter& Player,
        const APryorsPlayerController& PC,const APryorsGameState& State,const FObjective& Target,
        const FTeamOverlay& Team,bool Mini);
    void DrawHaze(const FHaze& B,UTexture2D* Map,const APryorsCharacter& Player,
        const APryorsPlayerController& PC,const APryorsGameState& State,const FObjective& Target);
}
