#include "PryorsHomePanel.h"

#include "PryorsCleanCanvas.h"
#include "PryorsConnection.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsGateBox.h"
#include "PryorsHomeGuards.h"
#include "PryorsHomeMode.h"
#include "PryorsHouseRules.h"
#include "PryorsKeys.h"
#include "PryorsNeighbourhood.h"
#include "PryorsOnline.h"
#include "PryorsSfx.h"

// The house at the computer in My Base: the plot of the player as an open model, with what it has and what the next
// phase adds, and the storage beside it. Drawing approved by the player on 25 December 2026.
namespace PryorsHomeHousePage
{
    using namespace PryorsClean;
    using namespace PryorsHouseRules;
    using PryorsCity::FBase;
    namespace Grid=PryorsFieldGrid;
    namespace Guards=PryorsHomeGuards;
    namespace Box=PryorsGateBox;

    constexpr const TCHAR* PhaseNames[Phases]={TEXT("Plot and first house"),TEXT("House, phase 2"),TEXT("House, phase 3"),TEXT("House, phase 4")};
    constexpr const TCHAR* PhaseNotes[Phases]={TEXT("Walled plot with the first house, for good."),
        TEXT("Adds the security room and a storeroom. Nothing you own moves."),TEXT("Adds a wing with the guards' room and the meeting room."),
        TEXT("Move to the fourth house with a basement and two garage doors.")};

    // The approved plan, in metres. The first three phases share rooms. The fourth has a separate plot.
    struct FRoom { const TCHAR* Name; float X0,Y0,X1,Y1; };
    constexpr FRoom Rooms[]={{TEXT("Bedroom"),-35.8f,-23.8f,-27.1f,-16},{TEXT("Storage room"),-26.9f,-23.8f,-17.1f,-16},
        {TEXT("Workbench room"),-16.9f,-23.8f,-8.2f,-16},{TEXT("Office"),-35.8f,-15.8f,-28.1f,-6.2f},{TEXT("Living room"),-27.9f,-15.8f,-15.1f,-6.2f},
        {TEXT("Hall"),-14.9f,-15.8f,-8.2f,-6.2f},{TEXT("Dressing room"),-42.9f,-23.8f,-36,-16},{TEXT("Bathroom"),-49.8f,-23.8f,-43.1f,-16},
        {TEXT("Kitchen"),-49.8f,-15.8f,-36,-6.2f},{TEXT("Gym"),-49.8f,-6,-38.2f,7.6f},{TEXT("Games room"),-49.8f,7.8f,-38.2f,21.8f},
        {TEXT("Security room"),-38,-6,-26.2f,1.2f},{TEXT("Storeroom"),-38,1.4f,-26.2f,5.8f},
        {TEXT("Guards' room"),-17.8f,-6,-8.2f,1.8f},{TEXT("Meeting room"),-17.8f,2,-8.2f,9.8f},
        // FourthRooms and FourthCuts, in plot coordinates.
        {TEXT("Living room"),-26,-8.32f,-18.6f,.08f},{TEXT("Hall"),-18.4f,-8.32f,-14.2f,-3.92f},
        {TEXT("Kitchen"),-14,-8.32f,-8.2f,-3.92f},{TEXT("Hall"),-26,-10.72f,-8.2f,-8.52f},
        {TEXT("Bedroom"),-26,-16.52f,-20,-10.92f},{TEXT("Bathroom"),-19.8f,-16.52f,-16.6f,-13.82f},
        {TEXT("Bathroom"),-19.8f,-13.62f,-16.6f,-10.92f},{TEXT("Bedroom"),-16.4f,-16.52f,-10.8f,-10.92f},
        {TEXT("Garage"),-8,-5.92f,2.8f,4.08f},{TEXT("Storage room"),-8,-10.52f,-2.7f,-6.12f},
        {TEXT("Office"),-2.5f,-10.52f,2.8f,-6.12f},{TEXT("Basement stairs"),-10.6f,-16.52f,-8.2f,-10.72f},
        {TEXT("Basement stairs"),-23.8f,-19.02f,-17.34f,-16.72f},{TEXT("Container"),10.55f,-3.92f,15.45f,8.28f},
        {TEXT("Workshop"),18.7f,-1.92f,32.7f,18.08f}};
    constexpr int32 FourthStart=15;
    constexpr int32 RoomsOf[Phases]={11,13,FourthStart,int32(UE_ARRAY_COUNT(Rooms))};
    // What a phase adds. The first one is the whole plot.
    constexpr FRoom News[Phases]={{TEXT(""),-55.8f,-24.9f,23.6f,27.9f},{TEXT(""),-38,-6,-26,6},{TEXT(""),-18,-6,-8,10},{TEXT(""),-29.4f,-21.28f,34.72f,21.28f}};
    const FVector2f Posts[Guards::Most]={{-4.4f,24.6f},{10.4f,-9.4f},{-23,8}};
    const FVector2f FourthPosts[Guards::Most]={{1,18.28f},{8,11.28f},{23,7.78f}};
    const FVector2f GateAt={6.4f,23.4f},SafeAt={-34.6f,-17.9f};

