#include "Heists/Missions/HeistMissions.h"
#include "PryorsTrade.h"
#include "PryorsVideo.h"
#include "PryorsMaps.h"
#include "PryorsPort.h"
#include "PryorsShops.h"
#include "PryorsRoles.h"
#include "Heists/TierTwo.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsKeys.h"
#include "PryorsConnection.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsSfx.h"
#include "PryorsStore.h"
#include "PryorsHUDPen.h"
#include "PryorsPrompt.h"
#include "PryorsHUDViews.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"

namespace
{
    constexpr int32 First[]={1,6,11,14,20};
    const TCHAR* const Tabs[]={TEXT("Backpacks"),TEXT("Vests"),TEXT("Utilities"),TEXT("Consumables")};
    const TCHAR* const Info[]={
        TEXT("Two pockets available."),TEXT("4 slots"),
        TEXT("5 slots"),TEXT("6 slots"),
        TEXT("8 slots · Above 6, using items takes 0.5 s longer"),
        TEXT("5 slots · The first Repair Kit takes only 1"),
        TEXT(""),TEXT("Uncommon · full protection with 4 plates"),
        TEXT("Epic · full protection with 3 plates"),TEXT("Legendary · full protection with 2 plates"),
        TEXT("Mythic · full protection with one plate"),
        TEXT("Group voice not available yet"),
        TEXT("Shows the way to the dock outside the map"),TEXT("Repairs a stopped car in 6 s"),
        TEXT("Cuts the wait between doses by 15 s"),TEXT(""),
        TEXT("Restores 30 health over 12 s"),TEXT("Restores full health in 5 s"),
        TEXT("15% faster sprint for 10 s"),TEXT("One plate for any vest"),
        TEXT("Stand up on your own while knocked, in 4 s"),
        TEXT("Restores 50 HP over 4 s")
    };
    static_assert(UE_ARRAY_COUNT(Info)==PryorsTrade::Count);
    const TCHAR* const Levels[]={TEXT(""),TEXT("Uncommon"),TEXT(""),TEXT("Epic"),TEXT("Legendary"),TEXT("Mythic")};
    static_assert(UE_ARRAY_COUNT(Levels)==PryorsFieldGrid::RarityCount);
    TArray<int32,TInlineAllocator<8>> Rows(const APryorsPlayerController& User)
    {
        TArray<int32,TInlineAllocator<8>> Items;
        if (User.bShop)
        {
            for (int32 I=First[User.ShopTab];I<First[User.ShopTab+1];++I)
                if (PryorsTrade::Valid(I) && (!PryorsTrade::Wear(I) || PryorsTrade::LegalWear(I) || User.Wallet.Has(I)))
                    Items.Add(I);
            if (User.ShopTab==2)
            {
                const auto* Runner=Cast<APryorsCharacter>(User.GetPawn());
                if (Runner && PryorsRoles::CanRob(*Runner))
                {
                    static const auto Tools=PryorsShops::Catalogue(PryorsShops::EShop::Legal).FilterByPredicate(
                        [](const auto& Offer) { return Offer.Kind==BayHeists::PickKind ||
                            Offer.Kind==BayHeists::CrowbarKind || Offer.Kind==BayHeists::DrillKind; });
                    for (const auto& Offer:Tools) Items.Add(Offer.Kind);
                    if (const auto* Board=User.FindComponentByClass<UHeistMissions>())
                        for (int32 Pass:{BayHeists::PolicePass,BayHeists::BankPass})
                            if (Board->TradePrice(Pass,0)>0) Items.Add(Pass);
                }
            }
        }
        else
            for (int32 I=PryorsTrade::FirstStock;I<PryorsTrade::Count;++I)
                if (I!=PryorsTrade::RepairKit && PryorsTrade::Valid(I) && PryorsTrade::Amount(User.Wallet.Carry,I)) Items.Add(I);
        return Items;
    }
    const TCHAR* Action(const APryorsPlayerController& User,int32 Id)
    {
        using namespace PryorsTrade;
        if (!Id) return TEXT("Close");
        if (!User.bShop) return TEXT("Use");
        if (!Valid(Id)) return TEXT("Buy");
        const auto& Account=User.Wallet;
        if (Id==Account.Pack || Id==Account.Vest) return TEXT("Equipped");
        if (Account.Has(Id)) return TEXT("Equip");
        if (Amount(Account.Reserve,Id)) return TEXT("Collect");
        return Wear(Id) ? TEXT("Buy and equip") : TEXT("Buy");
    }
}

