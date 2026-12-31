#include "PryorsHomePanel.h"

#include "PryorsCleanCanvas.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsHouseRules.h"
#include "PryorsKeys.h"
#include "PryorsOnline.h"

// The safe and the protected pouch in My Base: money moves like any object of the inventory, and the open safe above it
// shows the same money on its shelves. Drawing approved by the player on 25 December 2026.
namespace PryorsHomeSafePage
{
    using namespace PryorsClean;
    using namespace PryorsHouseRules;
    using PryorsCity::FBase;

    enum EPlace : int32 { Kept, Safe, Pouch, Places };
    constexpr float PanelWide=480,ViewTall=372;
    // The pouch goes to the city, so its stacks are the ones of the backpack.
    constexpr int32 Full(int32 Place) { return Place==Pouch ? PryorsFieldGrid::CashStack : Step; }
    constexpr int32 Spaces[Places]={48,FBase::SafeMost/Step,FBase::PouchMost/PryorsFieldGrid::CashStack};
    static_assert(Spaces[Safe]==4 && Spaces[Pouch]==2);
    constexpr double DoorFrame=.055;
    constexpr int32 DoorFrames=14;

    int32 Amount(const FBase& Base,int32 Place) { return Place==Safe ? Base.Safe : Place==Pouch ? Base.Pouch : Base.Credits; }
    // Full stacks and the rest. What does not fit in the last space of the panel is counted in it.
    TArray<int32> Stacks(const FBase& Base,int32 Place)
    {
        TArray<int32> Result;
        for (int32 Left=Amount(Base,Place);Left>0;)
        {
            const int32 One=Result.Num()+1==Spaces[Place] ? Left : FMath::Min(Left,Full(Place));
            Result.Add(One);
            Left-=One;
        }
        return Result;
    }
    // Money goes between the house and the other two, never straight from one to the other.
    bool Way(int32 From,int32 To,EMove& Move)
    {
        if (From==To || (From!=Kept && To!=Kept) || From<0 || To<0) return false;
        Move=From==Kept ? (To==Safe ? EMove::SafeIn : EMove::PouchIn) : (From==Safe ? EMove::SafeOut : EMove::PouchOut);
        return true;
    }
    // A click sends it to the safe or brings it home. Without a plot there is only the pouch.
    int32 Target(const FBase& Base,int32 From) { return From!=Kept ? Kept : Base.House ? Safe : Pouch; }
    FString Refusal(const FBase& Base,int32 From,int32 To,bool bLoaded)
    {
        EMove Move;
        if (PryorsOnline::On()) return TEXT("Only in practice for now");
        if (!bLoaded) return TEXT("Your money could not be read");
        if (To==Safe && !Base.House) return TEXT("The safe comes with the plot");
        return Way(From,To,Move) && Movable(Base,Move)>0 ? TEXT("") : TEXT("No more fits");
    }

    struct FLayout
    {
        FPage Page;
        FArea Home,Chest,View,Grids[Places];
        FLayout(float SizeX,float SizeY) : Page(SizeX,SizeY)
        {
            Home={Page.Left,Page.Top,PanelWide,Tall};
            Chest={Home.X+PanelWide+10,Page.Top,PanelWide,Tall};
            constexpr float W=Across*Pitch-4;
            View={Chest.X+Pad,Chest.Y+TabTop,W,ViewTall};
            Grids[Kept]={Home.X+Pad,Home.Y+GridTop,W,8*Pitch-4};
            Grids[Safe]={View.X,View.Y+ViewTall+14+TabTall+10,W,Side};
            Grids[Pouch]={View.X,Grids[Safe].Y+92+TabTall+10,W,Side};
        }
        FArea Tab(int32 Place) const { return {Grids[Place].X,Grids[Place].Y-TabTall-10,Grids[Place].W,TabTall}; }
        FArea Close() const { return {Home.X+Pad,Home.Y+Tall-Foot,110,Foot}; }
        // Where money can be dropped. The picture is the safe too.
        int32 PlaceAt(FVector2D At) const
        {
            if (Home.Contains(At)) return Kept;
            if (View.Contains(At) || Tab(Safe).Contains(At) || Grids[Safe].Contains(At)) return Safe;
            return Tab(Pouch).Contains(At) || Grids[Pouch].Contains(At) ? int32(Pouch) : INDEX_NONE;
        }
        // The stack under the pointer.
        bool StackAt(const FBase& Base,FVector2D At,int32& Place,int32& Index) const
        {
            for (Place=0;Place<Places;++Place)
            {
                const int32 Many=Stacks(Base,Place).Num();
                for (Index=0;Index<Many;++Index) if (Space(Grids[Place],Index).Contains(At)) return true;
            }
            Place=Index=INDEX_NONE;
            return false;
        }
    };

