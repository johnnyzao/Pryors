#include "PryorsConnection.h"
#include "PryorsBlock.h"
#include "PryorsAlpha.h"
#include "PryorsPracticeCargo.h"
#include "PryorsPortoSales.h"
#include "PryorsArena.h"
#include "PryorsKeys.h"
#include "PryorsFieldCache.h"
#include "Heists/PryorsRecords.h"
#include "PryorsInteraction.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsPortoJ1.h"
#include "PryorsPurpleJeweller.h"
#include "PryorsMarket.h"
#include "PryorsMaps.h"
#include "Heists/PryorsJewellerDisplay.h"
#include "Heists/HeistCapacity.h"
#include "PryorsLootReveal.h"
#include "PryorsRoles.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsMugshot.h"
#include "PryorsTide.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsCaldera.h"
#include "PryorsCar.h"
#include "PryorsWeaponAccess.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsWeaponLevels.h"
#include "PryorsFpsRules.h"
#include "PryorsSfx.h"
#include "PryorsTrade.h"
#include "PryorsShops.h"
#include "PryorsGateBox.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "InputKeyEventArgs.h"
#include "Components/AudioComponent.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#include "Engine/GameViewportClient.h"
#endif

namespace
{
    using namespace PryorsFieldGrid;
    using namespace PryorsFieldInventoryUI;
    constexpr uint8 Mode(EMode Value) { return static_cast<uint8>(Value); }
    constexpr uint8 Zone(EZone Value) { return static_cast<uint8>(Value); }

    const FPryorsFieldItem* Find(const TArray<FPryorsFieldItem>& Items,int32 Id)
    {
        return Items.FindByPredicate([Id](const FPryorsFieldItem& Item){return Item.Id==Id;});
    }

    UTexture2D* Icon(uint8 Kind,uint8 Rarity)
    {
        if (IsWeapon(Kind)) return WeaponCard(Kind-WeaponBase,Rarity);
        if (IsUtility(Kind)) return GrenadePicture(Kind-UtilityBase);
        if (IsAmmo(Kind)) return AmmoPicture(Kind-AmmoBase);
        if (IsPouch(Kind)) return PouchPicture();
        if (!PryorsTrade::Valid(Kind) && !PryorsTrade::FieldSupply(Kind) && !HasLootIcon(Kind))
            return nullptr;
        static TMap<uint8,TWeakObjectPtr<UTexture2D>> Textures;
        auto& Entry=Textures.FindOrAdd(IsVest(Kind) ? uint8(PryorsTrade::Harbor) : Kind);
        if (!Entry.IsValid())
        {
            if (IsVest(Kind))
            {
                Entry=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Equipment/Vest/T_Vest.T_Vest"));
                return Entry.Get();
            }
            if (Kind>=PryorsTrade::Duffel1 && Kind<=PryorsTrade::Duffel5)
            {
                Entry=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Equipment/Duffel/T_Duffel_Icon2D.T_Duffel_Icon2D"));
                return Entry.Get();
            }
            Entry=LoadObject<UTexture2D>(nullptr,
                Kind==PryorsTrade::Pills ? TEXT("/Game/Pryors/Equipment/Pills/Icons2D/T_Supply_Painkillers.T_Supply_Painkillers") :
                Kind==PryorsTrade::MedicKit ? TEXT("/Game/Pryors/Equipment/MedicKit/Icons2D/V3Adaptive/T_Supply_MedicKit.T_Supply_MedicKit") :
                Kind==PryorsTrade::Plate ? TEXT("/Game/Pryors/Equipment/ArmorPlate/V3Adaptive/T_Field_19.T_Field_19") :
                Kind==PryorsTrade::RepairKit ? TEXT("/Game/Pryors/Equipment/RepairKit/HD/T_Field_13.T_Field_13") :
                *FieldIconPath(Kind));
        }
        return Entry.Get();
    }

    // Display estimates only. Never use these fallback rates for sales or rewards.
    int32 CardPrice(uint8 Kind,uint8 Rarity,int32 Listed)
    {
        if (IsPortoCredential(Kind)) return 0;
        if (Listed>0) return Listed;
        using PryorsShops::EShop;
        if (const int32 Legal=PryorsShops::Price(EShop::Legal,Kind,Rarity)) return Legal;
        if (const int32 Market=PryorsShops::Price(EShop::BlackMarket,Kind,Rarity)) return Market;
        if (Kind==Firewall) return PryorsGateBox::FirewallPrice;
        if (Kind==GateAlarm) return PryorsGateBox::AlarmPrice;
        if (IsWeapon(Kind))
        {
            if (const int32 Next=PryorsShops::Price(EShop::Legal,Kind,Uncommon)) return Next/2;
            return IsPistol(Kind) ? 1500 : 3500;
        }
        if (IsPracticeKey(Kind)) return Kind==LegendaryHouseKey ? 10000 : 5000;
        if (Kind==Terminal) return 3000;
        if (Kind==PoliceFile) return 1000;
        // Recover the full rate from the fence for pouches, supplies and tools.
        return FMath::Max(100,2*FencePrice({1,Kind}));
    }

    // World gives the portrait of a police file and says whether the weapons show the parts of their level.
    FItem Card(const FPryorsFieldItem& Item,const UWorld* World=nullptr)
    {
        const auto Def=Describe(Item.Kind);
        const uint8 Rarity=IsWeapon(Item.Kind) ? ClampRarity(Item.Kind-WeaponBase,Item.Rarity) : Def.Rarity;
        const uint8 PricedUnits=IsAmmo(Item.Kind) ? BoxUnits(Item.Kind) : 1;
        FItem Result{Item.Id,Def.Name,Def.Detail,CardPrice(Item.Kind,Rarity,Def.Value),Rarity,Def.Width,Def.Height,
            Item.Level,PricedUnits,Item.Cell,Icon(Item.Kind,Rarity),Item.Kind==Case};
        Result.Count=Item.Count;
        // A sealed container has no sale price. Its cash counts only after opening.
        if (IsBankContainer(Item.Kind) || IsUnpricedBankItem(Item.Kind)) Result.Value=0;
        // Principal axes measured from the V3 alpha silhouettes.
        if (Def.Width!=Def.Height && !IsWeapon(Item.Kind))
        {
            if (PryorsTrade::TrialKit(Item.Kind)) Result.IconAxis=26.f;
            else if (Item.Kind==PryorsTrade::Syringe) Result.IconAxis=59.f;
            else if (IsBullion(Item.Kind)) Result.IconAxis=46.f;
            else if (Item.Kind==101) Result.IconAxis=47.f;
            else if (Item.Kind==Watch) Result.IconAxis=49.f;
            else if (Item.Kind==PryorsTrade::RepairKit) Result.IconAxis=32.f;
            else if (Item.Kind==PryorsTrade::MedicKit) Result.IconAxis=36.f;
            else if (Item.Kind==133) Result.IconAxis=41.f;
            else if (Item.Kind>=132 && Item.Kind<=137) Result.IconAxis=34.f;
            else Result.IconAxis=38.f;
        }
        if (Item.Kind==PoliceFile)
            if (auto* Portrait=PryorsMugshot::Icon(World,Item.Id)) Result.Icon=Portrait;
        if (Item.Kind==Cash)
        {
            Result.bCash=true;
            Result.Icon=CashPicture(Item.Count);
        }
        if (IsUtility(Item.Kind)) Result.UtilityIndex=Item.Kind-UtilityBase;
        if (IsWeapon(Item.Kind))
        {
            Result.bLevelParts=PryorsWeaponLevels::Shown(World,Item.Kind-WeaponBase,Item.Level,false,Item.bAdminSample)!=INDEX_NONE;
            Result.Cutout=HotbarCutout(Item.Kind-WeaponBase,Result.bLevelParts ? Item.Level : INDEX_NONE);
        }
        Result.bPistol=IsPistol(Item.Kind);
        return Result;
    }

    // Seconds between two objects of a sweep or of "Take all".
    constexpr double QueuePace=.15;

    int32 TargetCell(const FHit& Target,const FIntPoint& Offset)
    {
        if (Target.Zone!=EZone::Pack && Target.Zone!=EZone::External) return Target.Cell;
        const int32 X=Target.Cell%Columns-Offset.X,Y=Target.Cell/Columns-Offset.Y;
        return X<0 || Y<0 ? INDEX_NONE : Y*Columns+X;
    }
}

// Bank Inventory: Assets/Shared/Audio/Inventory/README.md.
void PryorsFieldInventoryUI::InventoryCue(const UObject* Owner,EHandCue Cue)
{
    struct FTakes { const TCHAR* Name; int32 Count; };
    static constexpr FTakes Takes[]={{TEXT("Open"),3},{TEXT("Close"),3},{TEXT("Grab"),3},{TEXT("Drop"),3},{TEXT("Swap"),3},
        {TEXT("Pass"),3},{TEXT("Split"),3},{TEXT("Card"),3},{TEXT("Discard"),3},{TEXT("Refused"),1},
        {TEXT("Weapon"),3},{TEXT("Notes"),3},{TEXT("Jewel"),3},{TEXT("Gold"),3},{TEXT("Pills"),3},{TEXT("Cloth"),3},
        {TEXT("LongGun"),2},{TEXT("Pistol"),2},{TEXT("VestOn"),2},{TEXT("VestOff"),2}};
    static_assert(UE_ARRAY_COUNT(Takes)==int32(EHandCue::Count));
    if (!Owner || Cue>=EHandCue::Count || !PryorsSfx::CanPlay(Owner->GetWorld())) return;
    // Never the same recording twice in a row.
    static int32 Heard[UE_ARRAY_COUNT(Takes)]={};
    const auto& Take=Takes[int32(Cue)];
    int32& Last=Heard[int32(Cue)];
    if (Take.Count>1) Last=(Last+FMath::RandRange(1,Take.Count-1))%Take.Count;
    if (auto* Wave=PryorsSfx::Load(*FString::Printf(TEXT("Inv_%s_%d"),Take.Name,Last+1)))
        UGameplayStatics::PlaySound2D(Owner,Wave,.2f);
}

void PryorsFieldInventoryUI::TransferCue(const UObject* Owner) { InventoryCue(Owner,EHandCue::Pass); }

PryorsFieldInventoryUI::EHandCue PryorsFieldInventoryUI::DropCue(uint8 Kind)
{
    if (IsWeapon(Kind) || Kind==101 || Kind==106) return EHandCue::Weapon;
    if (IsVest(Kind) || IsPouch(Kind) || Kind==Silk || (Kind>=PryorsTrade::Duffel1 && Kind<=PryorsTrade::Duffel5)) return EHandCue::Cloth;
    switch (Kind)
    {
    case Cash: case 124: case PoliceFile: return EHandCue::Notes;
    // Cutlery, coins and the gold bar.
    case 110: case 122: case 130: return EHandCue::Gold;
    // Watches, rings, necklaces, diamonds and keys.
    case Watch: case 100: case 102: case 103: case 104: case 105: case 117: case 120: case 125: return EHandCue::Jewel;
    case PryorsTrade::Pills: return EHandCue::Pills;
    default: return EHandCue::Drop;
    }
}

PryorsFieldInventoryUI::EHandCue PryorsFieldInventoryUI::WearCue(uint8 Kind)
{
    return IsVest(Kind) ? EHandCue::VestOn : IsPistol(Kind) ? EHandCue::Pistol : IsWeapon(Kind) ? EHandCue::LongGun : EHandCue::Cloth;
}

PryorsFieldInventoryUI::FItem PryorsFieldInventoryUI::KitCard(uint8 Kind,int32 Count,uint8 Level)
{
    FPryorsFieldItem Item{1,Kind,0,true};
    Item.Rarity=PryorsFieldGrid::Mythic;
    Item.Level=Level;
    Item.Count=Count;
    auto Result=Card(Item);
    if (IsWeapon(Kind))
    {
        const int32 Design=Kind-WeaponBase;
        Result.bLevelParts=PryorsWeaponLevels::Has(Design);
        Result.Cutout=HotbarCutout(Design,Level);
    }
    return Result;
}

PryorsFieldInventoryUI::FItem PryorsFieldInventoryUI::StoredCard(const FPryorsFieldItem& Item)
{
    auto Result=Card(Item);
    if (IsWeapon(Item.Kind))
    {
        // At home and in the armoury the picture always follows the level.
        const int32 Design=Item.Kind-WeaponBase;
        Result.bLevelParts=PryorsWeaponLevels::Has(Design);
        Result.Cutout=HotbarCutout(Design,Item.Level);
        Result.Ammo.Capacity=PryorsFps::Magazine(Design,Item.Level);
        Result.Ammo.Loaded=Item.Loaded<0 ? Result.Ammo.Capacity : Item.Loaded;
    }
    if (IsVest(Item.Kind)) Result.Armor=Item.StoredArmor;
    return Result;
}

bool APryorsPlayerController::FieldMouse(FVector2D& Position,float& Width,float& Height) const
{
    int32 W=0,H=0;
    float X=0,Y=0;
    GetViewportSize(W,H);
    const float Scale=FMath::Min(W/1152.f,H/684.f);
    if (Scale<=0 || !GetMousePosition(X,Y)) return false;
    Width=W/Scale;
    Height=H/Scale;
    Position={X/Scale,Y/Scale};
    return true;
}

static constexpr double FieldPulseSeconds=.55;

void APryorsPlayerController::ClientFieldResult_Implementation(int32 Request,int32 ItemId,bool bAccepted)
{
    if (Request!=FieldRequest || !FieldOpen()) return;
    if (bAccepted && FieldLocalMode==Mode(EMode::ArenaSafe) && !FieldCard)
        FieldSelected=ItemId;
    PulseFieldItem(ItemId,bAccepted);
}

