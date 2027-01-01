#include "PryorsHomePanel.h"

#include "Algo/Count.h"
#include "Engine/Canvas.h"
#include "Heists/HeistCapacity.h"
#include "PryorsCharacter.h"
#include "PryorsEvolution.h"
#include "PryorsText.h"
#include "PryorsConnection.h"
#include "PryorsHUDPen.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsGateBox.h"
#include "PryorsHomeSecurity.h"
#include "PryorsHomeKeyRack.h"
#include "PryorsHomeStore.h"
#include "PryorsKeys.h"
#include "PryorsNeighbourhood.h"
#include "PryorsOnline.h"
#include "PryorsPortoItems.h"
#include "PryorsSfx.h"
#include "PryorsTide.h"
#include "PryorsTrade.h"
#include "FieldSound.h"

// The storage and the backpack, and the gate box beside them when it is the one open, drawn and moved like the
// inventory of the game. Opened at the lockers, at the box itself or from the computer.
namespace PryorsHomeBoxPage
{
    using namespace PryorsGateBox;
    using namespace PryorsFieldInventoryUI;
    namespace Grid=PryorsFieldGrid;
    constexpr int32 Lockers=FBase::Backpack;
    constexpr int32 ArmouryRoom=FBase::RoomCount;
    static_assert(Lockers==FView::StoreTabs-1);
    static const TCHAR* const WeaponLevels[]={TEXT("Standard"),TEXT("Enhanced"),TEXT("Masterwork")};
    const FString LevelName(int32 Level) { return PryorsText::Show(WeaponLevels[FMath::Clamp(Level,0,2)]); }
    FPryorsFieldItem RackItem(int32 Design,int32 Level)
    {
        FPryorsFieldItem Item;
        Item.Id=100000+Design;
        Item.Kind=uint8(Grid::WeaponBase+Design);
        Item.Cell=uint8(Design*2);
        Item.Rarity=Grid::LowestRarity(Design);
        Item.Level=uint8(Level);
        Item.Loaded=PryorsFps::Magazine(Design,Level);
        return Item;
    }
    constexpr double PulseSeconds=.55;

    bool Same(const FBase& A,const FBase& B) { return PryorsHomeStore::Write(A)==PryorsHomeStore::Write(B) && Write(A.Box)==Write(B.Box); }
    const FPryorsFieldItem* At(const TArray<FPryorsFieldItem>& Items,int32 Cell)
    {
        return Items.FindByPredicate([Cell](const FPryorsFieldItem& Item) { return Item.Cell==Cell; });
    }

    // The first cell of the object held, or INDEX_NONE outside the grid.
    int32 Dropped(const FHit& Over,FIntPoint Offset)
    {
        if (Over.Cell<0) return INDEX_NONE;
        const int32 X=Over.Cell%Grid::Columns-Offset.X,Y=Over.Cell/Grid::Columns-Offset.Y;
        return X<0 || Y<0 ? INDEX_NONE : Y*Grid::Columns+X;
    }

    bool Settle(FBase& Base,int32 From,int32 FromCell,int32 To,int32 ToCell,bool bKeyRack=false)
    {
        // A full destination must not replace a different key or equipment.
        if (bKeyRack && From!=To) return Shift(Base,From,FromCell,To,ToCell);
        return Shift(Base,From,FromCell,To,ToCell) || TradePlaces(Base,From,FromCell,To,ToCell);
    }

    // A click: out of the box to the storage, what belongs in an open box to it, and the rest between the storage and the backpack.
    bool Send(FBase& Base,int32 Room,int32 Cell,int32 Locker,bool bBox=true)
    {
        const auto Items=Contents(Base,Room);
        const auto* Item=At(Items,Cell);
        if (!Item) return false;
        TArray<int32> Rooms;
        if (Room==BoxRoom) Rooms={Locker,1-Locker,FBase::Backpack};
        else if (bBox && Grid::IsGateItem(Item->Kind)) Rooms={BoxRoom};
        else if (Room==FBase::Backpack) Rooms={Locker,1-Locker};
        else Rooms={FBase::Backpack};
        bool bMoved=false;
        for (const int32 To : Rooms) bMoved|=Shift(Base,Room,Cell,To);
        return bMoved;
    }
    bool Empty(FBase& Base,int32 Locker)
    {
        bool bMoved=false;
        for (const auto& Item : Cards(Base)) bMoved|=Send(Base,BoxRoom,Item.Cell,Locker);
        return bMoved;
    }
    // As much of the backpack as the storage takes.
    bool EmptyPack(FBase& Base,int32 Locker,bool bKeyRack=false)
    {
        bool bMoved=false;
        const auto Packed=Base.Rooms[FBase::Backpack];
        for (const auto& Item : Packed)
            if (!bKeyRack || Grid::IsPortoCredential(Item.Kind))
                bMoved|=Send(Base,FBase::Backpack,Item.Cell,Locker,false);
        return bMoved;
    }

    // Hide unrelated items without offering their occupied cells as free.
    bool OnRack(FView& V,int32 Room,const FPryorsFieldItem& Item)
    {
        if (Grid::IsPortoCredential(Item.Kind)) return true;
        const auto Def=Grid::Describe(Item.Kind);
        const uint64 Occupied=Grid::CellBits(Item.Cell,Def.Width,Def.Height);
        if (Room==FBase::Backpack) V.PackBlocked|=Occupied;
        else V.StoreMask&=~uint32(Occupied);
        return false;
    }
}

int32 FPryorsHomePanel::RoomOf(PryorsFieldInventoryUI::EZone Zone) const
{
    using namespace PryorsHomeBoxPage;
    return Zone==EZone::Store ? (bArmoury ? ArmouryRoom : Locker) :
        Zone==EZone::Pack ? FBase::Backpack : Zone==EZone::External ? BoxRoom : INDEX_NONE;
}

bool FPryorsHomePanel::Dismiss()
{
    if (Opened.Room==INDEX_NONE && Doomed.Room==INDEX_NONE && Parting.Room==INDEX_NONE) return false;
    Opened=Doomed={};
    Parting={};
    ArmedDesign=ArmedLevel=INDEX_NONE;
    bArmedUpgrade=false;
    return true;
}

