#include "PryorsAdminMenu.h"
#include "Heists/PryorsHouse.h"
#include "PryorsAlpha.h"
#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsHeistAdmin.h"
#include "PryorsKeys.h"
#include "PryorsMaps.h"
#include "PryorsPremiumStore.h"
#include "PryorsSfx.h"
#include "PryorsText.h"
#include "PryorsTrade.h"
#include "PryorsWeaponDesigns.h"
#include "../Commerce/PryorsLocalCommerce.h"
#include "Engine/World.h"

// The lists of the administrator menu and the keys that walk through them.
namespace
{
    using FMenu=FPryorsAdminMenu;
    using FNode=FMenu::FNode;
    using FRow=FMenu::FRow;
    using namespace PryorsAdminEconomy;

    // Accents do not matter when searching.
    FString Plain(const FString& Source)
    {
        FString Out=Source.ToLower();
        constexpr const TCHAR* From=TEXT("\u00E1\u00E0\u00E2\u00E3\u00E9\u00EA\u00ED\u00F3\u00F4\u00F5\u00FA\u00E7");
        constexpr const TCHAR* To=TEXT("aaaaeeiooouc");
        for (TCHAR& C : Out)
            if (const TCHAR* At=FCString::Strchr(From,C)) C=To[At-From];
        return Out;
    }

    FRow Make(const FString& Name,const FString& Detail,const TCHAR* Verb,FNode::EDo Do=FNode::Use)
    {
        FRow Out=MakeShared<FNode>();
        Out->Name=Name;
        Out->Detail=Detail;
        Out->Verb=Verb;
        Out->Do=Do;
        return Out;
    }

    FRow List(const TCHAR* Name,const TCHAR* Detail) { return Make(Name,Detail,TEXT("Open##verb"),FNode::List); }

    const TCHAR* RarityName(int32 Rarity)
    {
        static const TCHAR* const Names[]={TEXT(""),TEXT("Uncommon"),TEXT(""),TEXT("Epic"),TEXT("Legendary"),TEXT("Mythic")};
        static_assert(UE_ARRAY_COUNT(Names)==PryorsFieldGrid::RarityCount);
        return Names[FMath::Clamp(Rarity,0,int32(UE_ARRAY_COUNT(Names))-1)];
    }

    FString Grouped(int32 Amount)
    {
        FString Out=FString::FromInt(Amount);
        for (int32 At=Out.Len()-3;At>0;At-=3) Out.InsertAt(At,TEXT(" "));
        return Out;
    }

    // Takes entries out of the catalogue. Whatever nobody takes still gets a row at the end.
    struct FPicker
    {
        const TArray<FMenu::FEntry>& Items;
        TBitArray<> Used;
        explicit FPicker(const TArray<FMenu::FEntry>& In) : Items(In),Used(false,In.Num()) {}

        const FMenu::FEntry* One(FMenu::EKind Kind,int32 Index)
        {
            for (int32 I=0;I<Items.Num();++I)
                if (!Used[I] && Items[I].Kind==Kind && Items[I].Index==Index) { Used[I]=true; return &Items[I]; }
            return nullptr;
        }
        template<class T> TArray<FMenu::FEntry> All(T&& Wanted)
        {
            TArray<FMenu::FEntry> Out;
            for (int32 I=0;I<Items.Num();++I)
                if (!Used[I] && Wanted(Items[I])) { Used[I]=true; Out.Add(Items[I]); }
            return Out;
        }
        // One row whose values each run an entry. Missing entries leave their value out.
        TSharedPtr<FNode> Values(const TCHAR* Name,const TCHAR* Detail,const TCHAR* Verb,const TCHAR* Label,FMenu::EKind Kind,
            std::initializer_list<TPair<const TCHAR*,int32>> Wanted)
        {
            FRow Out=Make(Name,Detail,Verb);
            Out->Label=Label;
            for (const auto& Each : Wanted)
                if (const auto* Entry=One(Kind,Each.Value)) { Out->Values.Add(Each.Key); Out->Entries.Add(*Entry); }
            return Out->Entries.IsEmpty() ? TSharedPtr<FNode>() : TSharedPtr<FNode>(Out);
        }
    };

    FRow Single(const FMenu::FEntry& Entry,const TCHAR* Verb)
    {
        FRow Out=Make(Entry.Name,Entry.Detail,Verb);
        Out->Entries.Add(Entry);
        return Out;
    }

    const TCHAR* Verb(const FMenu::FEntry& Entry)
    {
        if (FMenu::Placeable(Entry)) return TEXT("Place");
        if (Entry.Kind==FMenu::TestAction && Entry.Index>=PryorsHeistAdmin::Open) return PryorsHeistAdmin::Verb(Entry.Index);
        return Entry.Kind==FMenu::CalderaUtility ? TEXT("Equip") : Entry.Kind==FMenu::TradeItem ? TEXT("Add") : TEXT("Use");
    }

