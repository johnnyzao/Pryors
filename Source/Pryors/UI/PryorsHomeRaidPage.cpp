#include "PryorsHomePanel.h"

#include "PryorsCleanCanvas.h"
#include "PryorsConnection.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsGuardRules.h"
#include "PryorsHomeMode.h"
#include "PryorsKeys.h"
#include "PryorsOnline.h"
#include "PryorsRaidRules.h"
#include "PryorsSfx.h"

// The trial raid at the computer in My Base: one empty test house for each phase, with its cameras and guards where the
// game puts them, and what its gate box holds. Drawing approved by the player on 25 December 2026.
namespace PryorsHomeRaidPage
{
    using namespace PryorsClean;
    using namespace PryorsRaidRules;
    namespace Plan=PryorsNeighbourhoodPlan;
    namespace Grid=PryorsFieldGrid;
    constexpr int32 Houses=UE_ARRAY_COUNT(Trials),Shelf=18,Guns=2;
    constexpr float GunWide=148;
    constexpr const TCHAR* Loads[Boxes]={TEXT("Empty box"),TEXT("Five"),TEXT("Full box")};

    enum class EPart : uint8 { None, House, Load, Camera, Guard, Gate, Card, Tool, Gun, Go, Close };
    struct FPart { EPart What=EPart::None; int32 Index=0; FArea At; };

    struct FLayout
    {
        FPage Page;
        FArea Map,Side,Box,Loan;
        FLayout(float SizeX,float SizeY) : Page(SizeX,SizeY)
        {
            Map={Page.Left,Page.Top,PlanWide,Tall};
            Side={Map.X+PlanWide+10,Page.Top,480,Tall};
            Box={Side.X+Pad,Side.Y+GridTop,Across*Pitch-4,3*Pitch-4};
            Loan={Box.X,Box.Y+246+TabTall+10,Box.W,PryorsClean::Side};
        }
        FArea House(int32 I) const { constexpr float W=(PlanWide-2*Pad-8)/Houses; return {Map.X+Pad+I*(W+4),Map.Y+TabTop,W,TabTall}; }
        FArea Load(int32 I) const { const float W=(Box.W-8)/Boxes; return {Box.X+I*(W+4),Side.Y+TabTop,W,TabTall}; }
        FArea Gun(int32 I) const { return {Loan.X+Pitch+I*(GunWide+4),Loan.Y,GunWide,Loan.H}; }
        FArea Go() const { return {Loan.X,Loan.Y+134,Loan.W,60}; }
        FArea Close() const { return {Map.X+Pad,Map.Y+Tall-Foot,110,Foot}; }
        FArea Around(double X,double Y,float Size) const { const auto At=OnPlan(Map,FVector2f(X,Y)); return {float(At.X)-.5f*Size,float(At.Y)-.5f*Size,Size,Size}; }
        // The plot in the picture. What a camera sees stops at its walls.
        FArea Plot() const { return {Map.X+Pad+28,Map.Y+GridTop,PlanWide-2*Pad-56,640}; }
    };

    // The cards of the gate box of that house: stacks of firewalls, then the alarm.
    TArray<FPryorsFieldItem> Cards(int32 Kind,int32 Load)
    {
        TArray<FPryorsFieldItem> Result;
        const auto Box=TrialBox(Kind,Load);
        const auto Add=[&](uint8 What,int32 Many) { auto& Item=Result.AddDefaulted_GetRef(); Item.Kind=What; Item.Count=Many; };
        for (int32 Left=Box.Firewalls;Left>0;Left-=PryorsGateBox::Stack) Add(Grid::Firewall,FMath::Min(Left,PryorsGateBox::Stack));
        if (Box.bAlarm) Add(Grid::GateAlarm,1);
        return Result;
    }
    // The raider takes the guns they have equipped. Without any, the game lends a rifle and a pistol.
    TArray<FPryorsFieldItem> Armed(const APryorsPlayerController& PC)
    {
        TArray<FPryorsFieldItem> Result;
        for (const auto& Item : PC.EquippedKit()) if (Grid::IsWeapon(Item.Kind) && Result.Num()<Guns) Result.Add(Item);
        return Result;
    }