const TCHAR* PryorsTrade::ItemName(int Id)
{
    static const TCHAR* const Names[]={
        TEXT("Pockets"),TEXT("Duffel bag"),TEXT("Duffel bag"),TEXT("Duffel bag"),TEXT("Duffel bag"),TEXT("Duffel bag"),
        TEXT(""),TEXT("Kevlar"),TEXT("Kevlar"),TEXT("Kevlar"),TEXT("Kevlar"),
        TEXT(""),TEXT(""),TEXT("Repair Kit"),TEXT(""),TEXT(""),
        TEXT(""),TEXT("Medic kit"),TEXT("Cocaine"),TEXT("Armor plate"),TEXT("Revive Syringe"),TEXT("Painkillers")
    };
    static_assert(UE_ARRAY_COUNT(Names)==Count);
    if (Id==Adrenaline) return TEXT("ADREX");
    if (Id==Regenerator) return TEXT("ORVEX");
    return Names[Valid(Id) ? Id : 0];
}

void APryorsPlayerController::ClientMarket_Implementation()
{
    if (!SettingsOpen() && !MapOpen() && bHasBase)
    {
        CloseFieldInventory();
        TradeMenu(true,false);
    }
}

void APryorsPlayerController::TradeMenu(bool Shop,bool Bag)
{
    bShop=Shop;
    bBagMenu=Bag;
    ShopRow=ShopTab=0;
    MessageUntil=0;
    if (Trading())
        if (auto* P=Cast<APryorsCharacter>(GetPawn())) P->SuspendMatchInput();
    FlushPressedKeys();
    bShowMouseCursor=Trading();
    if (Trading())
        SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    else SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
}

void APryorsPlayerController::TradeInput(FKey Key)
{
    if (Key==EKeys::Escape || PryorsKeys::Is(EPryorsAction::Inventory,Key) || PryorsKeys::Is(EPryorsAction::Use,Key))
    {
        TradeMenu(false,false); return;
    }
    const auto Items=Rows(*this);
    const int32 N=Items.Num();
    const auto Section=[&](int32 Next)
    {
        ShopTab=Next;
        ShopRow=0;
        PryorsSfx::Menu(this,PryorsSfx::EMenu::Tab);
    };
    if (bShop && Key==EKeys::Tab)
    {
        Section((ShopTab+(IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::RightShift) ? 3 : 1))%4);
        return;
    }
    const int32 Before=ShopRow;
    if (PryorsStore::Move(Key,ShopRow,N))
    {
        if (ShopRow!=Before) PryorsSfx::Menu(this,PryorsSfx::EMenu::Move);
        return;
    }
    if (Key==EKeys::LeftMouseButton)
    {
        using PryorsStore::EZone;
        PryorsStore::FPage View;
        PryorsTrade::Page(*this,View);
        const auto Hit=PryorsStore::Under(View,PryorsStore::Pointer(*this));
        if (Hit.Is(EZone::Back)) { PryorsSfx::Menu(this,PryorsSfx::EMenu::Back); TradeMenu(false,false); return; }
        if (Hit.Is(EZone::Tab)) { if (Hit.Index!=ShopTab) Section(Hit.Index); return; }
        if (Hit.Is(EZone::Card))
        {
            // Credits are real here, so a card is only chosen. Buying takes the button or Enter.
            if (Hit.Index!=ShopRow) PryorsSfx::Menu(this,PryorsSfx::EMenu::Move);
            ShopRow=Hit.Index;
            return;
        }
        if (Hit.Is(EZone::Action)) Key=EKeys::Enter;
        else if (Hit.Is(EZone::Second)) Key=EKeys::BackSpace;
        else return;
    }
    if (Key!=EKeys::Enter && Key!=EKeys::BackSpace) return;
    if (!Items.IsValidIndex(ShopRow)) { TradeMenu(false,false); return; }
    const int32 Id=Items[ShopRow];
    if (bShop)
    {
        if (!PryorsTrade::Valid(Id))
        {
            if (Key!=EKeys::Enter) return;
            const uint8 Kind=uint8(Id);
            int32 Cost=PryorsShops::Price(PryorsShops::EShop::Legal,Kind,PryorsFieldGrid::Describe(Kind).Rarity);
            if (const auto* Board=FindComponentByClass<UHeistMissions>()) Cost=Board->TradePrice(Kind,Cost);
            if (Cost>0 && Purse()>=Cost && (PryorsFieldGrid::FindStack(FieldPack,{0,Kind})!=INDEX_NONE ||
                PryorsFieldGrid::FirstFit(FieldPack,{1,Kind},0,FieldPackCells())!=INDEX_NONE)) PryorsStore::Fire();
            ServerTrade(Id,false,false);
            return;
        }
        // The server decides. The round only leaves when the same rules accept the order here.
        PryorsTrade::Kit Trial=Wallet;
        Trial.Credits=Purse();
        if (Key==EKeys::Enter && (PryorsTrade::Wear(Id) || FieldFitsTradeItem(uint8(Id))) &&
            PryorsTrade::Order(Trial,Id,Goods().Load(),false,FieldReady())==PryorsTrade::Ok) PryorsStore::Fire();
        ServerTrade(Id,Key==EKeys::BackSpace,false);
    }
    else if (Key==EKeys::Enter)
    {
        TradeMenu(false,false);
        ServerTrade(Id,false,true);
    }
}