    void Add(FNode& Into,const TSharedPtr<FNode>& Each) { if (Each) Into.Kids.Add(Each.ToSharedRef()); }

    void Paths(FNode& Node,const FString& Path)
    {
        for (const auto& Kid : Node.Kids)
        {
            Kid->Path=Path;
            Paths(*Kid,Path.IsEmpty() ? PryorsText::Show(Kid->Name) : Path+TEXT(" / ")+PryorsText::Show(Kid->Name));
        }
    }

    template<class T> void EachLeaf(const FNode& Node,T&& Visit)
    {
        for (const auto& Kid : Node.Kids)
            if (Kid->Do==FNode::List) EachLeaf(*Kid,Visit);
            else if (Kid->Do!=FNode::PlacedList) Visit(Kid);
    }
}

void FPryorsAdminMenu::BuildTree(const APryorsPlayerController& PC)
{
    namespace Grid=PryorsFieldGrid;
    namespace Heist=PryorsHeistAdmin;
    FPicker Pick(Items);
    Root=List(TEXT("Admin"),TEXT(""));

    FRow Fly=Make(TEXT("Noclip"),TEXT("Leaves the body behind and flies the camera"),TEXT("Fly"),FNode::Noclip);
    Fly->Label=TEXT("Speed");
    Fly->Values={TEXT("Slow"),TEXT("Normal"),TEXT("Fast"),TEXT("Very fast"),TEXT("Full")};
    Root->Kids.Add(Fly);

    FRow Places=List(TEXT("Go to"),TEXT("Moves you in one step"));
    Places->Kids.Add(Make(TEXT("Previous position"),TEXT("Back to where you were"),TEXT("Go"),FNode::Return));
    const auto Destination=[&](const TCHAR* Name,const TCHAR* Detail,FVector At,float Yaw)
    {
        FRow Out=Make(Name,Detail,TEXT("Go"),FNode::Go);
        Out->At=At;
        Out->Yaw=Yaw;
        Places->Kids.Add(Out);
    };
    const UWorld* World=PC.GetWorld();
    const auto* State=World->GetGameState<APryorsGameState>();
    if (State && State->Block && State->Block->Shop.bLab)
    {
        // Metres from the centre of the TestZone. The fall starts under its roofs.
        struct FStop { const TCHAR* Name; double X,Y; float Yaw; };
        for (const FStop& Each : {FStop{TEXT("Avenue"),14,0,180},{TEXT("Square##place"),47,8,0},{TEXT("Shooting range"),-33,33,0},
            {TEXT("Workshop"),-43,-14,-90},{TEXT("Vehicle delivery"),-14,0,0},{TEXT("Homes"),82,12,0},{TEXT("Containers"),82,-26,0}})
            Destination(Each.Name,TEXT("TestZone"),FPryorsBlock::Origin+FVector(Each.X*100,Each.Y*100,260),Each.Yaw);
    }
    else if (PryorsMaps::IsTwin(World))
    {
        // The squares of the match map (PryorsPaperMap.cpp). The fall starts above the hills.
        struct FStop { const TCHAR* Name; double X,Y; };
        for (const FStop& Each : {FStop{TEXT("Praça da Ribeira"),-5200,-19850},{TEXT("Largo de São Domingos"),-14800,-51600},
            {TEXT("Praça da Batalha"),31000,-54800},{TEXT("Largo Miguel Bombarda"),-5600,19650},
            {TEXT("Largo de Santa Marinha"),-15600,53700},{TEXT("Largo Joaquim Magalhães"),25500,72700}})
            Destination(Each.Name,TEXT("Porto and Gaia"),FVector(Each.X,Each.Y,30000),0);
    }
    Root->Kids.Add(Places);

    FRow Guns=List(TEXT("Weapons"),TEXT("Equips at once. Left and right choose the level"));
    {
        TMap<int32,FRow> ByDesign;
        for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Kind==WeaponDesign; }))
        {
            const int32 Design=Entry.Index&255;
            if (!ByDesign.Contains(Design))
            {
                FRow Out=Make(Entry.Name,RarityName((Entry.Index>>8)&255),TEXT("Equip"));
                if (WeaponDesigns::IsTrial(Design)) Out->Detail=(Out->Detail.IsEmpty() ? FString() : PryorsText::Show(Out->Detail)+TEXT(" · "))+PryorsText::Show(TEXT("Only available in TestZone"));
                Out->Label=TEXT("Level");
                ByDesign.Add(Design,Out);
                Guns->Kids.Add(Out);
            }
            auto& Gun=*ByDesign[Design];
            Gun.Values.Add((Entry.Index>>16)==0 ? TEXT("Standard") : (Entry.Index>>16)==1 ? TEXT("Enhanced") : TEXT("Masterwork"));
            Gun.Entries.Add(Entry);
        }
        Guns->Kids.StableSort([](const FRow& A,const FRow& B)
            { return ((A->Entries[0].Index>>8)&255)<((B->Entries[0].Index>>8)&255); });
        FRow Finishes=List(TEXT("Special finishes"),TEXT("Collection finishes"));
        for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Kind==SpecialFinish; }))
        {
            FRow Out=Single(Entry,TEXT("Wear"));
            Out->Label=TEXT("Finish");
            Out->Values={TEXT("Original"),Entry.Name};
            // The second entry carries the choice, the first takes the finish off.
            Out->Entries.Insert(Entry,0);
            Out->Entries[0].Index=-1-Entry.Index;
            Out->Value=1;
            Finishes->Kids.Add(Out);
        }
        Guns->Kids.Add(Finishes);
    }
    Root->Kids.Add(Guns);

    FRow Gears=List(TEXT("Equipment"),TEXT("Goes to the backpack"));
    {
        const auto Worn=[&](const TCHAR* Name,const TCHAR* Detail,const TCHAR* Does,TArray<FEntry> Got,TFunctionRef<int32(int32)> Rarity)
        {
            if (Got.IsEmpty()) return;
            Got.StableSort([&](const FEntry& A,const FEntry& B) { return Rarity(A.Index)<Rarity(B.Index); });
            FRow Out=Make(Name,Detail,Does);
            Out->Label=TEXT("Rarity");
            for (const auto& Entry : Got) Out->Values.Add(RarityName(Rarity(Entry.Index)));
            Out->Entries=MoveTemp(Got);
            Gears->Kids.Add(Out);
        };
        const auto Trade=[](int32 Id) { return int32(Grid::Describe(uint8(Id)).Rarity); };
        Worn(TEXT("Backpack"),TEXT("Equips the bag"),TEXT("Equip"),Pick.All([](const FEntry& E)
            { return E.Kind==TradeItem && E.Index>=PryorsTrade::Duffel1 && E.Index<=PryorsTrade::Duffel5; }),Trade);
        Worn(TEXT("Kevlar"),TEXT("Equips the vest"),TEXT("Equip"),Pick.All([](const FEntry& E)
            { return E.Kind==TradeItem && PryorsTrade::Wear(E.Index); }),Trade);
        Worn(TEXT("Pouch"),TEXT("Keeps consumables when you die"),TEXT("Add"),Pick.All([](const FEntry& E) { return E.Kind==PouchItem; }),
            [](int32 Id) { return int32(Grid::Describe(uint8(Grid::PouchBase+Id)).Rarity); });
        TArray<FEntry> Drinks=Pick.All([](const FEntry& E) { return E.Kind==TradeItem && PryorsTrade::FieldSupply(E.Index); });
        for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Kind==TradeItem; })) Gears->Kids.Add(Single(Entry,TEXT("Add")));
        for (const auto& Entry : Drinks) Gears->Kids.Add(Single(Entry,TEXT("Add")));
        for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Kind==CalderaUtility; })) Gears->Kids.Add(Single(Entry,TEXT("Equip")));
        FRow Rounds=Make(TEXT("Ammunition"),TEXT("One box"),TEXT("Add"));
        Rounds->Label=TEXT("Calibre");
        Rounds->Entries=Pick.All([](const FEntry& E) { return E.Kind==AmmoStack; });
        for (const auto& Entry : Rounds->Entries) Rounds->Values.Add(Entry.Name);
        if (!Rounds->Entries.IsEmpty()) Gears->Kids.Add(Rounds);
        FRow Notes=Make(TEXT("Cash"),TEXT("Banknotes"),TEXT("Add"));
        Notes->Label=TEXT("Amount");
        Notes->Entries=Pick.All([](const FEntry& E) { return E.Kind==CashStack; });
        for (const auto& Entry : Notes->Entries) Notes->Values.Add(Grouped(Entry.Index));
        if (!Notes->Entries.IsEmpty()) Gears->Kids.Add(Notes);
    }
    Root->Kids.Add(Gears);

    FRow Cars=List(TEXT("Vehicles"),TEXT("Shows the car before it is delivered"));
    for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Kind==DrivableCar; }))
    {
        FRow Out=Single(Entry,TEXT("Place"));
        Out->Detail=APryorsCar::FleetClass(Entry.Index-1);
        Cars->Kids.Add(Out);
    }
    for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Kind==Helicopter; })) Cars->Kids.Add(Single(Entry,TEXT("Place")));
    if (const auto* Tires=Pick.One(CarOption,SwapTires))
    {
        FRow Out=Make(TEXT("Tires"),TEXT("Nearest car"),TEXT("Fit"));
        Out->Label=TEXT("Type");
        Out->Values={TEXT("Standard"),TEXT("Armored")};
        Out->Entries={*Tires,*Tires};
        Out->Entries[0].Index=StandardTires;
        Out->Entries[1].Index=ArmoredTires;
        Cars->Kids.Add(Out);
    }
    if (const auto* Entry=Pick.One(CarOption,Workshop)) Cars->Kids.Add(Single(*Entry,TEXT("Open##verb")));
    if (const auto* Entry=Pick.One(TestAction,4))
    {
        FRow Out=Single(*Entry,TEXT("Clear"));
        Out->Detail=TEXT("Your empty cars");
        Cars->Kids.Add(Out);
    }
    Root->Kids.Add(Cars);

    FRow Around=List(TEXT("World"),TEXT("Objects, sites, missions and time"));
    ObjectList=List(TEXT("Objects"),TEXT("Left and right turn it. Enter drops it"));
    Around->Kids.Add(ObjectList.ToSharedRef());
    FRow Loot=List(TEXT("Loot"),TEXT("Goes to the backpack"));
    {
        Pick.All([](const FEntry& E) { return E.Kind==AssetMesh; });
        const auto Heists=[&](const TCHAR* Name,const TCHAR* Detail,int32 Category)
        {
            FRow Out=List(Name,Detail);
            for (const auto& Entry : Pick.All([Category](const FEntry& E) { return E.Category==Category; }))
                Out->Kids.Add(Single(Entry,Verb(Entry)));
            Around->Kids.Add(Out);
        };
        Heists(TEXT("Interiors"),TEXT("Containers with loot and scenery"),Heist::Pieces);
        FRow Sites=List(TEXT("Sites"),TEXT("Left and right choose the order"));
        for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Category==Heist::Sites; }))
        {
            if (Sites->Kids.IsEmpty() || Sites->Kids.Last()->Name!=Entry.Name)
            {
                FRow Out=Make(Entry.Name,TEXT("Site"),TEXT("Run"));
                Out->Label=TEXT("Order");
                Sites->Kids.Add(Out);
            }
            Sites->Kids.Last()->Values.Add(Entry.Detail);
            Sites->Kids.Last()->Entries.Add(Entry);
        }
        // A place that exists once needs no number.
        const auto Base=[](const FString& Name) { int32 At; return Name.FindLastChar(TEXT('·'),At) ? Name.Left(At).TrimEnd() : Name; };
        TMap<FString,int32> Times;
        for (const auto& Site : Sites->Kids) ++Times.FindOrAdd(Base(Site->Name));
        for (const auto& Site : Sites->Kids) if (Times[Base(Site->Name)]==1) Site->Name=Base(Site->Name);
        Around->Kids.Add(Sites);
        Heists(TEXT("Missions"),TEXT("One at a time"),Heist::Missions);
        Heists(TEXT("City events"),TEXT("Replaces the current one"),Heist::Events);
        if (const auto* Light=Pick.One(TestAction,SwapLight))
        {
            FRow Out=Make(TEXT("Light"),TEXT("My Base"),TEXT("Set"));
            Out->Label=TEXT("Time");
            Out->Values={TEXT("Day"),TEXT("Night")};
            Out->Entries={*Light,*Light};
            Out->Entries[0].Index=DayLight;
            Out->Entries[1].Index=NightLight;
            Around->Kids.Add(Out);
        }
        Add(*Around,Pick.Values(TEXT("House"),TEXT("My Base · Opens it again with this house"),TEXT("Open##verb"),TEXT("House"),TestAction,
            {{TEXT("Phase 1"),121930},{TEXT("Phase 2"),121931},{TEXT("Phase 3"),121932},{TEXT("Phase 4"),121934},{TEXT("Brick"),121935},{TEXT("Owner"),121933}}));
        Add(*Around,Pick.Values(TEXT("Plantation"),TEXT("Weed plantation"),TEXT("Advance"),TEXT("Time"),TestAction,
            {{TEXT("1 hour"),121901},{TEXT("10 hours"),121910}}));

        const auto Shelf=[&](const TCHAR* Name,TFunctionRef<bool(int32)> Holds)
        {
            FRow Out=List(Name,TEXT("Goes to the backpack"));
            for (const auto& Entry : Pick.All([&](const FEntry& E) { return E.Category==Heist::Loot && Holds(E.Index-Heist::Item); }))
                Out->Kids.Add(Single(Entry,Verb(Entry)));
            Loot->Kids.Add(Out);
        };
        const auto Lone=[](int32 Id) { return Id==Grid::PoliceFile || Id==BayHeists::DispatchCodeKind; };
        Shelf(TEXT("Tools"),[](int32 Id) { return Id==100 || Id==101 || Id==106 || (Id>=139 && Id<=141); });
        Shelf(TEXT("Keys##items"),[](int32 Id) { return (Id>=102 && Id<=105) || Id==107 || Id==108 ||
            Grid::IsPracticeKey(Id) || PryorsPortoKeys::Find(Id); });
        const int32 GoodsAt=Loot->Kids.Num();
        Shelf(TEXT("Groceries"),[](int32 Id) { return Grid::IsGrocery(Id); });
        // Everything else that can be stolen, so a new item needs no change here.
        Shelf(TEXT("Valuables"),[&](int32 Id) { return !Lone(Id); });
        Loot->Kids.Swap(GoodsAt,GoodsAt+1);
        for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Category==Heist::Loot; })) Loot->Kids.Add(Single(Entry,Verb(Entry)));
    }
    Root->Kids.Add(Around);
    Root->Kids.Add(Loot);

    FRow Practice=List(TEXT("Practice"),TEXT("Damage, squad and TestZone"));
    for (const auto& Each : {TPair<int32,const TCHAR*>{0,TEXT("Call")},{1,TEXT("Hit")},{2,TEXT("Hit")},{3,TEXT("Restart")}})
        if (const auto* Entry=Pick.One(TestAction,Each.Key)) Practice->Kids.Add(Single(*Entry,Each.Value));
    Root->Kids.Add(Practice);

    FRow Money=List(TEXT("Economy"),TEXT("Simulated Pry only"));
    {
        const TCHAR* Detail=TEXT("Simulated Pry only");
        Add(*Money,Pick.Values(TEXT("Store##shop"),Detail,TEXT("Open##verb"),TEXT("Page"),LocalEconomy,{{TEXT("Shop"),Shop},{TEXT("Top up"),TopUp},{TEXT("History"),ShowHistory}}));
        Add(*Money,Pick.Values(TEXT("Balance"),Detail,TEXT("Set"),TEXT("Pry"),LocalEconomy,{{TEXT("Add 500"),Grant},{TEXT("0"),SetZero},{TEXT("850"),Starter},{TEXT("10 000"),SetTenK}}));
        Add(*Money,Pick.Values(TEXT("Unlock"),Detail,TEXT("Unlock"),TEXT("What"),LocalEconomy,{{TEXT("All finishes"),GrantAll},{TEXT("Pass"),GrantPass},{TEXT("Club"),GrantClub}}));
        if (const auto* Entry=Pick.One(LocalEconomy,LevelUp)) Money->Kids.Add(Single(*Entry,TEXT("Advance")));
        Add(*Money,Pick.Values(TEXT("Next payment"),Detail,TEXT("Set"),TEXT("Result"),LocalEconomy,{{TEXT("Decline"),DeclineNext},{TEXT("Delay"),DelayNext}}));
        Add(*Money,Pick.Values(TEXT("Pending payment"),Detail,TEXT("Run"),TEXT("Order"),LocalEconomy,{{TEXT("Approve"),Complete},{TEXT("Cancel"),Cancel}}));
        FRow Finishes=List(TEXT("Finishes"),TEXT("Unlocks the finish and wears it"));
        for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Kind==LocalEconomy && E.Index>=Skin; }))
            Finishes->Kids.Add(Single(Entry,TEXT("Wear")));
        Money->Kids.Add(Finishes);
        if (const auto* Entry=Pick.One(LocalEconomy,ResetProfile))
        {
            FRow Out=Single(*Entry,TEXT("Reset"));
            Out->bDanger=true;
            Money->Kids.Add(Out);
        }
    }
    Root->Kids.Add(Money);

    // A new entry shows up in its section even before somebody gives it a place above.
    for (const auto& Entry : Pick.All([](const FEntry& E) { return E.Index!=Heist::Open; }))
    {
        FNode& Home=Entry.Category==Weapons ? *Guns : Entry.Category==Utilities || Entry.Category==Gear ? *Gears :
            Entry.Category==Vehicles ? *Cars : Entry.Category==Testing ? *Practice : Entry.Category==Economy ? *Money : *Around;
        Home.Kids.Add(Single(Entry,Verb(Entry)));
    }

    PlacedRow=Make(TEXT("Placed"),TEXT("Everything you put in the world"),TEXT("Open##verb"),FNode::PlacedList);
    Root->Kids.Add(PlacedRow.ToSharedRef());
    Paths(*Root,FString());
    Stack.Reset();
    Stack.Add({Root,0});
    Recent.Reset();
    Query.Reset();
    Found.Reset();
    PlacedSeen=INDEX_NONE;
}

