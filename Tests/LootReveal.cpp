// Rules of the drawer by drawer loot reveal, without Unreal. Built and run by Tests/loot_reveal.py.
#include "../Source/Pryors/Gameplay/PryorsLootReveal.h"
#include "../Source/Pryors/Gameplay/Heists/HeistCatalog.h"
#include <random>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace PryorsLootReveal;

#define CHECK(X) do { if (!(X)) { std::printf("FAIL line %d: %s\n",__LINE__,#X); std::exit(1); } } while (0)

// Every item has Sides cells of width plus height, or from 2 to 6 in turn when it is zero.
static double Run(int Count,double Wait,double Frame,int StagesCount=1,int Sides=2,bool bPerson=false)
{
    FClock Clock;
    int Next=0,Drawn=0;
    double Time=0,Start=Ready;
    while (Next<Count)
    {
        const int Step=StageOf(Next,Count,StagesCount);
        const double Length=CountFor(Sides ? Sides : 2+Next%5,bPerson);
        if (Clock.Reveal(Step,Length,Drawn))
        {
            CHECK(std::abs(Time-Start-Length)<=Frame+1e-8);
            ++Next;
            if (Next<Count && StageOf(Next,Count,StagesCount)==Step)
            {
                if (!bPerson)
                {
                    Clock.Next(Wait);
                    CHECK(!Clock.Counts() && !Clock.bPulling);
                    Start+=Length+Wait;
                }
                else Start+=Length;
            }
            else Start+=Length+Ready;
        }
        else
        {
            CHECK(Drawn==Step+1);
            if (Clock.Counts()) CHECK(Time+1e-8>=Start);
            CHECK(Time<Start+Length+1e-8);
            Clock.Spent+=Frame;
            Time+=Frame;
        }
        CHECK(Time<60);
    }
    return Time;
}

