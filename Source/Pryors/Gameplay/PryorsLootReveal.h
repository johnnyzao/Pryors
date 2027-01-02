#pragma once

// Loot appears drawer by drawer: one press opens the window, the server opens the furniture from the bottom up and
// each drawer pours its items into the window as closed reels. One at a time they count up to their rarity and stop.
// Plain C++, checked by Tests/LootReveal.cpp.
namespace PryorsLootReveal
{
    // How a piece opens. Fixed pieces never do: shelves are taken from the front and the others from the top.
    // Door is also a lid. Passage is a door, gate or vault people walk through.
    enum class EShape { Fixed, Drawer, Door, Doors, Drawers, Passage };

    // Seconds. Travel lasts as long as the drawer sound. The reels drop while the drawer is still coming out, and the
    // first count starts when they touch the grid, during the bounce.
    inline constexpr double Travel=.8, Drop=.15, Fall=.30, Falls=.62, Ready=Drop+Fall;
    // The picture settles in its cell, and the price leaves it.
    inline constexpr double Lock=.26, Paid=.30;
    // One count per item, longer for a larger one: a quarter of a second for each cell of its width and of its height.
    // The next drawer's original fall already fills the pause between counts.
    // Dropped player bags reveal every item at a fixed 0.65 s cadence with no size penalty or random pause.
    inline constexpr double PerSide=.25, LongestCount=1.25, PersonCount=.65, MinPause=.07, MaxPause=.47;
    constexpr double CountFor(int Sides,bool bPerson=false)
    {
        return bPerson ? PersonCount : (Sides*PerSide<LongestCount ? Sides*PerSide : LongestCount);
    }
    inline constexpr int MostStages=3;

    // Dial, wheel and bolts turn during the last seconds of the wait, so the door can follow at once.
    inline constexpr double LockTime=5.;

    // Slot machine sounds. A reel is heard at the end of the count of Epic, Legendary and Mythic items.
    inline constexpr int FirstReel=3;
    inline constexpr double ReelSound[]={0,0,0,.60,.80,1.10};
    // Uncommon items climb a pentatonic scale, two steps for each drawer, and stay at the top.
    constexpr int Semitones(int Stage,int Place)
    {
        constexpr int Scale[]={0,2,4,7,9,12,14,16};
        const int Step=2*(Stage<0 ? 0 : Stage)+(Place<0 ? 0 : Place);
        return Scale[Step>7 ? 7 : Step];
    }

    // By furniture model (Heists/HouseBlocks.inl). Tests/loot_reveal.py compares it with the moving parts there.
    constexpr EShape Shape(int Model)
    {
        switch (Model)
        {
        case 0: case 15: case 18: return EShape::Drawers;
        case 2: case 3: case 17: case 20: case 22: return EShape::Doors;
        case 1: case 9: case 12: case 16: return EShape::Drawer;
        case 4: case 6: case 7: case 8: case 13: case 14: case 19: case 21: case 23: case 31: case 34: return EShape::Door;
        case 24: case 26: case 27: case 28: case 30: return EShape::Passage;
        default: return EShape::Fixed;
        }
    }

    // The bookcase and the shop shelf.
    constexpr bool Shelf(int Model) { return Model==5 || Model==10; }

    // One gesture collects everything (PryorsLootGesture.h): the hand comes in, sweeps from the loot to the bag as many times as
    // the number of objects asks for, and goes back. Rest and Shut are parts of a cycle, from one reach to the next.
    inline constexpr double ReachIn=.40, ReachCycle=.75, ReachOut=.46, ReachRest=.48, ReachShut=.485;
    inline constexpr int MostStrokes=4;
    // Stop at the next third of the original stock, even after an interrupted pickup.
    constexpr int ShelfBatch(int Full,int Left)
    {
        const int Taken=Full-Left;
        for (int Pass=1;Pass<=3;++Pass)
        {
            const int End=(Full*Pass+2)/3;
            if (End>Taken) return End-Taken;
        }
        return 0;
    }
    constexpr double ShelfContact(int Index,int Count)
    {
        return ReachIn+.04+.15*Index/Count;
    }
    constexpr int ReachStrokes(int Count) { return Count<4 ? 1 : Count>=3*MostStrokes ? MostStrokes : (Count+2)/3; }
    constexpr double ReachLength(int Strokes) { return ReachIn+(Strokes-ReachRest)*ReachCycle+ReachOut; }
    // First object of a stroke.
    constexpr int FirstOf(int Stroke,int Count) { return (Stroke*Count+ReachStrokes(Count)-1)/ReachStrokes(Count); }
    // The hand gets to the object of a stroke, counted from 1. The object leaves and the ring is full.
    constexpr double ReachTouch(int Stroke) { return ReachIn+.04+(Stroke-1)*ReachCycle; }
    // With the key held, the next object is asked for this long after the last one left. The rest of the time until the hand
    // turns home covers the network and slow frames.
    inline constexpr double ReachAgain=.08, ReachRetry=.12;
    // Until then another object is one more stroke of the same gesture.
    constexpr bool ReachGoesOn(double Age,int Strokes) { return Age>=0 && Age<ReachLength(Strokes)-ReachOut; }
    // The crosshair ring at a second of the gesture: one whole turn for each object. Asked: one more is on its way.
    struct FReachRing { double From=0,To=0; };
    constexpr FReachRing ReachRing(double Age,int Strokes,bool bAsked)
    {
        for (int Stroke=1;Stroke<=Strokes;++Stroke)
            if (Age<ReachTouch(Stroke)) return {Stroke>1 ? ReachTouch(Stroke-1) : 0.,ReachTouch(Stroke)};
        if (bAsked && ReachGoesOn(Age,Strokes)) return {ReachTouch(Strokes),ReachTouch(Strokes+1)};
        return {};
    }
    // When object I of Count leaves its place: as the hand touches it, the ones of the same stroke right after each other.
    constexpr double LeaveAt(int I,int Count)
    {
        const int Strokes=ReachStrokes(Count), Stroke=I*Strokes/Count;
        const int First=FirstOf(Stroke,Count), Share=FirstOf(Stroke+1,Count)-First;
        return ShelfContact(I-First,Share)+Stroke*ReachCycle;
    }

