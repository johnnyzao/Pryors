#pragma once

#include "CoreMinimal.h"
#include "PryorsNeighbourhoodPlan.h"

// Kitchen and living room of the raidable house, as approved on the pages of output/bairro/interiores on 25 December 2026.
// Residents' homes only (Kind 0..2): the owner's rooms have another plan and are not drawn.
// Models, sheets and light come from Assets/Environments/Homes (import_home.py).
namespace PryorsHomeRooms
{
    // One model of a room, in centimetres of the plot.
    struct FPiece
    {
        const TCHAR* Name;
        // 0 kitchen, 1 living room.
        int32 Room;
        FTransform Local;
        bool bBlocks;
        // Door frames and windows sit in the thickness of a wall.
        bool bInWall;
    };
    // Corner of least X and Y of each room, and its size, in metres of the plot.
    struct FRect { double X,Y,Wide,Deep; };
    inline constexpr FRect Rect[2]={{-49.8,-15.8,13.8,9.6},{-27.9,-15.8,12.8,9.6}};

    TArray<FPiece> Layout(int32 Kind);
    // Draws both rooms in the plot frame (FSite::Frame). False without touching anything when an asset is missing
    // or the home has no drawn rooms, so the plain furniture stays.
    bool Furnish(AActor& Owner,const FTransform& Frame,int32 Kind);
    // What the drawn rooms replace in the house. Kind INDEX_NONE replaces nothing.
    bool Covers(int32 Kind,double X,double Y);
    bool Covers(int32 Kind,const PryorsNeighbourhoodPlan::FPlaced& Piece);
    bool Covers(int32 Kind,const PryorsNeighbourhoodPlan::FThing& Piece);
    bool Covers(int32 Kind,const PryorsNeighbourhoodPlan::FRoom& Room);
    // A shut window that the room draws from inside.
    bool Covers(int32 Kind,const PryorsNeighbourhoodPlan::FWall& Wall,const PryorsNeighbourhoodPlan::FOpening& Hole);
    // A raid without power: the baked light and the lamps of the rooms of that plot.
    void SetLamps(UWorld& World,FName PlotTag,bool bLit);
}