PryorsFieldInventoryUI::FView FPryorsHomePanel::ItemsView(FVector2D Cursor) const
{
    using namespace PryorsHomeBoxPage;
    FView V;
    V.Mode=EMode::Home;
    V.bKeyRack=Page==EPage::KeyRack;
    V.SlotCount=0;
    V.Cursor=Cursor;
    const double Left=1-(FPlatformTime::Seconds()-Pulse.At)/PulseSeconds;
    const auto Fill=[&](TArray<FItem>& Cards,int32 Room)
    {
        for (const auto& Item : Contents(Base,Room))
        {
            if (V.bKeyRack && !OnRack(V,Room,Item)) continue;
            Cards.Add(StoredCard(Item));
            if (Left>0 && Pulse.Room==Room && Pulse.Cell==Item.Cell) V.Pulses.Add(Item.Id,float(Pulse.bOk ? Left : -Left));
            if (Grab.bMoved && Grab.Room==Room && Grab.Cell==Item.Cell) V.Dragged=Item.Id;
        }
    };
    if (bArmoury)
    {
        for (int32 Design=0;Design<WeaponDesigns::Count;++Design)
        {
            auto Item=RackItem(Design,ArmouryLevel);
            auto Gun=StoredCard(Item);
            Gun.Value=PryorsEvolution::Price(Design,ArmouryLevel);
            Gun.Detail=Gun.Detail+TEXT(" / ")+LevelName(ArmouryLevel);
            Gun.Level=uint8(ArmouryLevel);
            V.Store.Add(MoveTemp(Gun));
        }
    }
    else Fill(V.Store,Locker);
    Fill(V.Pack,FBase::Backpack);
    V.StoreTab=bArmoury ? 2 : Locker;
    for (int32 I=0;I<Lockers;++I)
        V.StoreCounts[I]=V.bKeyRack ? int32(Algo::CountIf(Base.Rooms[I],[](const auto& Item){return Grid::IsPortoCredential(Item.Kind);})) :
            Base.Rooms[I].Num();
    if (bArmoury) V.StoreCounts[2]=WeaponDesigns::Count;
    if (bArmoury)
    {
        V.StoreName=PryorsText::Show(TEXT("Armoury"))+TEXT(" / ")+LevelName(ArmouryLevel);
        V.StoreHint=PryorsText::Show(TEXT("Change level"));
    }
    V.PackCells=RoomCells(Base,FBase::Backpack);
    if (PryorsOnline::On() && Page==EPage::Store)
        V.PackCells=FMath::Max(V.PackCells,Grid::Columns*((Base.Rooms[FBase::Backpack].Num()+2)/3));
    V.PackName=FString::Printf(TEXT("%d / %d"),Grid::Used(Base.Rooms[FBase::Backpack]),V.PackCells);
    if (!Base.House && !bArmoury) V.StoreMask=0;
    if (Page==EPage::Box)
    {
        Fill(V.External,BoxRoom);
        const int32 Total=Spaces(Base.House);
        V.ExternalMask=(1u<<Total)-1;
        V.SourceName=TEXT("Gate box");
        V.SourceDetail=TEXT("Firewalls");
        V.SourceCount=Base.Box.Firewalls;
        V.SourceUsed=FString::Printf(TEXT("%d / %d"),V.External.Num(),Total);
    }
    else if (V.bKeyRack)
    {
        V.StoreName=TEXT("Key rack");
        V.PackAction=TEXT("Store keys");
    }
    else V.PackAction=TEXT("Empty the backpack");
    V.CloseName=bDirect || Page==EPage::Store ? TEXT("Close") : TEXT("Back");
    V.GrabOffset=Grab.Offset;
    const auto Chosen=[&](const FChosen& What)
    {
        if (bArmoury && What.Room==ArmouryRoom) return RackItem(What.Cell,ArmouryLevel);
        const auto Items=What.Room==INDEX_NONE ? TArray<FPryorsFieldItem>() : Contents(Base,What.Room);
        const auto* Item=At(Items,What.Cell);
        return Item ? *Item : FPryorsFieldItem();
    };
    const FPryorsFieldItem ChosenItem=Chosen(Opened);
    if (ChosenItem.Id)
    {
        V.Card=ChosenItem.Id;
        if (bArmoury && Opened.Room==ArmouryRoom)
        {
            const int32 Design=ChosenItem.Kind-Grid::WeaponBase;
            const int32 Known=PryorsEvolution::Known(Base,Design);
            if (ArmedDesign==Design && ArmedLevel==ArmouryLevel && !bArmedResearch)
                V.CardActions[FView::CardMain]=PryorsText::Show(TEXT("Confirm purchase"));
            else if (PryorsEvolution::InStock(Base,Design) && (ArmouryLevel==0 || Known>ArmouryLevel))
                V.CardActions[FView::CardMain]=PryorsText::Show(WeaponLevels[ArmouryLevel])+TEXT("  / $")+
                    FString::FromInt(PryorsEvolution::Price(Design,ArmouryLevel));
            else if (!PryorsEvolution::InStock(Base,Design))
                V.CardActions[FView::CardMain]=PryorsText::Show(TEXT("Sold out today"));
            else V.CardActions[FView::CardMain]=PryorsText::Show(TEXT("Research required"));
            if (ArmedDesign==Design && ArmedLevel==Known && bArmedResearch)
                V.CardActions[FView::CardShortcut]=PryorsText::Show(TEXT("Confirm research"));
            else if (Known>0 && Known<3)
                V.CardActions[FView::CardShortcut]=PryorsText::Show(Known==1 ? TEXT("Research Enhanced") : TEXT("Research Masterwork"))+
                    TEXT("  / ")+FString::FromInt(PryorsEvolution::ResearchCost(Design,Known));
        }
        else
        {
            const bool bIn=Opened.Room==FBase::Backpack || (Page==EPage::Box && Opened.Room!=BoxRoom && Grid::IsGateItem(ChosenItem.Kind));
            if (Base.House) V.CardActions[FView::CardMain]=bIn ? TEXT("Store") : TEXT("Take");
            if (Grid::IsWeapon(ChosenItem.Kind))
            {
                const int32 Design=ChosenItem.Kind-Grid::WeaponBase,Known=PryorsEvolution::Known(Base,Design);
                const int32 Next=int32(ChosenItem.Level)+1;
                if (ArmedDesign==Design && ArmedLevel==Next && bArmedUpgrade)
                    V.CardActions[FView::CardShortcut]=PryorsText::Show(TEXT("Confirm upgrade"));
                else if (Next<3 && Known>Next)
                {
                    const int32 Cost=PryorsEvolution::Price(Design,Next)-PryorsEvolution::Price(Design,ChosenItem.Level);
                    V.CardActions[FView::CardShortcut]=PryorsText::Show(TEXT("Upgrade"))+TEXT(" ")+LevelName(Next)+TEXT("  / $")+FString::FromInt(Cost);
                }
            }
            if (ChosenItem.Count>1) V.CardActions[FView::CardSplit]=TEXT("Split");
            if (!PryorsOnline::On()) V.CardActions[FView::CardDelete]=TEXT("Delete##item");
        }
    }
    V.PendingDelete=Chosen(Doomed).Id;
    V.Split=Chosen(Parting).Id;
    V.SplitCount=Parting.Count;
    V.SplitTotal=Parting.Total;
    for (const auto& Next : Passing.Waiting) if (const int32 Id=Chosen(Next).Id) V.Queued.Add(Id);
    if (PryorsOnline::On() && Page==EPage::Store && PryorsOnline::Ordering()) V.Notice=TEXT("Updating armoury");
    else if (PryorsOnline::On() && Page!=EPage::Store) V.Notice=TEXT("Only in practice for now");
    else if (!bLoaded) V.Notice=TEXT("Your storage could not be read");
    else if (FPlatformTime::Seconds()<FeedbackUntil) V.Notice=Feedback;
    else if (!Base.House) V.Notice=TEXT("The storage comes with the plot");
    return V;
}

void FPryorsHomePanel::TickItems(APryorsPlayerController& PC)
{
    using namespace PryorsHomeBoxPage;
    const bool OnlineStore=PryorsOnline::On() && Page==EPage::Store;
    if (OnlineStore)
    {
        if (PryorsOnline::Ordering()) return;
        const int32 Result=PryorsOnline::OrderResult();
        if (OnlineRead!=PryorsOnline::Answers() || OnlineResult!=Result)
        {
            const FString Previous=OnlineStamp;
            bLoaded=PryorsOnline::Armoury(Base,OnlineStamp);
            if (Previous!=OnlineStamp)
            {
                Dismiss();
                Passing={};
                Grab={};
                ArmedDesign=ArmedLevel=INDEX_NONE;
                bArmedUpgrade=false;
            }
            if (OnlineRead>=0 && OnlineResult!=Result)
            {
                Feedback=PryorsText::Show(Result>0 ? TEXT("Armoury updated") : TEXT("Check your online storage"));
                FeedbackUntil=FPlatformTime::Seconds()+2.6;
                PryorsSfx::Menu(&PC,Result>0 ? PryorsSfx::EMenu::Latch : PryorsSfx::EMenu::Back);
            }
            OnlineRead=PryorsOnline::Answers();
            OnlineResult=Result;
        }
    }
    // The same units as the inventory (FieldMouse).
    int32 W=0,H=0;
    float X=0,Y=0;
    PC.GetViewportSize(W,H);
    const float Scale=FMath::Min(W/1152.f,H/684.f);
    if (Scale<=0 || !PC.GetMousePosition(X,Y)) return;
    ItemsPointer(PC,W/Scale,H/Scale,{X/Scale,Y/Scale},PC.WasInputKeyJustPressed(EKeys::LeftMouseButton),
        PC.WasInputKeyJustPressed(EKeys::RightMouseButton));
}