void FPryorsAdminMenu::FillObjects()
{
    if (bObjectsReady || !ObjectList) return;
    LoadObjects();
    ObjectList->Kids.Reset();
    for (const auto& Entry : Items)
        if (Entry.Kind==AssetMesh) ObjectList->Kids.Add(Single(Entry,TEXT("Place")));
    Paths(*ObjectList,PryorsText::Show(TEXT("World"))+TEXT(" / ")+PryorsText::Show(ObjectList->Name));
}

void FPryorsAdminMenu::FillPlaced(const APryorsPlayerController& PC)
{
    if (!PlacedRow) return;
    int32 Count=0;
    for (const auto& Each : PC.AdminPlaced) Count+=IsValid(Each.Actor);
    if (Count==PlacedSeen) return;
    PlacedSeen=Count;
    PlacedRow->Kids.Reset();
    for (int32 I=PC.AdminPlaced.Num()-1;I>=0;--I)
        if (AActor* Actor=PC.AdminPlaced[I].Actor; IsValid(Actor))
        {
            FRow Out=Make(PC.AdminPlaced[I].Name,TEXT("Enter selects it. Delete removes it"),TEXT("Select"),FNode::Select);
            Out->Actor=Actor;
            PlacedRow->Kids.Add(Out);
        }
    if (Count)
    {
        FRow Out=Make(TEXT("Clear all"),TEXT("Removes everything you placed"),TEXT("Clear"),FNode::RemoveAll);
        Out->bDanger=true;
        PlacedRow->Kids.Add(Out);
    }
    if (!Stack.IsEmpty()) Row()=FMath::Clamp(Row(),0,FMath::Max(0,Rows().Num()-1));
}