void APryorsPlayerController::PulseFieldItem(int32 ItemId,bool bAccepted)
{
    if (!ItemId) return;
    const double Now=GetWorld()->GetRealTimeSeconds();
    for (auto It=FieldPulses.CreateIterator();It;++It)
        if (Now-It.Value().Started>=FieldPulseSeconds) It.RemoveCurrent();
    // One refusal is heard once, however many times it is asked for.
    const auto* Before=FieldPulses.Find(ItemId);
    if (!bAccepted && (!Before || Before->bAccepted)) InventoryCue(this,EHandCue::Refused);
    FieldPulses.Add(ItemId,FFieldPulse{Now,bAccepted});
}

PryorsFieldInventoryUI::FView APryorsPlayerController::FieldView() const
{
    FView V;
    V.PendingDelete=FieldPendingDelete;
    V.Queued=FieldQueue;
    V.Mode=static_cast<EMode>(FieldLocalMode);
    if (!bFieldReady) return {};
    const auto* Runner=Cast<APryorsCharacter>(GetPawn());
    const double Age=GetWorld()->GetTimeSeconds()-InterruptedAt;
    if (InterruptedKind && Age>=0. && Age<.55)
    {
        V.ReturnProgress=float(Age/.55);
        V.ReturnedItem=Card({InterruptedItemId,InterruptedKind});
    }
    V.SlotCount=FMath::Clamp(FieldShortcuts.Num(),2,6);
    const float GlareAge=float(GetWorld()->GetTimeSeconds()-GlareConfirmedAt);
    if (GlareAge>=0.f && GlareAge<.76f)
    {
        const float Rise=FMath::Min(1.f,GlareAge/.08f);
        const float Fade=FMath::Clamp((.76f-GlareAge)/.34f,0.f,1.f);
        V.GlareAlpha=(1.f-FMath::Square(1.f-Rise))*Fade*Fade;
    }
    V.UtilityCapacity=FMath::Min(3,V.SlotCount-2);
    const auto* State=GetWorld()->GetGameState();
    const double Now=State ? State->GetServerWorldTimeSeconds() : 0.;
    const bool ShowWeapon=Runner && (!Runner->Ride || Runner->Ride->IsMotorcycle() ||
        (!Runner->bHolstered && PryorsWeaponAccess::CanPrepare(*Runner)));
    const int32 Active=ShowWeapon ? Runner->DesignIndex() : INDEX_NONE;
    const bool bUsing=Runner && !Runner->Downed() && Runner->Consuming && Runner->ConsumeEnd>Runner->ConsumeStart;
    const double UseNow=bUsing ? Runner->Clock() : 0.;
    const float UseFrac=bUsing ? FMath::Clamp(float((UseNow-Runner->ConsumeStart)/(Runner->ConsumeEnd-Runner->ConsumeStart)),0.f,1.f) : -1.f;
    const float UseLeft=bUsing ? FMath::Max(0.f,float(Runner->ConsumeEnd-UseNow)) : 0.f;
    bool bUseBound=false;
    for (int32 I=0;I<FieldShortcuts.Num();++I)
    {
        const FPryorsFieldItem* Item=FindCarried(FieldShortcuts[I]);
        if (!Item) Item=Find(FieldEquipment,FieldShortcuts[I]);
        if (!Item) continue;
        auto Shortcut=Card(*Item,GetWorld());
        Shortcut.Cell=I;
        if (State && (Item->Kind==PryorsTrade::Cocaine || Item->Kind==PryorsTrade::Monstro))
        {
            Shortcut.Wait=FMath::Max(0.f,float(CocaineReady-Now));
            Shortcut.WaitDuration=float(PryorsTrade::CocaineWait);
        }
        else if (State && Runner)
            Shortcut.Wait=float(Runner->RecoveryWait(Item->Kind,Now,Shortcut.WaitDuration));
        if (bUsing && !bUseBound && Item->Kind==Runner->Consuming)
        {
            Shortcut.UseProgress=UseFrac;
            Shortcut.UseRemaining=UseLeft;
            bUseBound=true;
        }
        if (IsUtility(Item->Kind))
        {
            ++V.UtilityCount;
            if (Runner && !Runner->Ride && Runner->Utility==Shortcut.UtilityIndex+1) V.ActiveSlot=I;
        }
        else if (Runner && IsWeapon(Item->Kind)) Shortcut.Ammo=FPryorsAmmoCard::For(*Runner,int32(Item->Kind)-WeaponBase);
        V.Hotbar.Add(MoveTemp(Shortcut));
        // In a seat the weapon that R reloads stays marked, with its rounds.
        if (Runner && (!Runner->Utility || Runner->Ride) && Active>=0 && Item->Kind==WeaponBase+Active &&
            !Runner->HasCase()) V.ActiveSlot=I;
    }
    if (!FieldOpen())
    {
        if (bUsing && !bUseBound)
        {
            V.UnboundUse=Card({0,Runner->Consuming});
            V.UnboundUse.UseProgress=UseFrac;
            V.UnboundUse.UseRemaining=UseLeft;
        }
        // An equipped model can have its shortcut removed or replaced.
        if (Runner && V.ActiveSlot==INDEX_NONE && (!Runner->Utility || Runner->Ride) &&
            !Runner->HasCase() && Active>=0 && Active<WeaponDesigns::Count)
        {
            for (const auto& Item : FieldEquipment)
            {
                if (Item.Kind!=WeaponBase+Active) continue;
                auto Equipped=Card(Item,GetWorld());
                Equipped.Ammo=FPryorsAmmoCard::For(*Runner,Active);
                V.Unbound=MoveTemp(Equipped);
                break;
            }
        }
        V.UsedCells=Used(FieldPack);
        V.PackCells=FieldPackCells();
        // Compact vertical grenade column (Proposal 02): collect distinct carried grenade types in canonical order.
        struct FGrenadeGroup { uint8 Kind; int32 Total; const FPryorsFieldItem* Sample; };
        TArray<FGrenadeGroup> Grenades;
        const auto AddGrenades=[&](const TArray<FPryorsFieldItem>& List)
        {
            for (const auto& Entry : List)
            {
                if (!IsUtility(Entry.Kind) || Entry.Count<=0) continue;
                if (auto* Group=Grenades.FindByPredicate([&](const FGrenadeGroup& G){ return G.Kind==Entry.Kind; }))
                    Group->Total+=Entry.Count;
                else
                    Grenades.Add({Entry.Kind,Entry.Count,&Entry});
            }
        };
        AddGrenades(FieldPack);
        AddGrenades(FieldPouch);
        // Sort by canonical Caldera::Active order so the column is deterministic across client and server.
        Grenades.Sort([](const FGrenadeGroup& A,const FGrenadeGroup& B)
        {
            auto Order=[](uint8 Kind)
            {
                const int32 U=int32(Kind)-UtilityBase;
                for (int32 K=0;K<UE_ARRAY_COUNT(Caldera::Active);++K) if (Caldera::Active[K]==U) return K;
                return int32(UE_ARRAY_COUNT(Caldera::Active));
            };
            return Order(A.Kind)<Order(B.Kind);
        });
        V.GrenadeTypes=Grenades.Num();
        if (Grenades.Num()>1)
        {
            for (int32 G=0;G<Grenades.Num();++G)
                if (FieldShortcuts.Contains(Grenades[G].Sample->Id)) { V.GrenadeActiveIndex=G; break; }
        }
        if (Runner && !Runner->Ride && Runner->Utility>0 && V.ActiveSlot!=INDEX_NONE && Grenades.Num()>1)
        {
            const uint8 ActiveKind=uint8(UtilityBase+Runner->Utility-1);
            const int32 Start=Grenades.IndexOfByPredicate([ActiveKind](const FGrenadeGroup& G){ return G.Kind==ActiveKind; });
            if (Start!=INDEX_NONE)
            {
                V.GrenadeActiveIndex=Start;
                for (int32 Step=1;Step<Grenades.Num();++Step)
                {
                    const auto& Group=Grenades[(Start+Step)%Grenades.Num()];
                    auto Entry=Card(*Group.Sample,GetWorld());
                    Entry.Count=Group.Total;
                    V.GrenadeStack.Add(MoveTemp(Entry));
                }
            }
        }
        return V;
    }

    const double PulseNow=GetWorld()->GetRealTimeSeconds();
    for (const auto& Entry : FieldPulses)
    {
        const float Left=1.f-float((PulseNow-Entry.Value.Started)/FieldPulseSeconds);
        if (Left>0) V.Pulses.Add(Entry.Key,Entry.Value.bAccepted ? Left : -Left);
    }
    for (const auto& Item : FieldPack) V.Pack.Add(Card(Item,GetWorld()));
    for (const auto& Item : FieldEquipment) V.Equipment.Add(Card(Item,GetWorld()));
    for (const auto& Item : FieldPouch) V.Pouch.Add(Card(Item,GetWorld()));
    V.PouchSpaces=FieldPouchSpaces();
    if (V.Mode==EMode::ArenaSafe)
    {
        V.SafeAge=float(PulseNow-FieldOpenedAt);
        V.SafeBalance=Runner ? Runner->ArenaBank : 0;
        for (const auto& Stack:FieldPack)
        {
            if (Stack.Kind!=Cash || Stack.bPersonal) continue;
            V.SafeCash+=Stack.Count;
            if (!V.SafeStack || Stack.Id==FieldSelected) V.SafeStack=Stack.Id;
        }
    }
    else if (V.Mode!=EMode::Player)
        for (const auto& Item : FieldExternal) V.External.Add(Card(Item,GetWorld()));
    V.bTakingAll=bFieldTakeAll;
    if (V.Mode==EMode::Loot)
    {
        namespace Rules=PryorsLootReveal;
        for (int32 I=0;I<V.External.Num();++I)
            if (const double* At=FieldArrivals.Find(V.External[I].Id))
            {
                V.External[I].Arrival=float(PulseNow-*At);
                V.External[I].Price=SaleValue(FieldExternal[I]);
            }
        const double Pace=FMath::Max(.01f,FieldPace);
        const auto* LootBox=Cast<APryorsFieldCache>(FieldSource.Get());
        const bool bPerson=LootBox && LootBox->Kind==APryorsFieldCache::Person;
        for (const auto& Entry:FieldClosed)
        {
            const auto* Spin=FieldSpins.Find(Entry.Id);
            if (!Spin) continue;
            auto& Reel=V.Reels.AddDefaulted_GetRef();
            Reel.Cell=Entry.Cell;
            Reel.Width=Entry.Width;
            Reel.Height=Entry.Height;
            Reel.Turn=float(Spin->Turn);
            if (Spin->Dropped>0) Reel.Fall=float((PulseNow-Spin->Dropped)/Pace);
            if (!Entry.Lit || Spin->Counting<=0) continue;
            const auto At=Rules::Climb((PulseNow-Spin->Counting)/(Rules::CountFor(Entry.Width+Entry.Height,bPerson)*Pace),Entry.Lit-1);
            Reel.Step=At.Step;
            Reel.Ease=float(At.Ease);
            Reel.Price=Rules::PriceAt(At,Entry.Lit-1,Entry.Price);
        }
        if (V.Reels.Num())
        {
            // Phone, gold, perfume, diamonds, cutlery, ring, liquor, necklace, laptop and statuette.
            static constexpr uint8 Kinds[ReelPictures]={115,130,114,125,110,117,112,120,121,127};
            for (int32 I=0;I<ReelPictures;++I) V.ReelArt[I]=Icon(Kinds[I],0);
        }
    }
    V.SourceName=FieldTitle;
    V.SourceDetail=FieldSubtitle;
    if (V.Mode==EMode::Vehicle || V.Mode==EMode::Loot)
    {
        V.CargoSlots=FieldCargoSlots;
        V.bCargoTab=V.CargoSlots && bFieldCargoTab;
        if (V.Mode==EMode::Vehicle || V.CargoSlots || FieldContainerCells>Capacity)
            V.ExternalCells=V.bCargoTab ? V.CargoSlots : FieldContainerCells;
    }
    BayHeists::StockGrid ContainerGrid{FieldContainerCells};
    if (!V.CargoSlots && V.Mode==EMode::Loot && FieldContainerCells<Columns*Rows)
    {
        for (const auto& Entry:V.External)
            ContainerGrid.Occupied|=ContainerGrid.Mask(Entry.Cell,Entry.Width,Entry.Height);
        for (const auto& Entry:FieldClosed)
            ContainerGrid.Occupied|=ContainerGrid.Mask(Entry.Cell,Entry.Width,Entry.Height);
        V.ExternalMask=ContainerGrid.Slots();
    }
    V.SourceOwnerTag=FieldOwnerTag;
    V.SourceOwner=FieldOwner;
    // Inventory study 01 shows the rounds of each weapon, the protection left in each vest and the backpack worn.
    const auto Detail=[&](TArray<FItem>& Cards,const TArray<FPryorsFieldItem>& Items,bool bWorn)
    {
        for (int32 I=0;I<Cards.Num() && I<Items.Num();++I)
        {
            const auto& Item=Items[I];
            if (Runner && IsWeapon(Item.Kind))
            {
                auto& Ammo=Cards[I].Ammo;
                Ammo=FPryorsAmmoCard::For(*Runner,int32(Item.Kind)-WeaponBase);
                // A stored weapon keeps its own rounds.
                if (!bWorn) { Ammo.Loaded=Item.Loaded<0 ? Ammo.Capacity : Item.Loaded; Ammo.Reload=-1.f; }
            }
            if (IsVest(Item.Kind)) Cards[I].Armor=bWorn && Runner ? Runner->Armor : Item.StoredArmor;
        }
    };
    Detail(V.Pack,FieldPack,false);
    Detail(V.Equipment,FieldEquipment,true);
    Detail(V.External,FieldExternal,false);
    if (V.CargoSlots)
    {
        V.TrunkLimit=FieldContainerCells;
        for (const auto& Entry:V.External)
            if (Entry.Cell>=CargoStart) ++V.CargoUsed;
            else V.TrunkUsed+=Entry.Width*Entry.Height;
        V.External.RemoveAll([&](const FItem& Entry){return (Entry.Cell>=CargoStart)!=V.bCargoTab;});
        if (V.bCargoTab)
            for (auto& Entry:V.External) { Entry.Cell-=CargoStart; Entry.Width=Entry.Height=1; }
    }
    V.Pack.RemoveAll([](const FItem& Entry){return Entry.Cell==HotbarCell;});
    V.UsedCells=Used(FieldPack);
    V.PackCells=FieldPackCells();
    V.PackName=PryorsTrade::ItemName(Wallet.Pack);
    if (PryorsTrade::Valid(Wallet.Pack))
    {
        FPryorsFieldItem Worn;
        Worn.Kind=uint8(Wallet.Pack);
        V.PackItem=Card(Worn);
        V.PackItem.Id=INDEX_NONE;
    }

    const auto* InPack=Find(FieldPack,FieldSelected);
    const auto* Equipped=Find(FieldEquipment,FieldSelected);
    const auto* InSource=Find(FieldExternal,FieldSelected);
    const auto* Pouched=Find(FieldPouch,FieldSelected);
    const auto* Selected=InPack ? InPack : Equipped ? Equipped : Pouched ? Pouched : InSource;
    if (Selected)
    {
        V.Selected=Selected->Id;
        V.bSelectedEquippable=IsWeapon(Selected->Kind) || IsVest(Selected->Kind) || IsPouch(Selected->Kind);
        V.bSelectedBound=FieldShortcuts.Contains(Selected->Id);
        if (V.Mode==EMode::ArenaSafe && InPack && Selected->Kind==Cash && !Selected->bPersonal) V.PrimaryAction=TEXT("Deposit");
        else if (V.Mode==EMode::Loot) V.PrimaryAction=InPack ? TEXT("Return") : InSource ? TEXT("Take") : TEXT("Store");
        else if (V.Mode==EMode::Vehicle) V.PrimaryAction=InPack ? TEXT("Load") : InSource ? TEXT("Remove") : TEXT("Store");
        else if (InPack && IsBankContainer(Selected->Kind)) V.PrimaryAction=TEXT("Open##open");
        else if (Equipped) V.PrimaryAction=TEXT("Store");
        else if (V.bSelectedEquippable) V.PrimaryAction=TEXT("Equip");
        else if (IsUtility(Selected->Kind) || PryorsTrade::FieldSupply(Selected->Kind)) V.PrimaryAction=TEXT("Use##item");
        else if (Selected->Kind>=PryorsTrade::FirstStock && Selected->Kind<PryorsTrade::Count) V.PrimaryAction=TEXT("Use##item");
        if ((V.Mode==EMode::Player || V.Mode==EMode::ArenaSafe) && Selected->Kind!=Case && !IsBankContainer(Selected->Kind) &&
            (V.bSelectedBound || ((!IsWeapon(Selected->Kind) || Equipped) && FreeShortcut(FieldShortcuts,Selected->Kind)!=INDEX_NONE)))
            V.SecondaryAction=V.bSelectedBound ? TEXT("Remove shortcut") : TEXT("Create shortcut");
        if (FieldCard==Selected->Id)
        {
            V.Card=FieldCard;
            V.CardActions[FView::CardMain]=V.PrimaryAction;
            V.CardActions[FView::CardShortcut]=V.SecondaryAction;
            if (Selected->Count>1) V.CardActions[FView::CardSplit]=TEXT("Split");
            if (Selected!=InSource) V.CardActions[FView::CardDelete]=TEXT("Delete##item");
        }
    }
    if (FieldSplit.Id)
    {
        V.Split=FieldSplit.Id;
        V.SplitCount=FieldSplit.Count;
        V.SplitTotal=FieldSplit.Total;
    }
    float Width=0,Height=0;
    if (FieldMouse(V.Cursor,Width,Height) && bFieldPointerDown && FieldPressed &&
        FVector2D::Distance(V.Cursor,FieldPressPoint)>5)
    {
        V.Dragged=FieldPressed;
        V.GrabOffset=FieldGrabOffset;
    }
    if (bFenceOpen)
    {
        V.Mode=EMode::Fence;
        const int32 Point=Runner ? FencePoint(*Runner) : INDEX_NONE;
        const auto* Post=Runner ? PryorsPortoSales::Post(*Runner) : nullptr;
        V.FenceTableCash=Post ? Post->Payment : 0;
        V.FenceSpecialty=Point==0 ? TEXT("Electronics & Medical +50%") : TEXT("");
        V.SourceName=TEXT("Your offer");
        V.External.Reset();
        V.ExternalMask=MAX_uint32;
        const auto StockItems=FenceStock();
        V.PackItem={};
        V.PackName.Reset();
        for (const auto& Item : StockItems)
            if (Item.Id<0) { V.PackItem=Card(Item); V.PackName=V.PackItem.Name; }
        TArray<FPryorsFieldItem> Layout;
        // A split stack keeps its footprint on both sides until the server settles the sale.
        for (int32 I=V.Pack.Num()-1;I>=0;--I)
        {
            FItem& Kept=V.Pack[I];
            const auto* Item=Find(FieldPack,Kept.Id);
            Kept.Price=Item ? FencePrice(*Item,Point) : 0;
            Kept.bBonus=Point==0 && Item && Kept.Price>FencePrice(*Item,INDEX_NONE);
            if (Kept.Price<=0) continue;
            const int32 Index=FenceSelection.IndexOfByKey(Kept.Id);
            if (Index==INDEX_NONE || (FenceCounts.IsValidIndex(Index) && FenceCounts[Index]>Kept.Count))
            {
                V.bFenceCanAdd=true;
                if (Item && IsValuable(Item->Kind)) V.bFenceHasValuables=true;
                continue;
            }
            FItem Offered=Kept;
            if (FenceCounts.IsValidIndex(Index)) Offered.Count=FenceCounts[Index];
            Offered.Price=FencePrice(*Item,Point,Offered.Count);
            V.FenceQuote+=Offered.Price;
            if (Point==0) V.FenceBonus+=Offered.Price-FencePrice(*Item,INDEX_NONE,Offered.Count);
            Layout.Add(*Item);
            V.External.Add(Offered);
            Kept.Count-=Offered.Count;
            if (Kept.Count==0) V.Pack.RemoveAt(I);
            else
            {
                Kept.Price=FencePrice(*Item,Point,Kept.Count);
                V.bFenceCanAdd=true;
                if (Item && IsValuable(Item->Kind)) V.bFenceHasValuables=true;
            }
        }
        // Each physical stack gets one quote. A shortcut may also point at a pouch or equipment slot.
        for (auto& Item : V.Hotbar)
            if (const auto* Lot=Find(StockItems,Item.Id)) Item.Price=FencePrice(*Lot,Point);
        for (const auto& Item : StockItems)
        {
            if (Item.Cell!=HotbarCell && Find(FieldPack,Item.Id)) continue;
            const int32 Price=FencePrice(Item,Point);
            if (!Price) continue;
            const int32 Index=FenceSelection.Find(Item.Id);
            const int32 Count=Index==INDEX_NONE ? 0 : FenceCounts.IsValidIndex(Index) ? FenceCounts[Index] : Item.Count;
            const int32 Offered=Count>0 && Count<=Item.Count ? Count : 0;
            if (Offered<Item.Count) V.bFenceCanAdd=true;
            bool Placed=false;
            if (Offered)
            {
                auto Lot=Item;
                Lot.Count=Offered;
                const int32 Value=FencePrice(Lot,Point);
                V.FenceQuote+=Value;
                if (Point==0) V.FenceBonus+=Value-FencePrice(Lot);
                // Placement needs a positive grid ID even for the worn backpack.
                if (Lot.Id<0) Lot.Id=MAX_int32-1;
                Placed=Insert(Layout,Lot,INDEX_NONE,V.PackCells);
                if (Placed)
                {
                    auto CardItem=Card(Item,GetWorld());
                    CardItem.Cell=Layout.Last().Cell;
                    CardItem.Count=Offered;
                    CardItem.Price=Value;
                    V.External.Add(MoveTemp(CardItem));
                }
            }
            const auto Adjust=[&](FItem& Slot)
            {
                if (Slot.Id!=Item.Id) return;
                // A full offer grid must never hide extra gear or silently leave it out.
                if (Placed) Slot.Count-=Offered;
                else Slot.OfferedInPlace=Offered;
                Slot.Price=FencePrice(Item,Point,Slot.Count);
            };
            for (auto* Slots : {&V.Equipment,&V.Hotbar,&V.Pouch})
            {
                for (auto& Slot : *Slots) Adjust(Slot);
                Slots->RemoveAll([](const FItem& Slot){ return Slot.Count==0; });
            }
            Adjust(V.PackItem);
            if (!V.PackItem.Count) V.PackItem={};
        }
        if (V.Dragged)
        {
            V.bFromOffer=Hit(V,Width,Height,FieldPressPoint).Zone==EZone::External;
            const auto Destination=Hit(V,Width,Height,V.Cursor).Zone;
            const auto* Lot=Find(StockItems,V.Dragged);
            V.bCanDrop=V.bFromOffer ? Destination==EZone::Pack || Destination==EZone::Equipment ||
                Destination==EZone::Hotbar || Destination==EZone::Pouch :
                Destination==EZone::External && Lot && FencePrice(*Lot,Point)>0;
            if (V.bFromOffer) V.PackDrop=MAX_uint64;
            else if (Lot && FencePrice(*Lot,Point)>0) V.ExternalDrop=MAX_uint64;
        }
        if (const auto* Lot=FieldCard ? Find(StockItems,FieldCard) : nullptr)
        {
            const bool bPriced=FencePrice(*Lot,Point)>0;
            V.Card=FieldCard;
            V.bFromOffer=bFieldCardOffer;
            V.CardActions[FView::CardMain]=!bPriced ? TEXT("") : bFieldCardOffer ? TEXT("Return") : TEXT("Sell");
            V.CardActions[FView::CardSplit]=bPriced && Lot->Count>1 ? TEXT("Split") : TEXT("");
            V.CardActions[FView::CardDelete]=Lot->Id>0 ? TEXT("Delete##item") : TEXT("");
        }
    }
    if (V.Dragged && !V.bFromOffer)
    {
        if (V.Mode==EMode::Loot && FieldContainerCells==2)
            if (const auto* Held=Find(FieldPack,FieldPressed))
                V.ExternalMask=ContainerGrid.Slots(Describe(Held->Kind).Height);
        const FHit Target=Hit(V,Width,Height,V.Cursor);
        const auto* Item=Find(FieldPack,FieldPressed);
        const auto* From=Item ? &FieldPack : nullptr;
        if (!Item && (Item=Find(FieldEquipment,FieldPressed))) From=&FieldEquipment;
        if (!Item && (Item=Find(FieldPouch,FieldPressed))) From=&FieldPouch;
        if (!Item && (Item=Find(FieldExternal,FieldPressed))) From=&FieldExternal;
        if (Item)
        {
            const auto Def=Describe(Item->Kind);
            const bool bSeat=V.Mode==EMode::Vehicle && FieldTitle==TEXT("Underseat storage");
            const bool bSource=V.Mode==EMode::Loot || V.Mode==EMode::Vehicle;
            const bool bOwn=V.Mode==EMode::Player || V.Mode==EMode::Fence;
            const bool bSmall=!V.CargoSlots && V.Mode==EMode::Loot && FieldContainerCells<Columns*Rows;
            const int32 Ignored=Item->Id;
            // Whatever goes into a container stops being personal, so it joins the stacks there.
            FPryorsFieldItem Outgoing=*Item;
            Outgoing.bPersonal=false;
            const auto Closed=[&](int32 Cell)
            {
                // Never over an item still closed.
                const int32 X=Cell%Columns,Y=Cell/Columns;
                return FieldClosed.ContainsByPredicate([&](const FPryorsClosedItem& Entry)
                {
                    const int32 EX=Entry.Cell%Columns,EY=Entry.Cell/Columns;
                    return X<EX+Entry.Width && EX<X+Def.Width && Y<EY+Entry.Height && EY<Y+Def.Height;
                });
            };
            const auto Fits=[&](EZone To,int32 Cell)
            {
                if (Cell<0) return false;
                if (To==EZone::Pack) return CanPlace(FieldPack,*Item,Cell,Ignored,V.PackCells) || FindStack(FieldPack,*Item,Cell)!=INDEX_NONE;
                if (V.bCargoTab)
                    return Item->Kind==SpecialCargo && CargoPosition(FieldExternal,V.CargoSlots,V.StorageCell(Cell),Ignored)!=INDEX_NONE;
                if ((V.CargoSlots || bSeat) && Item->Kind==SpecialCargo) return false;
                if (bSeat && !FitsUnderSeat(Item->Kind,Cell)) return false;
                if (bSmall ? !BayHeists::PlanDeposit(FieldContainerCells,FieldExternal,*Item,Cell,
                        From==&FieldExternal,Describe,StackLimit,FindStack).Allowed :
                    !CanPlace(FieldExternal,*Item,Cell,Ignored,V.ExternalCells) && FindStack(FieldExternal,Outgoing,Cell)==INDEX_NONE) return false;
                return !Closed(Cell);
            };
            const auto Mounts=[&](int32 Cell)
            {
                return (bOwn || (bSource && IsWeapon(Item->Kind) && From==&FieldExternal)) &&
                    (Cell==2 ? IsVest(Item->Kind) :
                    Cell==PouchMount ? IsPouch(Item->Kind) && FitsPouchLimits(FieldPouch,PouchSpaces(Item->Kind)) :
                    IsWeapon(Item->Kind) && Cell==(IsPistol(Item->Kind) ? 1 : 0));
            };
            const auto Pouches=[&](int32 Cell){ return CanPouch(FieldPouch,V.PouchSpaces,*Item,Cell); };
            const auto Carried=FieldCarried();
            const auto Binds=[&](int32 Cell)
            {
                return From==&FieldExternal ? CanTakeToShortcut(FieldShortcuts,FieldPack,*Item,Cell,V.PackCells) :
                    CanBindShortcut(FieldShortcuts,Carried,FieldEquipment,*Item,Cell);
            };
            const auto Swaps=[&](int32 Cell)
            {
                const auto* To=Target.Zone==EZone::Pack ? &FieldPack : Target.Zone==EZone::Pouch ? &FieldPouch :
                    Target.Zone==EZone::External && bSource ? &FieldExternal : nullptr;
                if (!To || Cell<0) return false;
                if ((V.CargoSlots || bSeat) && (From==&FieldExternal || To==&FieldExternal) &&
                    (Item->Kind==SpecialCargo || (To==&FieldExternal && (V.bCargoTab || Cell>=V.ExternalCells)))) return false;
                const auto* Other=Find(*To,To==&FieldPouch ? PouchOccupant(FieldPouch,*Item,Cell) : Occupant(*To,*Item,Cell));
                // What is already on offer keeps its place.
                if (!Other || FenceSelection.Contains(Other->Id)) return false;
                if (From==&FieldEquipment)
                    return bOwn && To==&FieldPack && SameMount(Item->Kind,Other->Kind) &&
                        CanPlace(FieldPack,*Item,Other->Cell,Other->Id,V.PackCells) &&
                        (!IsPouch(Other->Kind) || FitsPouchLimits(FieldPouch,PouchSpaces(Other->Kind)));
                if (To==&FieldExternal && Closed(Cell)) return false;
                const auto CellsOf=[&](const TArray<FPryorsFieldItem>* Grid)
                    { return Grid==&FieldPack ? V.PackCells : Grid!=&FieldExternal ? Capacity : bSeat ? SeatCells : int32(FieldContainerCells); };
                if (To==&FieldPouch) return From!=To && CanSwapPouch(*From,CellsOf(From),*Item,Cell,FieldPouch,V.PouchSpaces,*Other,Item->Cell);
                if (From==&FieldPouch) return CanSwapPouch(*To,CellsOf(To),*Other,Item->Cell,FieldPouch,V.PouchSpaces,*Item,Cell);
                return CanSwap(*From,CellsOf(From),*To,CellsOf(To),*Item,Cell);
            };

            const int32 Cell=V.bCargoTab && Target.Zone==EZone::External ? Target.Cell : TargetCell(Target,FieldGrabOffset);
            if (Target.Zone==EZone::Pack || (Target.Zone==EZone::External && !bFenceOpen)) V.bCanDrop=Fits(Target.Zone,Cell);
            else if (Target.Zone==EZone::Equipment) V.bCanDrop=Mounts(Target.Cell);
            else if (Target.Zone==EZone::Pouch) V.bCanDrop=Pouches(Target.Cell);
            else if (Target.Zone==EZone::Hotbar) V.bCanDrop=Binds(Target.Cell);
            if (!V.bCanDrop) V.bCanDrop=V.bSwap=Swaps(Cell);

            // Every free place and open stack that takes it. A trade shows only under the pointer.
            const auto Places=[&](EZone To,const TArray<FPryorsFieldItem>& Grid,uint64 Mask,int32 Cells)
            {
                uint64 Found=0;
                for (int32 At=0;At<Cells;++At)
                {
                    const uint64 Room=CellBits(At,Def.Width,Def.Height);
                    if (!Room || (Room & ~Mask) || !Fits(To,At)) continue;
                    // An open stack counts once, from its own corner.
                    if (CanPlace(Grid,*Item,At,Ignored,Cells) || Grid.ContainsByPredicate([&](const FPryorsFieldItem& P)
                        { return P.Cell==At && P.Kind==Item->Kind && P.Id!=Item->Id; })) Found|=Room;
                }
                return Found;
            };
            V.PackDrop=Places(EZone::Pack,FieldPack,MAX_uint64,V.PackCells);
            if (V.Mode==EMode::ArenaSafe)
            {
                if (Target.Zone==EZone::External) V.bCanDrop=From==&FieldPack && Item->Kind==Cash && !Item->bPersonal;
                return V;
            }
            if (V.bCargoTab)
            {
                for (int32 At=0;At<V.CargoSlots;++At)
                    if (Fits(EZone::External,At)) V.ExternalDrop|=uint64(1)<<At;
            }
            else if (bSource && V.ExternalCells>Capacity)
            {
                V.BagDrop.Init(false,V.ExternalCells);
                for (int32 At=0;At<V.ExternalCells;++At)
                {
                    if (!Fits(EZone::External,At)) continue;
                    if (!CanPlace(FieldExternal,*Item,At,Ignored,V.ExternalCells) &&
                        !FieldExternal.ContainsByPredicate([&](const FPryorsFieldItem& P)
                            { return P.Cell==At && P.Kind==Item->Kind && P.Id!=Item->Id; })) continue;
                    for (int32 Y=0;Y<Def.Height;++Y)
                        for (int32 X=0;X<Def.Width;++X) V.BagDrop[At+Y*Columns+X]=true;
                }
            }
            else if (bSource) V.ExternalDrop=Places(EZone::External,FieldExternal,V.ExternalMask,V.ExternalCells);
            for (int32 At=0;At<=PouchMount;++At) if (Mounts(At)) V.MountDrop|=1u<<At;
            for (int32 At=0;At<V.PouchSpaces;++At) if (Pouches(At)) V.PouchDrop|=1u<<At;
            for (int32 At=0;At<V.SlotCount;++At) if (Binds(At)) V.KeyDrop|=1u<<At;
        }
    }
    return V;
}