void FPryorsHomePanel::ItemsPointer(APryorsPlayerController& PC,float W,float H,FVector2D Pt,bool bLeft,bool bRight)
{
    using namespace PryorsHomeBoxPage;
    const bool OnlineStore=PryorsOnline::On() && Page==EPage::Store;
    const FView Screen=ItemsView(Pt);
    const FHit Over=Hit(Screen,W,H,Pt);
    const int32 Room=RoomOf(Over.Zone);
    const auto Move=[&](int32 From,int32 Cell,int32 To,int32 ToCell,TFunctionRef<bool(FBase&)> Change)
    {
        if (OnlineStore)
        {
            if (!bLoaded || From<0 || From>=FBase::RoomCount || (To!=INDEX_NONE &&
                (From==FBase::Backpack)==(To==FBase::Backpack))) return;
            const auto* Gun=At(Base.Rooms[From],Cell);
            if (Gun && Grid::IsWeapon(Gun->Kind))
                PryorsOnline::OrderWeapon(OnlineStamp,From==FBase::Backpack ? TEXT("store") : TEXT("pack"),
                    Gun->Kind-Grid::WeaponBase,Gun->Level,Gun->Id-1);
            return;
        }
        FBase Trial=Base;
        bool bOk=!PryorsOnline::On() && bLoaded && Change(Trial);
        if (bOk)
        {
            // Cells follow the file, so it must be the one on screen.
            const FBase Shown=Base;
            bOk=Commit(PC,[&](FBase& Changed)
            {
                return (!Screen.bKeyRack || (Changed.House && Changed.House==Shown.House && Changed.Pack==Shown.Pack)) &&
                    Same(Changed,Shown) && Change(Changed);
            },false);
            if (bOk) FeedbackUntil=0; else Feedback=TEXT("Not saved. Nothing changed.");
            if (bOk && Screen.bKeyRack)
            {
                if (PryorsHomeKeyRack::Stored(Shown)!=PryorsHomeKeyRack::Stored(Base))
                    FieldSound::Play(PC,FieldSound::ECue::Key,PryorsNeighbourhood::KeyRack().GetLocation());
                if (const auto* Moved=At(Shown.Rooms[From],Cell); Moved && ToCell==INDEX_NONE)
                    for (int32 I=0;I<FBase::RoomCount;++I)
                        for (const auto& Each : Trial.Rooms[I])
                            if (Each.Id==Moved->Id) { To=I; ToCell=Each.Cell; }
            }
            else if (bOk && From!=To) TransferCue(&PC);
            if (bOk && Page==EPage::Box && PC.GetWorld()) PryorsNeighbourhood::ShowDevices(*PC.GetWorld());
        }
        Pulse={bOk ? To : From,bOk ? ToCell : Cell,bOk,FPlatformTime::Seconds()};
    };
    const auto Click=[&](int32 From,int32 Cell)
    {
        Move(From,Cell,INDEX_NONE,INDEX_NONE,[&](FBase& Changed) { return Send(Changed,From,Cell,Locker,Page==EPage::Box); });
    };

    const auto Cue=[&](PryorsSfx::EMenu Sound) { PryorsSfx::Menu(&PC,Sound); };
    if (bArmoury && Page==EPage::Store && PC.WasInputKeyJustPressed(EKeys::R))
    {
        const bool Reverse=PC.IsInputKeyDown(EKeys::LeftShift) || PC.IsInputKeyDown(EKeys::RightShift);
        ArmouryLevel=(ArmouryLevel+(Reverse ? 2 : 1))%3;
        ArmedDesign=ArmedLevel=INDEX_NONE;
        bArmedUpgrade=false;
        Cue(PryorsSfx::EMenu::Move);
        return;
    }
    const auto RackDesign=[&](int32 Id) { return Id>=100000 && Id<100000+WeaponDesigns::Count ? Id-100000 : INDEX_NONE; };
    if (bArmoury && Page==EPage::Store)
    {
        if (Opened.Room==ArmouryRoom && (bLeft || bRight))
        {
            const FChosen What=Opened;
            const int32 Design=What.Cell;
            if (Over.Zone==EZone::Card && bLeft && (Over.Cell==FView::CardMain || Over.Cell==FView::CardShortcut))
            {
                const bool Researching=Over.Cell==FView::CardShortcut;
                const int32 Target=Researching ? PryorsEvolution::Known(Base,Design) : ArmouryLevel;
                const bool Eligible=Design>=0 && Design<WeaponDesigns::Count &&
                    (Researching ? Target>0 && Target<3 :
                        (ArmouryLevel==0 || PryorsEvolution::Known(Base,Design)>ArmouryLevel) &&
                        PryorsEvolution::InStock(Base,Design));
                if (Eligible && (ArmedDesign!=Design || ArmedLevel!=Target || bArmedResearch!=Researching))
                {
                    ArmedDesign=Design;
                    ArmedLevel=Target;
                    bArmedResearch=Researching;
                    bArmedUpgrade=false;
                    Feedback=PryorsText::Show(Researching ? TEXT("Confirm research") : TEXT("Confirm purchase"));
                    FeedbackUntil=FPlatformTime::Seconds()+2.6;
                    Cue(PryorsSfx::EMenu::Latch);
                    return;
                }
                if (OnlineStore && Eligible)
                {
                    if (bLoaded) PryorsOnline::OrderWeapon(OnlineStamp,Researching ? TEXT("research") : TEXT("buy"),Design,Target);
                    ArmedDesign=ArmedLevel=INDEX_NONE;
                    Opened={};
                    return;
                }
                bool bOk=false;
                if (Eligible)
                    bOk=Commit(PC,[&](FBase& Changed)
                    {
                        return Researching ? PryorsEvolution::Research(Changed,Design,Target) :
                            PryorsEvolution::Buy(Changed,Design,Target);
                    });
                if (bOk) Feedback=PryorsText::Show(Researching ? TEXT("Research complete") : TEXT("Weapon purchased"));
                else Feedback=PryorsText::Show(Researching ? TEXT("Research unavailable") :
                    PryorsEvolution::InStock(Base,Design) ? TEXT("Purchase unavailable") : TEXT("Sold out today"));
                FeedbackUntil=FPlatformTime::Seconds()+2.6;
                ArmedDesign=ArmedLevel=INDEX_NONE;
                bArmedUpgrade=false;
                Opened={};
                Cue(bOk ? PryorsSfx::EMenu::Latch : PryorsSfx::EMenu::Back);
                return;
            }
            if (Over.Zone==EZone::Store && RackDesign(Over.Id)!=INDEX_NONE)
            {
                Opened={ArmouryRoom,RackDesign(Over.Id)};
                ArmedDesign=ArmedLevel=INDEX_NONE;
                bArmedUpgrade=false;
                return;
            }
            if (Over.Zone==EZone::Card) return;
            Opened={};
            if (bRight) return;
        }
        else if (Opened.Room==ArmouryRoom && (bLeft || bRight) && Over.Zone!=EZone::Store)
        {
            Opened={};
        }
        if (Opened.Room==INDEX_NONE)
        {
            if (bRight && Over.Zone==EZone::Store && RackDesign(Over.Id)!=INDEX_NONE)
            {
                Opened={ArmouryRoom,RackDesign(Over.Id)};
                ArmedDesign=ArmedLevel=INDEX_NONE;
                bArmedUpgrade=false;
                return;
            }
            if (bLeft && Over.Zone==EZone::Store && RackDesign(Over.Id)!=INDEX_NONE)
            {
                Opened={ArmouryRoom,RackDesign(Over.Id)};
                return;
            }
        }
        if (bLeft && Over.Zone==EZone::Action && Over.Cell>=2)
        {
            const int32 Tab=Over.Cell-2;
            bArmoury=Tab==2;
            if (!bArmoury) Locker=Tab;
            Opened={};
            Passing={};
            return;
        }
        if (bLeft && Over.Zone==EZone::Action && Over.Cell==1) { Leave(PC); return; }
        if (bLeft && Over.Zone==EZone::Action && Over.Cell==0)
            if (!Base.Rooms[FBase::Backpack].IsEmpty())
                Move(FBase::Backpack,INDEX_NONE,INDEX_NONE,INDEX_NONE,[&](FBase& Changed) { return EmptyPack(Changed,Locker); });
        if (Over.Zone==EZone::Pack && (bLeft || bRight)) Opened={};
        if (Over.Zone!=EZone::Pack) return;
    }
    const auto Quick=[&]
    {
        for (bool Alt : {false,true})
            if (const FKey Key=PryorsKeys::Get(EPryorsAction::FastMove,Alt); Key.IsValid() && !Key.IsMouseButton() && PC.IsInputKeyDown(Key)) return true;
        return false;
    };
    const auto Remove=[&](FChosen What)
    {
        Move(What.Room,What.Cell,What.Room,What.Cell,[&](FBase& Changed) { return DiscardAt(Changed,What.Room,What.Cell); });
    };
    const auto Ask=[&](FChosen What)
    {
        const auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
        if (Runner && !Runner->bConfirmDelete) { Remove(What); return; }
        Doomed=What;
        Cue(PryorsSfx::EMenu::DeleteWarning);
    };
    if (Doomed.Room!=INDEX_NONE)
    {
        const bool bYes=PC.WasInputKeyJustPressed(EKeys::E) || (bLeft && PryorsTide::Centered(W,H).Button(true).Contains(Pt));
        if (!bYes && !bLeft && !bRight) return;
        const auto What=Doomed;
        Doomed={};
        if (bYes) Remove(What);
        Cue(bYes ? PryorsSfx::EMenu::Fire : PryorsSfx::EMenu::Back);
        return;
    }
    if (Parting.Room!=INDEX_NONE)
    {
        const auto Bar=SplitBar(W,H);
        const auto Modal=SplitDialog(W,H);
        const int32 Step=(PC.WasInputKeyJustPressed(EKeys::MouseScrollUp) || PC.WasInputKeyJustPressed(EKeys::Right) ? 1 : 0)-
            (PC.WasInputKeyJustPressed(EKeys::MouseScrollDown) || PC.WasInputKeyJustPressed(EKeys::Left) ? 1 : 0);
        Parting.Count=FMath::Clamp(Parting.Count+Step*FMath::Max(1,Parting.Total/100),1,Parting.Total-1);
        if (bLeft && Bar.Contains(Pt)) Parting.bSliding=true;
        Parting.bSliding&=PC.IsInputKeyDown(EKeys::LeftMouseButton);
        if (Parting.bSliding)
        {
            const double Share=FMath::Clamp((Pt.X-Bar.X)/FMath::Max(1.f,Bar.W),0.,1.);
            Parting.Count=1+FMath::RoundToInt32(Share*(Parting.Total-2));
            return;
        }
        const bool bYes=PC.WasInputKeyJustPressed(EKeys::E) || PC.WasInputKeyJustPressed(EKeys::Enter) || (bLeft && Modal.Button(true).Contains(Pt));
        if (!bYes && !bRight && !(bLeft && Modal.Button(false).Contains(Pt))) return;
        const auto What=Parting;
        Parting={};
        if (bYes) Move(What.Room,What.Cell,What.Room,What.Cell,[&](FBase& Changed) { return SplitStack(Changed,What.Room,What.Cell,What.Count); });
        Cue(bYes ? PryorsSfx::EMenu::Latch : PryorsSfx::EMenu::Back);
        return;
    }
    const auto Under=[&](const FHit& Point)
    {
        // The armoury is a virtual catalogue; it has no backing room in FBase.
        if (bArmoury && Point.Zone==EZone::Store) return FPryorsFieldItem();
        const int32 Where=RoomOf(Point.Zone);
        const auto Items=Where==INDEX_NONE ? TArray<FPryorsFieldItem>() : Contents(Base,Where);
        const auto* Item=Point.Id ? Items.FindByPredicate([&](const FPryorsFieldItem& Each) { return Each.Id==Point.Id; }) : nullptr;
        return Item ? *Item : FPryorsFieldItem();
    };
    const FPryorsFieldItem Pointed=Under(Over);

    // The quick move held down passes every object of the room where it began, one at a time.
    if (Passing.Room!=INDEX_NONE)
    {
        if (!PC.IsInputKeyDown(EKeys::LeftMouseButton) || !Quick()) Passing.Room=INDEX_NONE;
        else if (!Pt.Equals(Passing.At,.5))
        {
            const FView Shown=ItemsView(Pt);
            const int32 Steps=FMath::Clamp(FMath::CeilToInt32(FVector2D::Distance(Passing.At,Pt)/12.),1,96);
            for (int32 N=1;N<=Steps;++N)
            {
                const FHit Passed=Hit(Shown,W,H,FMath::Lerp(Passing.At,Pt,double(N)/Steps));
                if (RoomOf(Passed.Zone)!=Passing.Room) continue;
                const auto Item=Under(Passed);
                if (!Item.Id || Passing.Seen.Contains(Item.Cell)) continue;
                Passing.Seen.Add(Item.Cell);
                Passing.Waiting.Add({Passing.Room,Item.Cell});
            }
            Passing.At=Pt;
        }
    }
    if (Passing.Waiting.Num() && FPlatformTime::Seconds()>=Passing.Next)
    {
        const auto Next=Passing.Waiting[0];
        Passing.Waiting.RemoveAt(0);
        Passing.Next=FPlatformTime::Seconds()+.15;
        Click(Next.Room,Next.Cell);
        return;
    }

    if (Opened.Room!=INDEX_NONE && (bLeft || bRight))
    {
        const auto What=Opened;
        if (Over.Zone==EZone::Card)
        {
            if (!bLeft || Over.Cell==INDEX_NONE) return;
            const auto Items=Contents(Base,What.Room);
            const auto* Item=At(Items,What.Cell);
            Opened={};
            if (!Item) return;
            if (Over.Cell==FView::CardMain) Click(What.Room,What.Cell);
            else if (Over.Cell==FView::CardShortcut && Grid::IsWeapon(Item->Kind))
            {
                const int32 Design=Item->Kind-Grid::WeaponBase,Target=int32(Item->Level)+1;
                if (Target<3 && PryorsEvolution::Known(Base,Design)>Target &&
                    (ArmedDesign!=Design || ArmedLevel!=Target || !bArmedUpgrade))
                {
                    ArmedDesign=Design;
                    ArmedLevel=Target;
                    bArmedResearch=false;
                    bArmedUpgrade=true;
                    Opened=What;
                    Feedback=PryorsText::Show(TEXT("Confirm upgrade"));
                    FeedbackUntil=FPlatformTime::Seconds()+2.6;
                    Cue(PryorsSfx::EMenu::Latch);
                    return;
                }
                if (OnlineStore)
                {
                    if (bLoaded && Target<3 && PryorsEvolution::Known(Base,Design)>Target)
                        PryorsOnline::OrderWeapon(OnlineStamp,TEXT("upgrade"),Design,Target,Item->Id-1);
                    ArmedDesign=ArmedLevel=INDEX_NONE;
                    bArmedUpgrade=false;
                    return;
                }
                const bool bOk=Target<3 && Commit(PC,[&](FBase& Changed)
                    { return PryorsEvolution::Upgrade(Changed,What.Room,What.Cell,Target); });
                Feedback=PryorsText::Show(bOk ? TEXT("Weapon upgraded") : TEXT("Upgrade unavailable"));
                FeedbackUntil=FPlatformTime::Seconds()+2.6;
                ArmedDesign=ArmedLevel=INDEX_NONE;
                bArmedUpgrade=false;
                Cue(bOk ? PryorsSfx::EMenu::Latch : PryorsSfx::EMenu::Back);
            }
            else if (Over.Cell==FView::CardDelete) Ask(What);
            else if (Over.Cell==FView::CardSplit && Item->Count>1)
            {
                Parting={};
                Parting.Room=What.Room;
                Parting.Cell=What.Cell;
                Parting.Total=Item->Count;
                Parting.Count=Item->Count/2;
                Cue(PryorsSfx::EMenu::Latch);
            }
            return;
        }
        Opened={};
        if (!Pointed.Id || (Room==What.Room && Pointed.Cell==What.Cell)) return;
    }
    if (bLeft && Pointed.Id && PC.IsInputKeyDown(EKeys::X)) { Ask({Room,Pointed.Cell}); return; }
    if (bLeft && Pointed.Id && Quick())
    {
        Passing={};
        Passing.Room=Room;
        Passing.At=Pt;
        Passing.Seen.Add(Pointed.Cell);
        Passing.Next=FPlatformTime::Seconds()+.15;
        Click(Room,Pointed.Cell);
        return;
    }
    if (bLeft)
    {
        Grab={};
        const auto Items=Room==INDEX_NONE ? TArray<FPryorsFieldItem>() : Contents(Base,Room);
        const auto* Item=Over.Id ? Items.FindByPredicate([&](const FPryorsFieldItem& Each) { return Each.Id==Over.Id; }) : nullptr;
        if (Item) Grab={Room,Item->Cell,{Over.Cell%Grid::Columns-Item->Cell%Grid::Columns,Over.Cell/Grid::Columns-Item->Cell/Grid::Columns},Pt,false};
        else if (Over.Zone==EZone::Action)
        {
            if (Over.Cell>=2)
            {
                const int32 Tab=Over.Cell-2;
                bArmoury=Tab==2;
                if (!bArmoury) Locker=Tab;
                Opened={};
                Passing={};
            }
            else if (Over.Cell==0 && (Page==EPage::Store || Screen.bKeyRack))
            {
                if (!Screen.Pack.IsEmpty()) Move(FBase::Backpack,INDEX_NONE,INDEX_NONE,INDEX_NONE,[&](FBase& Changed) { return EmptyPack(Changed,Locker,Screen.bKeyRack); });
            }
            else if (Over.Cell==0 && Any(Base.Box)) Move(BoxRoom,INDEX_NONE,INDEX_NONE,INDEX_NONE,[&](FBase& Changed) { return Empty(Changed,Locker); });
            // The same way out as the key.
            else if (Over.Cell==1) Leave(PC);
        }
        return;
    }
    if (bRight && Grab.Room==INDEX_NONE && Pointed.Id)
    {
        Opened={Room,Pointed.Cell};
        return;
    }
    if (Grab.Room==INDEX_NONE) return;
    Grab.bMoved|=FVector2D::Distance(Pt,Grab.From)>5;
    if (PC.IsInputKeyDown(EKeys::LeftMouseButton)) return;
    const FGrab Held=Grab;
    Grab={};
    if (!Held.bMoved) { Click(Held.Room,Held.Cell); return; }
    // A locker takes what is dropped on its tab.
    if (Over.Zone==EZone::Action && Over.Cell>=2)
    {
        const int32 To=Over.Cell-2;
        Move(Held.Room,Held.Cell,To,INDEX_NONE,[&](FBase& Changed) { return Shift(Changed,Held.Room,Held.Cell,To); });
        return;
    }
    if (Over.Zone==EZone::Ground) { Ask({Held.Room,Held.Cell}); return; }
    const int32 To=Dropped(Over,Held.Offset);
    if (Room==Held.Room && To==Held.Cell) return;
    Move(Held.Room,Held.Cell,Room,To,[&](FBase& Changed) { return Room!=INDEX_NONE && To!=INDEX_NONE && Settle(Changed,Held.Room,Held.Cell,Room,To,Screen.bKeyRack); });
}