    // Everything the pointer finds. The last one is on top.
    TArray<FPart> Parts(const FLayout& L,int32 Kind,int32 Load,int32 Carried)
    {
        TArray<FPart> Result;
        const auto Add=[&](EPart What,int32 Index,const FArea& At) { Result.Add({What,Index,At}); };
        for (int32 I=0;I<Houses;++I) Add(EPart::House,I,L.House(I));
        for (int32 I=0;I<Boxes;++I) Add(EPart::Load,I,L.Load(I));
        const auto Gate=Plan::BoxAt(Kind);
        Add(EPart::Gate,0,L.Around(Gate.X,Gate.Y,46));
        Plan::FWatch Eyes[Plan::MostWatches];
        const int32 Many=Plan::Watches(Kind,Eyes);
        for (int32 I=0;I<Many;++I) Add(EPart::Camera,I,L.Around(Eyes[I].At.X,Eyes[I].At.Y,28));
        for (int32 I=0;I<PryorsGuardRules::Posts(Kind);++I)
        {
            const auto From=PryorsGuardRules::Round(Kind,I)[0];
            Add(EPart::Guard,I,L.Around(From.X,From.Y,46));
        }
        const int32 Kept=Cards(Kind,Load).Num();
        for (int32 I=0;I<Kept;++I) Add(EPart::Card,I,Space(L.Box,I));
        Add(EPart::Tool,0,Space(L.Loan,0));
        for (int32 I=0;I<Carried;++I) Add(EPart::Gun,I,L.Gun(I));
        Add(EPart::Go,0,L.Go());
        Add(EPart::Close,0,L.Close());
        return Result;
    }
    FPart Under(const TArray<FPart>& All,FVector2D At)
    {
        for (int32 I=All.Num()-1;I>=0;--I) if (All[I].At.Contains(At)) return All[I];
        return {};
    }

    // What a basic camera sees, as the raid reads it: WatchReach metres, 60 degrees to each side. Cut at the walls of the plot.
    TArray<FVector2D> Seen(const FLayout& L,const Plan::FPoint& Eye)
    {
        const FArea Plot=L.Plot();
        const FVector2D From=OnPlan(L.Map,FVector2f(Eye.X,Eye.Y));
        TArray<FVector2D> Result={From};
        const double Middle=Eye.bAlongX ? (Eye.Way>0 ? 0 : 180) : 90*Eye.Way;
        for (int32 I=0;I<=12;++I)
        {
            const double Angle=FMath::DegreesToRadians(Middle-60+10*I);
            const FVector2D Way=OnPlan(L.Map,FVector2f(Eye.X+WatchReach*FMath::Cos(Angle),Eye.Y+WatchReach*FMath::Sin(Angle)))-From;
            double Share=1;
            if (Way.X>0) Share=FMath::Min(Share,(Plot.X+Plot.W-From.X)/Way.X);
            if (Way.X<0) Share=FMath::Min(Share,(Plot.X-From.X)/Way.X);
            if (Way.Y>0) Share=FMath::Min(Share,(Plot.Y+Plot.H-From.Y)/Way.Y);
            if (Way.Y<0) Share=FMath::Min(Share,(Plot.Y-From.Y)/Way.Y);
            Result.Add(From+Way*FMath::Max(0.,Share));
        }
        return Result;
    }
    void Lens(const FClay& B,const FArea& A)
    {
        constexpr float K=19/24.f;
        const auto At=[&](float U,float V) { return FVector2D(A.CX()+(U-12)*K,A.CY()+(V-12)*K); };
        const auto Red=Paint(0xff6b3d);
        const FVector2D Body[]={At(3,8),At(15,5),At(17,12),At(5,15)},Glass[]={At(17,7),At(21,6),At(22,10),At(18,11)};
        Polygon(B,Body,Red);
        Polygon(B,Glass,Paint(0xffd2c2));
        Stroke(B,At(9,14),At(10,20),Red,1.6f);
        Stroke(B,At(10,20),At(5,20),Red,1.6f);
    }