void APryorsPlayerController::ClientFieldAccess_Implementation(int32 Request,uint8 ModeValue)
{
    if (Request==FieldRequest) bHoldingFurniture=false;
    if (Request!=FieldRequest) return;
    if (!ModeValue) FieldSource.Reset();
    SetFieldMode(ModeValue);
    // On a slow connection the window was already open: what arrives with the answer was already there.
    FieldOpenedAt=GetWorld()->GetRealTimeSeconds();
}

void APryorsPlayerController::SetFieldMode(uint8 ModeValue)
{
    if (FieldLocalMode==ModeValue) return;
    const bool bWasOpen=FieldOpen();
    bFenceOpen=false;
    FenceSelection.Reset();
    FenceCounts.Reset();
    FieldLocalMode=ModeValue;
    bFieldCargoTab=false;
    FieldPendingDelete=FieldPressed=FieldSelected=FieldCard=0;
    FieldSplit={};
    FieldPlaced={};
    FieldAsked=0;
    bFieldPointerDown=false;
    EndFieldSweep();
    FieldQueue.Reset();
    FieldArrivals.Reset();
    FieldPulses.Reset();
    FieldKnown.Reset();
    EndFieldCues();
    bFieldTakeAll=false;
    FieldOpenedAt=GetWorld()->GetRealTimeSeconds();
    bShowMouseCursor=FieldOpen();
    if (IsLocalController() && FieldOpen()!=bWasOpen) InventoryCue(this,bWasOpen ? EHandCue::Close : EHandCue::Open);
    if (FieldOpen())
    {
        if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) Runner->SuspendFieldPointer();
        SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)
            .SetLockMouseToViewportBehavior(EMouseLockMode::LockInFullscreen));
    }
    else SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
}