void FPryorsHomePanel::DrawItems(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsHomeBoxPage;
    const float Scale=FMath::Min(Canvas.SizeX/1152.f,Canvas.SizeY/684.f);
    const float W=Canvas.SizeX/Scale,H=Canvas.SizeY/Scale;
    float X=-1,Y=-1;
    PC.GetMousePosition(X,Y);
    FView View=ItemsView(FVector2D(X/Scale,Y/Scale));
    if (Grab.bMoved)
    {
        const FHit Over=Hit(View,W,H,View.Cursor);
        const int32 Room=RoomOf(Over.Zone),Cell=Dropped(Over,Grab.Offset);
        FBase Trial=Base;
        View.bCanDrop=Room!=INDEX_NONE && Cell!=INDEX_NONE && ((Room==Grab.Room && Cell==Grab.Cell) || Settle(Trial,Grab.Room,Grab.Cell,Room,Cell,View.bKeyRack));
        // Every free place and open stack that takes it, as in the inventory.
        const auto Holding=Contents(Base,Grab.Room);
        if (const auto* Held=At(Holding,Grab.Cell))
        {
            const auto Def=Grid::Describe(Held->Kind);
            const auto Places=[&](int32 To)
            {
                const auto Items=Contents(Base,To);
                uint64 Found=0;
                if (!Base.House && To!=FBase::Backpack) return Found;
                if (To==BoxRoom && (!Grid::IsGateItem(Held->Kind) ||
                    (To!=Grab.Room && Held->Kind==Grid::GateAlarm && Grid::Units(Items,Held->Kind)))) return Found;
                for (int32 N=0;N<(To==BoxRoom ? Spaces(Base.House) : RoomCells(Base,To));++N)
                    if (Grid::CanPlace(Items,*Held,N,To==Grab.Room ? Held->Id : 0,RoomCells(Base,To)) || Items.ContainsByPredicate([&](const FPryorsFieldItem& Each)
                        { return Each.Cell==N && Each.Kind==Held->Kind && (To!=Grab.Room || N!=Grab.Cell) && Each.Count<Grid::StackLimit(Each.Kind); }))
                        Found|=Grid::CellBits(N,Def.Width,Def.Height);
                return Found;
            };
            View.StoreDrop=uint32(Places(Locker));
            View.PackDrop=Places(FBase::Backpack);
            if (Page==EPage::Box) View.ExternalDrop=Places(BoxRoom);
        }
    }
    PryorsFieldInventoryUI::Draw({{HUD,Canvas,Scale},nullptr},View,W,H);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeKeyRackInventoryTest,"Pryors.Home.KeyRack.Inventory",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeKeyRackInventoryTest::RunTest(const FString&)
{
    using namespace PryorsHomeBoxPage;
    using PryorsHomeStore::StoreCargo;
    namespace Rack=PryorsHomeKeyRack;
    constexpr int32 PackRoom=FBase::Backpack;
    int32 Tested=0;
    for (int32 N=0;N<256;++N)
    {
        const uint8 Kind=uint8(N);
        if (!Grid::IsPortoCredential(Kind)) continue;
        ++Tested;
        FBase Base,Reloaded;
        const FPryorsFieldItem Key{99,Kind,0,false};
        if (!TestTrue(TEXT("No storage without a home"),StoreCargo(Base,Key) && !EmptyPack(Base,0,true) &&
            Rack::Stored(Base)==Rack::FHooks{})) continue;
        Base.House=1;
        const int32 Id=Base.Rooms[PackRoom][0].Id;
        TestTrue(TEXT("Two independent copies use two hooks"),StoreCargo(Base,Key) && EmptyPack(Base,1,true) &&
            Base.Rooms[1].Num()==2 && Base.Rooms[1][0].Id==Id && Base.Rooms[1][1].Id!=Id &&
            Base.Rooms[PackRoom].IsEmpty() && Rack::Stored(Base)[30]==Kind && Rack::Stored(Base)[31]==Kind);
        TestTrue(TEXT("Take one and retain the other across a profile reload"),Send(Base,1,0,1,false) &&
            Base.Rooms[PackRoom].Num()==1 && Base.Rooms[PackRoom][0].Id==Id && Reloaded.Decode(Base.Encode()) &&
            !Rack::Stored(Reloaded)[30] && Rack::Stored(Reloaded)[31]==Kind &&
            Grid::Units(Reloaded.Rooms[PackRoom],Kind)==1 && Grid::Units(Reloaded.Rooms[1],Kind)==1);
    }
    TestEqual(TEXT("All Porto credentials"),Tested,10+PryorsPortoItems::KeyCount);
    FBase Full;
    Full.House=1;
    for (int32 I=0;I<Rack::Hooks;++I)
        TestTrue(TEXT("Each hook accepts one key"),PryorsHomeStore::Arrive(Full,{1,PryorsPortoItems::B08,0,false}) &&
            Rack::Stored(Full)[I]==PryorsPortoItems::B08);
    for (int32 I=0;I<RoomCells(Full,PackRoom);++I)
        TestTrue(TEXT("Fill the backpack"),StoreCargo(Full,{2,PryorsPortoItems::R02,0,false}));
    const FString Before=Full.Encode();
    TestTrue(TEXT("Full in either direction leaves both rooms unchanged"),!EmptyPack(Full,0,true) &&
        !Send(Full,0,0,0,false) && !Settle(Full,PackRoom,0,1,0,true) && !Settle(Full,0,0,PackRoom,0,true) &&
        Full.Encode()==Before);

    FBase Mixed,Reloaded;
    Mixed.House=1;
    if (!TestTrue(TEXT("Only credentials leave the backpack"),StoreCargo(Mixed,{1,PryorsPortoItems::H01,0,false}) &&
        StoreCargo(Mixed,{2,PryorsPortoItems::C05,0,false}) && EmptyPack(Mixed,0,true) &&
        Mixed.Rooms[PackRoom].Num()==1 && Mixed.Rooms[PackRoom][0].Kind==PryorsPortoItems::H01 &&
        Rack::Stored(Mixed)[0]==PryorsPortoItems::C05)) return false;
    FView Screen;
    Screen.bKeyRack=true;
    TestTrue(TEXT("The two cells under a hidden object cannot be selected"),Screen.VisibleStoreTabs()==2 &&
        !OnRack(Screen,PackRoom,Mixed.Rooms[PackRoom][0]) && Screen.PackBlocked==3 &&
        !OnRack(Screen,0,Mixed.Rooms[PackRoom][0]) && !(Screen.StoreMask&3));
    TestTrue(TEXT("Normal storage can also hold the goods after reload"),Send(Mixed,PackRoom,0,1,false) &&
        Reloaded.Decode(Mixed.Encode()) && Grid::Units(Reloaded.Rooms[1],PryorsPortoItems::H01)==1 &&
        !Rack::Stored(Reloaded)[30] && Rack::Stored(Reloaded)[0]==PryorsPortoItems::C05);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeStoreTest,"Pryors.Home.Store",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeStoreTest::RunTest(const FString&)
{
    using namespace PryorsHomeBoxPage;
    using PryorsHomeStore::Arrive;
    using PryorsHomeStore::Keeps;
    const auto Used=[](const FBase& Home,bool bPack) { return bPack ? Grid::Used(Home.Rooms[FBase::Backpack]) : Grid::Used(Home.Rooms[0])+Grid::Used(Home.Rooms[1]); };
    constexpr uint8 Rifle=Grid::WeaponBase+4, Rounds=Grid::AmmoBase+Grid::RifleAmmo;
    FPryorsFieldItem Gun{900,Rifle,Grid::HotbarCell,false};
    Gun.Rarity=Grid::LowestRarity(Rifle-Grid::WeaponBase);
    Gun.Loaded=7;
    for (const uint8 Kind : {Grid::Cash,Grid::Watch,Grid::PoliceFile,Grid::PouchBase,Grid::PurpleHouseKey,uint8(132)}) TestFalse(TEXT("Never kept"),Keeps(Kind));
    constexpr uint8 Credentials[]={102,103,104,105,181,182,183,184,185,186};
    for (const uint8 Kind : Credentials)
    {
        FBase Stored,Reloaded;
        Stored.House=1;
        FPryorsFieldItem Key{900,Kind,0,false};
        TestTrue(TEXT("Separate physical keys"),Arrive(Stored,Key) && Arrive(Stored,Key) && Grid::Units(Stored.Rooms[0],Kind)==2);
        TestTrue(TEXT("Pack only one copy"),Shift(Stored,0,0,FBase::Backpack,0) && Reloaded.Decode(Stored.Encode()) &&
            Grid::Units(Reloaded.Rooms[0],Kind)==1 && Grid::Units(Reloaded.Rooms[FBase::Backpack],Kind)==1 &&
            Reloaded.Encode()==Stored.Encode());
    }

    FBase Base;
    TestTrue(TEXT("Without a plot, only the backpack"),Arrive(Base,Gun) && Base.Rooms[FBase::Backpack].Num()==1 && !Send(Base,FBase::Backpack,0,0,false) && !EmptyPack(Base,0));
    TestTrue(TEXT("The backpack is arranged without a plot"),Shift(Base,FBase::Backpack,0,FBase::Backpack,8) && !Shift(Base,FBase::Backpack,8,0,0));
    FBase Copy;
    TestTrue(TEXT("And keeps its places"),Copy.Decode(Base.Encode()) && At(Copy.Rooms[FBase::Backpack],8));
    Base.House=1;
    TestTrue(TEXT("Into the storage"),Send(Base,FBase::Backpack,8,0,false) && Base.Rooms[0].Num()==1 && Base.Rooms[FBase::Backpack].IsEmpty());
    const FString Text=Base.Encode();
    TestTrue(TEXT("Saved whole"),Copy.Decode(Text) && Copy.Encode()==Text && Copy.Rooms[0][0].Rarity==Gun.Rarity && Copy.Rooms[0][0].Loaded==7);

    // Stacks fill before a new place is taken.
    FPryorsFieldItem Ammo{901,Rounds,0,false};
    Ammo.Count=Grid::StackLimit(Rounds)-5;
    TestTrue(TEXT("Ammunition"),Arrive(Base,Ammo) && Arrive(Base,Ammo) && Base.Rooms[0].Num()==3);
    TestTrue(TEXT("No round lost"),Grid::Units(Base.Rooms[0],Rounds)==2*Ammo.Count && Base.Rooms[0][1].Count==Grid::StackLimit(Rounds));

    // Rifles take two spaces: 30 of them fill the storage, then the backpack takes the next ones.
    FBase Full;
    Full.House=3;
    for (int32 I=0;I<30;++I) Arrive(Full,Gun);
    TestTrue(TEXT("60 spaces"),Used(Full,false)==60 && !Used(Full,true));
    int32 More=0;
    while (Arrive(Full,Gun)) ++More;
    TestTrue(TEXT("Then the backpack"),More==15 && Used(Full,true)==30);
    const FString Before=Full.Encode();
    TestTrue(TEXT("Nothing changes when full"),!Arrive(Full,Gun) && !Send(Full,0,0,0,false) && !EmptyPack(Full,0) && Full.Encode()==Before);
    TestTrue(TEXT("The fullest profile is saved"),Copy.Decode(Before) && Copy.Encode()==Before);
    Full.Rooms[0].Reset();
    TestTrue(TEXT("Empty the backpack"),EmptyPack(Full,0) && Used(Full,false)==60 && !Used(Full,true));

    // The longest text there can be: one small object in each of the 114 spaces.
    FBase Long;
    Long.House=4;
    Long.Pack=PryorsTrade::Duffel5;
    Long.Owned|=1<<Long.Pack;
    Long.Safe=FBase::SafeMost;
    Long.Pouch=FBase::PouchMost;
    Long.Credits=Long.Hauls=Long.Arrests=Long.Deliveries=Long.TableCash=Long.MissionPicks=PryorsTrade::Limit;
    FPryorsFieldItem Pick{902,100,0,false};
    Pick.Count=Grid::StackLimit(100);
    for (int32 K=0;K<PryorsHomeSecurity::Count;++K) if (PryorsHomeSecurity::Sold(K)) Long.Security.Owned[K]=uint8(PryorsHomeSecurity::Rules[K].Most);
    for (int32& Due : Long.GuardsDue) Due=9999999;
    Long.Box={75,true};
    Long.Security.Due=9999999;
    int32 Picks=0;
    while (Arrive(Long,Pick)) ++Picks;
    TestTrue(TEXT("Longest profile"),Picks==114 && Copy.Decode(Long.Encode()) && 2*Long.Encode().Len()+200<FBase::FileMost);

    const FString Plain=TEXT("0,0,0,0,0,0,0,0,0,0,0,1,0,0,");
    FBase Tools;
    Tools.House=1;
    const auto StoreTool=[&](int32 Id,uint8 Kind)
    {
        FPryorsFieldItem Tool{Id,Kind,0,false};
        Tool.Rarity=Grid::Describe(Kind).Rarity;
        return Arrive(Tools,Tool);
    };
    TestTrue(TEXT("The terminal and what goes in the gate box are kept, and firewalls stack"),StoreTool(903,Grid::Terminal) && StoreTool(904,Grid::GateAlarm) &&
        StoreTool(905,Grid::Firewall) && StoreTool(906,Grid::Firewall) && Tools.Rooms[0].Num()==3 && Used(Tools,false)==4 && Copy.Decode(Tools.Encode()) && Copy.Encode()==Tools.Encode());
    TestTrue(TEXT("Known text"),Copy.Decode(Plain+TEXT("064000001000000")));
    TestTrue(TEXT("A removed object only disappears"),Copy.Decode(Plain+TEXT("0FF000001000000")) && !PryorsHomeStore::Any(Copy));
    for (const TCHAR* Bad : {TEXT(""),TEXT("064"),TEXT("06400000100000g"),TEXT("364000001000000"),TEXT("064000000000000")})
        TestFalse(TEXT("Broken text"),Copy.Decode(Plain+Bad));
    TestFalse(TEXT("No storage without a plot"),Copy.Decode(TEXT("0,0,0,0,0,0,0,0,0,0,0,0,0,0,064000001000000")));

    // Trading places, splitting and deleting.
    FBase Yard;
    Yard.House=1;
    Arrive(Yard,{907,Grid::Terminal,0,false});
    Arrive(Yard,Pick);
    const int32 PickCell=Yard.Rooms[0].FindByPredicate([](const FPryorsFieldItem& Item) { return Item.Kind==100; })->Cell;
    TestTrue(TEXT("Two objects trade places between rooms"),SplitStack(Yard,0,PickCell,2) && Yard.Rooms[0].Num()==3 && Grid::Units(Yard.Rooms[0],100)==Pick.Count &&
        Shift(Yard,0,PickCell,FBase::Backpack,0) && Settle(Yard,FBase::Backpack,0,0,0) && Grid::Units(Yard.Rooms[FBase::Backpack],Grid::Terminal)==1);
    TestTrue(TEXT("Only the object chosen is deleted"),DiscardAt(Yard,FBase::Backpack,0) && Yard.Rooms[FBase::Backpack].IsEmpty() && Grid::Units(Yard.Rooms[0],100)==Pick.Count &&
        !DiscardAt(Yard,FBase::Backpack,0) && !SplitStack(Yard,0,0,99));

    // With no box open, what belongs in it moves like the rest.
    const int32 Cell=Tools.Rooms[0].FindByPredicate([](const FPryorsFieldItem& Item) { return Item.Kind==Grid::Firewall; })->Cell;
    TestTrue(TEXT("Firewalls go to the backpack"),Send(Tools,0,Cell,0,false) && !Any(Tools.Box) && Grid::Units(Tools.Rooms[FBase::Backpack],Grid::Firewall)==2);
    TestTrue(TEXT("And back to the locker on screen"),EmptyPack(Tools,1) && Grid::Units(Tools.Rooms[1],Grid::Firewall)==2 && Tools.Rooms[FBase::Backpack].IsEmpty());

    FView View;
    View.Mode=EMode::Home;
    View.SlotCount=0;
    View.CloseName=TEXT("Close");
    View.PackAction=TEXT("Empty the backpack");
    const auto Reach=[&](EZone Zone)
    {
        TSet<int32> Cells;
        for (int32 Y=0;Y<684;Y+=4)
            for (int32 X=0;X<1216;X+=4)
                if (const FHit Over=Hit(View,1216,684,FVector2D(X,Y)); Over.Zone==Zone) Cells.Add(Over.Cell);
        return Cells.Num();
    };
    TestTrue(TEXT("Two grids, two lockers, armoury and two buttons"),Reach(EZone::Store)==Grid::Capacity && Reach(EZone::Pack)==Grid::Capacity && !Reach(EZone::External) && Reach(EZone::Action)==FView::StoreTabs+2);
    // Each backpack shows its own rows, and what a larger one left below can still be reached.
    for (int32 Pack=0;Pack<=PryorsTrade::Duffel5;++Pack)
    {
        View.PackCells=PryorsTrade::PackCells(Pack);
        TestTrue(TEXT("As many spaces as the backpack has"),Reach(EZone::Pack)==View.PackCells);
    }
    View.PackCells=18;
    PryorsFieldInventoryUI::FItem Below;
    Below.Id=1; Below.Cell=40; Below.Width=Below.Height=1;
    View.Pack.Add(Below);
    TestTrue(TEXT("Below the backpack"),Reach(EZone::Pack)==42);
    View.Pack.Reset();
    View.PackCells=Grid::Capacity;
    FBase Small;
    Small.House=1;
    for (int32 I=0;I<20;++I) Arrive(Small,Pick);
    TestTrue(TEXT("Nothing goes past the 18 spaces of the pockets"),!Shift(Small,0,0,FBase::Backpack,18) && Shift(Small,0,0,FBase::Backpack,17));
    while (Small.Rooms[0].Num() && Send(Small,0,Small.Rooms[0][0].Cell,0,false)) {}
    TestTrue(TEXT("18 spaces"),Used(Small,true)==18);
    Small.Pack=PryorsTrade::Duffel5;
    Small.Owned|=1<<Small.Pack;
    TestTrue(TEXT("54 with the largest"),Shift(Small,FBase::Backpack,17,FBase::Backpack,53) && Copy.Decode(Small.Encode()) && At(Copy.Rooms[FBase::Backpack],53));
    View.StoreMask=0;
    TestTrue(TEXT("Without a plot, only the backpack"),!Reach(EZone::Store) && Reach(EZone::Pack)==Grid::Capacity);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeBoxTest,"Pryors.Home.Box",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeBoxTest::RunTest(const FString&)
{
    using namespace PryorsHomeBoxPage;
    FBase Base,Copy;
    Base.Credits=100000;
    TestTrue(TEXT("Nothing without the plot"),!Buy(Base,false,1) && !Buy(Base,true,1) && Base.Credits==100000);
    Base.House=1;
    const FString Plain=Base.Encode();
    TestTrue(TEXT("A home with an empty box reads as before"),Copy.Decode(Plain) && Copy.Encode()==Plain && !Any(Copy.Box));
    TestTrue(TEXT("Bought into the storage, five to a space"),Buy(Base,false,40) && Base.Credits==80000 && !Any(Base.Box) && Base.Rooms[0].Num()==8 && Room(Base,false)==40);
    for (int32 I=0;I<8;++I) Send(Base,0,I,0);
    TestTrue(TEXT("40 firewalls fill phase 1"),Base.Box.Firewalls==40 && Used(Base.Box)==8 && !Room(Base,false) && Base.Rooms[0].IsEmpty());
    TestTrue(TEXT("The alarm waits in the storage without a space"),Buy(Base,true,1) && Base.Credits==77500 && !Send(Base,0,0,0) && Base.Rooms[0].Num()==1);
    Base.Rooms[0].Reset();
    TestTrue(TEXT("Saved without anything else"),Copy.Decode(Base.Encode()) && Copy.Encode()==Base.Encode() && Copy.Box.Firewalls==40 && Copy.Box.Places.IsEmpty());
    // Every object, wherever it is.
    const auto Count=[](const FBase& Home,uint8 Kind) { int32 Total=0; for (int32 R=0;R<=BoxRoom;++R) Total+=Grid::Units(Contents(Home,R),Kind); return Total; };
    const auto Saved=[&] { return Copy.Decode(Base.Encode()) && Copy.Encode()==Base.Encode() && Same(Copy,Base); };
    TestTrue(TEXT("A click takes a stack to the storage"),Send(Base,BoxRoom,2,0) && Base.Box.Firewalls==35 && Base.Rooms[0].Num()==1 && Base.Rooms[0][0].Count==5 && !At(Cards(Base),2));
    TestTrue(TEXT("The space left open stays open once saved"),Saved() && !Copy.Box.Places.IsEmpty() && Cards(Copy).Num()==7 && !At(Cards(Copy),2));
    TestTrue(TEXT("A firewall taken from the gate regains its catalogue rarity"),Copy.Rooms[0].Num()==1 &&
        Copy.Rooms[0][0].Rarity==Grid::Describe(Grid::Firewall).Rarity);
    FPryorsFieldItem Bell{1,Grid::GateAlarm,0,false};
    TestTrue(TEXT("The alarm goes where it is dropped"),PryorsHomeStore::Arrive(Base,Bell) && Shift(Base,0,1,BoxRoom,2) && Base.Box.bAlarm && At(Cards(Base),2)->Kind==Grid::GateAlarm && Saved());
    TestTrue(TEXT("Only one alarm"),PryorsHomeStore::Arrive(Base,Bell) && Shift(Base,BoxRoom,7,1) && !Shift(Base,0,1,BoxRoom,7) && !Send(Base,0,1,0) && Count(Base,Grid::GateAlarm)==2);
    TestTrue(TEXT("Not beyond the spaces of the phase"),!Shift(Base,0,0,BoxRoom,8) && !Shift(Base,BoxRoom,0,BoxRoom,8) && Shift(Base,BoxRoom,0,BoxRoom,7) && !At(Cards(Base),0));
    TestTrue(TEXT("Nothing appeared or vanished"),Count(Base,Grid::Firewall)==40 && Base.Box.Firewalls==30 && Saved());
    FPryorsFieldItem Pick{1,100,0,false};
    TestTrue(TEXT("Only firewalls and the alarm"),PryorsHomeStore::Arrive(Base,Pick) && !Shift(Base,0,2,BoxRoom,0) && Send(Base,0,2,0) && Base.Rooms[FBase::Backpack].Num()==1 && Send(Base,FBase::Backpack,0,1) && Base.Rooms[1].Num()==2);
    FPryorsFieldItem Some{1,Grid::Firewall,0,false};
    Some.Count=3;
    Base.Rooms[0].Reset();
    Base.Rooms[1].Reset();
    Base.Box={};
    PryorsHomeStore::Arrive(Base,Some);
    TestTrue(TEXT("Dropped on a stack they join, and the rest stays"),Shift(Base,0,0,BoxRoom,4) && PryorsHomeStore::Arrive(Base,Some) && Shift(Base,0,0,BoxRoom,4) &&
        At(Cards(Base),4)->Count==5 && Base.Rooms[0].Num()==1 && Base.Rooms[0][0].Count==1 && !Shift(Base,0,0,BoxRoom,4) && Count(Base,Grid::Firewall)==6 && Saved());
    TestTrue(TEXT("Two stacks of a few keep their places"),Send(Base,0,0,0) && Cards(Base).Num()==2 && Saved() && Cards(Copy).Num()==2);
    Base.House=2;
    TestTrue(TEXT("The arrangement survives the next phase, with room to spare"),Saved() && Cards(Copy).Num()==2 && Shift(Base,BoxRoom,4,BoxRoom,11) && Saved() && At(Cards(Copy),11)->Count==5);
    TestTrue(TEXT("Take all"),Empty(Base,1) && !Any(Base.Box) && Grid::Units(Base.Rooms[1],Grid::Firewall)==6 && Saved());
    // The storage and the backpack are full of lockpicks.
    Pick.Count=Grid::StackLimit(100);
    Base.Rooms[1].Reset();
    Base.Box={12,true};
    while (PryorsHomeStore::Arrive(Base,Pick)) {}
    const FString Full=Base.Encode();
    TestTrue(TEXT("Nothing is paid without room"),!Buy(Base,false,1) && !Buy(Base,true,1) && Base.Encode()==Full);
    TestTrue(TEXT("Nothing changes without room"),!Send(Base,BoxRoom,0,0) && !Empty(Base,0) && Base.Encode()==Full);
    Base.Box.Places=TEXT("50000000");
    TestTrue(TEXT("An arrangement that no longer adds up is ignored"),!Arranged(Base.Box) && Grid::Units(Cards(Base),Grid::Firewall)==12 && Base.Encode()==Full);
    Base.House=3;
    TestTrue(TEXT("80 in phase 3"),Room(Base,false)==63 && Spaces(3)*Stack==80);
    Base.Rooms[0].Reset();
    Base.Credits=499;
    TestTrue(TEXT("Too little money"),!Buy(Base,false,1) && Base.Credits==499);

    const FString Head=TEXT("0,0,0,0,0,0,0,0,0,0,0,1,0,0,,,,");
    TestTrue(TEXT("Known text"),Copy.Decode(Head+TEXT("35.1")) && Copy.Box.Firewalls==35 && Copy.Box.bAlarm);
    TestTrue(TEXT("Known text with places"),Copy.Decode(Head+TEXT("7.1.0A500020")) && At(Cards(Copy),1)->Kind==Grid::GateAlarm && At(Cards(Copy),6)->Count==2);
    // Nothing, empty, more than phase 1 holds, a sign, half, a second alarm, too long, then places that lie, are missing, unknown or too many.
    for (const TCHAR* Bad : {TEXT(""),TEXT("0.0"),TEXT("36.1"),TEXT("41.0"),TEXT("-5.0"),TEXT("5"),TEXT("5.2"),TEXT("0005.0"),
        TEXT("7.1.0A500030"),TEXT("5.0."),TEXT("6.0.60000000"),TEXT("5.0.5000000000")})
        TestFalse(TEXT("Broken text"),Copy.Decode(Head+Bad));
    TestFalse(TEXT("No box without a plot"),Copy.Decode(TEXT("0,0,0,0,0,0,0,0,0,0,0,0,0,0,,,,5.0")));

    FView View;
    View.Mode=EMode::Home;
    View.SlotCount=0;
    View.ExternalMask=(1u<<8)-1;
    View.CloseName=TEXT("Close");
    // Every part answers to the pointer: both lockers, the three grids and the two buttons. Locked spaces do not.
    TMap<EZone,TSet<int32>> Found;
    for (int32 Y=0;Y<684;Y+=4)
        for (int32 X=0;X<1216;X+=4)
        {
            const FHit Over=Hit(View,1216,684,FVector2D(X,Y));
            Found.FindOrAdd(Over.Zone).Add(Over.Cell);
        }
    TestTrue(TEXT("Grids"),Found.FindRef(EZone::Store).Num()==Grid::Capacity && Found.FindRef(EZone::Pack).Num()==Grid::Capacity && Found.FindRef(EZone::External).Num()==8);
    TestTrue(TEXT("Buttons and lockers"),Found.FindRef(EZone::Action).Num()==4 && !Found.Contains(EZone::Equipment) && !Found.Contains(EZone::Hotbar));
    return true;
}
#endif