TArray<FPryorsAdminMenu::FRow> FPryorsAdminMenu::Rows() const
{
    if (Query) return Query->TrimStartAndEnd().IsEmpty() ? Recent : Found;
    if (Stack.IsEmpty()) return {};
    TArray<FRow> Out=Stack.Last().List->Kids;
    if (Stack.Last().List==Root) Out.Append(Recent);
    return Out;
}

TSharedPtr<FPryorsAdminMenu::FNode> FPryorsAdminMenu::Current() const
{
    const auto All=Rows();
    return All.IsValidIndex(Row()) ? TSharedPtr<FNode>(All[Row()]) : TSharedPtr<FNode>();
}

const FString& FPryorsAdminMenu::Title() const
{
    static const FString Seek(TEXT("Search"));
    return Query ? Seek : Stack.Last().List->Name;
}

bool FPryorsAdminMenu::Find(EKind Kind,int32 Index)
{
    if (!Root) return false;
    if (Kind==AssetMesh) FillObjects();
    TFunction<bool(const TSharedPtr<FNode>&)> Walk=[&](const TSharedPtr<FNode>& Node)
    {
        Stack.Add({Node,0});
        for (int32 I=0;I<Node->Kids.Num();++I)
        {
            const FRow Kid=Node->Kids[I];
            Stack.Last().Row=I;
            if (Kid->Do==FNode::List) { if (Walk(Kid)) return true; continue; }
            const int32 Value=Kid->Entries.IndexOfByPredicate([&](const FEntry& E) { return E.Kind==Kind && E.Index==Index; });
            if (Value==INDEX_NONE) continue;
            Kid->Value=Value;
            return true;
        }
        Stack.Pop();
        return false;
    };
    Query.Reset();
    Status.Reset();
    Stack.Reset();
    if (Walk(Root)) return true;
    Stack.Add({Root,0});
    return false;
}