void APryorsPlayerController::RequestField(uint8 ModeValue,AActor* Target)
{
    const auto* Box=Cast<APryorsFieldCache>(Target);
    FieldSource=ModeValue==Mode(EMode::Loot) ? Target : nullptr;
    bHoldingFurniture=Box && (!Box->HoldsLoot() || (!Box->FurnitureState && Box->OpenSeconds()>0));
    // The window opens at the press. Whoever may not rob waits for the server, which refuses or resolves the alarm.
    const auto* Runner=Cast<APryorsCharacter>(GetPawn());
    const bool bAsk=Box && Box->FurnitureIndex!=INDEX_NONE && (!Runner || !PryorsRoles::CanRob(*Runner));
    if (!bHoldingFurniture && !bAsk) SetFieldMode(ModeValue);
    ServerFieldAccess(++FieldRequest,ModeValue,Target);
}

void APryorsPlayerController::CloseFieldInventory()
{
    if (FieldOpen()) RequestField(0);
}

void APryorsPlayerController::FieldButton(int32 Action)
{
    const auto* Item=Find(FieldPack,FieldSelected);
    const bool InPack=Item!=nullptr;
    if (!Item) Item=Find(FieldEquipment,FieldSelected);
    if (!Item) Item=Find(FieldPouch,FieldSelected);
    if (!Item && FieldLocalMode!=Mode(EMode::Player)) Item=Find(FieldExternal,FieldSelected);
    if (!Item) return;
    if (Action==1)
    {
        const bool Bound=FieldShortcuts.Contains(FieldSelected);
        const int32 Slot=Bound ? INDEX_NONE : FreeShortcut(FieldShortcuts,Item->Kind);
        if (Bound || Slot!=INDEX_NONE) ServerFieldMove(FieldRequest,FieldSelected,Zone(EZone::Hotbar),Slot);
        else PulseFieldItem(FieldSelected,false);
        return;
    }
    if (FieldLocalMode==Mode(EMode::ArenaSafe) ? Item->Kind==Cash : FieldLocalMode!=Mode(EMode::Player))
    {
        TransferCue(this);
        ServerFieldMove(FieldRequest,FieldSelected,Zone(InPack ? EZone::External : EZone::Pack),INDEX_NONE);
    }
    // A consumable of the pouch is used from there, like one of the backpack.
    else if (!InPack && !Find(FieldPouch,FieldSelected))
    {
        InventoryCue(this,IsVest(Item->Kind) ? EHandCue::VestOff : DropCue(Item->Kind));
        ServerFieldMove(FieldRequest,FieldSelected,Zone(EZone::Pack),INDEX_NONE);
    }
    else if (IsWeapon(Item->Kind) || IsVest(Item->Kind) || IsPouch(Item->Kind))
    {
        InventoryCue(this,WearCue(Item->Kind));
        ServerFieldMove(FieldRequest,FieldSelected,Zone(EZone::Equipment),INDEX_NONE);
    }
    else
    {
        const bool Throw=IsUtility(Item->Kind);
        SelectFieldItem(FieldSelected);
        if (Throw) CloseFieldInventory();
    }
}

bool APryorsPlayerController::LootsFurniture() const
{
    const auto* Box=Cast<APryorsFieldCache>(FieldSource.Get());
    return FieldLocalMode==Mode(EMode::Loot) && Box && Box->FurnitureIndex!=INDEX_NONE;
}

void APryorsPlayerController::CloseFieldCard()
{
    // The object loses its selection too, or the next click on an empty cell would move it there.
    if (FieldCard) FieldCard=FieldSelected=0;
}

void APryorsPlayerController::DiscardFieldItem(int32 Id)
{
    const auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Runner || (!Find(FieldPack,Id) && !Find(FieldEquipment,Id) && !Find(FieldPouch,Id)))
    {
        PulseFieldItem(Id,false);
        return;
    }
    // It goes whole, also what was on offer.
    if (bFenceOpen) OfferFieldItem(Id,0);
    if (Runner->bConfirmDelete)
    {
        FieldSelected=FieldPendingDelete=Id;
        PryorsSfx::Menu(this,PryorsSfx::EMenu::DeleteWarning);
        return;
    }
    InventoryCue(this,EHandCue::Discard);
    ServerFieldDelete(FieldRequest,Id);
    FieldSelected=0;
}

void APryorsPlayerController::BeginFieldSplit(int32 Id)
{
    EZone To=EZone::Pack;
    const auto* Item=Find(FieldPack,Id);
    if (!Item && (Item=Find(FieldPouch,Id))) To=EZone::Pouch;
    // Loot of a house keeps its identity inside, so its part goes to the backpack.
    if (!Item && (Item=Find(FieldExternal,Id)) && !LootsFurniture()) To=EZone::External;
    if (!Item || Item->Count<2) return;
    FieldSplit={Id,Item->Count/2,Item->Count,Zone(To),false};
    FieldSelected=FieldCard=0;
    PryorsSfx::Menu(this,PryorsSfx::EMenu::Latch);
}

void APryorsPlayerController::SlideFieldSplit()
{
    FVector2D Position;
    float Width=0,Height=0;
    if (!FieldSplit.Id || !FieldMouse(Position,Width,Height)) return;
    const auto Bar=SplitBar(Width,Height);
    const double Share=FMath::Clamp((Position.X-Bar.X)/FMath::Max(1.f,Bar.W),0.,1.);
    FieldSplit.Count=1+FMath::RoundToInt32(Share*(FieldSplit.Total-2));
}

bool APryorsPlayerController::FieldSplitInput(const FInputKeyEventArgs& Args)
{
    const FKey& Key=Args.Key;
    const bool Press=Args.Event==IE_Pressed || Args.Event==IE_DoubleClick;
    const bool Step=Press || Args.Event==IE_Repeat;
    if (Key==EKeys::LeftMouseButton && Args.Event==IE_Released) { FieldSplit.bSliding=false; return true; }
    // Large stacks, such as notes, go in steps of one hundredth.
    const int32 Units=FMath::Max(1,FieldSplit.Total/100);
    int32 Change=0;
    if (Step && (Key==EKeys::MouseScrollUp || Key==EKeys::Right)) Change=Units;
    if (Step && (Key==EKeys::MouseScrollDown || Key==EKeys::Left)) Change=-Units;
    if (Change)
    {
        FieldSplit.Count=FMath::Clamp(FieldSplit.Count+Change,1,FieldSplit.Total-1);
        return true;
    }
    bool bConfirm=Args.Event==IE_Pressed && (Key==EKeys::E || Key==EKeys::Enter);
    bool bCancel=Press && (Key==EKeys::Escape || Key==EKeys::RightMouseButton);
    FVector2D Position;
    float Width=0,Height=0;
    if (Press && Key==EKeys::LeftMouseButton && FieldMouse(Position,Width,Height))
    {
        const auto Modal=SplitDialog(Width,Height);
        if (SplitBar(Width,Height).Contains(Position))
        {
            FieldSplit.bSliding=true;
            SlideFieldSplit();
        }
        else if (Modal.Button(true).Contains(Position)) bConfirm=true;
        else if (Modal.Button(false).Contains(Position)) bCancel=true;
    }
    if (!bConfirm && !bCancel) return true;
    const auto Asked=FieldSplit;
    FieldSplit={};
    if (bConfirm && bFenceOpen)
    {
        // At the seller the part goes on offer and the rest stays.
        OfferFieldItem(Asked.Id,Asked.Count);
        return true;
    }
    if (bCancel)
    {
        PryorsSfx::Menu(this,PryorsSfx::EMenu::Back);
        return true;
    }
    InventoryCue(this,EHandCue::Split);
    if (const auto* Item=Asked.Zone==Zone(EZone::External) ? Find(FieldExternal,Asked.Id) : nullptr)
        FieldPlaced={Item->Kind,Asked.Count,GetWorld()->GetRealTimeSeconds()};
    ServerFieldSplit(FieldRequest,Asked.Id,Asked.Zone,INDEX_NONE,Asked.Count);
    return true;
}