void PryorsTrade::Draw(const PryorsHUDCanvas::FHUDText& B,const APryorsPlayerController& User,APryorsCharacter* Runner,float W,float H)
{
    using namespace PryorsHUDCanvas;
    const auto& A=User.Wallet;
    const auto G=User.Goods();
    const int32 Used=User.FieldReady() ? PryorsFieldGrid::Used(User.SeizablePack()) : A.Used()+G.Load();
    if (!User.Trading())
    {
        const auto Here=Runner->GetActorLocation();
        const auto* PS=Runner->GetPlayerState<APryorsPlayerState>();
        const bool Thief=PS && PS->Profile==PryorsCity::Thief;
        const FString Summary=FString::Printf(TEXT("%s   %d/%d"),ItemName(A.Pack),Used,A.Capacity());
        const FHUDShapes Scene{B};
        // Last lines of the minimap column, which DrawMatch lays out on the 1600x900 scale of the HUD.
        const float Unit=FMath::Min(B.Canvas.SizeX/1600.f,B.Canvas.SizeY/900.f)*PryorsVideo::HudScale()/B.Scale;
        Scene.Say(Summary,MiniColumn::L*Unit,MiniColumn::Pack*Unit,17*Unit,Paper,240*Unit);
        if (G.Any()) Scene.Say(FString::Printf(TEXT("To sell   %d cr"),G.Value()),MiniColumn::L*Unit,MiniColumn::Sale*Unit,17*Unit,Sand,240*Unit);
        if (User.SaleStart>=0 || APryorsGameState::Peaceful(User.GetWorld())) return;
        if (User.Applying || !Runner->OnFootNow()) return;
        if (PryorsMaps::AtMarket(User.GetWorld(),Here))
            PryorsPrompt::Action(B,User,PryorsMaps::Market(User.GetWorld(),Here),TEXT("Shop at Tide House"));
        else if (const auto* Goods=Thief ? APryorsConsignment::Nearby(Runner) : nullptr)
            PryorsPrompt::Action(B,User,Goods->GetActorLocation(),TEXT("Pick up dropped goods"));
    }
}