void FPryorsAdminMenu::Search(const FString& Text)
{
    if (!Root) return;
    FillObjects();
    Query=Text;
    FoundRow=0;
    Refind();
}

void FPryorsAdminMenu::Refind()
{
    Found.Reset();
    TArray<FString> Words;
    Plain(*Query).ParseIntoArrayWS(Words);
    if (Words.IsEmpty()) return;
    // Every word, in English or in the player's language, in the name, the detail, the path or a value.
    EachLeaf(*Root,[&](const FRow& Leaf)
    {
        FString Says=Leaf->Name+TEXT(" ")+PryorsText::Show(Leaf->Name)+TEXT(" ")+Leaf->Detail+TEXT(" ")+PryorsText::Show(Leaf->Detail)+TEXT(" ")+Leaf->Path;
        for (const FString& Value : Leaf->Values) Says+=TEXT(" ")+Value+TEXT(" ")+PryorsText::Show(Value);
        Says=Plain(Says);
        for (const FString& Word : Words) if (!Says.Contains(Word)) return;
        Found.Add(Leaf);
    });
    const auto Starts=[&](const FRow& Leaf) { return Plain(Leaf->Name).StartsWith(Words[0]) || Plain(PryorsText::Show(Leaf->Name)).StartsWith(Words[0]); };
    Found.StableSort([&](const FRow& A,const FRow& B) { return Starts(A) && !Starts(B); });
}

