#pragma once
#include "PryorsHUDShapes.h"
#include "PryorsPings.h"

class APryorsCharacter;
class APryorsGameState;
class APryorsPlayerController;
namespace PryorsHUDCanvas
{
    const TCHAR* District(const UWorld* World,const FVector& Position);
    // Minimap and objective share the margin and the width of the health bar. Units of the 1600x900 HUD.
    namespace MiniColumn
    {
        inline constexpr float L=32,T=28,W=246,H=146;
        inline constexpr float Mode=194,Task=222,Detail=254,Place=290,City=315,Pack=340,Sale=364;
    }
    struct FObjective
    {
        FVector Point;
        FString Mode,Task,Detail;
        EMapIcon Icon=EMapIcon::None;
        bool bActive=true; // Free exploration still has a suggestion on the full map.
    };
    // One draw only. The minimap, status list and world labels see the same players.
    struct FTeamOverlay
    {
        TArray<const APryorsCharacter*,TInlineAllocator<5>> Allies;
        TArray<PryorsPings::FMarker> Markers;
        TArray<FVector,TInlineAllocator<2>> MostWanted;
        FTeamOverlay(const APryorsCharacter& Player,const APryorsGameState& State,bool IncludeAllies=true);
    };
    void DrawChart(const FHUDShapes& B,UTexture2D* Map,const APryorsCharacter& Player,
        const APryorsPlayerController& PC,const APryorsGameState& State,const FObjective& Target,
        const FTeamOverlay& Team,bool Mini);
    // The minimap of the lobby: the whole yard, drawn from its plan.
    void DrawYard(const FHUDShapes& B,const APryorsCharacter& Player,const APryorsPlayerController& PC,const FTeamOverlay& Team);
    void DrawMatch(const FHUDShapes& B,UTexture2D* Map,const APryorsCharacter& Player,
        const APryorsPlayerController& PC,const APryorsGameState& State,const FObjective& Target);
}