    // The four places of the safe and the two of the pouch, as parts of the picture.
    constexpr FArea Piles[]={{.202946f,.204255f,.225041f,.172340f},{.416530f,.204255f,.229951f,.169149f},{.206219f,.379787f,.222586f,.188298f},
        {.417349f,.377660f,.227496f,.184043f},{.354337f,.547872f,.143208f,.197872f},{.481178f,.544681f,.152209f,.195745f}};
}

void FPryorsHomePanel::TickSafe(APryorsPlayerController& PC)
{
    using namespace PryorsHomeSafePage;
    int32 W=0,H=0;
    float X=-1,Y=-1;
    PC.GetViewportSize(W,H);
    if (W<=0 || H<=0 || !PC.GetMousePosition(X,Y)) return;
    const FLayout L(W,H);
    const FVector2D At=FVector2D(X,Y)/L.Page.Scale;
    if (PC.WasInputKeyJustPressed(EKeys::LeftMouseButton))
    {
        Grab={};
        int32 From,Index;
        if (L.StackAt(Base,At,From,Index)) { Grab.Room=From; Grab.Cell=Index; Grab.From=At; }
        else if (L.Close().Contains(At)) Leave(PC);
        return;
    }
    if (Grab.Room==INDEX_NONE) return;
    Grab.bMoved|=FVector2D::Distance(At,Grab.From)>5;
    if (PC.IsInputKeyDown(EKeys::LeftMouseButton)) return;
    const FGrab Held=Grab;
    Grab={};
    const int32 To=Held.bMoved ? L.PlaceAt(At) : Target(Base,Held.Room);
    if (To==Held.Room || To==INDEX_NONE) return;
    const auto Shown=Stacks(Base,Held.Room);
    if (!Shown.IsValidIndex(Held.Cell)) return;
    const double Now=FPlatformTime::Seconds();
    Feedback=Refusal(Base,Held.Room,To,bLoaded);
    EMove Move=EMove::Buy;
    if (Feedback.IsEmpty() && Way(Held.Room,To,Move))
    {
        const bool bSaved=Commit(PC,[&](FBase& Changed) { return Apply(Changed,Move,0,FMath::Min(Step,Shown[Held.Cell])); },false);
        if (bSaved)
        {
            FeedbackUntil=0;
            Pulse={To,Stacks(Base,To).Num()-1,true,Now};
            PryorsFieldInventoryUI::TransferCue(&PC);
            return;
        }
        Feedback=TEXT("Not saved. Nothing changed.");
    }
    FeedbackUntil=Now+2.6;
    bError=true;
    Pulse={Held.Room,Held.Cell,false,Now};
}