void FPryorsAdminMenu::StepRow(const APryorsPlayerController& PC,int32 Way)
{
    const int32 Count=Rows().Num();
    if (!Count) return;
    const int32 Before=Row();
    Row()=FMath::Abs(Way)==1 ? (Before+Way+Count)%Count : FMath::Clamp(Before+Way,0,Count-1);
    Status.Reset();
    Sure.Reset();
    if (Row()!=Before) PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Move);
}

void FPryorsAdminMenu::Back(const APryorsPlayerController& PC)
{
    Status.Reset();
    if (Query) Query.Reset();
    else if (Stack.Num()>1) Stack.Pop();
    else return;
    Row()=FMath::Clamp(Row(),0,FMath::Max(0,Rows().Num()-1));
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Back);
}

void FPryorsAdminMenu::Section(const APryorsPlayerController& PC,int32 Way)
{
    TArray<int32> Lists;
    int32 Now=INDEX_NONE;
    for (int32 I=0;I<Root->Kids.Num();++I)
        if (Root->Kids[I]->Do==FNode::List)
        {
            if (Stack.Num()>1 && Stack[1].List==Root->Kids[I]) Now=Lists.Num();
            Lists.Add(I);
        }
    const int32 Next=Now==INDEX_NONE ? (Way>0 ? 0 : Lists.Num()-1) : (Now+Way+Lists.Num())%Lists.Num();
    Query.Reset();
    Status.Reset();
    Stack.Reset();
    Stack.Add({Root,Lists[Next]});
    Stack.Add({Root->Kids[Lists[Next]],0});
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Tab);
}