void APryorsPlayerController::FieldSplitTick()
{
    // The grab is heard once, when the object starts to follow the pointer.
    FVector2D Pointer;
    float ViewWidth=0,ViewHeight=0;
    if (!FieldOpen() || !bFieldPointerDown || !FieldPressed) FieldGrabbed=0;
    else if (FieldGrabbed!=FieldPressed && FieldMouse(Pointer,ViewWidth,ViewHeight) && FVector2D::Distance(Pointer,FieldPressPoint)>5)
    {
        FieldGrabbed=FieldPressed;
        InventoryCue(this,EHandCue::Grab);
    }
    if (FieldSplit.Id)
    {
        const auto* Item=Find(FieldPack,FieldSplit.Id);
        if (!Item) Item=Find(FieldPouch,FieldSplit.Id);
        if (!Item) Item=Find(FieldExternal,FieldSplit.Id);
        // The stack can change under the dialog, taken by another player or used.
        if (!FieldOpen() || !Item || Item->Count<2) FieldSplit={};
        else
        {
            FieldSplit.Total=Item->Count;
            FieldSplit.Count=FMath::Clamp(FieldSplit.Count,1,FieldSplit.Total-1);
            if (FieldSplit.bSliding) SlideFieldSplit();
        }
    }
}

int32 APryorsPlayerController::FenceOffered(int32 Id) const
{
    const int32 Index=FenceSelection.IndexOfByKey(Id);
    if (Index==INDEX_NONE) return 0;
    if (FenceCounts.IsValidIndex(Index)) return FenceCounts[Index];
    const auto StockItems=FenceStock();
    const auto* Lot=Find(StockItems,Id);
    return Lot ? Lot->Count : 0;
}

void APryorsPlayerController::OfferFieldItem(int32 Id,int32 Units)
{
    const auto StockItems=FenceStock();
    const auto* Item=Find(StockItems,Id);
    const auto* Body=Cast<APryorsCharacter>(GetPawn());
    if (!Item || !Body || FencePrice(*Item,FencePoint(*Body))<=0) return;
    // A whole-stack request may omit the parallel quantities.
    if (FenceCounts.IsEmpty())
        for (int32 SelectedId : FenceSelection)
        {
            const auto* Lot=Find(StockItems,SelectedId);
            FenceCounts.Add(Lot ? Lot->Count : 0);
        }
    const int32 Index=FenceSelection.IndexOfByKey(Id);
    const int32 Old=Index==INDEX_NONE ? 0 : FenceCounts[Index];
    Units=FMath::Clamp(Units,0,Item->Count);
    if (Old==Units) return;
    if (Units==0)
    {
        FenceSelection.RemoveAt(Index);
        FenceCounts.RemoveAt(Index);
    }
    else if (Index==INDEX_NONE)
    {
        FenceSelection.Add(Id);
        FenceCounts.Add(Units);
    }
    else FenceCounts[Index]=Units;
    TransferCue(this);
}

// One click on an object: the quick move, equipping, or only selecting what has nowhere to go.
void APryorsPlayerController::ClickFieldItem(uint8 FromZone,int32 Id,int32 Cell)
{
    const EZone From=static_cast<EZone>(FromZone);
    if (FieldLocalMode==Mode(EMode::Loot) && From==EZone::External)
    {
        // Another player may have emptied or replaced the stack in the meantime.
        const auto* Loot=Find(FieldExternal,Id);
        if (!Loot) return;
        FieldSelected=0;
        // Auto-placement can merge only part of a stack when there is no free footprint.
        auto Pack=FieldPack;
        if (!AddUnits(Pack,Loot->Kind,Loot->Count,Loot->bPersonal,[Id](){ return Id; },FieldPackCells()))
        {
            PulseFieldItem(Id,false);
            return;
        }
        TransferCue(this);
        ServerFieldMove(FieldRequest,Id,Zone(EZone::Pack),INDEX_NONE);
        return;
    }
    if (From==EZone::Hotbar && FieldSelected)
    {
        ServerFieldMove(FieldRequest,FieldSelected,Zone(EZone::Hotbar),Cell);
        return;
    }
    if (FieldLocalMode==Mode(EMode::Player) && (From==EZone::Pouch || (From==EZone::Pack && FieldPouchSpaces()>0)))
    {
        const auto* InPack=Find(FieldPack,Id);
        if (From==EZone::Pouch || (InPack && FitsPouch(InPack->Kind)))
        {
            FieldSelected=0;
            TransferCue(this);
            ServerFieldMove(FieldRequest,Id,Zone(InPack ? EZone::Pouch : EZone::Pack),INDEX_NONE);
            return;
        }
    }
    FieldSelected=Id;
    const auto* Packed=FindCarried(Id);
    const bool Moves=FieldLocalMode!=Mode(EMode::Player) || !Packed || IsWeapon(Packed->Kind) || IsVest(Packed->Kind) ||
        IsPouch(Packed->Kind);
    if (Moves && From!=EZone::Hotbar)
    {
        FieldButton(0);
        FieldSelected=0;
    }
}

void APryorsPlayerController::SelectFieldItem(int32 Id)
{
    const auto* Item=FindCarried(Id);
    if (Item && Item->Kind==PryorsTrade::RepairKit && Applying) return;
    // Every supply is used at once, without a second click. The selected weapon stays selected and comes back after the use.
    if (Item && Item->Kind>=PryorsTrade::RepairKit && (Item->Kind<PryorsTrade::Count || PryorsTrade::FieldSupply(Item->Kind)) && FieldOpen()) CloseFieldInventory();
    const auto* UserPawn=Cast<APryorsCharacter>(GetPawn());
    ServerFieldUse(Id,UserPawn && UserPawn->ReloadUntil>UserPawn->Clock() ? UserPawn->ReloadUntil : 0.);
}

void APryorsPlayerController::PlayerTick(float DeltaTime)
{
#if PLATFORM_WINDOWS
    // Mouse capture can lose either edge of a movement hold. Never replay a jump.
    if (IsLocalController() && FieldOpenedAt>0 && (FieldOpen() || GetWorld()->GetRealTimeSeconds()-FieldOpenedAt<.25) &&
        !FApp::IsUnattended() && FApp::HasFocus())
    {
        auto* Client=GetWorld()->GetGameViewport();
        using A=EPryorsAction;
        if (Client && Client->Viewport)
        for (A Action : {A::Forward,A::Backward,A::Left,A::Right,A::Run,A::Jump})
        for (bool Alt : {false,true})
        {
            const FKey Key=PryorsKeys::Get(Action,Alt);
            if (!Key.IsValid() || Key.IsMouseButton() || Key.IsGamepadKey()) continue;
            const bool Held=IsInputKeyDown(Key);
            if (!Held && (Action==A::Jump || !FieldOpen() || SettingsOpen() || MapOpen() ||
                Trading() || bFenceOpen || FieldSplit.Id || !Client->Viewport->HasFocus())) continue;
            const uint32 *Code=nullptr,*CharCode=nullptr;
            FInputKeyManager::Get().GetCodesFromKey(Key,Code,CharCode);
            if (!Code || !*Code || *Code>=256) continue;
            const bool Down=(::GetAsyncKeyState(*Code)&0x8000)!=0;
            if (Held!=Down)
                Super::InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        }
    }
#endif
    Super::PlayerTick(DeltaTime);
    if (IsLocalController() && PryorsArena::Active(GetWorld()))
    {
        if (auto* Room=GetWorld()->GetGameState<APryorsGameState>(); Room && !Room->ArenaWinner.IsEmpty())
        {
            RemoveChat();
            if (FieldOpen()) CloseFieldInventory();
            if (HasAuthority() && !bShowMouseCursor)
            {
                bShowMouseCursor=true;
                SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false));
            }
            return;
        }
    }
    if (IsLocalController())
    {
        // Let Enhanced Input process movement and jump normally. Check after dispatch
        // so Use and Jump in either order cannot reopen the source on the same frame.
        if (FieldLocalMode==Mode(EMode::ArenaSafe))
        {
            const auto* Body=Cast<APryorsCharacter>(GetPawn());
            if (!Body || PryorsArena::Near(*Body)!=PryorsArena::Deposit || PryorsKeys::Pressed(this,EPryorsAction::Jump))
                CloseFieldInventory();
        }
        if (FieldLocalMode==Mode(EMode::Loot))
        {
            const auto* Runner=Cast<APryorsCharacter>(GetPawn());
            const auto* Box=Cast<APryorsFieldCache>(FieldSource.Get());
            if (!Runner || !Box || !Box->CanReach(*Runner) || PryorsKeys::Pressed(this,EPryorsAction::Jump))
                CloseFieldInventory();
        }
        if (auto* State=GetWorld() ? GetWorld()->GetGameState<APryorsGameState>() : nullptr;
            State && State->Block && State->Block->Shop.bLab)
            State->Block->Shop.TickCarDraw(*this,DeltaTime);
    }
    if (bFenceOpen)
    {
        const auto* Body=Cast<APryorsCharacter>(GetPawn());
        if (!Body || FencePoint(*Body)==INDEX_NONE) CloseFieldInventory();
        // Deleted, joined or used since it was offered: the offer keeps only what is still carried.
        const auto StockItems=FenceSelection.Num() ? FenceStock() : TArray<FPryorsFieldItem>();
        for (int32 N=FenceSelection.Num()-1;N>=0;--N)
        {
            const auto* Lot=Find(StockItems,FenceSelection[N]);
            if (Lot)
            {
                if (FenceCounts.IsValidIndex(N)) FenceCounts[N]=FMath::Min(FenceCounts[N],Lot->Count);
                continue;
            }
            FenceSelection.RemoveAt(N);
            if (FenceCounts.IsValidIndex(N)) FenceCounts.RemoveAt(N);
        }
    }
    FieldRevealTick();
    FieldSplitTick();
    FieldSweepTick();
    FieldQueueTick();
}

UAudioComponent* APryorsPlayerController::FieldCue(const TCHAR* Name,float Pitch)
{
    if (!PryorsSfx::CanPlay(GetWorld())) return nullptr;
    // The coins of a sale also land in the world, so that one has two versions.
    auto* Cue=FCString::Stricmp(Name,TEXT("Loot_Land"))==0 ? PryorsSfx::LoadOwn(Name) : PryorsSfx::Load(Name);
    auto* Voice=Cue ? UGameplayStatics::SpawnSound2D(this,Cue,.14f,Pitch) : nullptr;
    FieldVoices.RemoveAll([](const TWeakObjectPtr<UAudioComponent>& Entry){return !Entry.IsValid() || !Entry->IsPlaying();});
    if (Voice) FieldVoices.Add(Voice);
    return Voice;
}

void APryorsPlayerController::EndFieldCues()
{
    // Closing the window silences the loot, so a long jackpot never follows the player out.
    for (const auto& Voice:FieldVoices) if (Voice.IsValid()) Voice->FadeOut(.05f,0.f);
    FieldVoices.Reset();
    FieldSpins.Reset();
    FieldLandAt=0;
    FieldReel.Reset();
    FieldStage=FieldPlace=0;
}