void FPryorsHomePanel::DrawSafe(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsHomeSafePage;
    const FLayout L(Canvas.SizeX,Canvas.SizeY);
    const FHUDText Board{{HUD,Canvas,L.Page.Scale},nullptr};
    const FHUDPen P{{Board}};
    float X=-1,Y=-1;
    PC.GetMousePosition(X,Y);
    const FVector2D At=FVector2D(X,Y)/L.Page.Scale;
    const double Now=FPlatformTime::Seconds();
    const float Since=float(Now-Pulse.At),Left=Pulse.Room==INDEX_NONE ? 0 : FMath::Clamp(1-Since/.55f,0.f,1.f);
    const auto Lime=Paint(0xb8f25a),Alert=Paint(0xff6b3d);
    int32 OverPlace,OverIndex;
    L.StackAt(Base,At,OverPlace,OverIndex);

    Dusk(P,L.Page.Width,L.Page.Height);
    Panel(P,L.Home,TEXT("Kept at home"));
    Panel(P,L.Chest,TEXT("Safe"));

    // The safe opens by itself when the page comes up. Each pile lies where its space is, behind the door.
    const FArea Whole{L.View.X-68,L.View.Y-49,566,436.3f};
    const int32 Frame=FMath::Clamp(int32((Now-ChangedAt)/DoorFrame),0,DoorFrames-1);
    UTexture2D* const Chest=Art[SafeArt].Get();
    UTexture2D* const Money=Art[MoneyArt].Get();
    const auto Cell=[](int32 I) { return FArea{I%4*768.f+.5f,I/4*592.f+.5f,767,591}; };
    Picture(P,Chest,{2304+Frame%4*192+.5f,1776+Frame/4*148+.5f,191,147},Whole,FLinearColor::White,&L.View);
    Picture(P,Chest,Cell(0),Whole,FLinearColor::White,&L.View);
    if (Frame>=DoorFrames/2 || Base.Safe || Base.Pouch)
        for (const int32 Where : {int32(Safe),int32(Pouch)})
        {
            const auto All=Stacks(Base,Where);
            for (int32 I=0;I<All.Num();++I)
            {
                const int32 Slot=Where==Safe ? I : I+Spaces[Safe];
                const FArea& Part=Piles[Slot];
                const int32 Bundles=FMath::Clamp(FMath::DivideAndRoundUp(All[I],10000),1,5);
                // The one that has just arrived drops into place.
                const float Drop=Pulse.bOk && Pulse.Room==Where && Pulse.Cell==I ? FMath::Square(1-FMath::Clamp(Since/.35f,0.f,1.f)) : 0;
                Picture(P,Money,{Slot*192+.5f,(Bundles-1)*128+.5f,191,127},{Whole.X+Part.X*Whole.W,Whole.Y+Part.Y*Whole.H-14*Drop,Part.W*Whole.W,Part.H*Whole.H},
                    FLinearColor(1,1,1,1-Drop),&L.View);
            }
        }
    {
        const FArea& Part=Piles[Spaces[Safe]];
        const float Size=.125f*Whole.W;
        Icon(P,PryorsFieldInventoryUI::PouchPicture(),Whole.X+(Part.X-.136f)*Whole.W+.5f*Size,Whole.Y+(Part.Y+Part.H*.2f)*Whole.H+.5f*Size,Size);
    }
    Picture(P,Chest,Cell(Frame+1),Whole,FLinearColor::White,&L.View);
    Outline(P,L.View,Paint(0xffffff,.08f),1,3);

    const auto Held=[&](int32 Where,int32 Most) { return Thousands(Amount(Base,Where))+TEXT(" / ")+Thousands(Most); };
    Tab(P,L.Tab(Kept),1,TEXT("Money"),Thousands(Base.Credits));
    Tab(P,L.Tab(Safe),1,TEXT("Money"),Held(Safe,FBase::SafeMost));
    Tab(P,L.Tab(Pouch),1,TEXT("Protected pouch"),Held(Pouch,FBase::PouchMost));
    const auto Stack=[&](const FArea& A,int32 Value,bool bOver,float Beat,float Alpha)
    {
        Tile(P,A,PryorsFieldInventoryUI::CashPicture(Value),Lime,Thousands(Value),bOver,Beat,50,5,Alpha);
    };
    const bool bDrag=Grab.Room!=INDEX_NONE && Grab.bMoved;
    for (int32 Where=0;Where<Places;++Where)
    {
        const auto All=Stacks(Base,Where);
        const int32 Open=Where==Safe && !Base.House ? 0 : Spaces[Where];
        for (int32 I=0;I<(Where==Kept ? Spaces[Kept] : Across);++I)
        {
            const FArea A=Space(L.Grids[Where],I);
            if (All.IsValidIndex(I))
                Stack(A,All[I],!bDrag && OverPlace==Where && OverIndex==I,Pulse.Room==Where && Pulse.Cell==I ? (Pulse.bOk ? Left : -Left) : 0,bDrag && Grab.Room==Where && Grab.Cell==I ? .38f : 1);
            else if (I<Open) Empty(P,A);
            else Closed(P,A);
        }
    }

    PryorsClean::Hint(P,L.Home,PryorsKeys::Name(EKeys::Escape),bDirect ? TEXT("Close") : TEXT("Back"));
    PryorsClean::Hint(P,L.Home,TEXT("1×"),TEXT("Click transfer"),2);
    const FString Always=PryorsOnline::On() ? TEXT("Only in practice for now") : !bLoaded ? TEXT("Your money could not be read") : !Base.House ? TEXT("Without a plot you keep up to 150 000.") : TEXT("");
    const bool bNews=Now<FeedbackUntil && !Feedback.IsEmpty();
    if (bNews || !Always.IsEmpty())
        P.DrawLabel(bNews ? Feedback : Always,L.Chest.X+Pad,L.Chest.Y+Tall-.5f*Foot,17,bNews || !bLoaded ? Alert : Paint(0xa8bdd0),PanelWide-2*Pad,0,EFace::Label,20);

    if (bDrag)
    {
        const auto All=Stacks(Base,Grab.Room);
        if (!All.IsValidIndex(Grab.Cell)) return;
        // The space it would take lights up.
        if (const int32 To=L.PlaceAt(At); To!=INDEX_NONE && To!=Grab.Room)
        {
            const bool bOk=Refusal(Base,Grab.Room,To,bLoaded).IsEmpty();
            const FArea A=Space(L.Grids[To],FMath::Min(Stacks(Base,To).Num(),Spaces[To]-1));
            const auto C=bOk ? Lime : Alert;
            Fill(P,A,C.CopyWithNewOpacity(.2f),3);
            Outline(P,A,C.CopyWithNewOpacity(.6f),1,3);
        }
        const FArea Moving{float(At.X)-.5f*Side,float(At.Y)-.5f*Side,Side,Side};
        Fill(P,{Moving.X+2,Moving.Y+8,Side,Side},Paint(0x060d18,.35f),4);
        Stack(Moving,FMath::Min(Step,All[Grab.Cell]),false,0,1);
        return;
    }
    if (OverPlace==INDEX_NONE || Left>0) return;
    FTip T;
    T.Name=OverPlace==Safe ? TEXT("Safe") : OverPlace==Pouch ? TEXT("Protected pouch") : TEXT("Money");
    T.Figure=TEXT("$")+Thousands(Stacks(Base,OverPlace)[OverIndex]);
    T.Notes={OverPlace==Safe ? TEXT("Raiders never take what is in the safe.") : OverPlace==Pouch ? TEXT("You take it to the city and keep it if you die.") : TEXT("Pays for the house. Raiders can take it.")};
    if (OverPlace==Pouch) T.Notes.Add(TEXT("Shops charge the money you carry."));
    T.Stop=Refusal(Base,OverPlace,Target(Base,OverPlace),bLoaded);
    Tip(P,T,Space(L.Grids[OverPlace],OverIndex),L.Page);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeMoneyTest,"Pryors.Home.Money",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeMoneyTest::RunTest(const FString&)
{
    using namespace PryorsHomeSafePage;
    // Profiles from before the notes read and write the same text.
    for (const TCHAR* Old : {TEXT("10000,0,0,0"),TEXT("2000000,3,2,1")})
    {
        FBase Kept;
        TestTrue(TEXT("Older profile"),Kept.Decode(Old) && Kept.Encode()==Old && !Kept.House && !Kept.Safe && !Kept.Pouch);
    }
    FBase Base;
    // Both releases must round-trip the same pre-choice residence, with or without the notes suffix.
    for (const TCHAR* Record : {TEXT("31000,0,0,0,0,0,0,0,0,0,0,4,70000,5000"),
        TEXT("31000,0,0,0,0,0,0,0,0,0,0,4,70000,5000,N125000:1")})
    {
        FBase Prior;
        TestTrue(TEXT("Shared residence save format"),Prior.Decode(Record) && Prior.Encode()==Record &&
            Prior.House==4 && Prior.Safe==70000 && Prior.Pouch==5000 && Prior.Credits==31000);
    }
    FBase Mixed;
    Mixed.Credits=25000;
    Mixed.PackNotes=75000;
    Mixed.Pouch=25000;
    Mixed.Safe=33000;
    Mixed.LegacyRemainder=0;
    TestTrue(TEXT("Carried stacks round trip"),Base.Decode(Mixed.Encode()) && Base.Encode()==Mixed.Encode());
    TestTrue(TEXT("Pack before pouch"),Base.PayNotes(80000) && !Base.PackNotes && Base.Pouch==20000 && Base.Credits==25000);
    TestTrue(TEXT("Safe excluded"),!Base.PayNotes(45001) && Base.Safe==33000 && Base.AvailableNotes()==45000);
    TestTrue(TEXT("Mixed plot payment"),Apply(Mixed,EMove::Buy,0) && !Mixed.PackNotes && !Mixed.Pouch &&
        Mixed.Credits==5000 && Mixed.Safe==33000);
    Base={};
    Base.Credits=119999;
    TestFalse(TEXT("Too little for the plot"),Apply(Base,EMove::Buy,0));
    Base.Credits=1000000;
    TestFalse(TEXT("No safe without the plot"),Apply(Base,EMove::SafeIn));
    TestFalse(TEXT("Phases in order"),Apply(Base,EMove::Buy,1));
    TestTrue(TEXT("Plot"),Apply(Base,EMove::Buy,0) && Base.House==1 && Base.Credits==880000);
    TestFalse(TEXT("Never paid twice"),Apply(Base,EMove::Buy,0));
    TestTrue(TEXT("Phases 2 and 3"),Apply(Base,EMove::Buy,1) && Apply(Base,EMove::Buy,2) && Base.House==3 && Base.Credits==250000);
    TestFalse(TEXT("Not enough for phase four"),Apply(Base,EMove::Buy,3));
    auto Fourth=Base;
    Fourth.Credits=Cost[3];
    Fourth.Doors=1;
    TestTrue(TEXT("Fourth purchase skips the owner save value"),Apply(Fourth,EMove::Buy,3) && Fourth.House==5 && !Fourth.Credits && !Fourth.Doors);
    Fourth.Credits=Cost[3];
    TestFalse(TEXT("Fourth cannot be bought twice"),Apply(Fourth,EMove::Buy,3));
    Fourth.House=4;
    TestFalse(TEXT("The owner cannot buy phase four"),Apply(Fourth,EMove::Buy,3));
    TestTrue(TEXT("Rejected purchases preserve the owner and money"),Fourth.House==4 && Fourth.Credits==Cost[3]);
    int32 Moves=0;
    while (Apply(Base,EMove::SafeIn)) ++Moves;
    TestTrue(TEXT("Safe limit"),Moves==4 && Base.Safe==FBase::SafeMost && Base.Credits==50000);
    TestTrue(TEXT("Pouch takes what is left"),Apply(Base,EMove::PouchIn) && Base.Pouch==50000 && !Base.Credits && !Apply(Base,EMove::PouchIn));
    FBase Copy;
    TestTrue(TEXT("Saved whole"),Copy.Decode(Base.Encode()) && Copy.House==3 && Copy.Safe==200000 && Copy.Pouch==50000);
    TestTrue(TEXT("Back home"),Apply(Base,EMove::PouchOut) && Apply(Base,EMove::SafeOut) && Base.Credits==100000 && Base.Safe==150000);
    FBase Poor;
    Poor.Credits=140000;
    Poor.Pouch=50000;
    TestTrue(TEXT("The basement stops at its limit"),Apply(Poor,EMove::PouchOut) && Poor.Credits==FBase::Basement && Poor.Pouch==40000 && !Apply(Poor,EMove::PouchOut));
    // The stacks on screen add up to the money, and each one moves by itself.
    FBase Rich;
    Rich.House=1;
    Rich.Credits=3140000;
    Rich.Safe=190000;
    const auto Sum=[](const TArray<int32>& All) { int32 Total=0; for (const int32 One : All) Total+=One; return Total; };
    const auto Home=Stacks(Rich,Kept);
    TestTrue(TEXT("The last space holds the rest"),Home.Num()==48 && Sum(Home)==Rich.Credits && Home[0]==Step && Home.Last()>Step);
    TestTrue(TEXT("Four stacks in the safe"),Stacks(Rich,Safe).Num()==4 && Stacks(Rich,Safe).Last()==40000 && Stacks(Rich,Pouch).IsEmpty());
    EMove Move=EMove::Buy;
    TestTrue(TEXT("The small stack leaves whole"),Way(Safe,Kept,Move) && Apply(Rich,Move,0,40000) && Rich.Safe==150000 && Rich.Credits==3180000);
    TestTrue(TEXT("And comes back whole"),Way(Kept,Safe,Move) && Apply(Rich,Move,0,40000) && Rich.Safe==190000);
    TestTrue(TEXT("Only what fits"),Apply(Rich,Move) && Rich.Safe==FBase::SafeMost && !Refusal(Rich,Kept,Safe,true).IsEmpty() && Refusal(Rich,Kept,Pouch,true).IsEmpty());
    TestTrue(TEXT("Never straight from the safe to the pouch"),!Way(Safe,Pouch,Move) && !Way(Pouch,Safe,Move) && !Way(Kept,Kept,Move) && !Way(Kept,INDEX_NONE,Move));
    FBase NoPlot;
    NoPlot.Credits=100000;
    TestTrue(TEXT("Without a plot, only the pouch"),Target(NoPlot,Kept)==Pouch && !Refusal(NoPlot,Kept,Safe,true).IsEmpty() && Refusal(NoPlot,Kept,Pouch,true).IsEmpty());
    // Every stack and every place answers to the pointer.
    Rich.Pouch=FBase::PouchMost;
    for (const FVector2D Size : {FVector2D(1920,1080),FVector2D(1280,1024),FVector2D(3440,1440)})
    {
        const FLayout L(Size.X,Size.Y);
        TSet<int32> Found,Drops;
        for (float Y=0;Y<L.Page.Height;Y+=6)
            for (float X=0;X<L.Page.Width;X+=6)
            {
                int32 Place,Index;
                if (L.StackAt(Rich,FVector2D(X,Y),Place,Index)) Found.Add(Place*100+Index);
                Drops.Add(L.PlaceAt(FVector2D(X,Y)));
            }
        TestTrue(TEXT("Stacks and places"),Found.Num()==48+4+2 && Drops.Num()==Places+1);
        TestTrue(TEXT("Inside the screen"),L.Home.Y>=0 && L.Home.Y+Tall<=L.Page.Height && L.Chest.X+L.Chest.W<=L.Page.Width);
    }
    TestFalse(TEXT("Impossible safe"),Copy.Decode(TEXT("0,0,0,0,0,0,0,0,0,0,0,1,200001,0")));
    TestTrue(TEXT("The pouch of an older profile sends the rest home"),Copy.Decode(TEXT("7,0,0,0,0,0,0,0,0,0,0,1,0,100000")) && Copy.Pouch==50000 && Copy.Credits==50007);
    TestTrue(TEXT("Two stacks in the pouch"),Stacks(Copy,Pouch)==TArray<int32>{25000,25000});
    TestFalse(TEXT("Impossible pouch"),Copy.Decode(TEXT("0,0,0,0,0,0,0,0,0,0,0,1,0,100001")));
    return true;
}
#endif