int main(int Count,char** Args)
{
    static_assert(ReachCycle==.75 && ShelfBatch(10,10)==4 && ShelfBatch(10,6)==3 && ShelfBatch(10,3)==3);
    for (int Full=1;Full<=80;++Full)
    {
        int Left=Full;
        for (int Pass=0;Pass<3 && Left;++Pass)
        {
            const int Batch=ShelfBatch(Full,Left);
            CHECK(Batch>0 && Batch<=Left);
            for (int I=0;I<Batch;++I) CHECK(ShelfBatch(Full,Left-I)==Batch-I);
            CHECK(ShelfContact(Batch+4,Batch+5)<ReachCycle);
            Left-=Batch;
            CHECK(Left==Full-((Pass+1)*Full+2)/3);
        }
        CHECK(!Left && !ShelfBatch(Full,0));
    }
    // Pairs "model shape" read from the furniture itself.
    for (int I=1;I+1<Count;I+=2) CHECK(int(Shape(std::atoi(Args[I])))==std::atoi(Args[I+1]));

    // A larger item takes longer: 1x1, 2x2 and 3x2, and nothing takes longer than that.
    static_assert(CountFor(2)==.50 && CountFor(3)==.75 && CountFor(4)==1. && CountFor(5)==1.25 && CountFor(9)==1.25);
    static_assert(PersonCount==.65 && CountFor(2,true)==.65 && CountFor(4,true)==.65 && CountFor(9,true)==.65);
    static_assert(MinPause==.07 && MaxPause==.47);
    const double Plain=Run(5,MinPause,1/60.),Rich=Run(5,MaxPause,1/60.);
    CHECK(Rich>Plain && Run(30,MinPause,1/30.)>16. && Run(5,MinPause,1/60.,1,5)>Plain+3.7);
    // Dropped player bags reveal every item in a fixed 0.65 s with no size penalty or random pause.
    CHECK(std::abs(Run(10,MaxPause,1/60.,1,0,true)-Ready-10*PersonCount)<.02);
    CHECK(std::abs(Run(20,MaxPause,1/60.,1,0,true)-Ready-20*PersonCount)<.02);
    CHECK(std::abs(Run(5,MaxPause,1/20.)-Rich)<.051);
    CHECK(std::abs(Run(1,MinPause,1/144.)-Ready-CountFor(2))<.007);
    CHECK(std::abs(Run(3,MinPause,1/60.,3)-3*(CountFor(2)+Ready))<.02);
    CHECK(std::abs(Run(10,MinPause,1/60.,1,0)-Ready-9*MinPause-9.5)<.02 && Run(12,MaxPause,1/144.,3,0)>Run(12,MinPause,1/144.,3,0));
    FClock Clock;
    int Drawn=0;
    constexpr double Large=CountFor(4);
    CHECK(!Clock.Reveal(0,Large,Drawn) && Drawn==1 && !Clock.Counts());
    Clock.Spent=Ready+.4;
    CHECK(!Clock.Reveal(0,Large,Drawn) && Clock.Counts());
    Clock.Pause();
    Clock.Spent=Large-.001;
    CHECK(!Clock.Reveal(0,Large,Drawn));
    Clock.Spent=Large;
    CHECK(Clock.Reveal(0,Large,Drawn));

    // The count only goes up, passes every rarity up to the real one and ends on the exact price.
    for (int Rarity : {1,3,4,5})
    {
        CHECK(Climb(-1,Rarity).Step==1 && PriceAt(Climb(0,Rarity),Rarity,3200)==0);
        int Step=0,Price=0;
        for (int I=0;I<=600;++I)
        {
            const auto At=Climb(I/500.,Rarity);
            const int Now=PriceAt(At,Rarity,3200);
            CHECK(At.Step>=Step && At.Step!=2 && Order(At.Step)<=Order(Step)+1 && At.Ease>=0 && At.Ease<=1 && Now>=Price);
            Step=At.Step;
            Price=Now;
        }
        CHECK(Step==Rarity && Price==3200 && PriceAt(Climb(1,Rarity),Rarity,50000)==50000);
        CHECK(Rarity<FirstReel || ReelSound[Rarity]>0);
        CHECK(!Rarity || Spin(Rarity)<Spin(Rarity-1));
    }
    // A reel starts above the window, never sinks below its cell, bounces twice and ends straight and still.
    int Bounces=0;
    double High=-1;
    for (int I=0;I<=700;++I)
    {
        const double T=I/1000.,Now=FallAt(T);
        CHECK(Now>=-1 && Now<=1e-9 && std::abs(Now-High)<.01 && LeanAt(T)>=-1e-9 && LeanAt(T)<=26);
        if (T>.3 && Now<-1e-4 && High>=-1e-4) ++Bounces;
        High=Now;
    }
    CHECK(Bounces==2 && FallAt(Falls)==0 && LeanAt(Falls)==0 && std::abs(FallAt(Fall))<1e-9);
    CHECK(SlipAt(0)==-1.2 && SlipAt(Lock)==0 && std::abs(SlipAt(.55*Lock)-.14)<1e-6 && std::abs(SlipAt(.8*Lock)+.05)<1e-6);

    // Closed is untouched. Doors stay ajar, passages open fully and the bottom drawer stays furthest out.
    for (const EShape Kind:{EShape::Drawer,EShape::Door,EShape::Doors,EShape::Drawers,EShape::Passage})
        for (int Group=0;Group<(Kind==EShape::Drawers ? 3 : Kind==EShape::Doors ? 2 : 1);++Group)
        {
            CHECK(Open(Kind,Group,0)==0);
            const double Out=Open(Kind,Group,Stages(Kind));
            CHECK(Out>0 && Out<=1);
            if (Kind==EShape::Door || Kind==EShape::Doors) CHECK(98*Out<=20 && Stages(Kind)==1);
            if (Kind==EShape::Passage) CHECK(Out==1);
            if (Kind==EShape::Drawers && Group) CHECK(Out<Open(Kind,Group-1,3) && Open(Kind,Group,Group)==0);
        }
    CHECK(Cart(25) && !Cart(5) && !Shelf(25) && DragStill<DragMoves);
    // Holding the key, as PileTick, CanReachNow and BeginReach do it: every object one cycle after the last, one gesture that
    // never goes home, and a ring that fills for each of them. Slow frames and up to 150 ms of network.
    for (const double Frame:{1/240.,1/144.,1/60.,1/30.}) for (const double Trip:{0.,.03,.08,.15}) for (int Seed=0;Seed<12;++Seed)
    {
        std::mt19937 Dice(Seed);
        std::uniform_real_distribution<double> Jitter(.6,1.4);
        constexpr int Objects=30;
        double Since=-1,Contact=-1,Start=-1,Retry=0,Full=0,Before=0;
        int Turn=0,Taken=0,Strokes=0,Asked=0,Begun=0;
        std::vector<double> Requests,Answers,Contacts;
        for (double Now=0;Taken<Objects && Now<60;Now+=Frame*Jitter(Dice))
        {
            if (Contact>=0 && Now>=Contact) { Contacts.push_back(Contact); Contact=-1; ++Taken; }
            while (!Requests.empty() && Now>=Requests.front())
            {
                Requests.erase(Requests.begin());
                if (Contact>=0) continue;
                if (Since>=0 && ReachGoesOn(Now-Since,Turn+1)) ++Turn;
                else { Since=Now; Turn=0; }
                Contact=Since+ReachTouch(Turn+1);
                Answers.push_back(Now+Trip/2);
            }
            while (!Answers.empty() && Now>=Answers.front())
            {
                Answers.erase(Answers.begin());
                if (Start>=0 && ReachGoesOn(Now-Start,Strokes)) ++Strokes;
                else { Start=Now; Strokes=1; ++Begun; }
            }
            const double Age=Now-Start;
            if (Start>=0)
            {
                const auto Ring=ReachRing(Age,Strokes,Asked==Strokes);
                const double Share=Ring.To>Ring.From ? (Age-Ring.From)/(Ring.To-Ring.From) : 0;
                CHECK(Share>=0 && Share<=1);
                // It only ever drops from full, give or take the frame that saw it last.
                if (Share<Before) { CHECK(Before>1-1.5*Frame/ReachTouch(1)-1e-9); ++Full; }
                Before=Share;
            }
            if (Start>=0 ? Age>=ReachTouch(Strokes)+ReachAgain && (Asked!=Strokes || Now>=Retry) : !Asked)
            {
                Requests.push_back(Now+Trip/2);
                Asked=Start>=0 ? Strokes : 1;
                Retry=Now+ReachRetry;
                if (Start<0) Asked=-1;
            }
        }
        CHECK(Taken==Objects && Begun==1 && Full>=Objects-2);
        for (std::size_t I=1;I<Contacts.size();++I) CHECK(std::abs(Contacts[I]-Contacts[I-1]-ReachCycle)<1e-9);
    }
    // Asked for too late, it is a new reach and never sooner than a cycle.
    for (int Strokes=1;Strokes<=40;++Strokes)
        CHECK(ReachTouch(Strokes)+ReachAgain<ReachLength(Strokes)-ReachOut-.25 && ReachLength(Strokes)-ReachOut+ReachTouch(1)>=ReachTouch(Strokes)+ReachCycle);
    CHECK(Shelf(5) && Shelf(10) && Shape(5)==EShape::Fixed && Shape(10)==EShape::Fixed && !Shelf(0));
    CHECK(Ease(0)==0 && Ease(1)==1 && Ease(.5)>.5);

    // Only shelves and the gold cart take one press. All the rest is held, at least a second and a half.
    int Touch=0,Hold=0;
    for (int Site=0;Site<=37;++Site)
        for (int Index=0;Index<BayHeists::Containers(Site);++Index)
        {
            const auto Box=BayHeists::ContainerAt(Site,Index);
            const int Model=BayHeists::ModelAt(Site,Index);
            const bool bOne=BayHeists::OneTouch(Site,Index);
            CHECK(!bOne || (Box.Cells>0 && !Box.RequiredItem && !BayHeists::IsControl(Site,Index) && (Shelf(Model) || Model==25)));
            CHECK(bOne || Box.Cells==0 || Model==11 || Box.OpenSeconds>=1.5);
            // What the TestZone shows by hand never takes longer than the real one.
            CHECK(Box.Cells==0 || BayHeists::LooseSeconds(Model)<=Box.OpenSeconds);
            // Hands and furniture 1.5 s, registers 3 s, small and wall safes 5 s.
            if (Model<=3 || (Model>=14 && Model<=19)) CHECK(Box.OpenSeconds==1.5);
            if (Model==9) CHECK(Box.OpenSeconds==3);
            if (Model==6 || Model==7) CHECK(Box.OpenSeconds==5);
            (bOne ? Touch : Hold)++;
        }
    CHECK(BayHeists::OneTouch(6,1) && !BayHeists::OneTouch(0,0) && !BayHeists::OneTouch(31,0));
    CHECK(BayHeists::LooseSeconds(0)==1.5 && BayHeists::LooseSeconds(4)==1.5 && BayHeists::LooseSeconds(10)==0 && BayHeists::LooseSeconds(-1)==0);

    // One gesture for any number of objects: up to three in a stroke and four strokes, the last ones fuller.
    CHECK(std::abs(ReachLength(1)-1.25)<1e-9 && std::abs(ReachLength(MostStrokes)-3.5)<1e-9);
    for (int Items=1;Items<=60;++Items)
    {
        const int Strokes=ReachStrokes(Items);
        CHECK(Strokes>=1 && Strokes<=MostStrokes && Strokes<=Items && Strokes>=ReachStrokes(Items-1));
        std::vector<int> Share(Strokes);
        double Last=ReachIn;
        for (int I=0;I<Items;++I)
        {
            const double At=LeaveAt(I,Items);
            const int Stroke=int((At-ReachIn)/ReachCycle);
            CHECK(At>Last && Stroke<Strokes);
            // While the hand is still at the loot, long before it shuts at the bag.
            CHECK(At-ReachIn-Stroke*ReachCycle<.2);
            ++Share[Stroke];
            Last=At;
        }
        for (const int Taken:Share) CHECK(Taken>=Items/Strokes && Taken<=Items/Strokes+1);
        CHECK(Last<ReachLength(Strokes)-ReachOut);
        CHECK(ReachGoesOn(Last,Strokes));
    }
    // The scale climbs through the drawers and stays at the top.
    CHECK(Semitones(0,0)==0 && Semitones(0,1)==2 && Semitones(1,0)==4 && Semitones(2,9)==16 && Semitones(-1,-1)==0);
    for (int Step=0;Step<12;++Step) CHECK(Semitones(0,Step)<=Semitones(0,Step+1));
    std::printf("PASS fast %.2f s, slow %.2f s, one press %d, hold %d\n",Plain,Rich,Touch,Hold);
}