void APryorsPlayerController::FieldRevealTick()
{
    const auto* Box=Cast<APryorsFieldCache>(FieldSource.Get());
    if (!Box || FieldLocalMode!=Mode(EMode::Loot)) return;
    namespace Rules=PryorsLootReveal;
    const double Now=GetWorld()->GetRealTimeSeconds(), Pace=FMath::Max(.01f,FieldPace);
    // What had already appeared when the window opened is simply there.
    const bool bFresh=Now-FieldOpenedAt<.25;
    bool bLocking=false;
    for (const auto& Item:FieldExternal)
    {
        const bool bNew=!FieldKnown.Contains(Item.Id);
        const int32 Rarity=IsWeapon(Item.Kind) ? ClampRarity(Item.Kind-WeaponBase,Item.Rarity) : Describe(Item.Kind).Rarity;
        const bool bPlaced=bNew && FieldPlaced.At>=0 && Now-FieldPlaced.At<2 && Item.Kind==FieldPlaced.Kind &&
            Item.Count==FieldPlaced.Count && !FieldSpins.Contains(Item.Id);
        if (bPlaced) FieldPlaced={};
        if (bNew && !bFresh && !bPlaced)
        {
            FieldArrivals.Add(Item.Id,Now);
            // The sound of the reel stops with it.
            if (FieldReel.IsValid()) FieldReel->FadeOut(.015f,0.f);
            FieldReel.Reset();
            if (FieldStage!=Box->StagesOpen()) { FieldStage=Box->StagesOpen(); FieldPlace=0; }
            const int32 Rise=Rarity<2 ? PryorsLootReveal::Semitones(FieldStage-1,FieldPlace) : 0;
            ++FieldPlace;
            FieldCue(*FString::Printf(TEXT("Loot_Rarity%d"),FMath::Clamp(Rarity,0,5)),FMath::Pow(2.f,Rise/12.f));
        }
        else if (bNew && bFieldTakeAll && !FieldSwept.Contains(Item.Id))
        {
            FieldSwept.Add(Item.Id);
            FieldQueue.Add(Item.Id);
        }
        FieldKnown.Add(Item.Id);
        const double* At=FieldArrivals.Find(Item.Id);
        if (!At) continue;
        // "Take all" lets each item be seen before it goes.
        if (Now-*At<Rules::Lock) bLocking=true;
        else if (bFieldTakeAll && !FieldSwept.Contains(Item.Id))
        {
            FieldSwept.Add(Item.Id);
            FieldQueue.Add(Item.Id);
        }
    }
    // The reels of the items still closed. Whatever was closed before this window opened is already in its cell.
    const double Delta=FMath::Clamp(Now-FieldSpunAt,0.,.1);
    FieldSpunAt=Now;
    bool bCounting=false;
    for (const auto& Entry:FieldClosed)
    {
        auto* Spin=FieldSpins.Find(Entry.Id);
        if (!Spin)
        {
            Spin=&FieldSpins.Add(Entry.Id);
            Spin->Turn=FMath::Fmod(Entry.Id*1.7,double(ReelPictures));
            if (Entry.bFalling)
            {
                Spin->Dropped=Now+Rules::Drop*Pace;
                FieldLandAt=Now+Rules::Ready*Pace;
            }
        }
        int32 Step=INDEX_NONE;
        if (Entry.Lit)
        {
            bCounting=true;
            const int32 Rarity=FMath::Min(Entry.Lit-1,5);
            if (Spin->Counting<=0) Spin->Counting=Now;
            const double Length=Rules::CountFor(Entry.Width+Entry.Height,Box->Kind==APryorsFieldCache::Person)*Pace, Done=Now-Spin->Counting;
            Step=Rules::Climb(Done/Length,Rarity).Step;
            if (Rarity>=Rules::FirstReel && !Spin->bHeard && Length-Done<=Rules::ReelSound[Rarity])
            {
                Spin->bHeard=true;
                FieldReel=FieldCue(*FString::Printf(TEXT("Loot_Reel%d"),Rarity));
            }
        }
        Spin->Turn=FMath::Fmod(Spin->Turn+Delta*Rules::Spin(Step),double(ReelPictures));
    }
    for (auto It=FieldSpins.CreateIterator();It;++It)
        if (!FieldClosed.ContainsByPredicate([&](const FPryorsClosedItem& Entry){return Entry.Id==It.Key();})) It.RemoveCurrent();
    // One landing for the whole drawer, always the low one: it says nothing about what is inside.
    if (FieldLandAt>0 && Now>=FieldLandAt)
    {
        FieldLandAt=0;
        FieldCue(TEXT("Loot_Land"));
    }
    // The count went away with no item: nobody is searching any more.
    if (!bCounting && FieldReel.IsValid())
    {
        FieldReel->FadeOut(.05f,0.f);
        FieldReel.Reset();
    }
    // Items put inside by hand were in the backpack before, so no reel stops for them.
    for (const auto* Grid:{&FieldPack,&FieldPouch}) for (const auto& Item:*Grid) FieldKnown.Add(Item.Id);
    // The furniture and the items reach a client apart, so the last one may still be on its way.
    if (bLocking || Box->bSearching || FieldQueue.Num()) FieldTakeAt=Now;
    else if (Now-FieldTakeAt>.6) bFieldTakeAll=false;
}

void APryorsPlayerController::EndFieldSweep()
{
    // What the stroke already passed over still goes, in its turn.
    FieldSweepKey=FKey();
}

void APryorsPlayerController::FieldQueueTick()
{
    if (FieldQueue.IsEmpty()) return;
    if (!FieldOpen() || !bFieldReady || Trading() || SettingsOpen() || MapOpen())
    {
        FieldQueue.Reset();
        return;
    }
    const double Now=GetWorld()->GetRealTimeSeconds();
    if (Now<FieldQueueNext) return;
    if (bFenceOpen)
    {
        const int32 Id=FieldQueue[0];
        FieldQueue.RemoveAt(0);
        OfferFieldItem(Id,FieldSweepFrom==Zone(EZone::External) ? 0 : MAX_int32);
        FieldQueueNext=Now+QueuePace;
        return;
    }
    const auto& Source=FieldSweepFrom==Zone(EZone::Pack) ? FieldPack :
        FieldSweepFrom==Zone(EZone::Pouch) ? FieldPouch : FieldExternal;
    while (FieldQueue.Num())
    {
        const int32 Id=FieldQueue[0];
        FieldQueue.RemoveAt(0);
        // Gone already: another player took it, or it was moved by hand.
        const auto* Item=Find(Source,Id);
        if (!Item) continue;
        auto Pack=FieldPack;
        if (FieldSweepFrom!=Zone(EZone::External) ||
            AddUnits(Pack,Item->Kind,Item->Count,Item->bPersonal,[Id](){ return Id; },FieldPackCells())) TransferCue(this);
        ServerFieldMove(FieldRequest,Id,FieldSweepTo,INDEX_NONE);
        if (!FieldOpen()) return;
        FieldAsked=Id;
        FieldAskedAt=Now;
        // Carry the frame remainder over, so the pace does not depend on the frame rate.
        FieldQueueNext=(Now-FieldQueueNext<QueuePace ? FieldQueueNext : Now)+QueuePace;
        return;
    }
}

void APryorsPlayerController::FieldSweepTick()
{
    if (!FieldSweepKey.IsValid()) return;
    FVector2D Position;
    float Width=0,Height=0;
    if (!FieldOpen() || !bFieldReady || FieldPendingDelete || FieldSplit.Id || Trading() || SettingsOpen() || MapOpen() ||
        !IsInputKeyDown(FieldSweepKey) || !FieldMouse(Position,Width,Height))
    {
        EndFieldSweep();
        return;
    }
    // A quick click with a slight slip is still one object, as in a drag.
    if (FVector2D::Distance(Position,FieldPressPoint)<=5 || Position.Equals(FieldSweepPoint,.5)) return;
    // Follow the whole path since the last frame, so a fast stroke does not skip cells.
    const FVector2D From=FieldSweepPoint;
    const int32 Steps=FMath::Clamp(FMath::CeilToInt32(FVector2D::Distance(From,Position)/12.),1,96);
    FieldSweepPoint=Position;
    const FView V=FieldView();
    for (int32 I=1;I<=Steps;++I)
    {
        const FHit Over=Hit(V,Width,Height,FMath::Lerp(From,Position,double(I)/Steps));
        // Only the grid where the stroke began, and each object once: a refused one is not asked for again.
        // At the seller, everything carried is one side and the offer is the other.
        const bool bCarried=Over.Zone==EZone::Equipment || Over.Zone==EZone::Hotbar || Over.Zone==EZone::Pouch;
        const uint8 Side=Zone(bFenceOpen && bCarried ? EZone::Pack : Over.Zone);
        if (!Over.Id || Side!=FieldSweepFrom || FieldSwept.Contains(Over.Id)) continue;
        FieldSwept.Add(Over.Id);
        const bool bToPouch=FieldSweepTo==Zone(EZone::Pouch);
        if (V.Mode==EMode::ArenaSafe)
        {
            const auto* Stack=Find(FieldPack,Over.Id);
            if (!Stack || Stack->Kind!=Cash || Stack->bPersonal) continue;
        }
        if (bToPouch)
        {
            const auto* Item=Find(FieldPack,Over.Id);
            if (!Item || !FitsPouch(Item->Kind)) continue;
        }
        FieldQueue.Add(Over.Id);
    }
}

void APryorsPlayerController::LetGoOfRecords()
{
    if (auto* Cabinet=RecordsHeld.Get()) ServerRecords(Cabinet,false);
    RecordsHeld.Reset();
}

bool APryorsPlayerController::TryDirectLoot(APryorsCharacter& Runner,int32 Revision,bool bRepeat)
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State) return false;
    const bool bGallery=State->Block || PortoJ1::Near(GetWorld(),Runner.GetActorLocation());
    if (const int32 Slot=State->Block ? APryorsPurpleJeweller::Nearby(Runner) : INDEX_NONE; Slot!=INDEX_NONE)
    {
        if (!Slot && bRepeat) return false; // The shop door.
        if (Slot) HoldDirectLoot(false);
        ServerUseJeweller(Revision,Slot);
        return true;
    }
    const bool bMarket=State->Block || (PryorsMaps::IsTwin(GetWorld()) && PryorsRoles::CanRob(Runner));
    if (const int32 Slot=bMarket ? APryorsMarket::Nearby(Runner) : INDEX_NONE; Slot!=INDEX_NONE)
    {
        HoldDirectLoot(false);
        ServerUseMarket(Revision,Slot);
        return true;
    }
    if (auto* Piece=bGallery ? APryorsJewellerDisplay::Nearby(Runner) : nullptr)
    {
        HoldDirectLoot(false);
        ServerUseLoose(Revision,Piece);
        return true;
    }
    int32 ProductId=0;
    if (auto* Box=APryorsFieldCache::Nearby(Runner,&ProductId))
    {
        if (!Box->InSight() || Box->Shown().IsEmpty()) return false;
        HoldDirectLoot(false);
        if (Box->IsCart())
        {
            PendingCart=Box;
            PileAsked=GetWorld()->GetTimeSeconds();
        }
        else ServerEmptyShelf(Box,ProductId);
        return true;
    }
    if (bRepeat && State->Block && PryorsRoles::CanRob(Runner))
        if (auto* Goods=APryorsConsignment::Nearby(&Runner))
        {
            HoldDirectLoot(false);
            ServerUseLoose(Revision,Goods);
            return true;
        }
    return false;
}

bool APryorsPlayerController::FieldBlocksCrouch() const
{
    if (FieldOpen() && FieldLocalMode!=Mode(EMode::Loot)) return true;
    if (!FieldTransferOnlyKey.IsValid() || !IsInputKeyDown(FieldTransferOnlyKey)) return false;
    for (bool Alt : {false,true})
    {
        const FKey Other=PryorsKeys::Get(EPryorsAction::Crouch,Alt);
        if (Other.IsValid() && Other!=FieldTransferOnlyKey && IsInputKeyDown(Other)) return false;
    }
    return true;
}