void PryorsTrade::Page(const APryorsPlayerController& User,PryorsStore::FPage& Out)
{
    const auto& A=User.Wallet;
    const auto G=User.Goods();
    const bool Shop=User.bShop;
    const auto Items=Rows(User);
    const FLinearColor Tints[]={PryorsPaper::RGB(0x67F835),PryorsPaper::RGB(0x67F835),PryorsPaper::RGB(0xE375FF),
        PryorsPaper::RGB(0xE375FF),PryorsPaper::RGB(0xFFB52E),PryorsPaper::RGB(0xFF5A4F)};
    Out.Title=Shop ? TEXT("Tide House") : TEXT("Your cargo");
    Out.Corner=FString::Printf(TEXT("%d credits"),A.Credits);
    Out.Empty=TEXT("No personal items.");
    Out.Row=User.ShopRow;
    if (Shop)
    {
        Out.Tab=User.ShopTab;
        for (const auto* Name:Tabs) Out.Tabs.Add(Name);
    }
    for (const int32 Id:Items)
    {
        auto& Card=Out.Cards.AddDefaulted_GetRef();
        // Visit tools live in the field grid, outside the fixed gear tables and reserve.
        if (!Valid(Id))
        {
            const uint8 Kind=uint8(Id);
            const auto Def=PryorsFieldGrid::Describe(Kind);
            if (PryorsFieldInventoryUI::HasLootIcon(Kind))
                Card.Photo=PryorsStudio::Card(PryorsFieldInventoryUI::FieldIconPath(Kind));
            Card.Name=Def.Name;
            Card.Detail=Def.Detail;
            if (Def.Rarity<UE_ARRAY_COUNT(Tints)) Card.Tint=Tints[Def.Rarity];
            Card.Mark=TEXT("This visit only");
            int32 PriceNow=PryorsShops::Price(PryorsShops::EShop::Legal,Kind,Def.Rarity);
            if (const auto* Board=User.FindComponentByClass<UHeistMissions>()) PriceNow=Board->TradePrice(Kind,PriceNow);
            Card.Price=FString::Printf(TEXT("%d cr"),PriceNow);
            Card.Body=FString::Printf(TEXT("%d × %d   ·   Stack limit %d   ·   Carrying %d"),Def.Width,Def.Height,
                PryorsFieldGrid::StackLimit(Kind),PryorsFieldGrid::Units(User.SeizablePack(),Kind));
            continue;
        }
        const bool Worn=Id==A.Pack || Id==A.Vest;
        Card.Photo=PryorsStudio::Gear(Id);
        Card.Name=ItemName(Id);
        const auto Def=PryorsFieldGrid::Describe(uint8(Id));
        if (Def.Rarity<UE_ARRAY_COUNT(Levels)) Card.Detail=Levels[Def.Rarity];
        if (Def.Rarity<UE_ARRAY_COUNT(Tints)) Card.Tint=Tints[Def.Rarity];
        Card.Body=PryorsText::Show(Info[Id]);
        if (Id>=Harbor && Id<=Riverside) Card.Body+=TEXT(". ")+PryorsText::Show(Walk(Id) ? TEXT("You can put it on while walking") : TEXT("Stop to put on the vest"));
        if (Id>=FirstStock) Card.Body+=TEXT(". ")+PryorsText::Show(FString::Printf(TEXT("%d slots per stack of %d   ·   Carrying %d"),Size[Id-FirstStock],Stack(Id),Amount(A.Carry,Id)));
        if (!Shop) Card.Price=FString::Printf(TEXT("× %d"),Amount(A.Carry,Id));
        else if (!A.Has(Id) && !Amount(A.Reserve,Id)) Card.Price=FString::Printf(TEXT("%d cr"),Price[Id]);
        if (Shop) Card.Mark=Worn ? FString(TEXT("Equipped")) : A.Has(Id) ? FString(TEXT("Purchased")) : Amount(A.Reserve,Id) ?
            FString::Printf(TEXT("Reserve × %d"),Amount(A.Reserve,Id)) : FString();
    }
    Out.Action=[&User,Items](int32 I) { return Items.IsValidIndex(I) ? FString(Action(User,Items[I])) : FString(); };
    const int32 Chosen=Items.IsValidIndex(User.ShopRow) ? Items[User.ShopRow] : 0;
    const bool bTool=Shop && Chosen && !Valid(Chosen);
    if (Shop && !bTool)
    {
        Out.Second=TEXT("Store");
        Out.bSecondLive=Chosen && (Chosen==A.Pack || Chosen==A.Vest || Amount(A.Carry,Chosen));
    }
    auto& Load=Out.Load;
    if (bTool)
    {
        Load.Name=TEXT("Backpack");
        Load.Cells=User.FieldPackCells();
        Load.Used=PryorsFieldGrid::Used(User.SeizablePack());
        Load.Note=TEXT("Tools use backpack space and cannot be stored at Tide House.");
    }
    else
    {
        Load.Cells=A.Capacity();
        Load.Own=A.Used();
        Load.Used=User.FieldReady() ? PryorsFieldGrid::Used(User.SeizablePack()) : Load.Own+G.Load();
        Load.Name=ItemName(A.Pack);
        Load.Value=FString::Printf(TEXT("Dock sale   ·   %d cr"),G.Value());
        Load.Goods=FString::Printf(TEXT("Silk × %d     Watches × %d"),G.Cloth,G.Watches);
        Load.Note=PryorsText::Show(Shop ? TEXT("Your reserve stays in the shop. Changing backpacks keeps your cargo.") : TEXT("Only stolen goods can be dropped."))+
            TEXT("  ·  ")+PryorsText::Show(TEXT("Personal equipment is protected"));
    }
    const auto* World=User.GetWorld();
    const double Now=World->GetGameState() ? World->GetGameState()->GetServerWorldTimeSeconds() : 0;
    if (User.Applying) Out.Status=FString::Printf(TEXT("Applying %s   ·   %.1f s"),ItemName(User.Applying),FMath::Max(0.,User.ApplyEnd-Now));
    else if (World->GetTimeSeconds()<User.MessageUntil) Out.Status=User.CityMessage;
    if (!Chosen || (Chosen!=A.Pack && Chosen!=A.Vest)) Out.Hints.Add({TEXT("Enter"),Action(User,Chosen)});
    if (Shop)
    {
        if (!bTool) Out.Hints.Add({TEXT("Backspace"),TEXT("Store")});
        Out.Hints.Add({TEXT("Tab"),TEXT("Section")});
    }
    Out.Hints.Add({TEXT("Esc"),TEXT("Close")});
}