    constexpr float HouseWide=PlanWide,StoreWide=480,Metre=PlanMetre;
    constexpr int32 Shelf=24;
    constexpr double HoldSeconds=1;

    enum class EPart : uint8 { None, Tab, Room, News, Guard, Post, Later, Gate, Safe, Ware, Stock, Raid, Close };
    struct FPart { EPart What=EPart::None; int32 Index=0; FArea At; };
    // What waits for the gate box: where it is, and its card.
    struct FStock { int32 Room=0,Cell=0; FPryorsFieldItem Item; };
    TArray<FStock> Stock(const FBase& Base)
    {
        TArray<FStock> Result;
        for (int32 R=0;R<FBase::RoomCount;++R)
            for (const auto& Item : Base.Rooms[R])
                if (Grid::IsGateItem(Item.Kind)) Result.Add({R,Item.Cell,Item});
        return Result;
    }

    struct FWare { bool bAlarm; int32 Many; };
    constexpr FWare Wares[]={{false,1},{false,Box::Stack},{true,1}};

    struct FLayout
    {
        FPage Page;
        FArea House,Store,Shop,Kept;
        FLayout(float SizeX,float SizeY) : Page(SizeX,SizeY)
        {
            House={Page.Left,Page.Top,HouseWide,Tall};
            Store={Page.Left+HouseWide+10,Page.Top,StoreWide,Tall};
            Shop={Store.X+Pad,Store.Y+GridTop,Across*Pitch-4,Side};
            Kept={Shop.X,Shop.Y+112+TabTall+10,Shop.W,4*Pitch-4};
        }
        FVector2D On(FVector2f Metres,bool bFourth) const
        {
            // The orthographic fourth camera is centred on X=2.66 instead of -16.
            if (bFourth) Metres.X-=18.66f;
            return OnPlan(House,Metres);
        }
        FArea On(const FRoom& R,bool bFourth) const
        {
            const auto A=On(FVector2f(R.X0,R.Y0),bFourth),B=On(FVector2f(R.X1,R.Y1),bFourth);
            return {float(A.X),float(A.Y),float(B.X-A.X),float(B.Y-A.Y)};
        }
        FArea Around(FVector2f Metres,float Size,bool bFourth) const { const auto At=On(Metres,bFourth); return {float(At.X)-.5f*Size,float(At.Y)-.5f*Size,Size,Size}; }
        FArea Tab(int32 I) const { constexpr float W=(HouseWide-2*Pad-4*(Phases-1))/Phases; return {House.X+Pad+I*(W+4),House.Y+TabTop,W,TabTall}; }
        // The walls of what is new rise a little above its floor.
        FArea Fresh(int32 Phase) const
        {
            FArea A=On(News[Phase],Phase==3);
            const float Up=Phase ? .85f*Metre : 0;
            A.Y-=Up; A.H+=Up;
            return A;
        }
        FArea Raid() const { return {Shop.X,Kept.Y+322,Shop.W,56}; }
        FArea Close() const { return {House.X+Pad,House.Y+Tall-Foot,110,Foot}; }
    };

