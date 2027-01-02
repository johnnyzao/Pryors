#pragma once

#include "CoreMinimal.h"

class UStaticMesh;

// The glass of a display, broken with the weapon or the fist (PryorsSmash.h). The blow is worked out once by the server; every machine
// then builds the same kind of pane in pieces, one mesh whose whole fall runs in the vertex shader of M_BrokenGlass.
// No physics, no particles and nothing per frame. Piece space in cm: +X the front, +Z up, so +Y is the left of whoever faces it.
namespace PryorsGlass
{
    // Seconds before the piece opens. A wait of Twice or more has a first blow, which only cracks the glass, Again earlier.
    constexpr double Last=.42,Again=.5,Twice=1.45;
    // The weapon lands straight ahead. The fist lands this far to the free side of the runner. With the weapon over the left shoulder it is the right one.
    constexpr double Aside=18.;
    // Radius of the crack of the first blow.
    constexpr double Crack=24.;

    struct FBoard { double From,To; };
    // Tests/smash.py compares it with the prop.json and the meshes of each piece.
    struct FPane
    {
        int32 Model;
        // Plane of the glass, and where the intact mesh has its pivot.
        double X;
        FVector Pivot;
        double Left[2],Height[2];
        // From the glass to the front of the piece, and to its back.
        double Front,Depth;
        // Two doors with the same pane on each side of the middle. Only the one that is struck breaks.
        bool bTwin;
        // Tops of the boards, each with the bottom of the next one.
        TArray<FBoard,TInlineAllocator<4>> Open;
        // The intact mesh is a glass box: its other sides stay when one breaks.
        FBox Box=FBox(ForceInit);
        // A low piece is broken from above by a runner who stands: the blow lands on the top, this far behind the front.
        double Over=0;
    };
    const FPane* Find(int32 Model);
    // Where a runner who stands at At hits the glass, in whole centimetres on the pane: to the left, and up on the front or
    // forward on the top. Side is how far to its left the blow lands. The top lies behind the front pane's lowest point, so the second number tells them apart.
    FIntPoint Strike(const FPane& Pane,const FVector& At,bool bLow,double Side);
    bool OnTop(const FPane& Pane,const FIntPoint& Struck);
    // The same point in piece space.
    FVector Point(const FPane& Pane,const FIntPoint& Struck);
    // The pane in pieces round the blow, in the space of the intact mesh. Null without the materials.
    UStaticMesh* Shatter(const FPane& Pane,const FIntPoint& Struck);
    // A breakable shopfront pane in local space (+X outward, +Y along width, +Z up), centered at origin.
    // Shards fall down to -Height/2 - Sill (ground level) and leave jagged teeth around the frame.
    UStaticMesh* ShatterWindow(int32 Seed,double Width,double Height,double Sill,const FVector2D& Blow);
}