void PryorsTrade::DrawMap(const PryorsHUDCanvas::FHUDText& B,const APryorsPlayerController& User,const FVector& Position,float L,float T)
{
    using namespace PryorsHUDCanvas;
    const FVector Places[]={PryorsMaps::Market(User.GetWorld(),Position),PryorsMaps::Exchange(User.GetWorld(),Position)};
    const auto& Map=PryorsMaps::Chart(User.GetWorld());
    const TCHAR* const Names[]={TEXT("Tide House"),TEXT("Dock · Sell")};
    for (int I=0;I<UE_ARRAY_COUNT(Places);++I)
    {
        const auto& At=Places[I];
        const float X=L+655*(At.Y-Map.West)/Map.Span,Y=T+655*(Map.North-At.X)/Map.Span;
        const auto Tint=I==0 ? Mint : Yellow;
        B.Line(X,Y,X+19,Y-14,Tint,2);
        B.Panel(X+12,Y-29,23,23,Tint,7);
        B.Label(FString::FromInt(I+1),X+23,Y-18,15,Ink,16,true);
        B.Label(FString::Printf(TEXT("%d   "),I+1)+PryorsText::Show(Names[I]),L+689,T+165+I*39,19,Tint,183);
        B.Label(FString::Printf(TEXT("%.0f m"),FVector::Dist(Position,At)/100),L+921,T+165+I*39,16,Ivory,67,true);
    }
    B.Note(TEXT("Green · Buy    Coral · Rob"),L+689,T+332,15,Muted,246);
    B.Label(User.UsesNotes() ? FString::Printf(TEXT("With you   %d cr"),User.Purse()) : FString::Printf(TEXT("Balance   %d cr"),User.Purse()),L+689,T+382,18,Ivory,235);
    B.Label(FString::Printf(TEXT("To sell   %d cr"),User.Goods().Value()),L+689,T+416,18,Yellow,235);
}