void FPryorsAdminMenu::Change(APryorsPlayerController& PC,int32 Way)
{
    const auto Now=Current();
    if (!Now) return;
    Status.Reset();
    if (Now->Opens())
    {
        if (Way>0) Use(PC);
        else Back(PC);
        return;
    }
    if (Now->Do==FNode::Noclip) PC.SetFlightSpeed(FMath::Clamp(int32(PC.FlightSpeed)+Way,0,Now->Values.Num()-1));
    else if (Now->Values.Num()) Now->Value=(Now->Value+Way+Now->Values.Num())%Now->Values.Num();
    else if (Now->Entry() && Placeable(*Now->Entry())) Turn=(Turn+Way*15+360)%360;
    else
    {
        if (Way<0) Back(PC);
        return;
    }
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Value);
}

void FPryorsAdminMenu::Remember(const FRow& Used)
{
    // The row under the paint must not move when the recent ones change place.
    const bool bHome=!Query && Stack.Num()==1;
    const auto Kept=Current();
    Recent.Remove(Used);
    Recent.Insert(Used,0);
    if (Recent.Num()>3) Recent.SetNum(3);
    if (bHome && Kept) Row()=FMath::Max(0,Rows().IndexOfByPredicate([&](const FRow& Each) { return Each==Kept; }));
}

void FPryorsAdminMenu::Use(APryorsPlayerController& PC)
{
    auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    const auto Now=Current();
    if (!Now || !Runner) return;
    Status.Reset();
    if (Now->Opens())
    {
        if (Now==ObjectList) FillObjects();
        Query.Reset();
        Stack.Add({Now,0});
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Tab);
        return;
    }
    if (Now->bDanger && (Sure.Pin()!=Now || SureUntil<FPlatformTime::Seconds()))
    {
        Sure=Now;
        SureUntil=FPlatformTime::Seconds()+4;
        Status=TEXT("Press again to confirm");
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::DeleteWarning);
        return;
    }
    Sure.Reset();
    const FRow Kept=Now.ToSharedRef();
    switch (Now->Do)
    {
    case FNode::Noclip:
        if (Runner->Ride || Runner->Out()) Status=TEXT("Not available right now.");
        else PC.ToggleAdminFlight(*Runner);
        return;
    case FNode::Go:
        Go(PC,Now->At,Now->Yaw);
        if (Status.IsEmpty()) Status=Now->Name;
        break;
    case FNode::Return:
        if (!Previous) { Status=TEXT("No previous position"); return; }
        Go(PC,Previous->GetLocation(),Previous->Rotator().Yaw);
        break;
    case FNode::Select:
        if (AActor* Actor=Now->Actor.Get())
        {
            SetOpen(PC,false);
            Selected=Actor;
            Aim(PC,*Actor);
        }
        return;
    case FNode::RemoveAll:
        ClearSpawned(PC);
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Latch);
        return;
    default:
        if (const FEntry* Entry=Now->Entry())
        {
            // The catalogue keeps its own second press for the reset.
            if (Now->bDanger) ConfirmResetUntil=FPlatformTime::Seconds()+4;
            Execute(PC,*Runner,FEntry(*Entry));
        }
    }
    Remember(Kept);
}