    FTip Tell(const FPart& Part,int32 Kind,int32 Load,const TArray<FPryorsFieldItem>& Carried)
    {
        FTip T;
        const auto Kept=Cards(Kind,Load);
        const bool bAlarm=Part.What==EPart::Card && Kept.IsValidIndex(Part.Index) && Kept[Part.Index].Kind==Grid::GateAlarm;
        switch (Part.What)
        {
        case EPart::Camera: T.Name=TEXT("Basic camera"); T.Notes={TEXT("It is slow to see you. One shot breaks it.")}; break;
        case EPart::Guard: T.Name=TEXT("Guards"); T.Notes={TEXT("They walk round the plot and shoot raiders.")}; break;
        case EPart::Gate: T.Name=TEXT("Gate box"); T.Notes={TEXT("Hack its firewalls one by one and the gate opens.")}; break;
        case EPart::Card:
            T.Name=bAlarm ? TEXT("Alarm") : TEXT("Firewall");
            T.Notes={bAlarm ? TEXT("Warns the owner when you start to hack the box.") : TEXT("Hack its firewalls one by one and the gate opens.")};
            break;
        case EPart::Tool: T.Name=TEXT("Terminal"); T.Notes={TEXT("Hacks the gate box. It is only lent for the raid.")}; break;
        case EPart::Gun: if (Carried.IsValidIndex(Part.Index)) T.Name=PryorsFieldInventoryUI::StoredCard(Carried[Part.Index]).Name; break;
        default: break;
        }
        return T;
    }
}

void FPryorsHomePanel::TickRaid(APryorsPlayerController& PC)
{
    using namespace PryorsHomeRaidPage;
    int32 W=0,H=0;
    float X=-1,Y=-1;
    PC.GetViewportSize(W,H);
    FPart Over;
    if (W>0 && H>0 && PC.GetMousePosition(X,Y) && PC.WasInputKeyJustPressed(EKeys::LeftMouseButton))
    {
        const FLayout L(W,H);
        Over=Under(Parts(L,Row,Place,Armed(PC).Num()),FVector2D(X,Y)/L.Page.Scale);
    }
    if (Over.What==EPart::Close) { Leave(PC); return; }
    if (Over.What==EPart::House || Over.What==EPart::Load)
    {
        int32& Chosen=Over.What==EPart::House ? Row : Place;
        if (Chosen!=Over.Index) PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Move);
        Chosen=Over.Index;
        return;
    }
    if (Over.What!=EPart::Go || PryorsOnline::On()) return;
    auto* Mode=PC.GetWorld() ? PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>() : nullptr;
    if (!Mode) return;
    const int32 House=Row,Load=Place;
    Close(PC);
    Mode->Raid.Start(PC,House,0,Load);
}