    // Everything the pointer finds. The last one is on top. View counts phases from zero.
    TArray<FPart> Parts(const FLayout& L,const FBase& Base,int32 View)
    {
        TArray<FPart> Result;
        const auto Add=[&](EPart What,int32 Index,const FArea& At) { Result.Add({What,Index,At}); };
        if (Base.House!=4) for (int32 I=0;I<Phases;++I) Add(EPart::Tab,I,L.Tab(I));
        const bool bFourth=View==3;
        for (int32 I=bFourth ? FourthStart : 0;I<RoomsOf[View];++I) Add(EPart::Room,I,L.On(Rooms[I],bFourth));
        if (View>=Base.House) Add(EPart::News,View,L.Fresh(View));
        if (Base.House)
        {
            const uint32 Taken=Guards::Mask(Base);
            for (int32 I=0;I<FMath::Min(View+1,Guards::Most);++I)
                Add(I>=Guards::Posts(Base) ? EPart::Later : Taken>>I&1 ? EPart::Guard : EPart::Post,I,L.Around(bFourth ? FourthPosts[I] : Posts[I],46,bFourth));
            Add(EPart::Gate,0,L.Around(bFourth ? FVector2f(4.2f,20.82f) : GateAt,46,bFourth));
            Add(EPart::Safe,0,L.Around(bFourth ? FVector2f(-2.2f,-10.22f) : SafeAt,46,bFourth));
        }
        for (int32 I=0;I<int32(UE_ARRAY_COUNT(Wares));++I) Add(EPart::Ware,I,Space(L.Shop,I));
        const int32 Kept=FMath::Min(Shelf,Stock(Base).Num());
        for (int32 I=0;I<Kept;++I) Add(EPart::Stock,I,Space(L.Kept,I));
        Add(EPart::Raid,0,L.Raid());
        Add(EPart::Close,0,L.Close());
        return Result;
    }
    FPart Under(const TArray<FPart>& All,FVector2D At)
    {
        for (int32 I=All.Num()-1;I>=0;--I) if (All[I].At.Contains(At)) return All[I];
        return {};
    }
    // The last post hired is the first to go.
    int32 LastGuard(const FBase& Base) { const uint32 Bits=Guards::Mask(Base); return Bits ? int32(FMath::FloorLog2(Bits)) : INDEX_NONE; }

    // Why it cannot be done. The page shows it and the action obeys it.
    FString Refusal(const FBase& Base,const FPart& Part,bool bLoaded)
    {
        const bool bMoney=Part.What==EPart::News || Part.What==EPart::Ware || Part.What==EPart::Stock || Part.What==EPart::Post || Part.What==EPart::Guard;
        if (!bMoney) return {};
        if (PryorsOnline::On()) return TEXT("Only in practice for now");
        if (!bLoaded) return TEXT("Your money could not be read");
        switch (Part.What)
        {
        case EPart::News:
            if (!Base.House) return TEXT("Choose a plot on the street first");
            if (Base.House<Part.Index) return TEXT("Buy the previous one first");
            return Base.AvailableNotes()<Cost[Part.Index] ? TEXT("Not enough money") : TEXT("");
        case EPart::Ware:
        {
            const auto& Ware=Wares[Part.Index];
            FBase Trial=Base;
            if (!Base.House) return TEXT("The gate box comes with the plot");
            if (Base.AvailableNotes()<Ware.Many*Box::Price(Ware.bAlarm)) return TEXT("Not enough money");
            return Box::Buy(Trial,Ware.bAlarm,Ware.Many) ? TEXT("") : TEXT("No room in the storage");
        }
        case EPart::Stock:
        {
            const auto Kept=Stock(Base);
            FBase Trial=Base;
            return Kept.IsValidIndex(Part.Index) && Box::Shift(Trial,Kept[Part.Index].Room,Kept[Part.Index].Cell,Box::BoxRoom) ? TEXT("") : TEXT("No more fits");
        }
        case EPart::Post:
            switch (Guards::Stops(Base))
            {
            case Guards::EStop::NoHouse: return TEXT("Guards come after the plot");
            case Guards::EStop::Full: return TEXT("Every post has a guard");
            case Guards::EStop::Money: return TEXT("Not enough money");
            default: return {};
            }
        default: return {};
        }
    }