    // A pile is only taken while the runner stands still.
    // The gold cart: its three bars are in plain sight and leave one for each action.
    constexpr bool Cart(int Model) { return Model==25; }
    // Below the first speed it starts, above the second it lets go. Centimetres per second.
    inline constexpr double DragStill=25., DragMoves=60.;
    // Seconds a press waits for somebody who is still stopping.
    inline constexpr double DragPatience=.6;
    // Rows of decoration that go together without a gesture leave one after the other.
    inline constexpr double RowGap=.12;

    // Only a set of drawers opens bit by bit. Everything else opens once and stays that way.
    constexpr int Stages(EShape Kind) { return Kind==EShape::Drawers ? 3 : 1; }

    // Opening step that holds item N of Count.
    constexpr int StageOf(int N,int Count,int Steps) { return Count>0 ? N*Steps/Count : 0; }

    // Share of the full travel, kept until the piece refills: taking things out moves nothing.
    // Doors and lids stay ajar, 16 degrees, enough to tell it was opened without showing the inside.
    // Drawers stay stepped, the bottom one furthest out, so all three can be seen.
    constexpr double Open(EShape Kind,int Group,int Drawn)
    {
        if (Kind==EShape::Fixed || Group<0 || Group>=MostStages) return 0;
        if (Kind==EShape::Drawers) return Drawn<=Group ? 0. : Group==0 ? .75 : Group==1 ? .56 : .375;
        return Drawn<=0 ? 0. : Kind==EShape::Passage ? 1. : Kind==EShape::Drawer ? .5 : .16;
    }

    constexpr double Ease(double T)
    {
        const double Left=T<=0 ? 1. : T>=1 ? 0. : 1.-T;
        return 1.-Left*Left*Left;
    }

    constexpr int Rank(int Rarity) { return Rarity<0 ? 0 : Rarity>5 ? 5 : Rarity; }

    // The count goes through every rarity from Uncommon to the real one. Each step jumps and then slows down.
    constexpr int Order(int Grade) { return Grade<=1 ? 0 : Grade<=3 ? 1 : Rank(Grade)-2; }
    struct FClimb { int Step=0; double Ease=0; };
    // T is the share of the count already done.
    constexpr FClimb Climb(double T,int Rarity)
    {
        const int Steps=Order(Rarity)+1;
        const double Last=Steps-.001, At=T<=0 ? 0. : T*Steps>Last ? Last : T*Steps;
        const int Step=int(At);
        return {Step ? Step+2 : 1,Ease(At-Step)};
    }
    constexpr int PriceAt(FClimb At,int Rarity,int Price)
    {
        return int(Price*(Order(At.Step)+At.Ease)/(Order(Rarity)+1)+.5);
    }
    // Pictures per second on a reel: full speed until its turn, slower at each step.
    constexpr double Spin(int Step)
    {
        constexpr double Speeds[]={13,11,9,7,5,3.5};
        return Step<0 ? 13. : Speeds[Rank(Step)];
    }
    // Height of a reel T seconds after it drops: from -1, above the window, to 0 in its cell, with two bounces.
    constexpr double FallAt(double T)
    {
        if (T<=0) return -1;
        if (T<Fall) return (T/Fall)*(T/Fall)-1;
        const double First=(T-.4)/.1, Second=(T-.56)/.06;
        if (T<.5) return -.055*(1-First*First);
        return T<Falls ? -.014*(1-Second*Second) : 0.;
    }
    // Lean of a falling reel in degrees, straight when it lands.
    constexpr double LeanAt(double T)
    {
        return T>=Falls ? 0. : T<Fall ? 26*(1-(T<0 ? 0 : T)/Fall) : 5*FallAt(T)/-.055;
    }
    // Where the picture is when the reel stops, in heights of itself: it drops past its place and comes back.
    constexpr double SlipAt(double T)
    {
        const double K=T/Lock;
        if (K<=0) return -1.2;
        if (K<.55) return -1.2+1.34*Ease(K/.55);
        if (K<.8) return .14-.19*Ease((K-.55)/.25);
        return K<1 ? -.05*(1-Ease((K-.8)/.2)) : 0.;
    }

    // Server clock of one container, shared by everybody looking into it.
    struct FClock
    {
        double Spent=0, Pace=1;
        bool bPulling=true;

        // True when the next item appears. Opens its drawer first when needed.
        bool Reveal(int Stage,double Count,int& Drawn)
        {
            if (Drawn<=Stage) { Drawn=Stage+1; bPulling=true; }
            if (bPulling)
            {
                if (Spent<Ready*Pace) return false;
                Spent-=Ready*Pace;
                bPulling=false;
            }
            if (Spent<Count*Pace) return false;
            Spent-=Count*Pace;
            return true;
        }
        // The reels have landed and the next item is counting.
        bool Counts() const { return !bPulling && Spent>=0.; }
        // Keep the remaining part of the frame. Waiting reels continue to spin in place.
        void Next(double Wait) { Spent-=Wait; }
        // Nobody looking: the item in progress starts over.
        void Pause() { Spent=0; }
    };
}