bool APryorsPlayerController::FieldInput(const FInputKeyEventArgs& Args,APryorsCharacter& Runner)
{
    // Sample once. Moving the pointer or taking the last item must not change stance.
    if (Args.Event==IE_Released && Args.Key==FieldTransferOnlyKey) FieldTransferOnlyKey=EKeys::Invalid;
    if (Args.Event==IE_Pressed && PryorsKeys::Is(EPryorsAction::Crouch,Args.Key))
    {
        if (Args.Key==FieldTransferOnlyKey) FieldTransferOnlyKey=EKeys::Invalid;
        if (FieldLocalMode==Mode(EMode::Loot) && PryorsKeys::Is(EPryorsAction::FastMove,Args.Key))
        {
            FVector2D Point;
            float Width=0,Height=0;
            if (FieldMouse(Point,Width,Height) && Hit(FieldView(),Width,Height,Point).Id)
                FieldTransferOnlyKey=Args.Key;
        }
    }
    if (Args.Event==IE_Released && FieldSweepKey.IsValid() &&
        (Args.Key==EKeys::LeftMouseButton || Args.Key==FieldSweepKey))
    {
        // A fast stroke can end between two ticks. Keep the final segment before ending it.
        FieldSweepTick();
        EndFieldSweep();
    }
    // Single-press E: releasing Use does not cancel continuous looting or furniture opening.
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || !State->bCity || (State->Block && !State->Block->Shop.bLab && !AdminMode()) || !bFieldReady || Trading() || SettingsOpen() || MapOpen())
        return false;
    const FKey& Key=Args.Key;
    const bool Press=Args.Event==IE_Pressed || Args.Event==IE_DoubleClick;
    const bool Use=PryorsKeys::Is(EPryorsAction::Use,Key);
    if (!FieldOpen() && Press && Use && PryorsArena::Near(Runner)==PryorsArena::Deposit)
    {
        RequestField(Mode(EMode::ArenaSafe));
        return true;
    }
    if (!FieldOpen() && Press && Use && State->Block && PryorsAlpha::Equips(GetWorld()) && !State->Block->bHome)
    {
        if (PryorsAlpha::ArrestTarget(Runner)) return false;
        if (SaleStart<0 && PryorsPracticeCargo::TryUse(*this,Runner,false,true)) return true;
    }
    if (!FieldOpen() && Press && Use && SaleStart<0)
    {
        if (auto* Counter=PryorsPortoSales::CashAt(Runner))
        {
            HoldDirectLoot(true);
            ServerFieldAccess(0,PryorsPortoSales::CollectRequest,Counter);
            return true;
        }
    }
    if (!FieldOpen() && Press && Use && FencePoint(Runner)!=INDEX_NONE)
    {
        if (SaleStart<0)
        {
            RequestField(Mode(EMode::Player),PryorsArena::Active(GetWorld()) ? static_cast<AActor*>(&Runner) : PryorsPortoSales::Post(Runner));
            bFenceOpen=FieldOpen();
        }
        return true;
    }
    // Deletion keeps travel live. Other dialogs still need releases for existing holds.
    if ((FieldPendingDelete || ((bFenceOpen || FieldSplit.Id) && Args.Event==IE_Released)) && !Key.IsMouseButton())
    {
        using A=EPryorsAction;
        // A modifier let go over a dialog must not look held afterwards.
        if (Args.Event==IE_Released && (Key==EKeys::X || PryorsKeys::Is(A::FastMove,Key) || PryorsKeys::Is(A::Crouch,Key))) return false;
        for (A Action : {A::Forward,A::Backward,A::Left,A::Right,A::Run})
            if (PryorsKeys::Is(Action,Key)) return false;
    }
    if (bFenceOpen && !FieldPendingDelete && !FieldSplit.Id)
    {
        auto ConfirmSale=[this]()
        {
            const auto Current=FieldView();
            if (Current.FenceQuote<=0) return;
            ServerFence(FieldRequest,FenceSelection,Current.FenceQuote,FenceCounts);
            CloseFieldInventory();
        };
        if (Press && Key==EKeys::Escape && FieldCard)
        {
            CloseFieldCard();
            PryorsSfx::Menu(this,PryorsSfx::EMenu::Back);
        }
        else if (Press && (Key==EKeys::Escape || Use || PryorsKeys::Is(EPryorsAction::Inventory,Key)))
            CloseFieldInventory();
        else if (Args.Event==IE_Pressed && Key==EKeys::Enter)
            ConfirmSale();
        // Keep both modifier edges in PlayerInput even though the trade dialog consumes other keys.
        else if (Key==EKeys::LeftControl || Key==EKeys::RightControl || Key==EKeys::X ||
            (!Key.IsMouseButton() && Key!=EKeys::MouseScrollUp && Key!=EKeys::MouseScrollDown && PryorsKeys::Is(EPryorsAction::FastMove,Key)))
            Super::InputKey(Args);
        else if (Key==EKeys::LeftMouseButton || Key==EKeys::RightMouseButton || Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown)
        {
            FVector2D Position;
            float Width=0,Height=0;
            if (!FieldMouse(Position,Width,Height))
            {
                bFieldPointerDown=false;
                FieldPressed=0;
                return true;
            }
            const auto View=FieldView();
            const auto Target=Hit(View,Width,Height,Position);
            const auto StockItems=FenceStock();
            const bool Grid=Target.Zone==EZone::Pack || Target.Zone==EZone::External ||
                Target.Zone==EZone::Equipment || Target.Zone==EZone::Hotbar || Target.Zone==EZone::Pouch;
            const auto Adding=[&](const FHit& HitItem)
            {
                const auto* Lot=Find(StockItems,HitItem.Id);
                const int32 I=FenceSelection.Find(HitItem.Id);
                return HitItem.Zone!=EZone::External && (I==INDEX_NONE || (Lot && FenceCounts.IsValidIndex(I) && FenceCounts[I]<Lot->Count));
            };
            const auto Move=[&](int32 Id,bool Add,bool Whole)
            {
                OfferFieldItem(Id,Whole ? (Add ? MAX_int32 : 0) : FenceOffered(Id)+(Add ? 1 : -1));
            };
            if (Press && FieldCard)
            {
                const int32 Id=FieldCard;
                const bool bOffered=bFieldCardOffer;
                if (Target.Zone==EZone::Card)
                {
                    if (Key!=EKeys::LeftMouseButton || Target.Cell==INDEX_NONE) return true;
                    if (Target.Cell==FView::CardMain) Move(Id,!bOffered,true);
                    else if (Target.Cell==FView::CardShortcut) FieldButton(1);
                    CloseFieldCard();
                    if (Target.Cell==FView::CardSplit) BeginFieldSplit(Id);
                    else if (Target.Cell==FView::CardDelete) DiscardFieldItem(Id);
                    return true;
                }
                CloseFieldCard();
                if ((Key!=EKeys::LeftMouseButton && Key!=EKeys::RightMouseButton) || !Target.Id || Target.Id==Id) return true;
            }
            if (Key==EKeys::RightMouseButton)
            {
                if (!Press || bFieldPointerDown || !Grid || !Target.Id) return true;
                if (Target.Zone==EZone::Hotbar) ServerFieldMove(FieldRequest,Target.Id,Zone(EZone::Hotbar),INDEX_NONE);
                else
                {
                    FieldSelected=FieldCard=Target.Id;
                    bFieldCardOffer=Target.Zone==EZone::External;
                    InventoryCue(this,EHandCue::Card);
                }
                return true;
            }
            if (Key!=EKeys::LeftMouseButton)
            {
                if (Press && Grid && !bFieldPointerDown) Move(Target.Id,Key==EKeys::MouseScrollUp,false);
            }
            else if (Press)
            {
                FieldPressed=0;
                bFieldPointerDown=false;
                if (Target.Zone==EZone::Action && Target.Cell==2) ConfirmSale();
                else if (Target.Zone==EZone::Action && Target.Cell==1) CloseFieldInventory();
                else if (Target.Zone==EZone::Action && Target.Cell==0)
                {
                    if (View.bFenceHasValuables)
                    {
                        if (FenceCounts.IsEmpty() && !FenceSelection.IsEmpty())
                            for (int32 SelectedId:FenceSelection)
                            {
                                const auto* Lot=Find(StockItems,SelectedId);
                                FenceCounts.Add(Lot ? Lot->Count : 0);
                            }
                        for (const auto& Item:StockItems)
                            if (IsValuable(Item.Kind) && FencePrice(Item,FencePoint(Runner))>0)
                            {
                                const int32 Index=FenceSelection.IndexOfByKey(Item.Id);
                                if (Index==INDEX_NONE) { FenceSelection.Add(Item.Id); FenceCounts.Add(Item.Count); }
                                else FenceCounts[Index]=Item.Count;
                            }
                        TransferCue(this);
                    }
                    else
                    {
                        FenceSelection.Reset();
                        FenceCounts.Reset();
                        if (View.bFenceCanAdd)
                            for (const auto& Item:StockItems)
                                if (FencePrice(Item,FencePoint(Runner))>0)
                                {
                                    FenceSelection.Add(Item.Id);
                                    FenceCounts.Add(Item.Count);
                                }
                        TransferCue(this);
                    }
                }
                else if (Grid && Target.Id)
                {
                    if (IsInputKeyDown(EKeys::X))
                    {
                        DiscardFieldItem(Target.Id);
                        return true;
                    }
                    FKey Quick;
                    for (const FKey& Held : {FKey(EKeys::LeftControl),FKey(EKeys::RightControl),
                        PryorsKeys::Get(EPryorsAction::FastMove,false),PryorsKeys::Get(EPryorsAction::FastMove,true)})
                        if (Held.IsValid() && !Held.IsMouseButton() && IsInputKeyDown(Held)) Quick=Held;
                    if (Quick.IsValid())
                    {
                        // Held down, the stroke passes every other object of the same side.
                        Move(Target.Id,Adding(Target),true);
                        FieldSweepKey=Quick;
                        FieldSweepFrom=Zone(Target.Zone==EZone::External ? EZone::External : EZone::Pack);
                        FieldSweepTo=Zone(Target.Zone==EZone::External ? EZone::Pack : EZone::External);
                        FieldPressPoint=FieldSweepPoint=Position;
                        FieldQueue.Reset();
                        FieldSwept.Reset();
                        FieldSwept.Add(Target.Id);
                        FieldQueueNext=GetWorld()->GetRealTimeSeconds()+QueuePace;
                    }
                    else if (Find(StockItems,Target.Id))
                    {
                        FieldPressed=Target.Id;
                        FieldPressPoint=Position;
                        FieldGrabOffset=FIntPoint::ZeroValue;
                        if (Target.Zone==EZone::Pack || Target.Zone==EZone::External)
                        {
                            const auto& Cards=Target.Zone==EZone::Pack ? View.Pack : View.External;
                            if (const auto* Held=Cards.FindByPredicate([&](const FItem& Entry){return Entry.Id==Target.Id;}))
                                FieldGrabOffset={Target.Cell%Columns-Held->Cell%Columns,Target.Cell/Columns-Held->Cell/Columns};
                        }
                        bFieldPointerDown=true;
                    }
                }
            }
            else if (Args.Event==IE_Released)
            {
                if (bFieldPointerDown)
                {
                    const int32 Held=FieldPressed;
                    const auto Origin=Hit(View,Width,Height,FieldPressPoint);
                    if (Origin.Id!=Held) {}
                    else if (!View.Dragged)
                    {
                        if (Target.Id==Held && Target.Zone==Origin.Zone) Move(Held,Adding(Origin),false);
                    }
                    else if (Origin.Zone==EZone::External || Target.Zone==EZone::External)
                    {
                        if (View.bCanDrop) Move(Held,Adding(Origin),true);
                    }
                    else if (Target.Zone==EZone::Ground) DiscardFieldItem(Held);
                    // Arranging what is carried works here as in the rest of the inventory.
                    else if (Grid && View.bCanDrop)
                    {
                        const auto* Moved=Find(StockItems,Held);
                        InventoryCue(this,View.bSwap ? EHandCue::Swap : !Moved ? EHandCue::Drop :
                            Target.Zone==EZone::Equipment ? WearCue(Moved->Kind) : DropCue(Moved->Kind));
                        ServerFieldMove(FieldRequest,Held,Zone(Target.Zone),TargetCell(Target,FieldGrabOffset));
                    }
                    else if (Grid) PulseFieldItem(Held,false);
                }
                FieldPressed=0;
                bFieldPointerDown=false;
            }
        }
        return true;
    }
    if (FieldOpen() && FieldSplit.Id) return FieldSplitInput(Args);
    if (FieldCard && !Find(FieldPack,FieldCard) && !Find(FieldEquipment,FieldCard) &&
        !Find(FieldPouch,FieldCard) && !Find(FieldExternal,FieldCard)) CloseFieldCard();
    if (FieldSelected && !Find(FieldPack,FieldSelected) && !Find(FieldEquipment,FieldSelected) &&
        !Find(FieldPouch,FieldSelected) && !Find(FieldExternal,FieldSelected)) FieldSelected=0;
    if (FieldPendingDelete && !Find(FieldPack,FieldPendingDelete) && !Find(FieldEquipment,FieldPendingDelete) &&
        !Find(FieldPouch,FieldPendingDelete)) FieldPendingDelete=0;
    if (FieldPendingDelete && FieldOpen())
    {
        FVector2D Position;
        float Width=0,Height=0;
        const bool bClickedConfirm=Key==EKeys::LeftMouseButton && Args.Event==IE_Pressed &&
            FieldMouse(Position,Width,Height) && PryorsTide::Centered(Width,Height).Button(true).Contains(Position);
        const bool Confirm=(Key==EKeys::E && Args.Event==IE_Pressed) || bClickedConfirm;
        if (Confirm || (Press && (Key==EKeys::Escape || Key==EKeys::RightMouseButton || Key==EKeys::LeftMouseButton)))
        {
            if (Confirm) ServerFieldDelete(FieldRequest,FieldPendingDelete);
            FieldPendingDelete=FieldSelected=0;
            if (Confirm) InventoryCue(this,EHandCue::Discard);
            else PryorsSfx::Menu(this,PryorsSfx::EMenu::Back);
        }
        return true;
    }
    // The question closed by itself: the next key belongs to the sale again.
    if (bFenceOpen) return true;
    if (FieldCard && Press && Key==EKeys::Escape)
    {
        CloseFieldCard();
        PryorsSfx::Menu(this,PryorsSfx::EMenu::Back);
        return true;
    }
    const bool DirectMove=FieldLocalMode>Mode(EMode::Player) &&
        (Key.IsMouseButton() || Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown) &&
        PryorsKeys::Is(EPryorsAction::FastMove,Key);
    if (!DirectMove && Press && PryorsKeys::Is(EPryorsAction::Inventory,Key) && !Runner.Out())
    {
        RequestField(FieldLocalMode==Mode(EMode::Player) ? 0 : Mode(EMode::Player));
        return true;
    }
    if (!DirectMove && Press && PryorsKeys::Is(EPryorsAction::Use,Key))
    {
        if (FieldOpen())
        {
            RequestField(0);
            return true;
        }
        if (Runner.Downed()) return false;
        const bool bGallery=PortoJ1::Near(GetWorld(),Runner.GetActorLocation());
        if ((State->Block || bGallery) && !FieldOpen() && SaleStart<0)
            if (auto* Entrance=APryorsLegendaryEntrance::Nearby(Runner))
            {
                ServerUseLoose(State->Revision,Entrance);
                return true;
            }
        if (!FieldOpen() && SaleStart<0 && TryDirectLoot(Runner,State->Revision,false)) return true;
        if (auto* Cabinet=FieldOpen() ? nullptr : APryorsRecords::Nearby(Runner))
        {
            RecordsHeld=Cabinet;
            ServerRecords(Cabinet,true);
            return true;
        }
        int32 ProductId=0;
        if (auto* Box=APryorsFieldCache::Nearby(Runner,&ProductId))
        {
            if (Box->InSight() && !FieldOpen()) return true;
            RequestField(Mode(EMode::Loot),Box);
            return true;
        }
        if (!FieldOpen() && !Runner.HasCase())
        {
            if (!State->Block && PryorsRoles::CanRob(Runner))
                if (auto* Goods=APryorsConsignment::Nearby(&Runner))
                {
                    HoldDirectLoot(false);
                    ServerUseLoose(State->Revision,Goods);
                    return true;
                }
            if (!State->Cargo && State->Carrier<0 &&
                FVector::DistSquared(Runner.GetActorLocation(),State->Bag)<=FMath::Square(235.) &&
                FPryorsInteractionRay(Runner).Score(State->Bag,FVector(32,25,24))<DBL_MAX)
            {
                ServerUseLoose(State->Revision,GetWorld()->GetGameState<APryorsGameState>());
                return true;
            }
        }
        if (auto* Car=FieldNearbyBoot(Runner))
        {
            RequestField(Mode(EMode::Vehicle),Car);
            return true;
        }
    }
    if (FieldOpen() && Press && Key==EKeys::Escape)
    {
        RequestField(0);
        return true;
    }
    if (FieldOpen() && Press && Key==EKeys::Enter)
    {
        if (FieldLocalMode==Mode(EMode::ArenaSafe) && !FieldCard) FieldSelected=FieldView().SafeStack;
        if (FieldSelected) { FieldButton(0); CloseFieldCard(); }
        else if (FieldLocalMode==Mode(EMode::Player))
        {
            const auto Carried=FieldCarried();
            const auto* Supply=Carried.FindByPredicate([](const FPryorsFieldItem& Item)
                { return Item.Kind>=PryorsTrade::FirstStock && Item.Kind<PryorsTrade::Count && Item.Kind!=PryorsTrade::RepairKit; });
            if (Supply) { FieldSelected=Supply->Id; SelectFieldItem(Supply->Id); }
        }
        return true;
    }
    if (const int32 I=PryorsKeys::SlotOf(Key); I!=INDEX_NONE)
    {
        if (Press && FieldShortcuts.IsValidIndex(I))
        {
            if (!FieldOpen() && FieldShortcuts[I]) SelectFieldItem(FieldShortcuts[I]);
            else if (!FieldOpen() && I==4) ServerFieldUse(0); // Resolve the empty grenade shortcut on the server.
            else if (FieldOpen())
            {
                // The key binds the object under the pointer; without one, the last object clicked.
                int32 Chosen=FieldSelected;
                FVector2D Point;
                float Width=0,Height=0;
                if (FieldMouse(Point,Width,Height))
                {
                    const FHit Over=Hit(FieldView(),Width,Height,Point);
                    if (Over.Id && (Over.Zone==EZone::Pack || Over.Zone==EZone::Equipment ||
                        Over.Zone==EZone::External || Over.Zone==EZone::Pouch)) Chosen=Over.Id;
                }
                if (Chosen) ServerFieldMove(FieldRequest,Chosen,Zone(EZone::Hotbar),I);
            }
        }
        return true;
    }
    if (!FieldOpen())
    {
        // Quick-cycle grenade types carried in inventory with mouse wheel while holding a grenade.
        if (Press && Runner.Utility>0 && !Runner.Ride && !Runner.Downed() && !Runner.HasCase() && !Runner.WindingUp())
        {
            const bool Up=PryorsKeys::Is(EPryorsAction::PreviousItem,Key);
            const bool Down=PryorsKeys::Is(EPryorsAction::NextItem,Key);
            if (Up || Down)
            {
                struct FGrenadeChoice { uint8 Kind; int32 Id; bool bBound; };
                TArray<FGrenadeChoice> Choices;
                const auto Gather=[&](const TArray<FPryorsFieldItem>& List)
                {
                    for (const auto& Entry : List)
                    {
                        if (!IsUtility(Entry.Kind) || Entry.Count<=0) continue;
                        const bool bBound=FieldShortcuts.Contains(Entry.Id);
                        if (auto* Existing=Choices.FindByPredicate([&](const FGrenadeChoice& C){ return C.Kind==Entry.Kind; }))
                        {
                            if (bBound && !Existing->bBound) { Existing->Id=Entry.Id; Existing->bBound=true; }
                        }
                        else Choices.Add({Entry.Kind,Entry.Id,bBound});
                    }
                };
                Gather(FieldPack);
                Gather(FieldPouch);
                if (Choices.Num()>1)
                {
                    Choices.Sort([](const FGrenadeChoice& A,const FGrenadeChoice& B)
                    {
                        auto Order=[](uint8 Kind)
                        {
                            const int32 U=int32(Kind)-UtilityBase;
                            for (int32 K=0;K<UE_ARRAY_COUNT(Caldera::Active);++K) if (Caldera::Active[K]==U) return K;
                            return int32(UE_ARRAY_COUNT(Caldera::Active));
                        };
                        return Order(A.Kind)<Order(B.Kind);
                    });
                    const uint8 CurrentKind=uint8(UtilityBase+Runner.Utility-1);
                    const int32 Cur=Choices.IndexOfByPredicate([CurrentKind](const FGrenadeChoice& C){ return C.Kind==CurrentKind; });
                    if (Cur!=INDEX_NONE)
                    {
                        const int32 Next=(Cur+(Up ? 1 : Choices.Num()-1))%Choices.Num();
                        // Negative IDs select without toggling on a delayed wheel repeat.
                        ServerFieldUse(-Choices[Next].Id);
                        return true;
                    }
                }
            }
        }
        return false;
    }
    if (Key!=EKeys::LeftMouseButton && Key!=EKeys::RightMouseButton &&
        !DirectMove && (PryorsKeys::Is(EPryorsAction::Fire,Key) || PryorsKeys::Is(EPryorsAction::Aim,Key))) return true;
    if (Key!=EKeys::LeftMouseButton && Key!=EKeys::RightMouseButton &&
        Key!=EKeys::MouseScrollUp && Key!=EKeys::MouseScrollDown &&
        Key!=EKeys::MiddleMouseButton && Key!=EKeys::ThumbMouseButton && Key!=EKeys::ThumbMouseButton2)
        return false;
    FVector2D Position;
    float Width=0,Height=0;
    if (!FieldMouse(Position,Width,Height)) { bFieldPointerDown=false; return true; }
    const FView V=FieldView();
    const FHit Target=Hit(V,Width,Height,Position);
    if (Press && FieldCard)
    {
        const int32 Id=FieldCard;
        if (Target.Zone==EZone::Card)
        {
            if (Key!=EKeys::LeftMouseButton || Target.Cell==INDEX_NONE) return true;
            if (Target.Cell<=FView::CardShortcut) FieldButton(Target.Cell==FView::CardMain ? 0 : 1);
            CloseFieldCard();
            if (Target.Cell==FView::CardSplit)
                BeginFieldSplit(Id);
            else if (Target.Cell==FView::CardDelete) DiscardFieldItem(Id);
            return true;
        }
        CloseFieldCard();
        // Outside it only closes, unless the click is already on another object.
        if ((Key!=EKeys::LeftMouseButton && Key!=EKeys::RightMouseButton) || !Target.Id || Target.Id==Id) return true;
    }
    if (Press && Key==EKeys::LeftMouseButton)
    {
        if (Target.Id && Target.Zone!=EZone::Action && IsInputKeyDown(EKeys::X))
        {
            DiscardFieldItem(Target.Id);
            return true;
        }
    }
    // With only the backpack open, the fast move goes in and out of the pouch.
    const bool bPouchMove=Target.Zone==EZone::Pouch ||
        (FieldLocalMode==Mode(EMode::Player) && Target.Zone==EZone::Pack && V.PouchSpaces>0);
    if (Press && !bFieldPointerDown && Target.Id && (bPouchMove || (FieldLocalMode>Mode(EMode::Player) &&
        (Target.Zone==EZone::Pack || Target.Zone==EZone::External))))
    {
        for (bool Alt : {false,true})
        {
            const FKey Shortcut=PryorsKeys::Get(EPryorsAction::FastMove,Alt);
            if (!Shortcut.IsValid()) continue;
            const bool Direct=Shortcut.IsMouseButton() || Shortcut==EKeys::MouseScrollUp || Shortcut==EKeys::MouseScrollDown;
            if (Direct ? Key!=Shortcut : (Key!=EKeys::LeftMouseButton || !IsInputKeyDown(Shortcut))) continue;
            FieldSelected=FieldPressed=0;
            const EZone Destination=Target.Zone!=EZone::Pack ? EZone::Pack : bPouchMove ? EZone::Pouch : EZone::External;
            const double Now=GetWorld()->GetRealTimeSeconds();
            const bool bSame=FieldSweepFrom==Zone(Target.Zone) && FieldSweepTo==Zone(Destination);
            if (!Direct && bSame && !bFieldTakeAll)
            {
                // Passing over it already asked for it, or others are waiting: it takes its turn.
                const bool bAsked=FieldQueue.Contains(Target.Id) || (FieldAsked==Target.Id && Now-FieldAskedAt<.4);
                if (bAsked || FieldQueue.Num())
                {
                    if (!bAsked) FieldQueue.Add(Target.Id);
                    FieldSwept.Add(Target.Id);
                    FieldSweepKey=Shortcut;
                    FieldPressPoint=FieldSweepPoint=Position;
                    return true;
                }
            }
            if (bPouchMove || !Direct) TransferCue(this);
            ServerFieldMove(FieldRequest,Target.Id,Zone(Destination),INDEX_NONE);
            if (!Direct && FieldOpen())
            {
                FieldSweepKey=Shortcut;
                FieldSweepFrom=Zone(Target.Zone);
                FieldSweepTo=Zone(Destination);
                FieldPressPoint=FieldSweepPoint=Position;
                FieldSwept.Reset();
                FieldSwept.Add(Target.Id);
                FieldQueue.Reset();
                bFieldTakeAll=false;
                FieldQueueNext=Now+QueuePace;
                FieldAsked=Target.Id;
                FieldAskedAt=Now;
            }
            return true;
        }
    }
    if (Key==EKeys::RightMouseButton && Press && Target.Zone==EZone::Hotbar && Target.Id)
        ServerFieldMove(FieldRequest,Target.Id,Zone(EZone::Hotbar),INDEX_NONE);
    // The right button opens the card of the object, with its buttons.
    else if (Key==EKeys::RightMouseButton && Press && !bFieldPointerDown && Target.Id &&
        (Target.Zone==EZone::Pack || Target.Zone==EZone::External || Target.Zone==EZone::Equipment ||
        Target.Zone==EZone::Pouch))
    {
        FieldSelected=FieldCard=Target.Id;
        InventoryCue(this,EHandCue::Card);
        return true;
    }
    if (Key!=EKeys::LeftMouseButton) return true;
    if (Press)
    {
        bFieldPointerDown=true;
        FieldPressPoint=Position;
        FieldPressed=Target.Id;
        FieldGrabOffset=FIntPoint::ZeroValue;
        if (Target.Zone==EZone::Pack || Target.Zone==EZone::External)
        {
            const auto* Item=Find(Target.Zone==EZone::Pack ? FieldPack : FieldExternal,FieldPressed);
            if (Item && !(V.bCargoTab && Target.Zone==EZone::External)) FieldGrabOffset={Target.Cell%Columns-Item->Cell%Columns,Target.Cell/Columns-Item->Cell/Columns};
        }
        return true;
    }
    if (Args.Event!=IE_Released || !bFieldPointerDown) return true;
    bFieldPointerDown=false;
    const int32 Pressed=FieldPressed;
    FieldPressed=0;
    if (Pressed && FVector2D::Distance(Position,FieldPressPoint)>5)
    {
        FieldSelected=Pressed;
        const bool bCarried=Find(FieldPack,Pressed) || Find(FieldEquipment,Pressed) || Find(FieldPouch,Pressed);
        if (Target.Zone==EZone::Ground && bCarried)
        {
            DiscardFieldItem(Pressed);
            return true;
        }
        const int32 Cell=V.Mode==EMode::ArenaSafe && Target.Zone==EZone::External ? 0 :
            V.bCargoTab && Target.Zone==EZone::External ? V.StorageCell(Target.Cell) : TargetCell(Target,FieldGrabOffset);
        if (Cell>=0)
        {
            // What does not fit waits for the refusal of the server.
            const auto* Worn=Find(FieldEquipment,Pressed);
            const auto* Moved=Worn ? Worn : FindCarried(Pressed);
            if (!Moved) Moved=Find(FieldExternal,Pressed);
            if (V.bCanDrop && Moved)
                InventoryCue(this,V.bSwap ? EHandCue::Swap : Target.Zone==EZone::Equipment ? WearCue(Moved->Kind) :
                    Worn && IsVest(Moved->Kind) && Target.Zone!=EZone::Hotbar ? EHandCue::VestOff : DropCue(Moved->Kind));
            ServerFieldMove(FieldRequest,Pressed,Zone(Target.Zone),Cell);
        }
        else PulseFieldItem(Pressed,false);
        return true;
    }
    if (Pressed && Pressed==Target.Id && Target.Zone!=EZone::Action)
    {
        ClickFieldItem(Zone(Target.Zone),Pressed,Target.Cell);
        return true;
    }
    // Another player may have emptied or replaced the stack between press and release.
    if (Pressed || Target.Id) return true;
    if (Target.Zone==EZone::Action)
    {
        if (V.Mode==EMode::ArenaSafe)
        {
            if (Target.Cell==1) CloseFieldInventory();
            else if (Target.Cell==2 && V.SafeStack) BeginFieldSplit(V.SafeStack);
            else if (Target.Cell==0 && V.SafeStack)
            {
                FieldSelected=V.SafeStack;
                FieldButton(0);
                FieldSelected=0;
            }
            return true;
        }
        if (V.CargoSlots && (Target.Cell==5 || Target.Cell==6))
        {
            bFieldCargoTab=Target.Cell==6;
            FieldSelected=0;
            EndFieldSweep();
            FieldQueue.Reset();
            bFieldTakeAll=false;
            return true;
        }
        // Footer buttons of inventory study 01: Take all (container footer) and Close (equipment footer).
        const auto* Box=Cast<APryorsFieldCache>(FieldSource.Get());
        if (Target.Cell==0 && (bFieldTakeAll || FieldQueue.Num()))
        {
            bFieldTakeAll=false;
            FieldQueue.Reset();
        }
        else if (Target.Cell==0 && FieldLocalMode!=Mode(EMode::Player) && (FieldExternal.Num() || Box))
        {
            FieldSweepFrom=Zone(EZone::External);
            FieldSweepTo=Zone(EZone::Pack);
            FieldSwept.Reset();
            bFieldTakeAll=Box!=nullptr && !V.CargoSlots;
            const double Now=FieldTakeAt=GetWorld()->GetRealTimeSeconds();
            for (const auto& Item : FieldExternal)
            {
                if (V.CargoSlots && (Item.Cell>=CargoStart)!=V.bCargoTab) continue;
                const double* At=FieldArrivals.Find(Item.Id);
                if (!Item.Id || (At && Now-*At<PryorsLootReveal::Lock)) continue;
                FieldQueue.Add(Item.Id);
                FieldSwept.Add(Item.Id);
            }
        }
        else if (Target.Cell==1) CloseFieldInventory();
    }
    else if (Target.Zone==EZone::Hotbar && FieldSelected)
        ServerFieldMove(FieldRequest,FieldSelected,Zone(EZone::Hotbar),Target.Cell);
    else if (FieldSelected && Target.Cell>=0) ServerFieldMove(FieldRequest,FieldSelected,Zone(Target.Zone),Target.Zone==EZone::External ? V.StorageCell(Target.Cell) : Target.Cell);
    return true;
}

UTexture2D* PryorsFieldInventoryUI::TradePicture(int32 Id) { return Icon(uint8(Id),0); }