    FTip Tell(const FBase& Base,const FPart& Part,bool bLoaded)
    {
        FTip T;
        static_assert(Guards::Hire==6000 && Guards::Week==6000);
        T.Stop=Refusal(Base,Part,bLoaded);
        switch (Part.What)
        {
        case EPart::Room: T.Name=Rooms[Part.Index].Name; break;
        case EPart::News: T.Name=PhaseNames[Part.Index]; T.Notes={PhaseNotes[Part.Index]}; break;
        case EPart::Guard:
        {
            T.Name=TEXT("Guards");
            T.Figure=FString::Printf(TEXT("%d / %d"),Guards::Count(Base),Guards::Posts(Base));
            T.Notes={TEXT("They walk round the plot and shoot raiders.")};
            const int32 Days=FMath::Max(0,FMath::DivideAndRoundUp(Base.GuardsDue[Part.Index]-Guards::Clock(),24));
            T.Notes.Add(Days>1 ? PryorsText::Show(TEXT("Days until the next payment"))+FString::Printf(TEXT(": %d"),Days) : PryorsText::Show(TEXT("The next payment is within a day")));
            T.Notes.Add(TEXT("Unpaid guards leave. The safe does not pay them."));
            if (Part.Index==LastGuard(Base)) T.Notes.Add(TEXT("Hold to let one go."));
            break;
        }
        case EPart::Post: T.Name=TEXT("Hire a guard"); T.Notes={TEXT("6 000 now and 6 000 every 7 days, never from the safe.")}; break;
        case EPart::Gate: T.Name=TEXT("Gate box"); T.Notes={TEXT("Firewalls that keep the gate shut.")}; break;
        case EPart::Safe: T.Name=TEXT("Safe"); T.Notes={TEXT("Raiders never take what is in the safe.")}; break;
        case EPart::Ware: case EPart::Stock:
        {
            const auto Kept=Stock(Base);
            const bool bWare=Part.What==EPart::Ware;
            const bool bAlarm=bWare ? Wares[Part.Index].bAlarm : Kept.IsValidIndex(Part.Index) && Kept[Part.Index].Item.Kind==Grid::GateAlarm;
            T.Name=bAlarm ? TEXT("Alarm") : TEXT("Firewall");
            T.Notes={bAlarm ? TEXT("Warns you when somebody starts to hack the box.") : TEXT("Raiders hack them one by one to open the gate."),
                bWare ? TEXT("It goes to the storage. Move it into the gate box.") : TEXT("Click to send it to the gate box.")};
            break;
        }
        case EPart::Raid: T.Name=TEXT("Trial raid"); T.Notes={TEXT("Learn to break into a plot, with nobody inside.")}; break;
        default: break;
        }
        return T;
    }

    void Dashes(const FHUDText& B,const FArea& A,FLinearColor C)
    {
        const FVector2D Corners[]={{A.X,A.Y},{A.X+A.W,A.Y},{A.X+A.W,A.Y+A.H},{A.X,A.Y+A.H}};
        for (int32 I=0;I<4;++I)
        {
            const FVector2D From=Corners[I],Way=(Corners[(I+1)%4]-From).GetSafeNormal();
            const float Long=FVector2D::Distance(From,Corners[(I+1)%4]);
            for (float At=0;At<Long;At+=19) Stroke(B,From+Way*At,From+Way*FMath::Min(Long,At+12),C,3);
        }
    }
}

void FPryorsHomePanel::TickHouse(APryorsPlayerController& PC)
{
    using namespace PryorsHomeHousePage;
    int32 W=0,H=0;
    float X=-1,Y=-1;
    PC.GetViewportSize(W,H);
    if (W<=0 || H<=0 || !PC.GetMousePosition(X,Y)) { Hold={}; return; }
    const FLayout L(W,H);
    HousePointer(PC,FVector2D(X,Y)/L.Page.Scale,PC.WasInputKeyJustPressed(EKeys::LeftMouseButton),
        PC.IsInputKeyDown(EKeys::LeftMouseButton),FPlatformTime::Seconds());
}

#if !UE_BUILD_SHIPPING
void FPryorsHomePanel::ProbePurchase(APryorsPlayerController& PC,int32 Phase)
{
    using namespace PryorsHomeHousePage;
    int32 W=0,H=0;
    PC.GetViewportSize(W,H);
    const FLayout L(W,H);
    const double Now=FPlatformTime::Seconds();
    const auto Tab=L.Tab(Phase);
    HousePointer(PC,{Tab.X+10,Tab.Y+10},true,true,Now);
    const auto A=L.Fresh(Phase);
    const FVector2D Point(A.X+A.W*.5f,A.Y+A.H*.5f);
    HousePointer(PC,Point,true,true,Now);
    HousePointer(PC,Point,false,true,Now+HoldSeconds+.1);
}
#endif