void FPryorsHomePanel::DrawRaid(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsHomeRaidPage;
    const FLayout L(Canvas.SizeX,Canvas.SizeY);
    const FClay Board{{HUD,Canvas,L.Page.Scale},nullptr,nullptr};
    const FDrum P{{Board}};
    float X=-1,Y=-1;
    PC.GetMousePosition(X,Y);
    const auto Carried=Armed(PC);
    const auto All=Parts(L,Row,Place,Carried.Num());
    const FPart Over=Under(All,FVector2D(X,Y)/L.Page.Scale);
    const auto White=Paint(0xffffff),Pale=Paint(0xa8bdd0),Gold=Paint(0xffc01a),Sky=Paint(0x4ad8e8),Alert=Paint(0xff6b3d),Dark=Paint(0x0c1726);
    const auto Kept=Cards(Row,Place);
    const bool bLive=!PryorsOnline::On();
    const auto Slanted=[&](const FArea& A,FLinearColor C)
    {
        const FVector2D Corners[]={{A.X+9,A.Y},{A.X+A.W,A.Y},{A.X+A.W-9,A.Y+A.H},{A.X,A.Y+A.H}};
        Polygon(P,Corners,C);
    };

    Dusk(P,L.Page.Width,L.Page.Height);
    Panel(P,L.Map,TEXT("Trial raid"));
    Panel(P,L.Side,TEXT("Gate box"));
    P.DrawLabel(PryorsText::Show(TEXT("Firewalls"))+FString::Printf(TEXT(": %d"),TrialBox(Row,Place).Firewalls),L.Side.X+L.Side.W-Pad,L.Side.Y+28,19,White,0,2,EFace::Label,0);
    Picture(P,Art[Row].Get(),{0,0,1560,1040},{L.Map.X+Pad,L.Map.Y+GridTop-31,PlanWide-2*Pad,728});
    Plan::FWatch Eyes[Plan::MostWatches];
    const int32 Many=Plan::Watches(Row,Eyes);
    for (int32 I=0;I<Many;++I)
    {
        const bool bOver=Over.What==EPart::Camera && Over.Index==I;
        Polygon(P,Seen(L,Eyes[I].At),Alert.CopyWithNewOpacity(bOver ? .45f : .25f));
    }

    for (int32 I=Kept.Num();I<Shelf;++I) { if (I<PryorsGateBox::Spaces(Row+1)) Empty(P,Space(L.Box,I)); else Closed(P,Space(L.Box,I)); }
    Tab(P,{L.Loan.X,L.Loan.Y-TabTall-10,L.Loan.W,TabTall},1,TEXT("What you take"),FString());
    for (int32 I=Carried.Num();I<Guns;++I) Empty(P,L.Gun(I));
    Empty(P,Space(L.Loan,Across-1));

    for (const auto& Part : All)
    {
        const FArea& A=Part.At;
        const bool bOver=Over.What==Part.What && Over.Index==Part.Index;
        switch (Part.What)
        {
        case EPart::House:
        {
            Plan::FWatch Theirs[Plan::MostWatches];
            const int32 Posts=PryorsGuardRules::Posts(Part.Index);
            const FString Facts=FString::Printf(TEXT("%d %s · %d %s"),Plan::Watches(Part.Index,Theirs),*Caps(TEXT("cameras")),Posts,*Caps(Posts>1 ? TEXT("Guards") : TEXT("guard")));
            Tab(P,A,1,PryorsText::Show(TEXT("House"))+FString::Printf(TEXT(" %d"),Part.Index+1),Facts,Part.Index==Row);
            if (bOver && Part.Index!=Row) Outline(P,A,Paint(0xffffff,.22f),1,0);
            break;
        }
        case EPart::Load:
        {
            const bool bChosen=Part.Index==Place;
            Slanted(A,bChosen ? Gold : Paint(0xffffff,bOver ? .17f : .08f));
            P.DrawLabel(Caps(Loads[Part.Index]),A.CX(),A.CY(),20,bChosen ? Dark : Pale,A.W-22,1,EFace::Label,40);
            break;
        }
        case EPart::Camera: Pin(P,A,Alert,bOver); Lens(P,A); break;
        case EPart::Guard: Pin(P,A,Alert,bOver); Person(P,A.CX(),A.CY(),1); break;
        case EPart::Gate:
        {
            FPryorsFieldItem Firewall;
            Firewall.Kind=Grid::Firewall;
            Pin(P,A,Sky,bOver);
            Icon(P,PryorsFieldInventoryUI::StoredCard(Firewall).Icon,A.CX(),A.CY(),38);
            break;
        }
        case EPart::Card: case EPart::Tool:
        {
            FPryorsFieldItem Item;
            if (Part.What==EPart::Tool) Item.Kind=Grid::Terminal; else Item=Kept[Part.Index];
            const auto Card=PryorsFieldInventoryUI::StoredCard(Item);
            Tile(P,A,Card.Icon,PryorsFieldInventoryUI::RarityColour(Card.Rarity),Item.Count>1 ? FString::Printf(TEXT("×%d"),Item.Count) : FString(),bOver);
            break;
        }
        case EPart::Gun:
        {
            const auto Card=PryorsFieldInventoryUI::StoredCard(Carried[Part.Index]);
            Tile(P,A,Card.Icon,PryorsFieldInventoryUI::RarityColour(Card.Rarity),FString(),bOver,0,A.W-12);
            break;
        }
        case EPart::Go:
            Slanted(A,!bLive ? Paint(0xffffff,.08f) : bOver ? Paint(0xffd35c) : Gold);
            P.DrawLabel(Caps(TEXT("Start the raid")),A.CX(),A.CY(),26,bLive ? Dark : Pale,A.W-40,1,EFace::Label,40);
            break;
        default: break;
        }
    }
    const auto Note=[&](float Mid,const TCHAR* Text,FLinearColor C) { P.DrawLabel(PryorsText::Show(Text),L.Loan.X+4,Mid,16,C,L.Loan.W-8,0,EFace::Text,0); };
    Note(L.Loan.Y+109,TEXT("Empty test plots. Nothing is won and nothing is lost."),Pale);
    if (!bLive) Note(L.Go().Y+82,TEXT("Only in practice for now"),Alert);
    else if (Carried.IsEmpty()) Note(L.Go().Y+82,TEXT("You borrow the terminal, a rifle and a pistol."),Pale);
    PryorsClean::Hint(P,L.Map,PryorsKeys::Name(EKeys::Escape),bDirect ? TEXT("Close") : TEXT("Back"));
    Tip(P,Tell(Over,Row,Place,Carried),Over.At,L.Page);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeTrialTest,"Pryors.Home.Trial",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeTrialTest::RunTest(const FString&)
{
    using namespace PryorsHomeRaidPage;
    for (int32 Kind=0;Kind<Houses;++Kind)
    {
        // The raid starts with the house that is on screen.
        TestEqual(TEXT("Tab and house"),int32(Trials[Kind].Kind),Kind);
        for (int32 Load=0;Load<Boxes;++Load)
        {
            int32 Walls=0,Bells=0;
            const auto Kept=Cards(Kind,Load);
            for (const auto& Item : Kept) (Item.Kind==Grid::Firewall ? Walls : Bells)+=Item.Count;
            const auto Box=TrialBox(Kind,Load);
            TestTrue(TEXT("The spaces show what the box holds"),Walls==Box.Firewalls && Bells==int32(Box.bAlarm) && Kept.Num()<=PryorsGateBox::Spaces(Kind+1));
        }
        TestEqual(TEXT("Full to the last space"),Cards(Kind,Boxes-1).Num(),PryorsGateBox::Spaces(Kind+1));
    }
    // Every part can be reached, on a wide and on a narrow screen, and no camera sees out of the plot.
    for (const FVector2D Size : {FVector2D(1920,1080),FVector2D(1280,1024),FVector2D(3440,1440)})
        for (int32 Kind=0;Kind<Houses;++Kind)
        {
            const FLayout L(Size.X,Size.Y);
            const auto All=Parts(L,Kind,Boxes-1,Guns);
            TSet<int32> Found;
            for (const auto& Part : All)
                TestTrue(TEXT("Inside the screen"),Part.At.X>=0 && Part.At.Y>=0 && Part.At.X+Part.At.W<=L.Page.Width && Part.At.Y+Part.At.H<=L.Page.Height);
            for (float Y=0;Y<L.Page.Height;Y+=6)
                for (float X=0;X<L.Page.Width;X+=6)
                    if (const FPart Hit=Under(All,FVector2D(X,Y)); Hit.What!=EPart::None) Found.Add(int32(Hit.What)*100+Hit.Index);
            TestEqual(TEXT("Every part answers to the pointer"),Found.Num(),All.Num());
            Plan::FWatch Eyes[Plan::MostWatches];
            const FArea Plot=L.Plot();
            for (int32 I=0;I<Plan::Watches(Kind,Eyes);++I)
                for (const auto& At : Seen(L,Eyes[I].At))
                    TestTrue(TEXT("What it sees stays on the plot"),At.X>=Plot.X-1 && At.X<=Plot.X+Plot.W+1 && At.Y>=Plot.Y-1 && At.Y<=Plot.Y+Plot.H+1);
        }
    return true;
}
#endif