// Letters belong to the search while it is open, so the key that closes the menu can be typed.
bool FPryorsAdminMenu::Type(const APryorsPlayerController& PC,const FKey& Key)
{
    const FString Name=Key.GetFName().ToString();
    const FKey Digits[]={EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    int32 Digit=0;
    while (Digit<10 && Digits[Digit]!=Key) ++Digit;
    if (Key==EKeys::Escape || (Key==EKeys::BackSpace && Query->IsEmpty())) { Back(PC); return true; }
    if (Key==EKeys::BackSpace) Query->LeftChopInline(1);
    else if (Name.Len()==1 && FChar::IsAlpha(Name[0])) { if (Query->Len()<24) *Query+=Name.ToLower(); }
    else if (Key==EKeys::SpaceBar || Key==EKeys::Hyphen) { if (Query->Len()<24) *Query+=Key==EKeys::Hyphen ? TEXT("-") : TEXT(" "); }
    else if (Digit<10) { if (Query->Len()<24) Query->AppendInt(Digit); }
    else return false;
    FoundRow=0;
    Status.Reset();
    Refind();
    return true;
}

bool FPryorsAdminMenu::Input(APryorsPlayerController& PC,const FKey& Key,EInputEvent Event)
{
    using A=EPryorsAction;
    if (Event==IE_Released || Key.IsAnalog()) return false;
    auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    if (!Runner || Runner->Out())
    {
        if (bOpen) SetOpen(PC,false);
        return false;
    }
    const bool bPressed=Event==IE_Pressed || Event==IE_DoubleClick;
    if (!bOpen) return EditorKey(PC,Key,Event);
    FillPlaced(PC);
    if (Query && Type(PC,Key)) return true;

    if (Key==EKeys::Up || Key==EKeys::Down) StepRow(PC,Key==EKeys::Up ? -1 : 1);
    else if (Key==EKeys::Left || Key==EKeys::Right) Change(PC,Key==EKeys::Left ? -1 : 1);
    else if (Key==EKeys::PageUp || Key==EKeys::PageDown) StepRow(PC,Key==EKeys::PageUp ? -8 : 8);
    else if (Key==EKeys::Home || Key==EKeys::End) StepRow(PC,Key==EKeys::Home ? -9999 : 9999);
    else if (Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown)
    {
        if (Grabbed.IsValid()) return EditorKey(PC,Key,Event);
        if (bPressed) StepRow(PC,Key==EKeys::MouseScrollUp ? -1 : 1);
    }
    else if (Key==EKeys::BackSpace) { if (bPressed) Back(PC); }
    else if (Key==EKeys::Enter) { if (bPressed) Use(PC); }
    else if (Key==EKeys::LeftMouseButton) { if (bPressed) Click(PC); }
    else if (Key==EKeys::RightMouseButton) { if (bPressed) { if (Grabbed.IsValid()) Drop(PC); Selected.Reset(); } }
    else if (Key==EKeys::Tab)
    {
        if (bPressed) Section(PC,PC.IsInputKeyDown(EKeys::LeftShift) || PC.IsInputKeyDown(EKeys::RightShift) ? -1 : 1);
    }
    else if (Key==EKeys::Delete)
    {
        if (const auto Now=Current(); bPressed && Now && Now->Do==FNode::Select && Now->Actor.IsValid())
            SendEdit(PC,*Now->Actor,Remove,FVector::ZeroVector,0);
    }
    else if (Key==EKeys::Escape || PryorsKeys::Is(A::Admin,Key))
    {
        if (bPressed)
        {
            SetOpen(PC,false);
            PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Back);
        }
    }
    else if (PryorsKeys::Is(A::Forward,Key) || PryorsKeys::Is(A::Backward,Key) || PryorsKeys::Is(A::Left,Key) || PryorsKeys::Is(A::Right,Key) ||
        PryorsKeys::Is(A::Jump,Key) || PryorsKeys::Is(A::Run,Key) || PryorsKeys::Is(A::Crouch,Key) || PryorsKeys::Is(A::Slow,Key) ||
        PryorsKeys::Is(A::Flight,Key)) return false;
    else if (Key==EKeys::F) { if (bPressed) Search(FString()); }
    // Everything else rests while the menu is open: no shot, no shop and no inventory.
    return true;
}
