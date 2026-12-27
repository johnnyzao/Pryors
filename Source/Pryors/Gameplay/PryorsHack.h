#pragma once

#include "CoreMinimal.h"
#include "Math/RandomStream.h"

// The only hack of the game, with one key. A hand goes round a dial: press while it is inside the white zone.
// Letting the zone go by costs nothing. The same everywhere, with the numbers approved by the player on 2026-12-25.
namespace PryorsHack
{
    struct FDial
    {
        // Seconds for one turn, then shares of a turn.
        static constexpr float Lap=1.2f,Zone=.25f,Near=.35f,Far=.7f;
        static constexpr int32 Hits=3,Misses=3;
        float Hand=0,Start=0,Good=0,Bad=0;
        int32 Hit=0,Miss=0;
        FRandomStream Dice;

        void Begin(int32 Seed)
        {
            *this=FDial();
            Dice.Initialize(Seed);
            Next();
        }
        // The next zone always starts ahead of the hand, so there is time to see it.
        void Next() { Start=FMath::Frac(Hand+Dice.FRandRange(Near,Far)); }
        bool Inside() const { return FMath::Frac(Hand-Start+1)<=Zone; }
        bool Won() const { return Hit>=Hits; }
        bool Lost() const { return Miss>=Misses; }
        void Update(float Dt,bool bPress)
        {
            Hand=FMath::Frac(Hand+Dt/Lap);
            Good=FMath::Max(0.f,Good-Dt*3);
            Bad=FMath::Max(0.f,Bad-Dt*3);
            if (!bPress || Won() || Lost()) return;
            if (Inside()) { ++Hit; Good=1; Next(); }
            else { ++Miss; Bad=1; }
        }
    };
}