void FPryorsHomePanel::HousePointer(APryorsPlayerController& PC,FVector2D Point,bool bPressed,bool bDown,double Now)
{
    using namespace PryorsHomeHousePage;
    int32 W=0,H=0;
    PC.GetViewportSize(W,H);
    const FLayout L(W,H);
    const FPart Over=Under(Parts(L,Base,Stage),Point);
    const auto Say=[&](const FString& Text,bool bBad) { Feedback=Text; bError=bBad; FeedbackUntil=Now+2.6; };
    const auto Save=[&](const TCHAR* Done,TFunctionRef<bool(FBase&)> Change)
    {
        const bool bSaved=Commit(PC,Change);
        Say(bSaved ? Done : TEXT("Not saved. Nothing changed."),!bSaved);
        return bSaved;
    };

    // A second on the same place buys the phase or lets the guard go.
    if (Hold.What!=0)
    {
        if (!bDown || int32(Over.What)!=Hold.What || Over.Index!=Hold.Index) { Hold={}; return; }
        if (Now-Hold.Since<HoldSeconds) return;
        Hold={};
        if (Over.What==EPart::Guard)
        {
            Save(TEXT("The guard left"),[](FBase& Changed) { return Guards::LetGo(Changed); });
            return;
        }
        const int32 Shown=PryorsNeighbourhood::ResidenceChoice();
        if (!Save(TEXT("It is yours"),[&](FBase& Changed) { return Changed.House && Apply(Changed,EMove::Buy,Over.Index); })) return;
        // From the first purchase on, the street shows what was bought instead of the house chosen for tests.
        PryorsNeighbourhood::Forget();
        if (PryorsNeighbourhood::ResidenceChoice()==Shown) return;
        Close(PC);
        APryorsHomeMode::Travel(&PC);
        return;
    }

    if (!bPressed || Over.What==EPart::None) return;
    if (const FString Stop=Refusal(Base,Over,bLoaded); !Stop.IsEmpty())
    {
        Say(Stop,true);
        Pulse={int32(Over.What),Over.Index,false,Now};
        return;
    }
    switch (Over.What)
    {
    case EPart::Tab:
        if (Stage!=Over.Index) PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Move);
        Stage=Over.Index;
        break;
    case EPart::News: Hold={int32(Over.What),Over.Index,Now}; break;
    case EPart::Guard: if (Over.Index==LastGuard(Base)) Hold={int32(Over.What),Over.Index,Now}; break;
    case EPart::Post:
        Save(TEXT("The guard is on the way to the post"),[](FBase& Changed) { return Guards::Take(Changed,Guards::Clock()); });
        break;
    case EPart::Ware:
    {
        const auto Ware=Wares[Over.Index];
        if (!Save(TEXT("In the storage"),[&](FBase& Changed) { return Box::Buy(Changed,Ware.bAlarm,Ware.Many); })) break;
        // The last one of its kind is where it arrived.
        const auto Kept=Stock(Base);
        const uint8 Kind=Box::Kind(Ware.bAlarm);
        for (int32 I=0;I<Kept.Num();++I) if (Kept[I].Item.Kind==Kind) Pulse={int32(EPart::Stock),I,true,Now};
        break;
    }
    case EPart::Stock:
    {
        const auto Sent=Stock(Base)[Over.Index];
        const bool bSaved=Commit(PC,[&](FBase& Changed)
        {
            // Places follow the file, so it must be the one on screen.
            const auto There=Stock(Changed);
            return There.IsValidIndex(Over.Index) && There[Over.Index].Room==Sent.Room && There[Over.Index].Cell==Sent.Cell && There[Over.Index].Item.Kind==Sent.Item.Kind &&
                Box::Shift(Changed,Sent.Room,Sent.Cell,Box::BoxRoom);
        },false);
        if (!bSaved) { Say(TEXT("Not saved. Nothing changed."),true); break; }
        FeedbackUntil=0;
        Pulse={int32(EPart::Gate),0,true,Now};
        PryorsFieldInventoryUI::TransferCue(&PC);
        if (PC.GetWorld()) PryorsNeighbourhood::ShowDevices(*PC.GetWorld());
        break;
    }
    case EPart::Gate: Enter(PC,EPage::Box); break;
    case EPart::Safe: Enter(PC,EPage::Safe); break;
    case EPart::Raid: Enter(PC,EPage::Raid); break;
    case EPart::Close: Leave(PC); break;
    default: break;
    }
}

