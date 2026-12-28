#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "PryorsSfx.h"

class FSlateWindowElementList;
struct FGeometry;

// World map of PLAY: a paper chart on the wall bench of the basement, approved on 2026-12-22.
// The bench, the chart and the lamps are the level MenuBasement; APryorsMenuScene moves the camera and the light.
// The player chooses on the chart itself, with no list. Here: the state of the shot and the names over the chart.
// Units are 1280 by 720.
namespace PryorsWorldMap
{
    // In the order of the keys 1 to 5. TestZone is temporary.
    enum EPlace : int32 { Twin, Marina, Home, TestZone, FFA, PlaceCount };
    enum class EResult { None, Close, EnterMarina, EnterHome, EnterTwin, EnterTestZone, Find, EnterFFA };
    enum class ESearch : uint8 { Calm, Finding, Failed };

    // Seconds of the shot: its length, when each lamp strikes and until when the menu rows are in view.
    constexpr float Length = 1.8f, LampAt = .88f, SpotAt = 1.22f, NearMenu = .75f;
    constexpr float Confirm = 1.25f;    // seconds from the choice to the travel

    struct FMap
    {
        int32 Focus = Twin, Entering = INDEX_NONE;
        float Fly = 0;          // place in the shot: 0 in the menu, Length over the bench
        float Since = 10;       // seconds since the destination changed
        float Enter = 0;        // seconds since the destination was confirmed
        float Rows = 1;         // menu rows and wallet: 1 in place, 0 gone
        float Back = 0;         // Esc hint: 1 in place
        float Names = 0;        // names over the chart
        bool bSent = false;
        // Online the cities are on servers: the choice first asks for a place, which Found or Failed answers.
        bool bOnline = false;
        ESearch Search = ESearch::Calm;
        int32 Asked = 0;        // number of the last request, so that a late answer is ignored
        float Looking = 0;      // seconds since it was asked
        FString Address, Fault;
        // Where the scene shows each destination. The panel fills it before painting.
        mutable FVector2D Spot[PlaceCount];
        mutable bool bSpots = false;
        // Sound requested by this frame. Whoever owns the map plays it.
        PryorsSfx::EMenu Cue = PryorsSfx::EMenu::None;
        PryorsSfx::EMenu TakeCue() { const auto Result = Cue; Cue = PryorsSfx::EMenu::None; return Result; }
        bool There() const { return Fly >= Length; }
    };

    // A place on standby has no name, no light and no key.
    bool Shown(int32 Place);
    // At once: the camera is already over the bench (coming back from a destination).
    void Open(FMap& Map, bool bAtOnce);
    // Runs with the menu too, to finish the way back. bOpen = the map is the page in use.
    EResult Tick(FMap& Map, bool bOpen, float Dt);
    int32 Paint(const FMap& Map, const FGeometry& G, FSlateWindowElementList& Out, int32 Layer);

    void Found(FMap& Map, int32 Asked, const FString& Address);
    void Failed(FMap& Map, int32 Asked, const TCHAR* Why);
    // Coming back from a city that could not be reached.
    void Fail(FMap& Map, int32 Place, const TCHAR* Why);

    EResult Key(FMap& Map, const FKey& Key);
    int32 HitDestination(const FMap& Map,FVector2D At);
    void MouseMove(FMap& Map, FVector2D At);
    EResult MouseDown(FMap& Map, FVector2D At);

    // A lamp that strikes, catches and settles. T = seconds since the switch.
    float Strike(float T);
}