void FPryorsHomePanel::DrawHouse(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsHomeHousePage;
    const FLayout L(Canvas.SizeX,Canvas.SizeY);
    const FHUDText Board{{HUD,Canvas,L.Page.Scale},nullptr};
    const FHUDPen P{{Board}};
    float X=-1,Y=-1;
    PC.GetMousePosition(X,Y);
    const auto All=Parts(L,Base,Stage);
    const FPart Over=Under(All,FVector2D(X,Y)/L.Page.Scale);
    const double Now=FPlatformTime::Seconds();
    const auto White=Paint(0xffffff),Pale=Paint(0xa8bdd0),Gold=Paint(0xffffff),Lime=Paint(0xb8f25a),Sky=Paint(0x4ad8e8),Alert=Paint(0xff6b3d),Dark=Paint(0x0c1726);
    const float Left=Pulse.Room==INDEX_NONE ? 0 : FMath::Clamp(1-float(Now-Pulse.At)/.55f,0.f,1.f);
    const auto Beat=[&](const FPart& Part) { return Pulse.Room==int32(Part.What) && Pulse.Cell==Part.Index ? (Pulse.bOk ? Left : -Left) : 0.f; };
    const auto Held=[&](const FPart& Part) { return Hold.What==int32(Part.What) && Hold.Index==Part.Index ? FMath::Clamp(float((Now-Hold.Since)/HoldSeconds),0.f,1.f) : 0.f; };
    const auto Price=[](int32 Amount) { return TEXT("$")+Thousands(Amount); };
    const auto Ink=[&](const FString& Text,float MidX,float MidY,float Size,FLinearColor C) { P.DrawLabel(Text,MidX,MidY,Size,C,0,1,EFace::Label,0,Paint(0x060d18,.9f)); };
    UTexture2D* const Pictures=Art[MoneyArt].Get();

    Dusk(P,L.Page.Width,L.Page.Height);
    Panel(P,L.House,TEXT("House"));
    Panel(P,L.Store,TEXT("Balance"),Thousands(Base.AvailableNotes()));
    if (Base.House==4)
        Tab(P,L.Tab(0),1,PryorsText::Show(Base.bBrickOwner ? TEXT("Brick house") : TEXT("Ranch")),Caps(TEXT("Yours")),true);
    else for (int32 I=0;I<Phases;++I)
    {
        const FArea A=L.Tab(I);
        Tab(P,A,1,PryorsText::Show(TEXT("Phase"))+FString::Printf(TEXT(" %d"),I+1),Base.House>I ? Caps(TEXT("Yours")) : Caps(Price(Cost[I])),I==Stage);
        if (I!=Stage && Over.What==EPart::Tab && Over.Index==I) Outline(P,A,Paint(0xffffff,.22f),1,0);
    }
    Picture(P,Art[Stage].Get(),{0,0,1560,1040},{L.House.X+Pad,L.House.Y+GridTop-31,1092,728});

    // The shop and what waits for the gate, under their tabs.
    const FArea ShopTab{L.Shop.X,L.Store.Y+TabTop,L.Shop.W,TabTall},KeptTab{L.Kept.X,L.Kept.Y-TabTall-10,L.Kept.W,TabTall};
    const auto Kept=Stock(Base);
    Tab(P,ShopTab,1,TEXT("Buy"),FString());
    Tab(P,KeptTab,1,TEXT("For the gate box"),FString::FromInt(Kept.Num()));
    for (int32 I=UE_ARRAY_COUNT(Wares);I<Across;++I) Empty(P,Space(L.Shop,I));
    for (int32 I=Kept.Num();I<Shelf;++I) Empty(P,Space(L.Kept,I));

    for (const auto& Part : All)
    {
        const FArea& A=Part.At;
        const bool bOver=Over.What==Part.What && Over.Index==Part.Index;
        const float Done=Held(Part);
        switch (Part.What)
        {
        case EPart::Room: if (bOver) Outline(P,A,Paint(0xffffff,.69f),2,0); break;
        case EPart::News:
        {
            const bool bNext=Part.Index==Base.House;
            P.Panel(A.X,A.Y,A.W,A.H,Gold.CopyWithNewOpacity(bOver && bNext ? .40f : .24f),0);
            Dashes(P,A,Gold);
            // The price in the middle. It fills while the button is held.
            const FString Text=Price(Cost[Part.Index]);
            const float W=PryorsPrompt::Wide(P,Text,22)+30,TagX=A.CX()-.5f*W,TagY=A.CY()-19+Beat(Part)*4;
            const FVector2D Corners[]={{TagX+7,TagY},{TagX+W,TagY},{TagX+W-7,TagY+38},{TagX,TagY+38}};
            Polygon(P,Corners,bNext ? Gold : Paint(0x0c1726,.88f));
            if (Done>0) P.Panel(TagX+2,TagY+34,(W-9)*Done,4,Dark,0);
            P.DrawLabel(Text,A.CX(),TagY+19,22,bNext ? Dark : Gold,W-16,1,EFace::Label,0);
            break;
        }
        case EPart::Guard:
            Pin(P,A,Beat(Part)<0 ? Alert : Lime,bOver);
            Person(P,A.CX(),A.CY(),1);
            if (Done>0) P.Panel(A.X,A.Y+A.H-4,A.W*Done,4,Gold,0);
            break;
        case EPart::Post:
            Pin(P,A,Beat(Part)<0 ? Alert : Gold,bOver);
            Stroke(P,{A.CX()-8,A.CY()},{A.CX()+8,A.CY()},Gold,3);
            Stroke(P,{A.CX(),A.CY()-8},{A.CX(),A.CY()+8},Gold,3);
            break;
        case EPart::Later:
            Pin(P,A,Gold,false,.75f);
            Person(P,A.CX(),A.CY(),.75f);
            break;
        case EPart::Gate:
        {
            FPryorsFieldItem Firewall;
            Firewall.Kind=Grid::Firewall;
            Pin(P,A,Beat(Part)>0 ? Lime : Sky,bOver);
            Icon(P,PryorsFieldInventoryUI::StoredCard(Firewall).Icon,A.CX(),A.CY(),38);
            Ink(FString::Printf(TEXT("%d / %d"),Box::Cards(Base).Num(),Box::Spaces(Base.House)),A.CX(),A.Y+A.H+10,17,White);
            break;
        }
        case EPart::Safe:
            Pin(P,A,Lime,bOver);
            Picture(P,Pictures,{0,640,128,128},{A.CX()-18,A.CY()-18,36,36});
            Ink(Thousands(Base.Safe),A.CX(),A.Y+A.H+10,17,White);
            break;
        case EPart::Ware: case EPart::Stock:
        {
            const bool bWare=Part.What==EPart::Ware;
            FPryorsFieldItem Item;
            if (bWare) { Item.Kind=Box::Kind(Wares[Part.Index].bAlarm); Item.Count=Wares[Part.Index].Many; }
            else Item=Kept[Part.Index].Item;
            const auto Card=PryorsFieldInventoryUI::StoredCard(Item);
            const bool bPoor=bWare && !Refusal(Base,Part,bLoaded).IsEmpty();
            Tile(P,A,Card.Icon,PryorsFieldInventoryUI::RarityColour(Card.Rarity),Item.Count>1 ? FString::Printf(TEXT("×%d"),Item.Count) : FString(),bOver,Beat(Part),46,0,bPoor ? .42f : 1);
            if (bWare) P.DrawLabel(Thousands(Item.Count*Box::Price(Wares[Part.Index].bAlarm)),A.CX(),A.Y+A.H+15,17,bPoor ? Pale : Gold,Side,1,EFace::Label,0);
            break;
        }
        case EPart::Raid:
            Fill(P,A,Paint(0xffffff,.043f),3);
            Outline(P,A,bOver ? Gold : Paint(0xffffff,.05f),bOver ? 2 : 1,3);
            P.DrawLabel(Caps(TEXT("Trial raid")),A.X+18,A.CY(),20,White,A.W-36,0,EFace::Label,40);
            break;
        default: break;
        }
    }

    PryorsClean::Hint(P,L.House,PryorsKeys::Name(EKeys::Escape),TEXT("Close"));
    if (Base.House && Stage==FMath::Min(Base.House,Phases)) PryorsClean::Hint(P,L.House,TEXT("1×"),TEXT("Hold to buy"),2);
    PryorsClean::Hint(P,L.Store,TEXT("1×"),TEXT("Buy or send to the gate"));
    const FString Always=PryorsOnline::On() ? TEXT("Only in practice for now") : !bLoaded ? TEXT("Your money could not be read") : TEXT("");
    if (Now<FeedbackUntil || !Always.IsEmpty())
        P.DrawLabel(Always.IsEmpty() ? Feedback : Always,L.House.CX(),L.House.Y+Tall-.5f*Foot,17,Always.IsEmpty() && !bError ? Lime : Alert,460,1,EFace::Label,20);
    if (!Hold.What) Tip(P,Tell(Base,Over,bLoaded),Over.At,L.Page);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomePlanTest,"Pryors.Home.Plan",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomePlanTest::RunTest(const FString&)
{
    using namespace PryorsHomeHousePage;
    const auto Why=[](const FBase& Base,EPart What,int32 Index) { return Refusal(Base,{What,Index,{}},true); };
    const auto Free=[&](const FBase& Base,EPart What,int32 Index) { return Why(Base,What,Index).IsEmpty(); };

    // Phases, in order, with the same reasons the page shows.
    FBase Base;
    Base.Credits=20000000;
    for (int32 Phase=0;Phase<Phases;++Phase)
        TestEqual(TEXT("Choose a plot before buying at the desk"),Why(Base,EPart::News,Phase),FString(TEXT("Choose a plot on the street first")));
    Base.House=1;
    TestTrue(TEXT("A legacy home can buy its next phase"),Free(Base,EPart::News,1) && !Free(Base,EPart::News,2));
    TestFalse(TEXT("Nothing without reading the money"),Refusal(Base,{EPart::News,0,{}},false).IsEmpty());

    // Firewalls and the alarm.
    FBase Shop;
    Shop.Credits=2499;
    TestTrue(TEXT("No firewalls without the plot"),!Free(Shop,EPart::Ware,0) && !Free(Shop,EPart::Ware,1));
    Shop.House=1;
    TestTrue(TEXT("One, but not five nor the alarm"),Free(Shop,EPart::Ware,0) && !Free(Shop,EPart::Ware,1) && !Free(Shop,EPart::Ware,2));
    Shop.Credits=2500;
    TestTrue(TEXT("Five or the alarm"),Free(Shop,EPart::Ware,1) && Free(Shop,EPart::Ware,2));

    // What was bought waits on the shelf and goes to the box, until it is full.
    Shop.Credits=1000000;
    for (int32 I=0;I<9;++I) Box::Buy(Shop,false,Box::Stack);
    TestTrue(TEXT("Nine stacks wait"),Stock(Shop).Num()==9);
    int32 Sent=0;
    while (Free(Shop,EPart::Stock,0))
    {
        const auto First=Stock(Shop)[0];
        if (!Box::Shift(Shop,First.Room,First.Cell,Box::BoxRoom)) break;
        ++Sent;
    }
    TestTrue(TEXT("Eight fit in phase 1 and the other one stays"),Sent==8 && Shop.Box.Firewalls==40 && Stock(Shop).Num()==1);

    TestTrue(TEXT("The last guard hired is the one that can leave"),LastGuard(Shop)==INDEX_NONE && Free(Shop,EPart::Post,0) && Guards::Take(Shop,1000) && LastGuard(Shop)==0 && !Free(Shop,EPart::Post,1));

    // Every part can be reached in every phase, on a wide and on a narrow screen.
    for (const FVector2D Size : {FVector2D(1920,1080),FVector2D(1280,1024),FVector2D(3440,1440)})
        for (int32 House=0;House<=5;++House)
            for (int32 View=0;View<Phases;++View)
            {
                FBase Home;
                Home.House=House;
                Home.Credits=1000000;
                Box::Buy(Home,true,1);
                const FLayout L(Size.X,Size.Y);
                const auto All=Parts(L,Home,View);
                if (View==3 && House==5)
                {
                    const auto Garage=Under(All,L.On(FVector2f(0,0),true));
                    TestTrue(TEXT("Fourth garage has its own room"),Garage.What==EPart::Room && Garage.Index==FourthStart+8);
                    TestTrue(TEXT("Fourth safe is in the office"),Under(All,L.On(FVector2f(-2.2f,-10.22f),true)).What==EPart::Safe);
                }
                TSet<int32> Wanted,Found;
                for (const auto& Part : All)
                {
                    if (Part.What!=EPart::Room) Wanted.Add(int32(Part.What)*100+Part.Index);
                    TestTrue(TEXT("Inside the screen"),Part.At.X>=0 && Part.At.Y>=0 && Part.At.X+Part.At.W<=L.Page.Width && Part.At.Y+Part.At.H<=L.Page.Height);
                }
                for (float Y=0;Y<L.Page.Height;Y+=6)
                    for (float X=0;X<L.Page.Width;X+=6)
                        if (const FPart Hit=Under(All,FVector2D(X,Y)); Hit.What!=EPart::None && Hit.What!=EPart::Room) Found.Add(int32(Hit.What)*100+Hit.Index);
                TestEqual(TEXT("Every part answers to the pointer"),Found.Num(),Wanted.Num());
                TestEqual(TEXT("The next phase is shown only while it is not owned"),All.ContainsByPredicate([](const FPart& Part) { return Part.What==EPart::News; }),View>=House);
            }
    return true;
}
#endif
