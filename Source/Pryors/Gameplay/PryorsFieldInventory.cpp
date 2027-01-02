#include "PryorsArena.h"
#include "PryorsFFACash.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "PryorsProgress.h"
#include "PryorsMaps.h"
#include "PryorsMarket.h"
#include "PryorsRules.h"
#include "PryorsRoles.h"
#include "Heists/PryorsHouse.h"
#include "Heists/HouseRules.h"
#include "Heists/Security/HeistSecurity.h"
#include "Heists/Events/HeistEvents.h"
#include "Heists/Missions/HeistMissions.h"
#include "Heists/PryorsCaseWatch.h"
#include "TimerManager.h"
#include "PryorsAlpha.h"
#include "PryorsPracticeCargo.h"
#include "PryorsPortoSales.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsBlock.h"
#include "PryorsLegendaryJeweller.h"
#include "PryorsPortoJ1.h"
#include "PryorsPortoLoot.h"
#include "PryorsPortoItems.h"
#include "PryorsValuables.h"
#include "PryorsCombatKits.h"
#include "PryorsFieldCache.h"
#include "Heists/PryorsRecords.h"
#include "PryorsLootReveal.h"
#include "PryorsCashRules.h"
#include "PryorsBay.h"
#include "PryorsFieldGrid.h"
#include "PryorsInventoryTypes.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsCar.h"
#include "PryorsStreet.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsFpsRules.h"
#include "PryorsHomeStore.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/ScopeExit.h"

namespace
{
    using namespace PryorsFieldGrid;
    using PryorsInventory::EMode;
    using PryorsInventory::EZone;
    bool BlockHomeCash(APryorsPlayerController& PC,bool External,bool Notes)
    {
        if (!External || !Notes || !PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()) return false;
        PC.CityNotice(TEXT("Keep banknotes in your bag at My Base"),true);
        return true;
    }
    constexpr int32 MissionId=MAX_int32;
    // Everyone starts with the KA-47 and the PX9-S. Other weapons come from the shop, loot or the administrator.
    constexpr uint8 StartRifle=4, StartPistol=1;
    constexpr uint8 Mode(EMode Value) { return static_cast<uint8>(Value); }

    void ArenaReply(APryorsFFACash& Desk,int32 Event)
    {
        uint8& Cue=Desk.NextReply[Event];
        Desk.Seller(Cue);
        Cue=3+3*Event+(Cue+1)%3;
    }

    FVector SellerWindow(const APryorsPracticeCargo& Post)
    {
        if (Post.IsA<APryorsPortoSale>()) return Post.GetActorLocation()+FVector(0,0,127);
        return FPryorsBlock::Origin+PryorsAlpha::SalePoints[0]+PryorsAlpha::CounterOffset+FVector(0,0,127);
    }

    FPryorsFieldItem NewItem(APryorsGameMode& Game,uint8 Kind,bool bPersonal=false)
    {
        FPryorsFieldItem Item{Game.AllocateFieldItem(),Kind,0,bPersonal};
        // A new weapon starts at the lowest rarity its class allows; loot and the admin menu can raise it.
        if (IsWeapon(Kind)) Item.Rarity=LowestRarity(Kind-WeaponBase);
        return Item;
    }

    FPryorsFieldItem* Find(TArray<FPryorsFieldItem>& Items,int32 Id)
    {
        return Items.FindByPredicate([Id](const FPryorsFieldItem& Item){return Item.Id==Id;});
    }

    const FPryorsFieldItem* Find(const TArray<FPryorsFieldItem>& Items,int32 Id)
    {
        return Items.FindByPredicate([Id](const FPryorsFieldItem& Item){return Item.Id==Id;});
    }

    void Remove(TArray<FPryorsFieldItem>& Items,int32 Id)
    {
        Items.RemoveAll([Id](const FPryorsFieldItem& Item){return Item.Id==Id;});
    }

    // Whether AddUnits would succeed, tried on a copy with ids that never leave it.
    bool FitsUnits(TArray<FPryorsFieldItem> Pack,uint8 Kind,int32 Count,bool bPersonal,int32 Cells)
    {
        int32 Id=MissionId;
        return AddUnits(Pack,Kind,Count,bPersonal,[&Id]{return --Id;},Cells);
    }

    TArray<FPryorsFieldItem>* Stock(AActor* Source)
    {
        if (auto* Box=Cast<APryorsFieldCache>(Source)) return &Box->Stock;
        if (auto* Car=Cast<APryorsCar>(Source)) return &Car->FieldStock;
        return nullptr;
    }

    void SyncCase(TArray<FPryorsFieldItem>& Grid,bool bHasCase,int32 Cells=Capacity)
    {
        if (!bHasCase) Remove(Grid,MissionId);
        else if (!Find(Grid,MissionId)) Insert(Grid,{MissionId,Case,0,false},INDEX_NONE,Cells);
    }

    void GiveTestZoneGrenades(UWorld& World,TArray<FPryorsFieldItem>& Pack)
    {
        const auto* State=World.GetGameState<APryorsGameState>();
        auto* Game=World.GetAuthGameMode<APryorsGameMode>();
        if (!Game || !State || State->bAlpha || !State->Block || !State->Block->Shop.bLab || State->bPeaceful) return;
        for (const auto Type:Caldera::Active)
        {
            auto Item=NewItem(*Game,UtilityBase+Type,true);
            Item.Count=StackLimit(Item.Kind);
            Insert(Pack,Item);
        }
    }

    int32 TestZonePackOrder(uint8 Kind,uint8 PrimaryAmmo)
    {
        using namespace PryorsTrade;
        if (IsUtility(Kind))
        {
            for (int32 I=0;I<UE_ARRAY_COUNT(Caldera::Active);++I)
                if (Kind==uint8(UtilityBase+Caldera::Active[I])) return I;
            return 9;
        }
        if (Kind==Plate) return 10;
        if (Kind==Adrenaline) return 20;
        if (Kind==Regenerator) return 21;
        if (Kind==Pills) return 22;
        if (Kind==MedicKit) return 23;
        if (Kind==Syringe) return 24;
        if (Kind==RepairKit) return 25;
        if (Kind==Cocaine) return 30;
        if (IsAmmo(Kind)) return Kind==PrimaryAmmo ? 40 : 41 + int32(Kind-AmmoBase);
        return 100 + int32(Kind);
    }

    void SortTestZonePack(TArray<FPryorsFieldItem>& Pack,int32 PrimaryDesign,int32 Cells)
    {
        const uint8 PrimaryAmmo=AmmoOf(PrimaryDesign);
        TArray<FPryorsFieldItem> Sorted,Bag;
        Sorted.Reserve(Pack.Num());
        Bag.Reserve(Pack.Num());
        for (const auto& Item : Pack)
            if (Item.Cell==HotbarCell) Sorted.Add(Item);
            else Bag.Add(Item);
        Bag.StableSort([PrimaryAmmo](const FPryorsFieldItem& A,const FPryorsFieldItem& B)
        {
            const int32 OA=TestZonePackOrder(A.Kind,PrimaryAmmo),OB=TestZonePackOrder(B.Kind,PrimaryAmmo);
            if (OA!=OB) return OA<OB;
            return A.Count>B.Count;
        });
        for (auto& Item : Bag)
            if (!Insert(Sorted,Item,INDEX_NONE,Cells)) return;
        Pack=MoveTemp(Sorted);
    }

    bool Bay(const UWorld* World,bool bAdmin=false)
    {
        const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
        return State && State->bCity && (bAdmin || !State->Block || State->Block->Shop.bLab);
    }

    bool CanUseCar(const APryorsCharacter& Runner,const APryorsCar& Car)
    {
        if (Runner.Out() || !Car.Running()) return false;
        if (Car.IsMotorcycle() && (Runner.Ride || Car.Driver)) return false;
        if (Runner.Ride) return Runner.Ride==&Car;
        if (!Runner.OnFootNow() || FMath::Abs(Car.Speed)>=60 ||
            FVector::DistSquared(Runner.GetActorLocation(),Car.Boot())>FMath::Square(225.)) return false;
        if (FVector::DotProduct(Runner.GetActorLocation()-Car.GetActorLocation(),Car.GetActorForwardVector())*Car.EngineEnd()>=(Car.IsMotorcycle() ? 0. : -55.))
            return false;
        FHitResult Hit;
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(FieldBootUse),false,&Runner);
        return !Runner.GetWorld()->LineTraceSingleByChannel(Hit,Runner.GetPawnViewLocation(),Car.Boot(),
            ECC_Visibility,Trace) || Hit.GetActor()==&Car;
    }

    bool Supplies(uint8 Kind)
    {
        return Kind>=PryorsTrade::FirstStock && PryorsTrade::Valid(Kind);
    }

    TArray<FPryorsFieldItem> Seed(APryorsGameMode& Game,const TArray<uint8>& Kinds)
    {
        TArray<FPryorsFieldItem> Result;
        for (const uint8 Kind : Kinds) Insert(Result,NewItem(Game,Kind));
        return Result;
    }
}

void APryorsGameMode::SpawnFieldCaches()
{
    using namespace PryorsTrade;
    using namespace PryorsFieldGrid;
    const TArray<uint8> House={Cocaine,Pills,Silk,Duffel5,Silk,MedicKit,Duffel2,Pills};
#if !UE_BUILD_SHIPPING
    if (GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("PryorsFieldTest")))
    {
        if (auto* Fixture=APryorsFieldCache::Create(*GetWorld(),APryorsFieldCache::House,
            PryorsMaps::IsTwin(GetWorld()) ? FVector(8000,83100,425) : FVector(13500,900,23),TEXT("Balcony"),Seed(*this,House)))
            Fixture->Tags.Add(TEXT("FieldTestHouse"));
    }
#endif
    if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>(); GS && GS->bCity && !GS->Block
#if !UE_BUILD_SHIPPING
        && !(FParse::Param(FCommandLine::Get(),TEXT("HeistPerf")) && FParse::Param(FCommandLine::Get(),TEXT("HeistBaseline")))
#endif
        )
    {
        PryorsPortoSales::Start(*GetWorld());
        for (int32 Site=0;Site<BayHeists::SiteCount;++Site)
        {
            if (!PryorsMaps::HasSite(GetWorld(),Site)) continue;
            auto* Home=GetWorld()->SpawnActorDeferred<APryorsHouse>(APryorsHouse::StaticClass(),
                FTransform::Identity,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
            if (!Home) continue;
            Home->SiteId=Site;
            Home->FinishSpawning(FTransform::Identity);
        }
        if (!AHeistEvents::Find(GetWorld())) GetWorld()->SpawnActor<AHeistEvents>();
        return;
    }
    const TArray<uint8> Locker={Harbor,Pills,Duffel5,Pills,Silk,Cocaine,MedicKit,Pills,Pills};
    const TArray<uint8> Crate={Duffel2,Pills,Duffel2,Silk,Cocaine,Pills,Watch,Pills,Silk,Pills};
    for (const auto& Entry:PryorsMaps::Entries(GetWorld()).LootSites)
    {
        FVector Box=Entry.Loot();
        FHitResult Floor;
        if (GetWorld()->LineTraceSingleByObjectType(Floor,Box+FVector(0,0,100),Box-FVector(0,0,80),
            FCollisionObjectQueryParams(ECC_WorldStatic))) Box.Z=Floor.ImpactPoint.Z+22.;
        APryorsFieldCache::Create(*GetWorld(),APryorsFieldCache::Crate,Box,Entry.Name,Seed(*this,Crate));
    }
    const auto& City=PryorsCity::Raids;
    APryorsFieldCache::Create(*GetWorld(),APryorsFieldCache::House,City[0]+FVector(-120,-255,-50),
        TEXT("Balcony"),Seed(*this,House));
    APryorsFieldCache::Create(*GetWorld(),APryorsFieldCache::Locker,
        PryorsCity::Dispatch+FVector(-280,-230,-35),TEXT("Bay Bank"),Seed(*this,Locker));
    APryorsFieldCache::Create(*GetWorld(),APryorsFieldCache::Crate,
        PryorsCity::Exchange+FVector(-390,-275,-52),TEXT("Unloading Dock"),Seed(*this,Crate));

}

bool APryorsPlayerController::CanSelectUtility(uint8 Slot) const
{
    if (!Caldera::IsActive(Slot-1)) return false;
    if (!bFieldReady) return AdminMode() && !Bay(GetWorld());
    const auto Has=[&](const TArray<FPryorsFieldItem>& List)
    {
        return List.ContainsByPredicate([&](const FPryorsFieldItem& Item)
        {
            return Item.Kind==UtilityBase+Slot-1 && Item.Count>0 &&
                (AdminMode() || FieldAuthorityMode==Mode(EMode::Player) || FieldShortcuts.Contains(Item.Id));
        });
    };
    return Has(FieldPack) || Has(FieldPouch);
}

void APryorsPlayerController::ResetTestZoneInventory(APryorsCharacter& Runner)
{
    if (!HasAuthority() || (!AdminMode() && !PryorsAlpha::Active(GetWorld())) ||
        !GetWorld()->GetGameState<APryorsGameState>()->Block) return;
    CloseFieldInventory();
    FieldPack.Reset();
    FieldEquipment.Reset();
    FieldPouch.Reset();
    FieldShortcuts.Init(0,HotbarSize(Wallet.Pack));
    if (PryorsAlpha::Equips(GetWorld()))
    {
        bFieldReady=false;
        EquipAlpha(Runner);
        return;
    }
    GiveTestZoneGrenades(*GetWorld(),FieldPack);
    bFieldReady=true;
    SyncFieldPack(Runner);
}

void APryorsPlayerController::EquipLobby(APryorsCharacter& Runner)
{
    if (!HasAuthority() || !APryorsGameState::Peaceful(GetWorld())) return;
    EquipHardcore(Runner,false);
}

bool APryorsPlayerController::EquipHardcore(APryorsCharacter& Runner,bool bHardcore)
{
    if (!HasAuthority() || !GetWorld() ||
        (!APryorsGameState::Peaceful(GetWorld()) && GetWorld()->GetNetMode()!=NM_Standalone)) return false;
    CloseFieldInventory();
    if (Applying) InterruptUse(Runner);
    Runner.ResetUtilities();
    PryorsCity::FBase Saved;
    const bool bRead=Saved.Load();
    if (bHardcore && (!bRead || Saved.LocalRevision.IsEmpty() || GetNetMode()!=NM_Standalone)) return false;
    Wallet=bRead ? Saved : PryorsCity::FBase();
    FieldPack.Reset();
    FieldEquipment.Reset();
    FieldPouch.Reset();
    MagazineItem[0]=MagazineItem[1]=0;
    bFieldReady=false;
    if (auto* Identity=GetPlayerState<APryorsPlayerState>())
    {
        Identity->MarketPack=uint8(Wallet.Pack);
        Identity->ForceNetUpdate();
    }
    UpdateMarketVest(Runner,uint8(Wallet.Vest),true);
    if (!BeginField(Runner,bHardcore)) return false;
    SyncMagazines(Runner);
    Runner.ForceNetUpdate();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOBBY kit saved=%d pack=%d equipment=%d vest=%d"),int32(bRead),FieldPack.Num(),FieldEquipment.Num(),Wallet.Vest);
    return true;
}

void APryorsPlayerController::KeepKit(APryorsCharacter& Runner)
{
    if (!HasAuthority() || !bFieldReady || KitAside) return;
    CloseFieldInventory();
    if (Applying) InterruptUse(Runner);
    Runner.ResetUtilities();
    SyncMagazines(Runner);
    auto& Kit=KitAside.Emplace();
    Kit.Pack=FieldPack;
    Kit.Equipment=FieldEquipment;
    Kit.Pouch=FieldPouch;
    Kit.Shortcuts=FieldShortcuts;
    Kit.Wallet=Wallet;
    for (int32 I=0;I<2;++I) Kit.Magazine[I]=MagazineItem[I];
    Kit.HP=Runner.HP;
    Kit.Armor=Runner.Armor;
    Kit.Charge=Runner.Charge;
    Kit.SpareCharge=Runner.SpareCharge;
    Kit.Vest=Runner.PlateVest;
    Kit.Primary=Runner.PrimaryDesign;
    Kit.Sidearm=Runner.SidearmDesign;
    Kit.bCompact=Runner.bCompact;
    Kit.bHolstered=Runner.bHolstered;
    if (!FieldEquipment.ContainsByPredicate([](const FPryorsFieldItem& Item) { return PryorsFieldGrid::IsWeapon(Item.Kind); })) ResetTestZoneInventory(Runner);
}

void APryorsPlayerController::TakeKitBack(APryorsCharacter& Runner)
{
    if (!HasAuthority() || !KitAside) return;
    CloseFieldInventory();
    if (Applying) InterruptUse(Runner);
    auto Kit=MoveTemp(*KitAside);
    KitAside.Reset();
    Runner.ResetUtilities();
    FieldPack=MoveTemp(Kit.Pack);
    FieldEquipment=MoveTemp(Kit.Equipment);
    FieldPouch=MoveTemp(Kit.Pouch);
    FieldShortcuts=MoveTemp(Kit.Shortcuts);
    Wallet=MoveTemp(Kit.Wallet);
    for (int32 I=0;I<2;++I) MagazineItem[I]=Kit.Magazine[I];
    Runner.PrimaryDesign=Kit.Primary;
    Runner.SidearmDesign=Kit.Sidearm;
    Runner.bCompact=Kit.bCompact;
    Runner.RefreshPractice();
    Runner.bHolstered=Kit.bHolstered;
    Runner.Charge=Kit.Charge;
    Runner.SpareCharge=Kit.SpareCharge;
    Runner.SetPlateVest(Kit.Vest,true);
    Runner.Armor=Kit.Armor;
    Runner.HP=Kit.HP;
    bFieldReady=true;
    SyncMagazines(Runner);
    Runner.ForceNetUpdate();
    ForceNetUpdate();
}

bool APryorsPlayerController::ChooseCombatKit(APryorsCharacter& Runner,int32 Choice)
{
    auto* Shop=FPryorsBlockShop::For(Runner);
    if (!Shop || !Shop->bLab ||
        (Shop->View!=FPryorsBlockShop::EView::CombatKits && Shop->View!=FPryorsBlockShop::EView::CarDraw) ||
        GetNetMode()!=NM_Standalone || !AdminMode() || !ApplyCombatKit(Runner,Choice)) return false;
    RoomKit=Choice;
    return true;
}

bool APryorsPlayerController::ApplyCombatKit(APryorsCharacter& Runner,int32 Choice)
{
    namespace Kits=PryorsCombatKits;
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    Kits::FLoadout Loadout;
    if (!Game || GetPawn()!=&Runner || !bFieldReady ||
        !Kits::Decode(Choice,Loadout) || FieldShortcuts.Num()<2) return false;

    // Stage against the actual entry pack. Keep grenade stacks, supplies, vest and shortcut IDs.
    const int32 Cells=FieldPackCells();
    auto Gear=FieldEquipment;
    auto Pack=FieldPack;
    auto Carry=Wallet.Carry;
    Pack.RemoveAll([](const FPryorsFieldItem& Item){return IsAmmo(Item.Kind);});
    const auto Allocate=[Game]{return Game->AllocateFieldItem();};
    for (const uint8 Kind:Kits::Supplies)
    {
        const int32 Target=FMath::Max(0,Kits::SupplyCount(Kind)-Units(FieldPouch,Kind));
        const int32 Missing=Target-Units(Pack,Kind);
        const bool Trial=PryorsTrade::FieldSupply(Kind);
        if (Missing<0 || (Missing && !AddUnits(Pack,Kind,Missing,!Trial,Allocate,Cells))) return false;
        if (!Trial) Carry=Carry-PryorsTrade::Unit(Kind)*PryorsTrade::Amount(Carry,Kind)+PryorsTrade::Unit(Kind)*Target;
    }
    // Every kit carries a full stack of each grenade, online rooms included. Stacks already in the pack are topped up.
    for (const auto Type:Caldera::Active)
    {
        const uint8 Kind=uint8(UtilityBase+Type);
        const int32 Missing=Kits::SupplyCount(Kind)-Units(Pack,Kind);
        if (Missing>0 && !AddUnits(Pack,Kind,Missing,true,Allocate,Cells)) return false;
    }
    for (int32 Slot=0;Slot<2;++Slot)
    {
        const int32 Design=Slot ? Loadout.Sidearm : Loadout.Primary;
        const uint8 Level=Slot ? Loadout.SidearmLevel : Loadout.PrimaryLevel;
        auto* Weapon=Find(Gear,FieldShortcuts[Slot]);
        if (!Weapon || Weapon->Cell!=Slot || !IsWeapon(Weapon->Kind)) return false;
        Weapon->Kind=uint8(WeaponBase+Design);
        Weapon->Rarity=LowestRarity(Design);
        Weapon->Level=Level;
        Weapon->Loaded=INDEX_NONE;
        if (!AddUnits(Pack,AmmoOf(Design),Kits::Reserve(Design),true,Allocate,Cells)) return false;
    }
    FieldEquipment=MoveTemp(Gear);
    FieldPack=MoveTemp(Pack);
    Wallet.Carry=Carry;
    MagazineItem[0]=MagazineItem[1]=0;
    Runner.PrimaryDesign=Loadout.Primary;
    Runner.SidearmDesign=Loadout.Sidearm;
    Runner.SelectDesign(Loadout.Primary);
    SyncMagazines(Runner);
    SyncFieldPack(Runner);
    for (const uint8 Kind : {uint8(PryorsTrade::Plate),uint8(PryorsTrade::MedicKit),
        uint8(PryorsTrade::Regenerator),uint8(UtilityBase+Caldera::Shock)})
    {
        const bool bUtility=IsUtility(Kind);
        const auto Bound=[&](const FPryorsFieldItem& Item)
        {
            return (bUtility ? IsUtility(Item.Kind) : Item.Kind==Kind) && FieldShortcuts.Contains(Item.Id);
        };
        const auto Carried=FieldCarried();
        const auto* Item=Carried.FindByPredicate([Kind](const FPryorsFieldItem& Entry){ return Entry.Kind==Kind; });
        const int32 Free=FreeShortcut(FieldShortcuts,Kind);
        if (Item && Free!=INDEX_NONE && !Carried.ContainsByPredicate(Bound))
        {
            FieldShortcuts[Free]=Item->Id;
            for (auto& Entry : FieldPack) if (Entry.Id==Item->Id) Entry.Cell=HotbarCell;
        }
    }
    SortTestZonePack(FieldPack,Loadout.Primary,Cells);
    Runner.ForceNetUpdate();
    ForceNetUpdate();
    return true;
}

bool APryorsPlayerController::EquipTestZoneItem(APryorsCharacter& Runner,int32 Design,int32 Rarity,int32 Level,bool bCatalogue)
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || GetPawn()!=&Runner || Design<0 || Design>=WeaponDesigns::Count || Level<0 || Level>2) return false;
    const bool Trial=WeaponDesigns::IsTrial(Design);
    if (bCatalogue || Level || Trial)
    {
        if (!AdminMode() || SavedAdminSession() || !Runner.OnFootNow() || Runner.HasCase() ||
            (Trial && Rarity!=INDEX_NONE && Rarity!=LowestRarity(Design))) return false;
    }
    else if (!State->Block) return false;
    if (!HasAuthority())
    {
        // The pack belongs to the server. It answers with a notice when the pack is full.
        if (!AdminMode() || !bFieldReady) return false;
        ServerTestZoneEquip(Design,Rarity,Level);
        return true;
    }
    bool Allowed=AdminMode();
#if !UE_BUILD_SHIPPING
    if (HasAuthority() && GetPawn()==&Runner && GetNetMode()==NM_DedicatedServer &&
        (FParse::Param(FCommandLine::Get(),TEXT("PryorsDamageNet")) || FParse::Param(FCommandLine::Get(),TEXT("PryorsGestureNet"))))
    {
        if (!bFieldReady) BeginField(Runner);
        Allowed=true;
    }
    if (HasAuthority() && GetPawn()==&Runner && FParse::Param(FCommandLine::Get(),TEXT("PryorsWalkthrough")) &&
        FParse::Param(FCommandLine::Get(),TEXT("PryorsDuel")))
    {
        if (!bFieldReady) BeginField(Runner);
        Allowed=true;
    }
#endif
    if (!Allowed || !bFieldReady || !FieldShortcuts.IsValidIndex(1)) return false;
    SyncMagazines(Runner);
    const uint8 Kind=WeaponBase+Design;
    const bool Sample=bCatalogue || Trial || Level!=0;
    const auto Same=[Kind,Sample](const FPryorsFieldItem& Item)
        {return Item.Kind==Kind && Item.bPersonal && Item.bAdminSample==Sample;};
    // Refresh the grade when reusing an existing copy.
    const auto Grade=[&](FPryorsFieldItem& Item)
    {
        Item.bAdminSample=Sample;
        if (Sample) Item.SampleOwner=this;
        Item.Rarity=LowestRarity(Design);
        if (Item.Level!=Level)
        {
            Item.Level=uint8(Level);
            Item.Loaded=INDEX_NONE;
            MagazineItem[IsPistol(Kind) ? 1 : 0]=0;
        }
    };
    if (auto* Worn=FieldEquipment.FindByPredicate(Same)) Grade(*Worn);
    else
    {
        // Stage the swap so a full pack never loses the previous item.
        auto Pack=FieldPack;
        auto* Existing=Pack.FindByPredicate(Same);
        FPryorsFieldItem Next=Existing ? *Existing : NewItem(*GetWorld()->GetAuthGameMode<APryorsGameMode>(),Kind,true);
        if (Existing) Remove(Pack,Next.Id);
        Grade(Next);
        Next.Cell=IsPistol(Kind) ? 1 : 0;
        auto* Old=FieldEquipment.FindByPredicate([&](const FPryorsFieldItem& Item){return Item.Cell==Next.Cell;});
        if (Old && !Insert(Pack,*Old,INDEX_NONE,FieldPackCells()))
        {
            // Change only a personal admin model in place, never overwrite loot.
            if (!AdminMode() || Old->bAdminSample!=Sample || Same(*Old) || !Old->bPersonal || !IsWeapon(Old->Kind) || Find(FieldPack,Next.Id)) return false;
            Next=*Old;
            Next.Kind=Kind;
            Next.Loaded=INDEX_NONE;
            MagazineItem[Next.Cell]=0;
            Next.Rarity=LowestRarity(Design);
            Grade(Next);
        }
        if (Old)
        {
            if (Next.bAdminSample) Next.DisplacedWeaponId=Old->bAdminSample ? Old->DisplacedWeaponId : Old->Id;
            const bool AlreadyBound=Old->Id!=Next.Id && FieldShortcuts.Contains(Next.Id);
            for (auto& Slot:FieldShortcuts) if (Slot==Old->Id) Slot=AlreadyBound ? 0 : Next.Id;
            *Old=Next;
        }
        else FieldEquipment.Add(Next);
        FieldPack=MoveTemp(Pack);
        if (!FieldShortcuts.Contains(Next.Id))
        {
            const int32 Free=FieldShortcuts[Next.Cell] ? FreeShortcut(FieldShortcuts,Next.Kind) : Next.Cell;
            if (Free!=INDEX_NONE) FieldShortcuts[Free]=Next.Id;
        }
    }
    if (Runner.Utility) Runner.ServerUtility(0);
    Runner.ReloadUntil=Runner.EquipUntil=0;
    Runner.SelectDesign(Design);
    SyncMagazines(Runner);
    if (Sample)
    {
        // A trial starts loaded and has a spare magazine when the pack has room.
        // Respect stack limits (the 200-round box takes more than one stack).
        const auto AmmoKind=AmmoOf(Design);
        auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
        if (Game)
        {
            int32 Missing=Runner.Capacity()-FieldReserve(Design);
            // One at a time, so a nearly full pack still takes what fits.
            while (Missing>0 && AddUnits(FieldPack,AmmoKind,1,true,[Game]{return Game->AllocateFieldItem();},FieldPackCells())) --Missing;
        }
        (Runner.bCompact ? Runner.SpareCharge : Runner.Charge)=PryorsFps::Magazine(Design,Level);
        if (auto* Worn=FieldEquipment.FindByPredicate(Same)) Worn->Loaded=PryorsFps::Magazine(Design,Level);
        ForceNetUpdate();
    }
    SyncMagazines(Runner);
    Runner.ForceNetUpdate();
    return true;
}

bool APryorsPlayerController::BeginField(APryorsCharacter& Runner,bool bHardcore)
{
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    const auto* Identity=Runner.GetPlayerState<APryorsPlayerState>();
    if (!Game || !Identity) return false;
    FieldShortcuts.Init(0,HotbarSize(Wallet.Pack));
    if (!bHardcore) GiveTestZoneGrenades(*GetWorld(),FieldPack);
    if (Identity->Profile!=PryorsCity::Civil)
    {
        FPryorsFieldItem Primary=NewItem(*Game,WeaponBase+StartRifle,true);
        FPryorsFieldItem Secondary=NewItem(*Game,WeaponBase+StartPistol,true);
        Secondary.Cell=1;
        FieldEquipment={Primary,Secondary};
        FieldShortcuts[0]=Primary.Id;
        FieldShortcuts[1]=Secondary.Id;
    }
    if (Wallet.Vest)
    {
        FPryorsFieldItem Vest=NewItem(*Game,uint8(Wallet.Vest),true);
        Vest.Cell=2;
        FieldEquipment.Add(Vest);
    }
    if (UsesNotes())
    {
        // Everybody goes out with the small pouch, and the notes put in it at home are inside.
        FieldPouch.Reset();
        CleanNotes=0;
        FieldEquipment.Add(NewItem(*Game,PouchBase,false));
        FieldEquipment.Last().Cell=PouchMount;
        for (int32 Left=Wallet.Pouch,Cell=0;Left>0;++Cell)
        {
            auto Notes=NewItem(*Game,Cash,false);
            Notes.Cell=uint8(Cell);
            Notes.Count=FMath::Min(Left,CashStack);
            Left-=Notes.Count;
            FieldPouch.Add(Notes);
        }
    }
    const auto Plan=Wallet.RestoreQuickSlots();
    uint64 RemainingStock=Wallet.Carry;
    for (int32 Key=0;Key<FieldShortcuts.Num();++Key)
    {
        const uint8 Kind=uint8(Plan.Keys[Key]);
        if (!Kind) continue;
        auto Held=NewItem(*Game,Kind,true);
        Held.Cell=HotbarCell;
        Held.Count=FMath::Min(PryorsTrade::Amount(RemainingStock,Kind),StackLimit(Kind));
        RemainingStock-=PryorsTrade::Unit(Kind)*Held.Count;
        FieldShortcuts[Key]=Held.Id;
        FieldPack.Add(Held);
    }
    bFieldReady=true;
    SyncFieldPack(Runner);
    DeliverReservedPicks(Runner);
    RestockFieldAmmo();
    if (!OpenHomePack(bHardcore)) return false;
    if (!bHardcore) TakeCityNotes();
    if (APryorsGameState::Peaceful(GetWorld())) SyncLocalNotes(true);
    Runner.ReloadUntil=Runner.EquipUntil=0;
    FieldDefaultWeapon(Runner);
    SyncMagazines(Runner);
    ForceNetUpdate();
    return true;
}

void APryorsPlayerController::UpdateMarketVest(APryorsCharacter& Runner,uint8 Vest,bool bResetArmor)
{
    if (Vest && (Vest<PryorsTrade::Harbor || Vest>PryorsTrade::Riverside)) return;
    Wallet.Vest=Vest;
    Runner.SetPlateVest(Vest,bResetArmor);
    if (!bFieldReady) return;
    FieldEquipment.RemoveAll([](const FPryorsFieldItem& Item){ return IsVest(Item.Kind); });
    if (Vest)
    {
        FieldPack.RemoveAll([Vest](const FPryorsFieldItem& Item){ return Item.bPersonal && Item.Kind==Vest; });
        if (auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>())
            FieldEquipment.Add({Game->AllocateFieldItem(),Vest,2,true});
    }
}

void APryorsPlayerController::SyncFieldPack(APryorsCharacter& Runner)
{
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game) return;
    const int32 Slots=HotbarSize(Wallet.Pack),Cells=FieldPackCells();
    // A smaller backpack closes up. What still does not fit stays below, to be used, moved or dropped.
    Repack(FieldPack,Cells);
    // When downsizing, keep occupied keys reachable until their stacks fit again.
    for (int32 I=FieldShortcuts.Num()-1;I>=Slots;--I)
    {
        if (auto* Held=Find(FieldPack,FieldShortcuts[I]); Held && Held->Cell==HotbarCell)
        {
            const int32 Free=FirstFit(FieldPack,*Held,Held->Id,Cells);
            if (Free==INDEX_NONE) break;
            Held->Cell=uint8(Free);
        }
        FieldShortcuts.Pop();
    }
    if (FieldShortcuts.Num()<Slots) FieldShortcuts.SetNumZeroed(Slots);
    const auto Sync=[&](uint8 Kind,int32 Count)
    {
        int32 Present=0;
        for (int32 I=FieldPack.Num()-1;I>=0;--I)
        {
            if (!FieldPack[I].bPersonal || FieldPack[I].Kind!=Kind) continue;
            const int32 Keep=FMath::Min<int32>(FieldPack[I].Count,Count-Present);
            Present+=Keep;
            if (Keep>0) { FieldPack[I].Count=Keep; continue; }
            for (int32& Key : FieldShortcuts) if (Key==FieldPack[I].Id) Key=0;
            FieldPack.RemoveAt(I);
        }
        while (Present<Count)
        {
            FPryorsFieldItem Extra{0,Kind,0,true};
            if (const int32 Stack=FindStack(FieldPack,Extra); Stack!=INDEX_NONE)
            {
                const int32 Added=FMath::Min(Count-Present,StackLimit(Kind)-FieldPack[Stack].Count);
                FieldPack[Stack].Count+=Added;
                Present+=Added;
                continue;
            }
            Extra.Id=1;
            if (FirstFit(FieldPack,Extra,0,Cells)==INDEX_NONE) break;
            Extra=NewItem(*Game,Kind,true);
            Extra.Count=FMath::Min(Count-Present,StackLimit(Kind));
            Insert(FieldPack,Extra,INDEX_NONE,Cells);
            Present+=Extra.Count;
        }
    };
    for (uint8 Kind=PryorsTrade::FirstStock;Kind<PryorsTrade::Count;++Kind)
        if (PryorsTrade::Valid(Kind)) Sync(Kind,PryorsTrade::Amount(Wallet.Carry,Kind));
    Sync(Watch,Watches);
    Sync(Silk,Cloth);
    SyncCase(FieldPack,Runner.HasCase(),Cells);
}

bool APryorsCar::AllowsStorage(const APryorsCharacter& Runner) const
{
    if (AllowsOccupant(Runner)) return true;
    const auto* PC=Cast<APryorsPlayerController>(Runner.GetController());
    return Runner.OnFootNow() && PC && PC->FieldCarries(BayHeists::PickKind);
}

bool APryorsPlayerController::OpenSeatedTrunk(APryorsCharacter& Runner)
{
    if (!bFieldReady || !Bay(GetWorld(),AdminMode()) || !Runner.Ride) return false;
    if (!FieldOpen() && !Trading() && !SettingsOpen() && !MapOpen() && Runner.Ride->CanAccessBoot(Runner))
        RequestField(Mode(EMode::Vehicle),Runner.Ride.Get());
    return true;
}

bool APryorsCar::CanAccessBoot(const APryorsCharacter& Runner) const
{
    return CanUseCar(Runner,*this);
}

APryorsCar* APryorsPlayerController::FieldNearbyBoot(APryorsCharacter& Runner)
{
    bool bBoot=false;
    auto* Car=APryorsCar::UnderCrosshair(Runner,bBoot);
    return bBoot && Car && CanUseCar(Runner,*Car) ? Car : nullptr;
}

bool APryorsPlayerController::CanAccessFieldTarget(const APryorsCharacter& Runner) const
{
    if (FieldAuthorityMode==Mode(EMode::ArenaSafe))
    {
        const auto* Room=GetWorld()->GetGameState<APryorsGameState>();
        return Room && Room->ArenaWinner.IsEmpty() && ArenaLife.CanFight() && !Runner.Out() && !Runner.Downed() &&
            PryorsArena::Near(Runner)==PryorsArena::Deposit;
    }
    if (const auto* Box=Cast<APryorsFieldCache>(FieldTarget.Get()))
    {
        if (Box->IsA<APryorsPortoLock>() && (!Box->FurnitureState || !PryorsRoles::CanRob(Runner))) return false;
        if (Box->FurnitureIndex!=INDEX_NONE)
        {
            const auto* Home=Cast<APryorsHouse>(Box->GetOwner());
            auto* Controlled=Cast<APryorsCharacter>(GetPawn());
            if (Home && Home->SiteId==36 && Box->FurnitureIndex==15 &&
                (!Home->Security.IsValid() || !Home->Security->GoldReady())) return false;
            if (!Home || Controlled!=&Runner || !Home->Permitted(*Controlled) || !Home->Cycle.Locks[Box->FurnitureIndex].Open || !PryorsRoles::CanRob(Runner)) return false;
        }
        return Box->CanReach(Runner);
    }
    if (const auto* Car=Cast<APryorsCar>(FieldTarget.Get())) return CanUseCar(Runner,*Car) && Car->AllowsStorage(Runner);
    return false;
}

void APryorsPlayerController::SyncFieldTarget(APryorsCharacter& Runner)
{
    AActor* Target=FieldTarget.Get();
    const bool bAccessible=!Runner.Out() && CanAccessFieldTarget(Runner);
    if (Runner.Out() || (!bAccessible && (FieldAuthorityMode==Mode(EMode::Loot) || FieldAuthorityMode==Mode(EMode::ArenaSafe))))
    {
        FieldAuthorityMode=0;
        FieldTarget.Reset();
        FieldExternal.Reset();
        FieldClosed.Reset();
        FieldSubtitle.Reset();
        ClientFieldAccess(FieldAuthorityRequest,0);
        return;
    }
    if (!bAccessible)
    {
        FieldExternal.Reset();
        FieldClosed.Reset();
        FieldSubtitle=TEXT("Out of reach");
        return;
    }
    if (auto* Box=Cast<APryorsFieldCache>(Target))
    {
        FieldSubtitle=Box->Title;
        FieldCargoSlots=Box->VehicleSlots;
        if (Box->Kind==APryorsFieldCache::VehicleCargo) FieldContainerCells=Box->BagCells;
        Box->ShowFolder();
        const uint8 Status=Box->Stock.IsEmpty() ? 2 : 1;
        if ((Box->FurnitureIndex!=INDEX_NONE || Box->HeistSite<=-2) && Box->FurnitureState!=Status) Box->SetFurnitureState(Status);
        Box->Search();
        // Only what has already appeared leaves the server. Of the rest of an open drawer, just its place and size.
        auto Closed=Box->Closed();
        const auto Seen=Box->Stock.FilterByPredicate([Box](const FPryorsFieldItem& Item){return !Box->IsHidden(Item.Id);});
        if (Seen!=FieldExternal || Closed!=FieldClosed)
        {
            FieldExternal=Seen;
            FieldClosed=MoveTemp(Closed);
            FieldPace=Box->Tempo();
            ForceNetUpdate();
        }
        return;
    }
    if (auto* Car=Cast<APryorsCar>(Target))
    {
        FieldSubtitle=Car->FleetName();
        FieldCarOwner(*Car);
        const auto* State=GetWorld()->GetGameState<APryorsGameState>();
        FieldCargoSlots=Car->CargoSpaces();
        FieldContainerCells=Car->TrunkCells();
        SyncCase(Car->FieldStock,State && State->Cargo==Car,FieldContainerCells);
    }
    if (const auto* Items=Stock(Target); Items && *Items!=FieldExternal) FieldExternal=*Items;
}

int32 APryorsPlayerController::FencePoint(const APryorsCharacter& Runner) const
{
    if (PryorsMaps::IsTwin(GetWorld())) return PryorsPortoSales::PriceList(Runner);
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (PryorsArena::Active(GetWorld()))
        return State && State->ArenaWinner.IsEmpty() && PryorsArena::Near(Runner)==PryorsArena::Sell ?
            PryorsArena::BuyerPriceList : INDEX_NONE;
    if (!State || !State->Block || State->Block->bHome || !PryorsAlpha::Equips(GetWorld())) return INDEX_NONE;
    const FVector Local=Runner.GetActorLocation()-FPryorsBlock::Origin;
    int32 Point=INDEX_NONE;
    const FVector Offset=Local-PryorsAlpha::SalePoints[0];
    if (Runner.OnFootNow() && Runner.GetCharacterMovement()->IsMovingOnGround() &&
        FMath::Abs(Offset.Z-90)<80 && Offset.X>=-65 && Offset.X<=105 && FMath::Abs(Offset.Y)<=PryorsAlpha::SaleRadius)
        Point=0;
    return Point;
}

TArray<FPryorsFieldItem> APryorsPlayerController::FenceStock() const
{
    if (PryorsArena::Active(GetWorld())) return FieldPack;
    auto StockItems=FieldCarried();
    StockItems.Append(FieldEquipment);
    // The worn pack lives in the practice wallet. Its negative ID cannot alias a field item.
    const auto* Identity=GetPlayerState<APryorsPlayerState>();
    const int32 Pack=HasAuthority() ? Wallet.Pack : Identity ? Identity->MarketPack : 0;
    if (Pack>=PryorsTrade::Duffel2 && Pack<=PryorsTrade::Duffel5)
        StockItems.Add({-Pack,uint8(Pack),0,true});
    return StockItems;
}

static int32 FenceTotal(const TArray<FPryorsFieldItem>& Pack,const TArray<int32>& Items,int32 Point,
    const TArray<int32>& Counts)
{
    if (Items.IsEmpty() || Items.Num()>Pack.Num() ||
        (!Counts.IsEmpty() && Counts.Num()!=Items.Num())) return 0;
    int32 Total=0;
    for (int32 I=0;I<Items.Num();++I)
    {
        const auto* Item=Find(Pack,Items[I]);
        if (!Item || Items.Find(Items[I])!=I) return 0;
        const int32 UnitsOffered=Counts.IsEmpty() ? Item->Count : Counts[I];
        if (UnitsOffered<=0) return 0;
        const int32 Price=PryorsFieldGrid::FencePrice(*Item,Point,UnitsOffered);
        if (Price<=0 || Price>MAX_int32-Total) return 0;
        Total+=Price;
    }
    return Total;
}

void APryorsPlayerController::ServerFence_Implementation(int32 Request,const TArray<int32>& Items,int32 Quote,
    const TArray<int32>& Counts)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Runner || FieldAuthorityRequest!=Request || FieldAuthorityMode!=Mode(EMode::Player) ||
        !bFieldReady || SaleStart>=0 || Quote<=0) return;
    const int32 Point=FencePoint(*Runner);
    if (Point==INDEX_NONE || FenceTotal(FenceStock(),Items,Point,Counts)!=Quote) return;
    if (Point==PryorsArena::BuyerPriceList)
    {
        if (!ArenaLife.CanFight() || Runner->Out() ||
            !PryorsFFACash::Credit(*GetWorld(),PryorsArena::BuyerAt(*Runner),Quote)) return;
        if (auto* Desk=PryorsFFACash::Desk(*GetWorld(),PryorsArena::BuyerAt(*Runner))) ArenaReply(*Desk,0);
        // The quote above validated every ID and quantity against this pack.
        for (auto& Item:FieldPack)
        {
            const int32 Index=Items.Find(Item.Id);
            if (Index==INDEX_NONE) continue;
            Item.Count-=Counts.IsEmpty() ? Item.Count : Counts[Index];
            if (!Item.Count)
                for (int32& Key:FieldShortcuts) if (Key==Item.Id) Key=0;
        }
        FieldPack.RemoveAll([](const FPryorsFieldItem& Item){return Item.Count==0;});
        FieldAuthorityMode=0;
        ForceNetUpdate();
        CityNotice(TEXT("Collect your cash from the table"));
        return;
    }
    auto* Post=Cast<APryorsPracticeCargo>(FieldTarget.Get());
    if (!Post || (PryorsMaps::IsTwin(GetWorld()) && Post!=PryorsPortoSales::Post(*Runner))) return;
    if (Quote>PryorsTrade::Limit-Post->Payment) return;
    // Stage all three containers before changing the loadout. If the pouch goes, its unsold contents must fit.
    auto Pack=FieldPack;
    auto Gear=FieldEquipment;
    auto Pouch=FieldPouch;
    TArray<FPryorsFieldItem> Sold;
    for (auto* Source : {&Pack,&Gear,&Pouch})
    {
        for (auto& Item : *Source)
        {
            const int32 I=Items.Find(Item.Id);
            if (I==INDEX_NONE) continue;
            auto& Lot=Sold.Add_GetRef(Item);
            if (!Counts.IsEmpty()) Lot.Count=Counts[I];
            Item.Count-=Lot.Count;
        }
        Source->RemoveAll([](const FPryorsFieldItem& Item){return Item.Count==0;});
    }
    const auto SoldMount=[&](int32 Cell)
    {
        return FieldEquipment.ContainsByPredicate([&](const FPryorsFieldItem& Item)
            { return Item.Cell==Cell && Items.Contains(Item.Id); });
    };
    // Without the backpack only the 18 spaces of the pockets are left, so what is not sold has to fit there.
    const int32 Cells=PryorsTrade::PackCells(Wallet.Pack && Items.Contains(-Wallet.Pack) ? 0 : Wallet.Pack);
    if (Cells<FieldPackCells() && !Repack(Pack,Cells)) { CityNotice(TEXT("Backpack full"),true); return; }
    if (SoldMount(PouchMount))
    {
        for (const auto& Item : Pouch) if (!Insert(Pack,Item,INDEX_NONE,Cells)) { CityNotice(TEXT("Backpack full"),true); return; }
        Pouch.Reset();
    }
    const bool SoldVest=SoldMount(2);
    const bool SoldActive=FieldEquipment.ContainsByPredicate([&](const FPryorsFieldItem& Item)
        {return Item.Kind==WeaponBase+Runner->DesignIndex() && Items.Contains(Item.Id);});
    FieldPack=MoveTemp(Pack);
    FieldEquipment=MoveTemp(Gear);
    FieldPouch=MoveTemp(Pouch);
    for (const auto& Lot : Sold)
    {
        if (Lot.Id==FieldApplying) InterruptUse(*Runner);
        if (Lot.Kind==Case)
            if (auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>()) Game->RecoverInventoryCase(Runner);
        if (Lot.bPersonal)
        {
            if (Lot.Kind==Silk) Cloth=FMath::Max(0,Cloth-Lot.Count);
            else if (Lot.Kind==Watch) Watches=FMath::Max(0,Watches-Lot.Count);
            else if (Supplies(Lot.Kind))
                Wallet.Carry-=PryorsTrade::Unit(Lot.Kind)*FMath::Min(Lot.Count,PryorsTrade::Amount(Wallet.Carry,Lot.Kind));
            else if (IsVest(Lot.Kind)) Wallet.Owned&=~(1<<Lot.Kind);
        }
        if (FindCarried(Lot.Id)) continue;
        for (int32& Key : FieldShortcuts) if (Key==Lot.Id) Key=0;
        if (IsUtility(Lot.Kind) && Runner->Utility==Lot.Kind-UtilityBase+1) Runner->ServerUtility(0);
    }
    if (Wallet.Pack && Items.Contains(-Wallet.Pack))
    {
        Wallet.Owned&=~(1<<Wallet.Pack);
        Wallet.Pack=0;
        if (auto* Identity=GetPlayerState<APryorsPlayerState>())
        {
            Identity->MarketPack=0;
            Identity->ForceNetUpdate();
        }
    }
    if (SoldVest)
    {
        Wallet.Vest=0;
        Runner->SetPlateVest(0,true);
    }
    if (SoldActive)
    {
        Runner->bHolstered=true;
        Runner->ReloadUntil=Runner->EquipUntil=0;
        FieldDefaultWeapon(*Runner);
    }
    Post->SetStock(Post->bCrateReady,Post->Payment+Quote);
    // Consume this visit before the client's close request arrives.
    FieldTarget.Reset();
    Post->MulticastSale(SellerWindow(*Post),Post->NextSaleCue);
    Post->NextSaleCue=Post->NextSaleCue==5 ? 3 : Post->NextSaleCue+1;
    CityNotice(TEXT("Collect payment at the table"));
    Runner->ForceNetUpdate();
    ForceNetUpdate();
}

void APryorsPlayerController::FieldTick(APryorsCharacter& Runner)
{
    if (!HasAuthority() || !Bay(GetWorld(),AdminMode() && bFieldReady)) return;
    // My Base has no selling points.
    if (bFieldReady && !PryorsArena::Active(GetWorld()) && PryorsAlpha::Equips(GetWorld()) && !GetWorld()->GetAuthGameMode<APryorsHomeMode>()) PryorsPracticeCargo::Tick(*this,Runner);
    if (!bHasBase && !PryorsAlpha::Active(GetWorld()) && !APryorsGameState::Peaceful(GetWorld()) &&
        !(AdminMode() && GetWorld()->GetGameState<APryorsGameState>()->Block)) return;
    if (!bFieldReady) BeginField(Runner);
    if (!bFieldReady) return;
    SyncFieldPack(Runner);
    SyncMagazines(Runner);
    SyncLocalNotes();
    KeepPouch();
    if (FieldAuthorityMode && (Runner.Surrendered() || Runner.InCustody()))
    {
        ServerFieldAccess_Implementation(FieldAuthorityRequest,0,nullptr);
        return;
    }
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(Runner);
    else if (FieldAuthorityMode && Runner.Out())
    {
        FieldAuthorityMode=0;
        ClientFieldAccess(FieldAuthorityRequest,0);
    }
}

void APryorsPlayerController::ServerFieldAccess_Implementation(int32 Request,uint8 Wanted,AActor* Target)
{
    if (Wanted==PryorsPortoSales::CollectRequest)
    {
        if (auto* Hand=Cast<APryorsCharacter>(GetPawn()); Hand && !FieldAuthorityMode && !bVaultRejected)
            PryorsPortoSales::Collect(*this,*Hand,Target);
        return;
    }
    ReleaseFurniture();
    FieldAuthorityRequest=Request;
    if (!Wanted && FieldAuthorityMode==Mode(EMode::Player))
    {
        if (auto* Desk=Cast<APryorsFFACash>(FieldTarget.Get())) ArenaReply(*Desk,2);
        else if (auto* Post=Cast<APryorsPracticeCargo>(FieldTarget.Get()))
        {
            static uint8 NextLeave=9;
            Post->MulticastSale(SellerWindow(*Post),NextLeave);
            NextLeave=NextLeave==11 ? 9 : NextLeave+1;
        }
    }
    if (FieldAuthorityMode==Mode(EMode::Vehicle))
    {
        if (auto* Car=Cast<APryorsCar>(FieldTarget.Get()); Car && Car->bOpen)
        {
            bool OtherViewer=false;
            for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
            {
                const auto* Other=Cast<APryorsPlayerController>(It->Get());
                if (Other && Other!=this && Other->FieldTarget.Get()==Car &&
                    Other->FieldAuthorityMode==Mode(EMode::Vehicle))
                {
                    OtherViewer=true;
                    break;
                }
            }
            if (!OtherViewer)
            {
                Car->bOpen=false;
                Car->ForceNetUpdate();
            }
        }
    }
    FieldAuthorityMode=0;
    FieldTarget.Reset();
    FieldExternal.Reset();
    FieldClosed.Reset();
    FieldTitle.Reset();
    FieldSubtitle.Reset();
    FieldContainerCells=Columns*Rows;
    FieldCargoSlots=0;
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Wanted || !Runner || Runner->Out() || Runner->Surrendered() || Runner->InCustody() ||
        bVaultRejected || !bFieldReady || !Bay(GetWorld(),AdminMode()))
    {
        ClientFieldAccess(Request,0);
        return;
    }
    if (Wanted==Mode(EMode::ArenaSafe))
    {
        FieldAuthorityMode=Wanted;
        if (!CanAccessFieldTarget(*Runner)) FieldAuthorityMode=0;
    }
    else if (Wanted==Mode(EMode::Player))
    {
        if (Target==Runner && PryorsArena::Active(GetWorld()))
        {
            auto* Desk=FencePoint(*Runner)==PryorsArena::BuyerPriceList ? PryorsFFACash::Desk(*GetWorld(),PryorsArena::BuyerAt(*Runner)) : nullptr;
            if (!Desk) { ClientFieldAccess(Request,0); return; }
            FieldTarget=Desk;
            ArenaReply(*Desk,1);
        }
        else if (auto* Post=Cast<APryorsPracticeCargo>(Target))
        {
            if (FencePoint(*Runner)==INDEX_NONE || SaleStart>=0 ||
                (PryorsMaps::IsTwin(GetWorld()) && Post!=PryorsPortoSales::Post(*Runner)))
            {
                ClientFieldAccess(Request,0);
                return;
            }
            FieldTarget=Post;
            static uint8 NextOpen=6;
            Post->MulticastSale(SellerWindow(*Post),NextOpen);
            NextOpen=NextOpen==8 ? 6 : NextOpen+1;
        }
        FieldAuthorityMode=Wanted;
    }
    else if (Wanted==Mode(EMode::Loot))
    {
        if (auto* Box=Cast<APryorsFieldCache>(Target); Box && Box->CanReach(*Runner))
        {
            if (Box->IsA<APryorsPortoLock>() && (!PryorsRoles::CanRob(*Runner) ||
                (!Box->FurnitureState && Box->OpenSeconds()<=0)))
            {
                ClientFieldAccess(Request,0);
                return;
            }
            // Reserved displays only open through a server shelf gesture.
            // A client-supplied request number cannot imitate this guard.
            if (const auto* Display=Cast<APryorsJewelleryCase>(Box); Display && Display->RequiredKey &&
                (!bShelfQuiet || !PryorsFieldGrid::Units(FieldPack,Display->RequiredKey)))
            {
                ClientFieldAccess(Request,0);
                return;
            }
            if (Box->FurnitureIndex!=INDEX_NONE)
            {
                auto* Home=Cast<APryorsHouse>(Box->GetOwner());
                if (Home && (BayHeists::IsControl(Home->SiteId,Box->FurnitureIndex) ||
                    BayHeists::HasSidePanel(Home->SiteId,Box->FurnitureIndex)))
                {
                    if (Home->Resolve(*Runner))
                    {
                        CityNotice(TEXT("Incident resolved"));
                        ClientFieldAccess(Request,0);
                        return;
                    }
                    if (Home->SiteId>=31)
                    {
                        ClientFieldAccess(Request,0);
                        return;
                    }
                }
                if (!Home || !Home->Permitted(*Runner) || !PryorsRoles::CanRob(*Runner))
                {
                    ClientFieldAccess(Request,0);
                    return;
                }
                if (Home->Cycle.Locks[Box->FurnitureIndex].Open && BayHeists::IsControl(Home->SiteId,Box->FurnitureIndex))
                {
                    ClientFieldAccess(Request,0);
                    return;
                }
                if (Home->SiteId==36)
                {
                    const int32 Index=Box->FurnitureIndex;
                    if (Index==13 || Index==14 || Index>=17)
                    {
                        if (Home->Security.IsValid()) Home->Security->UseVault(*Runner,Box);
                        ClientFieldAccess(Request,0);
                        return;
                    }
                    if (Index==15 && (!Home->Security.IsValid() || !Home->Security->GoldReady()))
                    {
                        ClientFieldAccess(Request,0);
                        return;
                    }
                }
                if (Home->Cycle.Locks[Box->FurnitureIndex].Open)
                {
                    auto* Events=AHeistEvents::Find(GetWorld());
                    if (Events) Events->ReadCode(*Runner,*Box);
                    if (Home->SiteId==33 && Box->FurnitureIndex==0 && (!Events || !Events->ShipmentActive()))
                        Home->GrantCode(*Runner);
                }
                if (!Home->Cycle.Locks[Box->FurnitureIndex].Open)
                {
                    OpeningFurniture=Box;
                    OpeningRunner=Runner;
                    OpeningHealth=Runner->HP+Runner->Armor;
                    GetWorldTimerManager().SetTimer(FurnitureTimer,this,&APryorsPlayerController::AdvanceFurniture,.05f,true);
                    AdvanceFurniture();
                    return;
                }
            }
            else if (!Box->FurnitureState && Box->OpenSeconds()>0)
            {
                OpeningFurniture=Box;
                OpeningRunner=Runner;
                OpeningHealth=Runner->HP+Runner->Armor;
                GetWorldTimerManager().SetTimer(FurnitureTimer,this,&APryorsPlayerController::AdvanceFurniture,.05f,true);
                AdvanceFurniture();
                return;
            }
            FieldAuthorityMode=Wanted;
            FieldTarget=Target;
            FieldTitle=APryorsFieldCache::Label(static_cast<APryorsFieldCache::EKind>(Box->Kind));
            if (Box->HeistSite<=-2 && PryorsLegendaryJeweller::OnPlot(Box->GetActorLocation()-FPryorsBlock::Origin)
                && GetWorld()->GetMapName().EndsWith(TEXT("TestZone")))
                FieldTitle=Box->Title;
            FieldSubtitle=Box->Title;
            if (Box->Kind==APryorsFieldCache::Person) FieldContainerCells=Box->BagCells;
            else if (Box->FurnitureIndex!=INDEX_NONE)
                FieldContainerCells=BayHeists::ContainerAt(Box->HeistSite,Box->FurnitureIndex).Cells;
            FieldOwnerTag.Reset();
            FieldOwner.Reset();
        }
    }
    else if (Wanted==Mode(EMode::Vehicle))
    {
        if (auto* Car=Cast<APryorsCar>(Target); Car && CanUseCar(*Runner,*Car))
        {
            if (!Car->AllowsStorage(*Runner))
            {
                CityNotice(TEXT("Lockpick required"),true);
                ClientFieldAccess(Request,0);
                return;
            }
            FieldAuthorityMode=Wanted;
            FieldTarget=Target;
            FieldTitle=Car->IsMotorcycle() ? TEXT("Underseat storage") : TEXT("Trunk");
            FieldSubtitle=Car->FleetName();
            FieldCarOwner(*Car);
            if (GetWorld()->GetGameState<APryorsGameState>()->Cargo!=Car)
            {
                Car->bOpen=true;
                Car->ForceNetUpdate();
            }
        }
    }
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
    if (!FieldAuthorityMode) CityNotice(TEXT("Source out of reach"),true);
    ForceNetUpdate();
    ClientFieldAccess(Request,FieldAuthorityMode);
}

bool APryorsPlayerController::FieldFitsCase() const
{
    return !bFieldReady || FirstFit(FieldPack,{MissionId,Case,0,false},MissionId,FieldPackCells())!=INDEX_NONE;
}

bool APryorsPlayerController::FieldFitsTradeItem(uint8 Kind) const
{
    if (!Supplies(Kind) || PryorsTrade::Amount(Wallet.Carry,Kind)>=PryorsTrade::StockMask(Kind)) return false;
    if (!bFieldReady)
    {
        auto Trial=Wallet;
        Trial.Carry+=PryorsTrade::Unit(Kind);
        return Trial.Used()+Goods().Load()<=Trial.Capacity();
    }
    return FindStack(FieldPack,{0,Kind,0,true})!=INDEX_NONE || FirstFit(FieldPack,{1,Kind,0,true},0,FieldPackCells())!=INDEX_NONE;
}

bool APryorsPlayerController::FieldOwnsDesign(uint8 Design) const
{
    if (WeaponDesigns::IsTrial(Design) && !bFieldReady) return false;
    return !bFieldReady || FieldEquipment.ContainsByPredicate([Design](const FPryorsFieldItem& Item)
        { return Item.Kind==WeaponBase+Design; });
}

bool APryorsPlayerController::ConsumeFieldSupply(int32 Kind)
{
    const bool bGrenade=Kind>=UtilityBase && Kind<UtilityBase+Caldera::Count && IsUtility(uint8(Kind));
    int32 Id=FieldApplying;
    if (bGrenade)
    {
        // Throws are independent of any medical item being applied.
        const auto Matches=[Kind](const FPryorsFieldItem& Item){ return Item.Kind==Kind && Item.Count>0; };
        const auto* Stack=FieldPack.FindByPredicate([&](const FPryorsFieldItem& Item)
            { return Matches(Item) && FieldShortcuts.Contains(Item.Id); });
        if (!Stack) Stack=FieldPouch.FindByPredicate([&](const FPryorsFieldItem& Item)
            { return Matches(Item) && FieldShortcuts.Contains(Item.Id); });
        if (!Stack) Stack=FieldPack.FindByPredicate(Matches);
        if (!Stack) Stack=FieldPouch.FindByPredicate(Matches);
        if (!Stack) return false;
        Id=Stack->Id;
    }
    auto& Holder=Find(FieldPouch,Id) ? FieldPouch : FieldPack;
    auto* P=Find(Holder,Id);
    if (!P || P->Kind!=Kind) return false;
    if (!bGrenade) FieldApplying=0;
    if (P->Count>1)
    {
        --P->Count;
        ForceNetUpdate();
        return true;
    }
    // Keep the countdown on the same shortcut while another stack is carried.
    const auto Carried=FieldCarried();
    const FPryorsFieldItem* Next=FieldShortcuts.Contains(Id) ? Carried.FindByPredicate([&](const FPryorsFieldItem& Item)
        { return Item.Kind==Kind && Item.Id!=Id && !FieldShortcuts.Contains(Item.Id); }) : nullptr;
    const int32 NextId=Next ? Next->Id : 0;
    for (int32& Key : FieldShortcuts) if (Key==Id) Key=NextId;
    if (NextId && FieldShortcuts.Contains(NextId))
        if (auto* Spare=Find(FieldPack,NextId)) Spare->Cell=HotbarCell;
    Remove(Holder,Id);
    ForceNetUpdate();
    return true;
}

TArray<FPryorsFieldItem> APryorsPlayerController::FieldCarried() const
{
    auto Items=FieldPack;
    Items.Append(FieldPouch);
    return Items;
}

const FPryorsFieldItem* APryorsPlayerController::FindCarried(int32 Id) const
{
    const auto* Item=Find(FieldPack,Id);
    return Item ? Item : Find(FieldPouch,Id);
}

int32 APryorsPlayerController::FieldLootValue(bool IncludeSaleBonus) const
{
    PryorsTrade::Goods Loot;
    int32 Money=0;
    const auto* Events=AHeistEvents::Find(GetWorld());
    for (const auto& Item : FieldPack)
    {
        if (Item.bPersonal) continue;
        if (IncludeSaleBonus && Events && IsValuable(Item.Kind)) Money+=Events->Bonus(Item.Kind,Describe(Item.Kind).Value*Item.Count);
        if (Item.Kind==Silk) ++Loot.Cloth;
        if (Item.Kind==Watch) ++Loot.Watches;
        if (Item.Kind==Cash) Money+=Item.Count;
        if (Item.Kind>=110 && IsValuable(Item.Kind)) Money+=Describe(Item.Kind).Value*Item.Count;
    }
    return Loot.Value()+Money;
}

bool APryorsPlayerController::HasHeistGold() const
{
    return FieldPack.ContainsByPredicate([](const FPryorsFieldItem& Item){return Item.Kind==130 && Item.Count>0;});
}

bool APryorsPlayerController::GrantHeistItem(uint8 Kind,const APryorsMarket* SourceMarket)
{
    if (PryorsPortoItems::Find(Kind))
    {
        if (!HasAuthority() || !bFieldReady || !AdminMode() || SavedAdminSession() || SourceMarket) return false;
        auto* OwnerGame=GetWorld()->GetAuthGameMode<APryorsGameMode>();
        if (!OwnerGame) return false;
        FPryorsFieldItem Sample{OwnerGame->AllocateFieldItem(),Kind,0,true};
        Sample.Rarity=Describe(Kind).Rarity;
        Sample.bAdminSample=true;
        Sample.SampleOwner=this;
        if (!Insert(FieldPack,Sample,INDEX_NONE,FieldPackCells())) return false;
        ForceNetUpdate();
        return true;
    }
    // Only the server-side market pickup supplies a source after its slot and reach checks.
    const auto* Shopper=SourceMarket ? Cast<APryorsCharacter>(GetPawn()) : nullptr;
    const bool bPortoGrocery=Shopper && PryorsFieldGrid::IsGrocery(Kind) && PryorsMaps::IsTwin(GetWorld()) &&
        SourceMarket->GetWorld()==GetWorld() && SourceMarket->HasAuthority() && PryorsRoles::CanRob(*Shopper);
    const bool bKit=PryorsTrade::FieldSupply(Kind) && AdminMode() && !SavedAdminSession();
    const bool bPracticeKey=(PryorsFieldGrid::IsPracticeKey(Kind) || PryorsFieldGrid::IsGrocery(Kind)) && (APryorsHomeMode::Practice(GetWorld()) || (AdminMode() && !SourceMarket && !SavedAdminSession()));
    const bool bGalleryKey=Kind==PryorsFieldGrid::LegendaryHouseKey && GetPawn() &&
        PortoJ1::Near(GetWorld(),GetPawn()->GetActorLocation());
    if (!HasAuthority() || !bFieldReady || (Kind<100 && !bKit && !IsUtility(Kind) && Kind!=PryorsFieldGrid::Silk && Kind!=PryorsFieldGrid::Watch) ||
        Kind==109 || Kind==PryorsFieldGrid::PoliceFile ||
        (Kind>PryorsFieldGrid::GateAlarm && !bPracticeKey && !bGalleryKey && !bPortoGrocery)) return false;
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    // A partially used TestZone starter stack keeps its ownership when topped up from K.
    const bool bTopUpKit=IsUtility(Kind) && FindStack(FieldPack,{0,Kind,0,true})!=INDEX_NONE;
    if (!Game || !AddUnits(FieldPack,Kind,1,bTopUpKit,[Game]{return Game->AllocateFieldItem();},FieldPackCells())) return false;
    ClientPickup(Kind,1);
    ForceNetUpdate();
    return true;
}

int32 APryorsPlayerController::GrantPoliceFile()
{
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game || !bFieldReady) return 0;
    const FPryorsFieldItem Item{Game->AllocateFieldItem(),PoliceFile,0,false};
    if (!Insert(FieldPack,Item,INDEX_NONE,FieldPackCells())) return 0;
    if (auto* State=GetWorld()->GetGameState<APryorsGameState>())
    {
        // The portrait is the one of this moment. Changing clothes later does not change what the police have.
        const auto* Identity=GetPlayerState<APryorsPlayerState>();
        FPryorsPoliceFolder Folder;
        Folder.Item=Item.Id;
        if (Identity)
        {
            Folder.Name=Identity->GetPlayerName();
            Folder.Look=Identity->Street;
            if (Folder.Look.IsEmpty()) Folder.Look=PryorsStreet::Pack(PryorsStreet::Hero(Identity->GetPlayerId()%PryorsStreet::Heroes));
        }
        // Practice has no service to take a file out of the match.
        while (State->Folders.Num()>=32) State->Folders.RemoveAt(0);
        State->Folders.Add(MoveTemp(Folder));
        State->ForceNetUpdate();
    }
    ClientPickup(PoliceFile,1);
    ForceNetUpdate();
    return Item.Id;
}

void APryorsPlayerController::RemovePoliceFile(int32 Item)
{
    if (!Find(FieldPack,Item)) return;
    Remove(FieldPack,Item);
    for (int32& Key : FieldShortcuts) if (Key==Item) Key=0;
    ForceNetUpdate();
}

bool APryorsPlayerController::GrantMissionPicks(int32 Count)
{
    if (!HasAuthority() || !bHasBase || Count<=0 || Count>PryorsTrade::Limit-Wallet.MissionPicks) return false;
    Wallet.MissionPicks+=Count;
    return true;
}

bool APryorsPlayerController::HasRoomFor(uint8 Kind,int32 Count) const
{
    auto Pack=FieldPack;
    int32 Id=MAX_int32-4;
    return AddUnits(Pack,Kind,Count,false,[&Id]{ return Id++; },FieldPackCells());
}

void APryorsPlayerController::ClientPickup_Implementation(uint8 Kind,int32 Count,uint8 Level)
{
    if (Count<=0 || !IsLocalController()) return;
    const double Now=GetWorld()->GetTimeSeconds();
    PickupLines.RemoveAll([Now](const FPickupLine& Line){ return Now-Line.Start>=3.32; });
    // Preserve individual receipts even when several arrive in one network update.
    const double Start=PickupLines.IsEmpty() ? Now : FMath::Max(Now,PickupLines.Last().Start+.2);
    PickupLines.Add(FPickupLine{Kind,Level,Count,Start});
    if (PickupLines.Num()>24)
    {
        PickupLines.RemoveAt(0);
        // Keep the most recent burst bounded even for a whole container at once.
        if (PickupLines[0].Start>Now)
            for (int32 I=0;I<PickupLines.Num();++I) PickupLines[I].Start=Now+.2*I;
    }
}

bool APryorsPlayerController::GrantFieldCash(int32 Amount,bool bReport)
{
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game || !bFieldReady || Amount>CashStack*FieldPackCells() ||
        !AddUnits(FieldPack,Cash,Amount,false,[Game]{return Game->AllocateFieldItem();},FieldPackCells())) return false;
    if (bReport) ClientPickup(Cash,Amount);
    ForceNetUpdate();
    return true;
}

bool APryorsPlayerController::GrantFieldAmmo(int32 Ammo)
{
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game || !bFieldReady || Ammo<0 || Ammo>=AmmoCount) return false;
    const uint8 Kind=uint8(AmmoBase+Ammo);
    if (!AddUnits(FieldPack,Kind,BoxUnits(Kind),false,[Game]{return Game->AllocateFieldItem();},FieldPackCells())) return false;
    ClientPickup(Kind,BoxUnits(Kind));
    ForceNetUpdate();
    return true;
}

bool APryorsPlayerController::BuyTestZoneAmmo(int32 Ammo)
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || !State->Block || !AdminMode() || !bFieldReady || Ammo<0 || Ammo>=AmmoCount) return false;
    if (HasAuthority()) return GrantFieldAmmo(Ammo);
    // The server decides. A guest already knows when the stack cannot fit.
    const uint8 Kind=uint8(AmmoBase+Ammo);
    if (!FitsUnits(FieldPack,Kind,BoxUnits(Kind),false,FieldPackCells())) return false;
    ServerTestZoneAmmo(Ammo);
    return true;
}

bool APryorsPlayerController::BuyTestZoneGrenades(int32 Type)
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || !State->Block || !AdminMode() || !bFieldReady || !Caldera::IsActive(Type)) return false;
    const uint8 Kind=uint8(UtilityBase+Type);
    // Tops up the stack of the starting kit with its own ownership, like the admin menu.
    const bool bTopUpKit=FindStack(FieldPack,{0,Kind,0,true})!=INDEX_NONE;
    if (!HasAuthority())
    {
        if (!FitsUnits(FieldPack,Kind,StackLimit(Kind),bTopUpKit,FieldPackCells())) return false;
        ServerTestZoneGrenades(Type);
        return true;
    }
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game || !AddUnits(FieldPack,Kind,StackLimit(Kind),bTopUpKit,[Game]{return Game->AllocateFieldItem();},FieldPackCells())) return false;
    ClientPickup(Kind,StackLimit(Kind));
    ForceNetUpdate();
    return true;
}

int32 APryorsPlayerController::FieldReserve(int32 Design) const
{
    return Units(FieldPack,AmmoOf(Design))+Units(FieldPouch,AmmoOf(Design));
}

int32 APryorsPlayerController::TakeFieldAmmo(int32 Design,int32 Rounds)
{
    if (!HasAuthority()) return 0;
    ReloadReceipt.End=0;
    auto* PlayerPawn=Cast<APryorsCharacter>(GetPawn());
    if (PlayerPawn && PlayerPawn->ReloadUntil>0 && PlayerPawn->DesignIndex()==Design &&
        !PryorsFps::LoadsByShell(Design) && !IsLocalController() && Rounds>0)
    {
        ReloadReceipt.Owner=PlayerPawn;
        ReloadReceipt.End=PlayerPawn->ReloadUntil;
        ReloadReceipt.Weapon=MagazineItem[PlayerPawn->bCompact ? 1 : 0];
        ReloadReceipt.Loaded=PlayerPawn->Ammo();
        ReloadReceipt.Pack=FieldPack;
        ReloadReceipt.Pouch=FieldPouch;
    }
    // The rounds at risk go first. The pouch only gives what the backpack does not have.
    int32 Taken=TakeUnits(FieldPack,AmmoOf(Design),Rounds);
    Taken+=TakeUnits(FieldPouch,AmmoOf(Design),Rounds-Taken);
    ReloadReceipt.Taken=Taken;
    if (Taken) ForceNetUpdate();
    return Taken;
}

void APryorsPlayerController::SyncMagazines(APryorsCharacter& Runner)
{
    if (!HasAuthority() || !bFieldReady) return;
    for (int32 Cell=0;Cell<2;++Cell)
    {
        const int32 Design=Cell ? Runner.SidearmDesign : Runner.PrimaryDesign;
        int32& Pool=Cell ? Runner.SpareCharge : Runner.Charge;
        auto* Item=FieldEquipment.FindByPredicate([&](const FPryorsFieldItem& Entry)
            { return Entry.Cell==Cell && Entry.Kind==WeaponBase+Design; });
        uint8& Level=Cell ? Runner.SecondaryLevel : Runner.PrimaryLevel;
        if (Item && Item->bAdminSample) Runner.AdminWeaponSlots|=uint8(1<<Cell);
        else Runner.AdminWeaponSlots&=uint8(~(1<<Cell));
        if (!Item) { MagazineItem[Cell]=0; Level=0; continue; }
        const bool Changed=Level!=Item->Level;
        Level=Item->Level;
        if (Changed || MagazineItem[Cell]!=Item->Id)
        {
            const int32 Limit=PryorsFps::Magazine(Design,Level);
            MagazineItem[Cell]=Item->Id;
            Pool=Item->Loaded<0 ? Limit : FMath::Min(Item->Loaded,Limit);
        }
        Item->Loaded=Pool;
    }
}

void APryorsPlayerController::RestockFieldAmmo()
{
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game || !bFieldReady) return;
    for (const auto& Item : FieldEquipment)
    {
        if (!IsWeapon(Item.Kind)) continue;
        const uint8 Kind=AmmoOf(Item.Kind-WeaponBase);
        AddUnits(FieldPack,Kind,BoxUnits(Kind)-FieldReserve(Item.Kind-WeaponBase),true,[Game]{return Game->AllocateFieldItem();},FieldPackCells());
    }
    ForceNetUpdate();
}

bool APryorsPlayerController::TakeHome(APryorsCharacter& Runner,bool bMove,bool bHardcore)
{
    const bool bPrivateStandalone=bHardcore && GetWorld() && GetWorld()->GetNetMode()==NM_Standalone;
    if (!HasAuthority() || !bFieldReady) return true;
    const bool bCredentialsOnly=!UsesNotes() && !bPrivateStandalone;
    if (bCredentialsOnly && !UPryorsProgress::Of(GetWorld())) return true;
    SyncMagazines(Runner);
    // The rounds every visit starts with are free, so only the others are kept.
    int32 Free[AmmoCount]={};
    if (const auto* Identity=Runner.GetPlayerState<APryorsPlayerState>(); Identity && Identity->Profile!=PryorsCity::Civil)
        for (const uint8 Design : {StartRifle,StartPistol}) Free[AmmoOf(Design)-AmmoBase]+=BoxUnits(AmmoOf(Design));
    auto Home=Wallet;
    // The local pouch remains at home for this operation.
    TMap<int32,int32> Taken;
    bool bVest=false;
    for (const auto* Items : {&FieldPack,&FieldPouch,&FieldEquipment})
        for (auto Item : *Items)
        {
            if (Item.bAdminSample || Item.bPersonal || !PryorsHomeStore::Keeps(Item.Kind)) continue;
            // Online weapons and credits have separate service records. Only the
            // carried list survives in this wallet, even when a house is owned.
            if (bCredentialsOnly)
            {
                if (!IsPortoCredential(Item.Kind)) continue;
                if (!PryorsHomeStore::StoreCargo(Home,Item)) return false;
                Taken.Add(Item.Id,Item.Count);
                continue;
            }
            if (IsAmmo(Item.Kind))
            {
                int32& Left=Free[Item.Kind-AmmoBase];
                const int32 Part=FMath::Min(Left,Item.Count);
                Left-=Part;
                Item.Count-=Part;
                if (!Item.Count) continue;
            }
            if (Items==&FieldEquipment && IsVest(Item.Kind))
            {
                Item.StoredArmor=Runner.Armor;
                bVest=true;
            }
            if (!PryorsHomeStore::Arrive(Home,Item)) return false;
            Taken.Add(Item.Id,Item.Count);
        }
    const bool bStoreChanged=!Taken.IsEmpty() || bPrivateStandalone;
    if (!bMove || !bStoreChanged) return true;
    if (bPrivateStandalone && !Home.Save()) return false;
    // A host stays in the city after a sale, so nothing may exist twice.
    for (auto* Items : {&FieldPack,&FieldPouch,&FieldEquipment})
        Items->RemoveAll([&](FPryorsFieldItem& Item)
        {
            const int32* Part=Taken.Find(Item.Id);
            if (!Part || (Item.Count-=*Part)>0) return false;
            for (int32& Key : FieldShortcuts) if (Key==Item.Id) Key=0;
            return true;
        });
    if (bVest) Runner.SetPlateVest(0,true);
    Wallet=MoveTemp(Home);
    FieldDefaultWeapon(Runner);
    ForceNetUpdate();
    return true;
}

TArray<FPryorsFieldItem> APryorsPlayerController::OnlineWeapons()
{
    TArray<FPryorsFieldItem> Guns;
    if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) SyncMagazines(*Runner);
    const auto Add=[&](const TArray<FPryorsFieldItem>& Items)
    {
        for (const auto& Item : Items)
            if (!Item.bAdminSample && !Item.bPersonal && PryorsFieldGrid::IsWeapon(Item.Kind)) Guns.Add(Item);
    };
    Add(FieldEquipment);
    Add(FieldPack);
    Add(FieldPouch);
    for (const auto& Room : Wallet.Rooms) Add(Room);
    return Guns;
}

bool APryorsPlayerController::OpenHomePack(bool bHardcore)
{
    auto& Packed=Wallet.Rooms[PryorsCity::FBase::Backpack];
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    const bool bPrivateStandalone=bHardcore && Game && GetWorld()->GetNetMode()==NM_Standalone;
    if (!Game || !HasAuthority()) return false;
    if ((!bPrivateStandalone && !bHasBase && !APryorsGameState::Peaceful(GetWorld())) || Packed.IsEmpty()) return true;
    const bool CargoOnly=!UsesNotes() && !bPrivateStandalone && !UPryorsProgress::Of(GetWorld());
    const int32 Before=Packed.Num();
    Packed.RemoveAll([&](const FPryorsFieldItem& Item)
    {
        if (CargoOnly && !PryorsHomeStore::IsCargo(Item.Kind)) return false;
        if (StackLimit(Item.Kind)>1)
            return AddUnits(FieldPack,Item.Kind,Item.Count,false,[Game]{return Game->AllocateFieldItem();},FieldPackCells());
        auto Out=Item;
        Out.Id=Game->AllocateFieldItem();
        return Insert(FieldPack,Out,INDEX_NONE,FieldPackCells());
    });
    // From here on these objects are at risk like any other. Saved at once, so they are never in two places.
    if (Packed.Num()!=Before)
    {
        if (bPrivateStandalone)
        {
            if (!Wallet.Save()) return false;
            PryorsCity::FBase Current;
            if (!Current.Load()) return false;
            Wallet=MoveTemp(Current);
        }
        else Statement(Wallet.Encode(),-2,0);
    }
    return true;
}

bool APryorsPlayerController::GrantFieldPouch(int32 Pouch)
{
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game || !bFieldReady || Pouch<0 || Pouch>=PouchCount) return false;
    if (!AddUnits(FieldPack,uint8(PouchBase+Pouch),1,false,[Game]{return Game->AllocateFieldItem();},FieldPackCells())) return false;
    ForceNetUpdate();
    return true;
}

int32 APryorsPlayerController::FieldPouchSpaces() const
{
    const auto* Worn=FieldEquipment.FindByPredicate([](const FPryorsFieldItem& Item){ return IsPouch(Item.Kind); });
    return Worn ? PouchSpaces(Worn->Kind) : 0;
}

int32 APryorsPlayerController::FieldPackCells() const
{
    const auto* Identity=GetPlayerState<APryorsPlayerState>();
    return PryorsTrade::PackCells(HasAuthority() ? Wallet.Pack : Identity ? Identity->MarketPack : 0);
}

// The pouch is a row of spaces, limited by the pouch worn. What is inside belongs to the pouch, not to the wallet.
int32 APryorsPlayerController::MoveToFieldPouch(APryorsCharacter& Runner,TArray<FPryorsFieldItem>& Source,
    FPryorsFieldItem Item,int32 Cell)
{
    const int32 Spaces=FieldPouchSpaces();
    const bool bInside=&Source==&FieldPouch;
    if (!Spaces) return 0;
    if (!FitsPouch(Item.Kind) || (Item.Kind==Cash && !UsesNotes() && MirroredPack<0)) return 0;
    if (Cell<INDEX_NONE || Cell>=Spaces || (bInside && Cell==INDEX_NONE)) return 0;
    const auto* Current=Find(Source,Item.Id);
    if (!Current || !(*Current==Item) || Item.Count<1 || Item.Count>StackLimit(Item.Kind) ||
        !FitsPouchLimits(FieldPouch,Spaces) || (!bInside && Find(FieldPouch,Item.Id))) return 0;
    const bool bOwned=Item.bPersonal;
    const int32 Whole=Item.Count;
    if (bOwned && PryorsTrade::Amount(Wallet.Carry,Item.Kind)<Whole) return 0;
    Item.bPersonal=false;
    int32 Into=0;
    for (int32 Stack=FindPouchStack(FieldPouch,Item,Cell);Stack!=INDEX_NONE && Item.Count;
        Stack=Cell==INDEX_NONE ? FindPouchStack(FieldPouch,Item) : INDEX_NONE)
    {
        const int32 Added=FMath::Min<int32>(Item.Count,StackLimit(Item.Kind)-FieldPouch[Stack].Count);
        FieldPouch[Stack].Count+=Added;
        Item.Count-=Added;
        Into=FieldPouch[Stack].Id;
    }
    const bool bJoined=Item.Count<Whole;
    if (bJoined)
    {
        if (Item.Count) Find(Source,Item.Id)->Count=Item.Count;
        else
        {
            // The key follows the units to the stack that took them.
            const int32 Key=FieldShortcuts.Contains(Into) ? 0 : Into;
            for (int32& Slot : FieldShortcuts) if (Slot==Item.Id) Slot=Key;
            Remove(Source,Item.Id);
        }
    }
    int32 Left=Item.Count;
    if (Left && (!bJoined || Cell==INDEX_NONE))
    {
        if (PlaceInPouch(FieldPouch,Spaces,Item,Cell))
        {
            if (!bInside) Remove(Source,Item.Id);
            Left=0;
        }
        else if (!bJoined)
            return 0;
    }
    if (bOwned && Whole>Left)
    {
        Wallet.Carry-=PryorsTrade::Unit(Item.Kind)*(Whole-Left);
        Statement(Wallet.Encode(),-2,0);
    }
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(Runner);
    ForceNetUpdate();
    return Left || !Find(FieldPouch,Item.Id) ? Into : Item.Id;
}

void APryorsPlayerController::ExpireAdminWeapons(APryorsCharacter& Runner)
{
    if (!HasAuthority() || !bFieldReady) return;
    const auto Sample=[](const FPryorsFieldItem& Item){return Item.bAdminSample;};
    if (!FieldPack.ContainsByPredicate(Sample) && !FieldEquipment.ContainsByPredicate(Sample)) return;
    SyncMagazines(Runner);
    for (auto& Key:FieldShortcuts)
        if (const auto* Item=Find(FieldPack,Key); Item && Item->bAdminSample) Key=0;
    FieldPack.RemoveAll(Sample);
    for (auto& Slot:FieldEquipment)
    {
        if (!Slot.bAdminSample) continue;
        const int32 Cell=Slot.Cell;
        // Seizure clears the pack. Never rescue an unrelated weapon in place of the original.
        const auto* Own=Find(FieldPack,Slot.DisplacedWeaponId);
        if (Own && (!IsWeapon(Own->Kind) || IsPistol(Own->Kind)!=(Cell==1))) Own=nullptr;
        for (auto& Key:FieldShortcuts) if (Key==Slot.Id) Key=Own ? Own->Id : 0;
        if (!Own) continue;
        Slot=*Own;
        Slot.Cell=Cell;
        Remove(FieldPack,Slot.Id);
        Runner.SelectDesign(Slot.Kind-WeaponBase);
    }
    FieldEquipment.RemoveAll(Sample);
    FieldDefaultWeapon(Runner);
    if (!FieldOwnsDesign(Runner.DesignIndex())) Runner.bHolstered=true;
    SyncMagazines(Runner);
    Runner.ForceNetUpdate();
    ForceNetUpdate();
}

void APryorsPlayerController::ClearFieldLoot(APryorsCharacter* Runner,bool bDrop,bool bDeath,bool bHardcore)
{
    if (!HasAuthority() || !bFieldReady) return;
    const bool bPrivateStandalone=bHardcore && GetWorld() && GetWorld()->GetNetMode()==NM_Standalone;
    if (Runner && bDeath && bDrop) SyncFieldPack(*Runner);
    if (Runner) SyncMagazines(*Runner);
    TArray<FPryorsFieldItem> Loss;
    // Catalogue weapons keep their temporary identity even in a dropped bag.
    const auto ForgetTrial=[this](const FPryorsFieldItem& Item)
    {
        for (int32& Key : FieldShortcuts) if (Key==Item.Id) Key=0;
    };
    for (const auto& Item : FieldPack)
    {
        if (Item.Kind==Case || (Item.bPersonal && !bDeath)) continue;
        if (Item.bPersonal && !Item.bAdminSample && IsTrialWeapon(Item.Kind)) ForgetTrial(Item);
        else Loss.Add_GetRef(Item).bPersonal=Item.bAdminSample;
    }
    const auto LoseMount=[bDeath,bDrop](const FPryorsFieldItem& Item)
    {
        return !IsPouch(Item.Kind) && (bDeath ? bDrop : !Item.bPersonal);
    };
    for (const auto& Item : FieldEquipment)
        if (LoseMount(Item))
        {
            if (Item.bPersonal && !Item.bAdminSample && IsTrialWeapon(Item.Kind)) { ForgetTrial(Item); continue; }
            FPryorsFieldItem Dropped=Item;
            Dropped.bPersonal=Item.bAdminSample;
            if (Runner && IsVest(Item.Kind)) Dropped.StoredArmor=Runner->Armor;
            Dropped.Cell=HotbarCell;
            Loss.Add(Dropped);
        }
    // The worn pack lives in the wallet, outside the equipment grid.
    const bool bDropPack=bDeath && bDrop && Wallet.Pack>=PryorsTrade::Duffel2 && Wallet.Pack<=PryorsTrade::Duffel5;
    if (bDropPack)
    {
        auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
        if (!Game) return;
        Loss.Add_GetRef(NewItem(*Game,uint8(Wallet.Pack))).Cell=HotbarCell;
    }
    if (bDrop && Runner && !Loss.IsEmpty())
    {
        // Repack preserves all fields and never merges stacks. Give unplaced items
        // an out-of-grid address so they participate like any other overflow.
        for (auto& Item : Loss) if (Item.Cell==HotbarCell) Item.Cell=HotbarCell-1;
        int32 Cells=Capacity;
        while (!Repack(Loss,Cells))
        {
            Cells+=Columns;
            if (!ensure(Cells<HotbarCell)) return;
        }
        const FVector Origin=Runner->GetActorLocation();
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(FieldDropFloor),false,Runner);
        FHitResult Floor;
        const bool bGround=GetWorld()->LineTraceSingleByChannel(Floor,Origin,Origin-FVector(0,0,10000),ECC_WorldStatic,Trace);
        auto* Bag=APryorsFieldCache::Create(*GetWorld(),APryorsFieldCache::Person,
            bGround ? FVector(Floor.ImpactPoint) : Origin,PlayerState ? PlayerState->GetPlayerName() : TEXT("Operator"),Loss,
            FRotationMatrix::MakeFromZX(bGround ? FVector(Floor.ImpactNormal) : FVector::UpVector,Runner->GetActorForwardVector()).Rotator());
        if (!ensure(Bag)) return;
        Bag->BagCells=uint8(Cells);
    }
    if (bDeath)
    {
        // Seizure takes the backpack contents. Only a fatal drop also takes worn gear.
        Wallet.Carry=0;
        FieldPack.RemoveAll([](const FPryorsFieldItem& Item){ return Item.Kind!=Case; });
        if (bDrop) Wallet.Vest=0;
        if (bDropPack)
        {
            Wallet.Owned&=~(1<<Wallet.Pack);
            Wallet.Pack=0;
            if (auto* Identity=GetPlayerState<APryorsPlayerState>())
            {
                Identity->MarketPack=0;
                Identity->ForceNetUpdate();
            }
        }
        SyncLocalNotes();
        if (bPrivateStandalone)
        {
            if (!Wallet.Save()) UE_LOG(LogTemp,Error,TEXT("PRYORS_HARDCORE gear loss could not save the local profile"));
        }
        else if (!PryorsArena::Active(GetWorld())) Statement(Wallet.Encode(),-2,0);
    }
    for (int32& Key : FieldShortcuts) if (Find(Loss,Key)) Key=0;
    // A sale or a new job takes the goods, not the ammunition or a spare pouch. Only a knockout drops them.
    FieldPack.RemoveAll([bDrop](const FPryorsFieldItem& Item)
        { return !Item.bPersonal && (bDrop || (!IsAmmo(Item.Kind) && !IsPouch(Item.Kind) && Item.Kind!=PoliceFile)); });
    if (Runner && FieldEquipment.ContainsByPredicate([&](const FPryorsFieldItem& Item)
        { return LoseMount(Item) && IsVest(Item.Kind); }))
        Runner->SetPlateVest(0,true);
    FieldEquipment.RemoveAll(LoseMount);
    FieldApplying=0;
    if (Runner) FieldDefaultWeapon(*Runner);
    ForceNetUpdate();
}

void APryorsPlayerController::FieldDefaultWeapon(APryorsCharacter& Runner)
{
    const int32 Current=Runner.DesignIndex();
    if (FieldOwnsDesign(uint8(Current))) return;
    if (const auto* Weapon=FieldEquipment.FindByPredicate([](const FPryorsFieldItem& Item){return IsWeapon(Item.Kind);}))
        Runner.SelectDesign(Weapon->Kind-WeaponBase);
}

void APryorsPlayerController::ServerFieldDelete_Implementation(int32 Request,int32 ItemId)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!ItemId || Request!=FieldAuthorityRequest || !FieldAuthorityMode || !Runner || Runner->Out() ||
        Runner->Surrendered() || Runner->InCustody() || bVaultRejected || !bFieldReady || !Bay(GetWorld(),AdminMode())) return;
    SyncFieldPack(*Runner);
    SyncMagazines(*Runner);
    auto* Source=Find(FieldPack,ItemId) ? &FieldPack : Find(FieldEquipment,ItemId) ? &FieldEquipment :
        Find(FieldPouch,ItemId) ? &FieldPouch : nullptr;
    if (!Source) return;
    const auto Item=*Find(*Source,ItemId);
    if (Source==&FieldEquipment && IsPouch(Item.Kind) && Units(FieldPouch,Cash)) return;
    const bool Worn=Source==&FieldEquipment;
    if (FieldApplying==ItemId)
    {
        Applying=FieldApplying=0;
        Runner->ConsumeEnd=0;
    }
    if (Item.Kind==Case)
    {
        if (auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>()) Game->RecoverInventoryCase(Runner);
    }
    if (Item.bPersonal)
    {
        if (Item.Kind==Silk && Cloth) --Cloth;
        else if (Item.Kind==Watch && Watches) --Watches;
        else if (Item.Kind>=PryorsTrade::FirstStock && Item.Kind<PryorsTrade::Count)
        {
            const int32 UnitsHeld=PryorsTrade::Amount(Wallet.Carry,Item.Kind);
            Wallet.Carry-=PryorsTrade::Unit(Item.Kind)*FMath::Min<int32>(UnitsHeld,Item.Count);
        }
    }
    Remove(*Source,ItemId);
    for (int32& Slot : FieldShortcuts) if (Slot==ItemId) Slot=0;
    if (IsUtility(Item.Kind) && Runner->Utility==Item.Kind-UtilityBase+1) Runner->ServerUtility(0);
    if (Worn && IsPouch(Item.Kind))
    {
        // Keep overflow available when another pouch is equipped.
        for (int32 I=FieldPouch.Num()-1;I>=0;--I)
            if (Insert(FieldPack,FieldPouch[I],INDEX_NONE,FieldPackCells())) FieldPouch.RemoveAt(I);
    }
    if (Worn && IsVest(Item.Kind))
    {
        Wallet.Vest=0;
        Runner->SetPlateVest(0,true);
    }
    if (Worn && IsWeapon(Item.Kind) && Runner->DesignIndex()==Item.Kind-WeaponBase)
    {
        Runner->bHolstered=true;
        Runner->ReloadUntil=Runner->EquipUntil=0;
        FieldDefaultWeapon(*Runner);
        Runner->ForceNetUpdate();
    }
    Statement(Wallet.Encode(),-2,0);
    ForceNetUpdate();
}

// No client ever asks with this number, so its window stays closed.
static constexpr int32 QuietRequest=-1;

void APryorsPlayerController::ServerRecords_Implementation(APryorsRecords* Cabinet,bool bDown)
{
    if (Cabinet && (!bDown || (!FieldAuthorityMode && !OpeningFurniture.IsValid()))) Cabinet->Hold(*this,bDown);
}

void APryorsPlayerController::ServerEmptyShelf_Implementation(APryorsFieldCache* Shelf,int32 ProductId)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Runner || !CanReachNow(*Runner) || !Shelf || !Shelf->InSight() || Shelf->Stock.IsEmpty() || FieldAuthorityMode ||
        Runner->Surrendered() || Runner->InCustody() ||
        !Shelf->CanReach(*Runner) || (Shelf->IsCart() && Runner->GetVelocity().Size()>PryorsLootReveal::DragMoves)) return;
    const auto* Display=Cast<APryorsJewelleryCase>(Shelf);
    if (Display && Display->RequiredKey && !PryorsFieldGrid::Units(FieldPack,Display->RequiredKey))
    {
        if (const auto* Key=PryorsPortoKeys::Find(Display->RequiredKey)) CityNotice(Key->Missing,true);
        return;
    }
    // What will really go, tried on a copy of the backpack in the same order. The gesture lasts as long as these objects ask for.
    const bool bThief=PryorsRoles::CanRob(*Runner);
    bool bForbidden=false;
    const int32 Limit=Shelf->PickupSize();
    int32 Picked=0;
    auto Pack=FieldPack;
    TArray<int32> Plan;
    TArray<int32> Targets;
    int32 Money=PryorsCashRules::Grab;
    if (Shelf->IsProductDisplay())
    {
        if (!ProductId || !Shelf->FindShown(ProductId) || !Shelf->ReachProduct(*Runner,ProductId)) return;
        Targets.Add(ProductId);
    }
    else Targets=Shelf->Sweep(Runner->LeftHold());
    for (const int32 Id:Targets)
    {
        // Decoration needs no room.
        if (Id<0) { Plan.Add(Id); continue; }
        if (Picked>=Limit) break;
        const auto* Lying=Find(Shelf->Stock,Id);
        if (!Lying) continue;
        auto Item=*Lying;
        if (!bThief && IsValuable(Item.Kind)) { bForbidden=true; continue; }
        // Larger cash stacks stay on display until the next pickup.
        if (Item.Kind==Cash)
        {
            Item.Count=FMath::Min(Item.Count,Money);
            if (!Item.Count) continue;
        }
        const int32 Portion=Item.Count;
        // Something smaller may still fit.
        if (FirstFit(Pack,Item,0,FieldPackCells())==INDEX_NONE)
        {
            int32 Room=0;
            for (const auto& Entry:Pack)
                if (Entry.Cell!=HotbarCell && Entry.Kind==Item.Kind && Entry.bPersonal==Item.bPersonal)
                    Room+=FMath::Max(0,StackLimit(Entry.Kind)-Entry.Count);
            if (Room<Item.Count) continue;
        }
        for (int32 Stack=FindStack(Pack,Item);Stack!=INDEX_NONE && Item.Count;Stack=FindStack(Pack,Item))
        {
            const int32 Added=FMath::Min<int32>(Item.Count,StackLimit(Item.Kind)-Pack[Stack].Count);
            Pack[Stack].Count+=Added;
            Item.Count-=Added;
        }
        if (Item.Count) Insert(Pack,Item,INDEX_NONE,FieldPackCells());
        if (Item.Kind==Cash) Money-=Portion;
        ++Picked;
        Plan.Add(Id);
    }
    if (!Picked)
    {
        CityNotice(bForbidden ? TEXT("Only the thief can collect valuables to extract") : TEXT("The item does not fit there"),true);
        return;
    }
    const TGuardValue<bool> CheckingDisplay(bShelfQuiet,true);
    ServerFieldAccess_Implementation(QuietRequest,Mode(EMode::Loot),Shelf);
    const bool bAllowed=FieldAuthorityMode==Mode(EMode::Loot) && FieldTarget.Get()==Shelf;
    ServerFieldAccess_Implementation(QuietRequest,0,nullptr);
    if (!bAllowed) return;
    // Asked during the gesture, it is one more stroke of it, so asking often never makes it faster.
    BeginReach(*Runner);
    EmptyingShelf=Shelf;
    ShelfRunner=Runner;
    ShelfPlan=MoveTemp(Plan);
    ShelfNext=0;
    ShelfCash=PryorsCashRules::Grab;
    TArray<uint8> Kinds;
    // Each accepted request is one hand contact, regardless of the number of items.
    for (const int32 Id:ShelfPlan)
        if (const auto* Lying=Find(Shelf->Stock,Id)) { Kinds.Add(Lying->Kind); break; }
    Runner->ShowSweep(1,Shelf->IsCart(),Kinds);
    AwaitShelf();
}

// Each object leaves as the hand gets to it.
void APryorsPlayerController::AwaitShelf()
{
    const double Wait=ShelfSince+PryorsLootReveal::ShelfContact(ShelfNext,ShelfPlan.Num())+
        ShelfTurn*PryorsLootReveal::ReachCycle-ShelfRunner->Clock();
    GetWorldTimerManager().SetTimer(ShelfTimer,this,&APryorsPlayerController::AdvanceShelf,FMath::Max(.001f,float(Wait)),false);
}

void APryorsPlayerController::ReleaseShelf()
{
    GetWorldTimerManager().ClearTimer(ShelfTimer);
    EmptyingShelf.Reset();
    ShelfRunner.Reset();
    ShelfPlan.Reset();
}

void APryorsPlayerController::AdvanceShelf()
{
    auto* Shelf=EmptyingShelf.Get();
    auto* Runner=ShelfRunner.Get();
    const auto Interrupt=[&]()
    {
        if (Runner) Runner->StopSweep();
        ShelfSince=-1;
        ReleaseShelf();
    };
    // Walking away, a shot, the inventory or another piece of furniture ends it. What was taken stays taken.
    if (!Shelf || !Runner || GetPawn()!=Runner || Runner->Out() || Runner->Downed() || Runner->Surrendered() || FieldAuthorityMode || !ShelfPlan.IsValidIndex(ShelfNext) ||
        OpeningFurniture.IsValid() || Runner->ShotAge()<Runner->Clock()-ShelfSince || !Shelf->CanReach(*Runner) ||
        (Shelf->IsCart() && Runner->GetVelocity().Size()>PryorsLootReveal::DragMoves))
    {
        Interrupt();
        return;
    }
    const int32 Id=ShelfPlan[ShelfNext++];
    if (Id<0) Shelf->Undress(APryorsFieldCache::BoardOf(Id));
    // Somebody else may have been quicker.
    else if (Find(Shelf->Stock,Id))
    {
        if (Shelf->IsProductDisplay() && !Shelf->ReachProduct(*Runner,Id)) { Interrupt(); return; }
        // The same steps as the window, in one go: reach, permission, alarm, space and records.
        const TGuardValue<bool> Hush(bShelfQuiet,true);
        ServerFieldAccess_Implementation(QuietRequest,Mode(EMode::Loot),Shelf);
        const bool bAllowed=FieldAuthorityMode==Mode(EMode::Loot) && FieldTarget.Get()==Shelf;
        if (bAllowed)
        {
            const auto* Lying=Find(Shelf->Stock,Id);
            const auto* Display=Cast<APryorsJewelleryCase>(Shelf);
            const uint8 Required=Display ? Display->RequiredKey : 0;
            const int32 KeyIndex=Required ? FieldPack.IndexOfByPredicate([Required](const FPryorsFieldItem& Entry)
                { return Entry.Kind==Required && Entry.Count==1; }) : INDEX_NONE;
            auto* Reserves=Required ? GetWorld()->GetSubsystem<UPryorsPortoLoot>() : nullptr;
            if (Required && (!Reserves || KeyIndex==INDEX_NONE || !Lying || Lying->Kind!=Display->TableKind))
            {
                ServerFieldAccess_Implementation(QuietRequest,0,nullptr);
                Interrupt();
                return;
            }
            const int32 KeyId=Required ? FieldPack[KeyIndex].Id : 0;
            const bool bCash=Lying && Lying->Kind==Cash;
            const int32 Whole=Lying ? Lying->Count : 0,Part=bCash ? FMath::Min(Whole,ShelfCash) : Whole;
            if (bCash) ShelfCash-=Part;
            if (Part==Whole) ServerFieldMove_Implementation(QuietRequest,Id,uint8(EZone::Pack),INDEX_NONE);
            else if (Part) SplitFieldItem(QuietRequest,Id,uint8(EZone::Pack),INDEX_NONE,Part);
            // Both the transfer and the lock change run synchronously on the
            // authority. The card stays in the bag until this exact ID arrives.
            if (Required && !Find(Shelf->Stock,Id) && Find(FieldPack,Id))
            {
                Remove(FieldPack,KeyId);
                for (int32& Shortcut:FieldShortcuts) if (Shortcut==KeyId) Shortcut=0;
                Reserves->UnlockReserve(Required);
                CityNotice(TEXT("Reserve unlocked"));
                ForceNetUpdate();
            }
            if (Shelf->Stock.IsEmpty() && Shelf->FurnitureState!=2) Shelf->SetFurnitureState(2);
        }
        Shelf->Expose();
        ServerFieldAccess_Implementation(QuietRequest,0,nullptr);
        if (!bAllowed) { Interrupt(); return; }
    }
    if (ShelfPlan.IsValidIndex(ShelfNext)) { AwaitShelf(); return; }
    ReleaseShelf();
}

// Inspect the committed transfer once, outside recursive equipment moves and swap rollback.
void APryorsPlayerController::ReportFieldTake(const TArray<FPryorsFieldItem>& Before,const TArray<FPryorsFieldItem>& After)
{
    for (const auto& Entry:Before)
    {
        const auto* Left=Find(After,Entry.Id);
        const int32 Taken=Entry.Count-(Left ? Left->Count : 0);
        if (Taken>0) ClientPickup(Entry.Kind,Taken,Entry.Level);
    }
}

void APryorsPlayerController::ServerFieldMove_Implementation(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell)
{
    auto* Bag=Cast<APryorsFieldCache>(FieldTarget.Get());
    const bool bTaking=Bag && Bag->Kind==APryorsFieldCache::Person && Find(Bag->Stock,ItemId);
    const auto* Outside=FieldAuthorityMode>Mode(EMode::Player) ? Stock(FieldTarget.Get()) : nullptr;
    TArray<FPryorsFieldItem> Before;
    const bool bExternalSource=Outside && Find(*Outside,ItemId);
    if (Outside && bExternalSource!=(RawZone==uint8(EZone::External))) Before=*Outside;
    int32 Received=MoveFieldItem(Request,ItemId,RawZone,Cell);
    if (!Received && Cell>=0) Received=SwapFieldItem(Request,ItemId,RawZone,Cell);
    if (Received && !Before.IsEmpty()) ReportFieldTake(Before,*Outside);
    if (Received) SyncLocalNotes();
    if (Request!=QuietRequest && Request==FieldAuthorityRequest && FieldAuthorityMode)
        ClientFieldResult(Request,Received ? Received : ItemId,Received!=0);
    // Inspect the committed transaction only. Split always leaves a remainder.
    if (bTaking && Bag->Stock.IsEmpty())
    {
        for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
        {
            auto* Viewer=Cast<APryorsPlayerController>(It->Get());
            if (!Viewer || Viewer->FieldTarget.Get()!=Bag) continue;
            Viewer->ServerFieldAccess_Implementation(Viewer->FieldAuthorityRequest,0,nullptr);
            Viewer->ForceNetUpdate();
        }
        Bag->Destroy();
    }
}

int32 APryorsPlayerController::MoveFieldItem(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (Request!=FieldAuthorityRequest || !FieldAuthorityMode || !Runner || Runner->Out() ||
        Runner->Surrendered() || Runner->InCustody() || bVaultRejected || !bFieldReady || !Bay(GetWorld(),AdminMode())) return 0;
    if (FieldAuthorityMode>Mode(EMode::Player) && !CanAccessFieldTarget(*Runner))
    {
        SyncFieldTarget(*Runner);
        return 0;
    }
    if (Applying && FieldApplying==ItemId) return 0;
    SyncFieldPack(*Runner);
    SyncMagazines(*Runner);
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
    auto* External=Stock(FieldTarget.Get());
    auto* Source=Find(FieldPack,ItemId) ? &FieldPack : Find(FieldEquipment,ItemId) ? &FieldEquipment :
        Find(FieldPouch,ItemId) ? &FieldPouch : External && Find(*External,ItemId) ? External : nullptr;
    if (!Source) return 0;
    auto* Searched=Cast<APryorsFieldCache>(FieldTarget.Get());
    if (Source==External && Searched && Searched->IsHidden(ItemId)) return 0;
    FPryorsFieldItem Item=*Find(*Source,ItemId);
    if (Item.bAdminSample && (Item.SampleOwner.Get()!=this || !AdminMode() || SavedAdminSession())) return 0;
    const uint8 LootKind=Item.Kind;
    const int32 LootCount=Item.Count;
    if (Source==&FieldEquipment && IsVest(Item.Kind)) Item.StoredArmor=Runner->Armor;
    const EZone Zone=static_cast<EZone>(RawZone);
    if (BlockHomeCash(*this,Source==External || Zone==EZone::External,Item.Kind==Cash)) return 0;
    if (FieldAuthorityMode==Mode(EMode::ArenaSafe) && Zone==EZone::External)
    {
        auto* Room=GetWorld()->GetGameState<APryorsGameState>();
        if (!Room || Source!=&FieldPack || Item.Kind!=Cash || Item.bPersonal || Item.Count<=0 ||
            Item.Count>CashStack || Runner->ArenaBank>MAX_int32-Item.Count || !CanAccessFieldTarget(*Runner)) return 0;
        FieldPack.RemoveAll([ItemId](const FPryorsFieldItem& Stack){return Stack.Id==ItemId;});
        for (int32& Key:FieldShortcuts) if (Key==ItemId) Key=0;
        Runner->ArenaBank+=Item.Count;
        if (auto* Scores=Runner->GetPlayerState<APryorsPlayerState>())
        {
            Scores->ArenaDeposited=Runner->ArenaBank;
            Scores->ForceNetUpdate();
        }
        Runner->ForceNetUpdate();
        ForceNetUpdate();
        if (Runner->ArenaBank>=1000000)
        {
            Room->ArenaWinningCash=Runner->ArenaBank;
            Room->ArenaWinner=PlayerState ? PlayerState->GetPlayerName() : FString();
            if (Room->ArenaWinner.IsEmpty()) Room->ArenaWinner=TEXT("FFA");
            Room->bPeaceful=true;
            Room->ForceNetUpdate();
            for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
                It->GameHasEnded(It->GetPawn(),*It==this);
        }
        return ItemId;
    }
    // Whatever really leaves the drawer shows the hand collecting it. The hotbar goes through the backpack move above.
    const bool bFromDrawer=Source==External && Zone!=EZone::External && Zone!=EZone::Hotbar && Searched;
    ON_SCOPE_EXIT
    {
        if (Searched && LootKind==PoliceFile) Searched->ShowFolder();
        if (!bFromDrawer || bShelfQuiet) return;
        const auto* Left=Find(*External,ItemId);
        if (!Left || Left->Count<LootCount) Runner->ShowLoot(LootKind);
    };
    if (Source==External && (IsValuable(Item.Kind) || Item.Kind==Case))
    {
        const auto* Identity=Runner->GetPlayerState<APryorsPlayerState>();
        if (!Identity || !PryorsRoles::CanRob(*Runner))
            return 0;
    }

    bool Reported=false;
    // A part taken from a stack still answers for the loot of that stack.
    const int32 SourceId=FieldOrigin ? FieldOrigin : ItemId;
    const auto Transferred=[&,this,Kind=Item.Kind](int32 Count,int32 IntoId,bool Withdraw)
    {
        if (Count<=0) return;
        auto* Missions=FindComponentByClass<UHeistMissions>();
        int32 Original=0;
        if (Withdraw)
        {
            if (auto* Box=Cast<APryorsFieldCache>(FieldTarget.Get()))
                if (auto* Home=Cast<APryorsHouse>(Box->GetOwner()))
                {
                    if (!Reported) Home->Crime(*Runner,true);
                    if (PryorsPortoKeys::Find(Kind))
                        if (auto* Reserves=GetWorld()->GetSubsystem<UPryorsPortoLoot>())
                            Reserves->ClaimKey(*Box,SourceId);
                    if (int32* Left=Home->OriginalUnits.Find(SourceId); Left && *Left>0)
                    {
                        Original=FMath::Min(Count,*Left);
                        *Left-=Original;
                        if (auto* Dossier=UPryorsCaseWatch::Of(this)) Dossier->Took(*Home,*Box,Kind);
                        if (Missions && Home->SiteId<BayHeists::SiteCount)
                            Missions->Record(Home->SiteId,Kind,Original,IsValuable(Kind) ? Describe(Kind).Value*Original : 0,SourceId,IntoId);
                    }
                }
            Reported=true;
        }
        if (Missions && IntoId!=SourceId && Count>Original) Missions->MoveUnits(SourceId,IntoId,Count-Original);
    };
    if (Zone==EZone::Pouch)
    {
        auto* Box=Source==External ? Cast<APryorsFieldCache>(FieldTarget.Get()) : nullptr;
        if (Box && Box->HeistSite==37) return 0;
        const auto Before=FieldPouch;
        const int32 Received=MoveToFieldPouch(*Runner,*Source,Item,Cell);
        for (const auto& Entry:FieldPouch)
        {
            if (Entry.Kind!=Item.Kind) continue;
            const auto* Previous=Before.FindByPredicate([&](const auto& Old){return Old.Id==Entry.Id;});
            Transferred(Entry.Count-(Previous ? Previous->Count : 0),Entry.Id,Box && Box->FurnitureIndex!=INDEX_NONE);
        }
        return Received;
    }

    if (Zone==EZone::Hotbar)
    {
        if (Item.Kind==Case) return 0;
        const int32 BoundId=FieldShortcuts.IsValidIndex(Cell) ? FieldShortcuts[Cell] : 0;
        if (Source==External)
        {
            if (auto* BoundPack=BoundId ? Find(FieldPack,BoundId) : nullptr;
                BoundPack && BoundPack->Kind==Item.Kind && !BoundPack->bPersonal && BoundPack->Count<StackLimit(Item.Kind))
            {
                const auto* Box=Cast<APryorsFieldCache>(FieldTarget.Get());
                const bool FromHouse=Box && Box->FurnitureIndex!=INDEX_NONE;
                const int32 Added=FMath::Min<int32>(Item.Count,StackLimit(Item.Kind)-BoundPack->Count);
                BoundPack->Count+=Added;
                Item.Count-=Added;
                Transferred(Added,BoundPack->Id,FromHouse || IsValuable(Item.Kind));
                if (Item.Count) Find(*External,ItemId)->Count=Item.Count;
                else Remove(*External,ItemId);
                SyncFieldTarget(*Runner);
                ForceNetUpdate();
                return BoundPack->Id;
            }
            if (!CanTakeToShortcut(FieldShortcuts,FieldPack,Item,Cell,FieldPackCells())) return 0;
            const int32 TakenId=MoveFieldItem(Request,ItemId,uint8(EZone::Pack),INDEX_NONE);
            const auto* Taken=TakenId ? Find(FieldPack,TakenId) : nullptr;
            if (!Taken) return 0;
            if (FieldShortcuts.IndexOfByKey(TakenId)==Cell) return TakenId;
            Item=*Taken;
            ItemId=Item.Id;
            Source=&FieldPack;
        }
        const int32 Previous=FieldShortcuts.IndexOfByKey(ItemId);
        if (Cell==INDEX_NONE)
        {
            if (Previous==INDEX_NONE) return 0;
            if (auto* Held=Find(FieldPack,ItemId))
            {
                const int32 Free=FirstFit(FieldPack,*Held,ItemId,FieldPackCells());
                if (Free==INDEX_NONE) return 0;
                Held->Cell=uint8(Free);
            }
            FieldShortcuts[Previous]=0;
        }
        else
        {
            if (!CanBindShortcut(FieldShortcuts,FieldCarried(),FieldEquipment,Item,Cell)) return 0;
            if (BoundId && BoundId!=ItemId)
            {
                if (auto* BoundPack=Find(FieldPack,BoundId);
                    BoundPack && BoundPack->Kind==Item.Kind && BoundPack->Count<StackLimit(Item.Kind) &&
                    ((Source==&FieldPack && BoundPack->bPersonal==Item.bPersonal) || (Source==&FieldPouch && !BoundPack->bPersonal)))
                {
                    const int32 Added=FMath::Min<int32>(Item.Count,StackLimit(Item.Kind)-BoundPack->Count);
                    BoundPack->Count+=Added;
                    Item.Count-=Added;
                    Transferred(Added,BoundPack->Id,false);
                    if (Item.Count) Find(*Source,ItemId)->Count=Item.Count;
                    else
                    {
                        if (Previous!=INDEX_NONE) FieldShortcuts[Previous]=0;
                        Remove(*Source,ItemId);
                    }
                    ForceNetUpdate();
                    return BoundPack->Id;
                }
                if (auto* BoundPouch=Find(FieldPouch,BoundId);
                    BoundPouch && BoundPouch->Kind==Item.Kind && BoundPouch->Count<StackLimit(Item.Kind))
                {
                    if (const int32 Joined=MoveToFieldPouch(*Runner,*Source,Item,BoundPouch->Cell)) return Joined;
                    return 0;
                }
            }
            if (Previous!=INDEX_NONE) Swap(FieldShortcuts[Previous],FieldShortcuts[Cell]);
            else
            {
                if (auto* Old=Find(FieldPack,FieldShortcuts[Cell]))
                {
                    if (Applying && FieldApplying==Old->Id) return 0;
                    const int32 Free=FirstFit(FieldPack,*Old,ItemId,FieldPackCells());
                    if (Free==INDEX_NONE) return 0;
                    Old->Cell=uint8(Free);
                }
                FieldShortcuts[Cell]=ItemId;
            }
            if (auto* Held=Find(FieldPack,ItemId)) Held->Cell=HotbarCell;
        }
        ForceNetUpdate();
        return ItemId;
    }

    const bool ExternalWeapon=Zone==EZone::Equipment && Source==External && IsWeapon(Item.Kind) &&
        (FieldAuthorityMode==Mode(EMode::Loot) || FieldAuthorityMode==Mode(EMode::Vehicle)) && Cell>=0;
    auto* Destination=Zone==EZone::Pack ? &FieldPack :
        Zone==EZone::Equipment && (FieldAuthorityMode==Mode(EMode::Player) || ExternalWeapon) ? &FieldEquipment :
        Zone==EZone::External ? External : nullptr;
    const auto RoomOf=[this,External](const TArray<FPryorsFieldItem>* Grid)
    {
        if (Grid==External && (FieldCargoSlots || FieldAuthorityMode==Mode(EMode::Vehicle))) return int32(FieldContainerCells);
        return Grid==&FieldPack ? FieldPackCells() : Grid==External ? FMath::Max(Capacity,int32(FieldContainerCells)) : Capacity;
    };
    const int32 Cells=RoomOf(Destination);
    const bool bCargo=Destination && Destination==External && Item.Kind==SpecialCargo &&
        (FieldAuthorityMode==Mode(EMode::Vehicle) || (Searched && Searched->Kind==APryorsFieldCache::VehicleCargo));
    if (!Destination || Cell<INDEX_NONE || (!bCargo && Cell>=Cells)) return 0;
    if (bCargo)
    {
        if (Item.Count!=1) return 0;
        Cell=CargoPosition(*Destination,FieldCargoSlots,Cell,Source==Destination ? ItemId : 0);
        if (Cell==INDEX_NONE) return 0;
    }
    if (Destination==External && Item.bAdminSample && (!Searched || Searched->Kind!=APryorsFieldCache::Person)) return 0;
    // A drop never joins a stack that is still closed.
    if (Destination==External && Searched && Cell!=INDEX_NONE && Searched->HidesCell(Cell)) return 0;
    if (Destination==External && Item.bPersonal && !Item.bAdminSample && !Supplies(Item.Kind) && Item.Kind!=Silk && Item.Kind!=Watch)
        return 0;

    if (IsVest(Item.Kind) && Source!=Destination &&
        (Source==&FieldEquipment || Destination==&FieldEquipment))
    {
        if (Applying) return 0;
    }

    if (Zone==EZone::Equipment)
    {
        if (Cell==INDEX_NONE)
        {
            if (IsVest(Item.Kind)) Cell=2;
            else if (IsPouch(Item.Kind)) Cell=PouchMount;
            else Cell=IsPistol(Item.Kind) ? 1 : 0;
        }
        // Primary mount: any weapon but a pistol. Secondary mount: pistols only.
        if ((Cell!=2 || !IsVest(Item.Kind)) && (Cell!=PouchMount || !IsPouch(Item.Kind)) && (!IsWeapon(Item.Kind) || Cell!=(IsPistol(Item.Kind) ? 1 : 0)))
            return 0;
        if (Item.Cell==Cell && Source==Destination) return ItemId;
        const auto* Identity=Runner->GetPlayerState<APryorsPlayerState>();
        if (!Identity || (Identity->Profile==PryorsCity::Civil && IsWeapon(Item.Kind) && !Item.bAdminSample)) return 0;
        if (IsPouch(Item.Kind) && !FitsPouchLimits(FieldPouch,PouchSpaces(Item.Kind)))
            return 0;
        auto* Occupied=FieldEquipment.FindByPredicate([Cell](const FPryorsFieldItem& P){return P.Cell==Cell;});
        if (Item.bAdminSample && Occupied)
            Item.DisplacedWeaponId=Occupied->bAdminSample ? Occupied->DisplacedWeaponId : Occupied->Id;
        int32 ReplacedWeapon=0;
        if (ExternalWeapon)
        {
            // Reserve the vacated footprint before touching either inventory. Never stage in the pack.
            FPryorsFieldItem Returning;
            if (Occupied)
            {
                if (Occupied->bAdminSample && (!Searched || Searched->Kind!=APryorsFieldCache::Person)) return 0;
                Returning=*Occupied;
                if (Returning.bPersonal && !Returning.bAdminSample && IsTrialWeapon(Returning.Kind)) return 0;
                Returning.Cell=Item.Cell;
                Returning.bPersonal=Returning.bAdminSample;
                if (!IsWeapon(Returning.Kind) || !CanPlace(*External,Returning,Item.Cell,Item.Id,RoomOf(External))) return 0;
                if (const auto* Car=Cast<APryorsCar>(FieldTarget.Get()); Car && Car->IsMotorcycle() &&
                    !FitsUnderSeat(Returning.Kind,Item.Cell)) return 0;
                if (Searched && Searched->FurnitureIndex!=INDEX_NONE)
                {
                    if (Searched->HeistSite==37) return 0;
                    auto Remaining=*External;
                    Remove(Remaining,Item.Id);
                    if (!BayHeists::PlanDeposit(FieldContainerCells,Remaining,Returning,Item.Cell,false,
                        Describe,StackLimit,FindStack).Allowed) return 0;
                }
                ReplacedWeapon=Returning.Id;
            }
            // ServerDesign checks ownership. Stage only the mount and roll back if hands are busy.
            const auto Previous=FieldEquipment;
            const auto Reload=Runner->ReloadUntil;
            const auto Equip=Runner->EquipUntil;
            Item.Cell=uint8(Cell);
            if (Occupied) *Occupied=Item;
            else FieldEquipment.Add(Item);
            Runner->ReloadUntil=Runner->EquipUntil=0;
            Runner->SelectDesign(Item.Kind-WeaponBase);
            if ((Cell ? Runner->SidearmDesign : Runner->PrimaryDesign)!=Item.Kind-WeaponBase)
            {
                FieldEquipment=Previous;
                Runner->ReloadUntil=Reload;
                Runner->EquipUntil=Equip;
                return 0;
            }
            if (ReplacedWeapon) *Find(*External,Item.Id)=Returning;
            else Remove(*External,Item.Id);
            if (Searched && Searched->FurnitureIndex!=INDEX_NONE) Transferred(Item.Count,Item.Id,true);
            SyncFieldTarget(*Runner);
        }
        else if (Occupied)
        {
            if (Source==Destination)
            {
                if (IsVest(Item.Kind)!=IsVest(Occupied->Kind)) return 0;
                Occupied->Cell=Item.Cell;
                Find(FieldEquipment,Item.Id)->Cell=uint8(Cell);
            }
            else
            {
                if (!CanPlace(*Source,*Occupied,Item.Cell,Item.Id,RoomOf(Source)))
                    return 0;
                FPryorsFieldItem Replaced=*Occupied;
                if (IsWeapon(Replaced.Kind)) ReplacedWeapon=Replaced.Id;
                if (IsVest(Replaced.Kind)) Replaced.StoredArmor=Runner->Armor;
                Replaced.Cell=Item.Cell;
                *Find(*Source,Item.Id)=Replaced;
                Item.Cell=uint8(Cell);
                *Occupied=Item;
            }
        }
        else
        {
            Remove(*Source,Item.Id);
            Item.Cell=uint8(Cell);
            FieldEquipment.Add(Item);
        }
        if (!IsWeapon(Item.Kind))
            for (int32& Key : FieldShortcuts) if (Key==Item.Id) Key=0;
        if (IsPouch(Item.Kind))
        {
            // A smaller pouch closes up the gaps between the objects.
            const int32 Spaces=PouchSpaces(Item.Kind);
            if (FieldPouch.ContainsByPredicate([Spaces](const FPryorsFieldItem& P){return P.Cell>=Spaces;}))
                CompactPouch(FieldPouch);
        }
        if (IsVest(Item.Kind))
        {
            // Keep the moved item and its identity, including for personal vests.
            Wallet.Vest=Item.bPersonal ? Item.Kind : 0;
            Runner->Armor=Item.StoredArmor;
            Runner->SetPlateVest(Item.Kind,false);
            Find(FieldEquipment,Item.Id)->StoredArmor=0;
            Statement(Wallet.Encode(),-2,0);
        }
        if (IsWeapon(Item.Kind) && Source!=Destination)
        {
            // The equipped weapon inherits the hotbar key of the weapon it replaced.
            const int32 Inherited=ReplacedWeapon ? FieldShortcuts.IndexOfByKey(ReplacedWeapon) : INDEX_NONE;
            if (Inherited!=INDEX_NONE)
            {
                for (int32& Key : FieldShortcuts) if (Key==Item.Id) Key=0;
                FieldShortcuts[Inherited]=Item.Id;
            }
            else if (!FieldShortcuts.Contains(Item.Id))
            {
                const int32 Free=FieldShortcuts.IsValidIndex(Cell) && !FieldShortcuts[Cell] ? Cell : FreeShortcut(FieldShortcuts,Item.Kind);
                if (Free!=INDEX_NONE) FieldShortcuts[Free]=Item.Id;
            }
        }
        if (IsWeapon(Item.Kind))
        {
            // A swap cancels the reload of the weapon that leaves, or its rounds would go into the new one.
            if (!ExternalWeapon)
            {
                if (Source!=Destination) Runner->ReloadUntil=Runner->EquipUntil=0;
                Runner->SelectDesign(Item.Kind-WeaponBase);
            }
            SyncMagazines(*Runner);
        }
        ForceNetUpdate();
        return ItemId;
    }

    // Notes only leave the pouch to pay, or at home.
    if (Source==&FieldPouch && Item.Kind==Cash) return 0;
    const auto* Vehicle=Destination==External ? Cast<APryorsCar>(FieldTarget.Get()) : nullptr;
    const bool bUnderSeat=Vehicle && Vehicle->IsMotorcycle();
    if (bUnderSeat && !FitsUnderSeat(Item.Kind,Cell==INDEX_NONE ? 0 : Cell)) return 0;
    if (Source==&FieldEquipment && IsPouch(Item.Kind) && FieldPouch.Num())
        return 0;
    const auto* FurnitureBox=Cast<APryorsFieldCache>(FieldTarget.Get());
    const bool FromHouse=FurnitureBox && FurnitureBox->FurnitureIndex!=INDEX_NONE && Source==External;
    int32 FurnitureCell=INDEX_NONE;
    if (Destination==External && FurnitureBox && FurnitureBox->FurnitureIndex!=INDEX_NONE)
    {
        if (FurnitureBox->HeistSite==37 && Source!=Destination) return 0;
        const int32 Spaces=BayHeists::ContainerAt(FurnitureBox->HeistSite,FurnitureBox->FurnitureIndex).Cells;
        auto Remaining=*Destination;
        if (FieldLeaving) Remove(Remaining,FieldLeaving);
        const auto Plan=BayHeists::PlanDeposit(Spaces,Remaining,Item,Cell,Source==Destination,
            Describe,StackLimit,FindStack);
        if (!Plan.Allowed)
            return 0;
        if (Source==Destination && Plan.Cell==INDEX_NONE)
            if (const auto* Home=Cast<APryorsHouse>(FurnitureBox->GetOwner());
                Home && Home->OriginalUnits.FindRef(ItemId)>0) return 0;
        FurnitureCell=Plan.Cell;
    }
    // Equal supplies join: a quick transfer fills the open stacks first, a drop fills the stack under the pointer.
    const bool bGivesUp=Destination==External && Item.bPersonal && Supplies(Item.Kind);
    if (bGivesUp && PryorsTrade::Amount(Wallet.Carry,Item.Kind)<Item.Count) return 0;
    const int32 Ignored=Source==Destination ? ItemId : FieldLeaving;
    if (!bCargo && (Cell==INDEX_NONE ? Source!=Destination : !CanPlace(*Destination,Item,Cell,Ignored,Cells)))
    {
        FPryorsFieldItem Arriving=Item;
        if (Destination==External) Arriving.bPersonal=Arriving.bAdminSample;
        // A click must leave the entire stack untouched if the remainder cannot fit.
        if (Source==External && Destination==&FieldPack && Cell==INDEX_NONE &&
            FirstFit(*Destination,Arriving,0,Cells)==INDEX_NONE)
        {
            int32 Room=0;
            for (const auto& Entry : *Destination)
                if (Entry.Cell!=HotbarCell && Entry.Kind==Arriving.Kind && Entry.bPersonal==Arriving.bPersonal && Entry.Id!=Arriving.Id)
                    Room+=FMath::Max(0,StackLimit(Entry.Kind)-Entry.Count);
            if (Room<Arriving.Count)
                return 0;
        }
        int32 Joined=0,Into=0;
        for (int32 Stack=FindStack(*Destination,Arriving,Cell);Stack!=INDEX_NONE && Arriving.Count;
            Stack=Cell==INDEX_NONE ? FindStack(*Destination,Arriving) : INDEX_NONE)
        {
            auto& Open=(*Destination)[Stack];
            const int32 Added=FMath::Min<int32>(Arriving.Count,StackLimit(Item.Kind)-Open.Count);
            Open.Count+=Added;
            Arriving.Count-=Added;
            Joined+=Added;
            Into=Open.Id;
            // Units that join a stack still to appear bring it into view, or they would seem lost.
            if (Destination==External && Searched) Searched->Reveal(Into);
            Transferred(Added,Into,Source!=Destination && (FromHouse || (Source==External && IsValuable(Item.Kind))));
        }
        if (Joined)
        {
            if (bGivesUp)
            {
                Wallet.Carry-=PryorsTrade::Unit(Item.Kind)*Joined;
                Statement(Wallet.Encode(),-2,0);
            }
            Item.Count=Arriving.Count;
            if (Item.Count) Find(*Source,ItemId)->Count=Item.Count;
            else
            {
                // Only a protected pouch shortcut follows a merge into the backpack.
                const int32 Key=Source==&FieldPouch && Destination==&FieldPack && !FieldShortcuts.Contains(Into) ? Into : 0;
                if (Key && FieldShortcuts.Contains(ItemId)) Find(FieldPack,Key)->Cell=HotbarCell;
                for (int32& Slot : FieldShortcuts) if (Slot==ItemId) Slot=Key;
                Remove(*Source,ItemId);
            }
            if (!Item.Count || Cell!=INDEX_NONE || FirstFit(*Destination,Item,0,Cells)==INDEX_NONE)
            {
                if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
                ForceNetUpdate();
                return Into;
            }
        }
    }
    if (Cell==INDEX_NONE) Cell=FurnitureCell!=INDEX_NONE ? FurnitureCell : FirstFit(*Destination,Item,Ignored,Cells);
    if ((bUnderSeat && !FitsUnderSeat(Item.Kind,Cell)) || (!bCargo && !CanPlace(*Destination,Item,Cell,Ignored,Cells)))
        return 0;
    if (Source==Destination)
    {
        if (Item.Cell==HotbarCell)
            for (int32& Key : FieldShortcuts) if (Key==ItemId) Key=0;
        Find(*Source,ItemId)->Cell=uint8(Cell);
        if (Source==External) SyncFieldTarget(*Runner);
        ForceNetUpdate();
        return ItemId;
    }
    if (Source==&FieldEquipment && IsWeapon(Item.Kind) &&
        !FieldEquipment.ContainsByPredicate([ItemId](const FPryorsFieldItem& P){return P.Id!=ItemId && IsWeapon(P.Kind);}))
        return 0;

    if (Item.Kind==Case)
    {
        auto* Car=Cast<APryorsCar>(FieldTarget.Get());
        auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
        const auto* State=GetWorld()->GetGameState<APryorsGameState>();
        if (!Car || !Game || !State) return 0;
        if (Source==&FieldPack && Runner->HasCase()) Game->Store(Car);
        else if (Source==External && State->Cargo==Car)
        {
            Runner->UseRevision=State->Revision;
            Game->AssignCargo(Runner);
        }
        const bool bMoved=Destination==&FieldPack ? Runner->HasCase() : State->Cargo==Car;
        if (!bMoved) return 0;
        Remove(*Source,Item.Id);
        Item.Cell=uint8(Cell);
        Destination->Add(Item);
    }
    else
    {
        if (Destination==External && Item.bPersonal && !Item.bAdminSample)
        {
            if (Item.Kind==Silk) { if (!Cloth) return 0; --Cloth; }
            else if (Item.Kind==Watch) { if (!Watches) return 0; --Watches; }
            else
            {
                if (PryorsTrade::Amount(Wallet.Carry,Item.Kind)<Item.Count) return 0;
                Wallet.Carry-=PryorsTrade::Unit(Item.Kind)*Item.Count;
                Statement(Wallet.Encode(),-2,0);
            }
            Item.bPersonal=false;
        }
        Remove(*Source,Item.Id);
        Item.Cell=uint8(Cell);
        if (Destination==&FieldPack && Source==&FieldPouch && FieldShortcuts.Contains(Item.Id)) Item.Cell=HotbarCell;
        Destination->Add(Item);
        if (Destination==External || (Source==&FieldEquipment && IsWeapon(Item.Kind)))
            for (int32& Key : FieldShortcuts) if (Key==Item.Id) Key=0;
    }
    if (Source!=Destination && (FromHouse || (Source==External && IsValuable(Item.Kind)))) Transferred(Item.Count,ItemId,true);
    if (Source==&FieldEquipment && IsVest(Item.Kind))
    {
        if (Item.bPersonal) UpdateMarketVest(*Runner,0,true);
        else
        {
            Wallet.Vest=0;
            Runner->SetPlateVest(0,true);
        }
        Statement(Wallet.Encode(),-2,0);
    }
    if (Source==&FieldEquipment && Source!=Destination && Item.bAdminSample)
    {
        if (Runner->DesignIndex()==Item.Kind-WeaponBase)
        {
            Runner->bHolstered=true;
            Runner->ReloadUntil=Runner->EquipUntil=0;
        }
        SyncMagazines(*Runner);
        Runner->ForceNetUpdate();
    }
    if (Vehicle && !bUnderSeat) if (auto* Dossier=UPryorsCaseWatch::Of(this)) Dossier->Stowed(*Vehicle);
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
    FieldDefaultWeapon(*Runner);
    ForceNetUpdate();
    return ItemId;
}

int32 APryorsPlayerController::SwapFieldItem(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (Request!=FieldAuthorityRequest || !FieldAuthorityMode || !Runner || Runner->Out() || Applying ||
        Runner->Surrendered() || Runner->InCustody() || bVaultRejected || !bFieldReady || !Bay(GetWorld(),AdminMode()) || Cell<0) return 0;
    auto* External=FieldAuthorityMode>Mode(EMode::Player) && CanAccessFieldTarget(*Runner) ? Stock(FieldTarget.Get()) : nullptr;
    const EZone Zone=static_cast<EZone>(RawZone);
    auto* To=Zone==EZone::Pack ? &FieldPack : Zone==EZone::Pouch ? &FieldPouch : Zone==EZone::External ? External : nullptr;
    auto* From=Find(FieldPack,ItemId) ? &FieldPack : Find(FieldEquipment,ItemId) ? &FieldEquipment :
        Find(FieldPouch,ItemId) ? &FieldPouch : External && Find(*External,ItemId) ? External : nullptr;
    if (To==External && (FieldCargoSlots || FieldAuthorityMode==Mode(EMode::Vehicle)) && Cell>=FieldContainerCells) return 0;
    if (!To || !From || Cell>=(To==&FieldPack ? FieldPackCells() : To==External ? FMath::Max(Capacity,int32(FieldContainerCells)) : Capacity)) return 0;
    const auto Item=*Find(*From,ItemId);
    const int32 OtherId=To==&FieldPouch ? PouchOccupant(FieldPouch,Item,Cell) : Occupant(*To,Item,Cell);
    if (!OtherId) return 0;
    const auto Other=*Find(*To,OtherId);
    if (BlockHomeCash(*this,From==External || To==External,Item.Kind==Cash || Other.Kind==Cash)) return 0;
    if (Item.bAdminSample || Other.bAdminSample)
    {
        if (!AdminMode() || SavedAdminSession() || (Item.bAdminSample && Item.SampleOwner.Get()!=this) ||
            (Other.bAdminSample && Other.SampleOwner.Get()!=this)) return 0;
        const auto* Bag=Cast<APryorsFieldCache>(FieldTarget.Get());
        if ((To==External || From==External) && (!Bag || Bag->Kind!=APryorsFieldCache::Person)) return 0;
    }
    // What is worn goes down where the other one was, and the other one is worn.
    if (From==&FieldEquipment)
        return To==&FieldPack && SameMount(Item.Kind,Other.Kind) &&
            MoveFieldItem(Request,OtherId,uint8(EZone::Equipment),INDEX_NONE) ? ItemId : 0;

    auto* Box=Cast<APryorsFieldCache>(FieldTarget.Get());
    const auto* Car=Cast<APryorsCar>(FieldTarget.Get());
    const bool bExternal=From==External || To==External;
    if (bExternal && (Car || (Box && Box->Kind==APryorsFieldCache::VehicleCargo)) &&
        (Item.Kind==SpecialCargo || Other.Kind==SpecialCargo)) return 0;
    if (bExternal && Box && (Box->IsHidden(ItemId) || Box->IsHidden(OtherId) || (From!=To && Box->HeistSite==37))) return 0;
    const auto CellsOf=[&](const TArray<FPryorsFieldItem>* Grid)
    {
        return Grid==&FieldPack ? FieldPackCells() : Grid!=External ? Capacity : Car && Car->IsMotorcycle() ? SeatCells : int32(FieldContainerCells);
    };
    if (From==&FieldPouch && To==&FieldPouch) return 0;
    const bool bFits=To==&FieldPouch ? CanSwapPouch(*From,CellsOf(From),Item,Cell,FieldPouch,FieldPouchSpaces(),Other,Item.Cell) :
        From==&FieldPouch ? CanSwapPouch(*To,CellsOf(To),Other,Item.Cell,FieldPouch,FieldPouchSpaces(),Item,Cell) :
        CanSwap(*From,CellsOf(From),*To,CellsOf(To),Item,Cell);
    if (!bFits) return 0;
    if (From==To)
    {
        Find(*From,ItemId)->Cell=uint8(Cell);
        Find(*From,OtherId)->Cell=Item.Cell;
        if (From==External) SyncFieldTarget(*Runner);
        ForceNetUpdate();
        return ItemId;
    }

    // Settle every reason to refuse either half before the first one moves.
    const auto Allowed=[&](const FPryorsFieldItem& Moving,const TArray<FPryorsFieldItem>* Source,const TArray<FPryorsFieldItem>* Target)
    {
        if (Moving.Kind==Case) return false;
        if (Source==External && IsValuable(Moving.Kind) && !PryorsRoles::CanRob(*Runner)) return false;
        if (Target==&FieldPouch && Moving.Kind==Cash && !UsesNotes() && MirroredPack<0) return false;
        if (Moving.bAdminSample) return AdminMode() && !SavedAdminSession() && Target!=&FieldPouch;
        if (!Moving.bPersonal || Target==&FieldPack) return true;
        if (Supplies(Moving.Kind)) return PryorsTrade::Amount(Wallet.Carry,Moving.Kind)>=Moving.Count;
        return Target==External && ((Moving.Kind==Silk && Cloth) || (Moving.Kind==Watch && Watches));
    };
    if (!Allowed(Item,From,To) || !Allowed(Other,To,From)) return 0;
    const auto ZoneOf=[&](const TArray<FPryorsFieldItem>* Grid)
    {
        return uint8(Grid==&FieldPack ? EZone::Pack : Grid==&FieldPouch ? EZone::Pouch : EZone::External);
    };
    // The pouch has no spare room, so what is inside leaves first. Otherwise the first half goes into the container.
    const bool bItemFirst=From==&FieldPouch || (To!=&FieldPouch && To==External);
    const auto First=bItemFirst ? Item : Other, Second=bItemFirst ? Other : Item;
    const uint8 FirstTo=ZoneOf(bItemFirst ? To : From), SecondTo=ZoneOf(bItemFirst ? From : To);
    const int32 FirstCell=bItemFirst ? Cell : Item.Cell, SecondCell=bItemFirst ? Item.Cell : Cell;
    int32 Moved=0;
    {
        TGuardValue<int32> Leaving(FieldLeaving,Second.Id);
        Moved=MoveFieldItem(Request,First.Id,FirstTo,FirstCell);
    }
    if (!Moved) return 0;
    if (MoveFieldItem(Request,Second.Id,SecondTo,SecondCell)) return ItemId;
    // The way back is still free, because the second object never left.
    MoveFieldItem(Request,First.Id,SecondTo,First.Cell);
    return 0;
}

void APryorsPlayerController::ServerFieldSplit_Implementation(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell,int32 Count)
{
    const int32 Received=SplitFieldItem(Request,ItemId,RawZone,Cell,Count);
    if (Received) SyncLocalNotes();
    if (Request==FieldAuthorityRequest && FieldAuthorityMode) ClientFieldResult(Request,Received ? Received : ItemId,Received!=0);
}

int32 APryorsPlayerController::SplitFieldItem(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell,int32 Count)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (Request!=FieldAuthorityRequest || !FieldAuthorityMode || !Runner || !Game || Runner->Out() || bVaultRejected ||
        Runner->Surrendered() || Runner->InCustody() || !bFieldReady || !Bay(GetWorld(),AdminMode()) || Count<1 || (Applying && FieldApplying==ItemId)) return 0;
    const EZone Zone=static_cast<EZone>(RawZone);
    if (Zone!=EZone::Pack && Zone!=EZone::External && Zone!=EZone::Pouch && Zone!=EZone::Hotbar) return 0;
    // Settle the stacks before counting them.
    SyncFieldPack(*Runner);
    auto* External=FieldAuthorityMode>Mode(EMode::Player) && CanAccessFieldTarget(*Runner) ? Stock(FieldTarget.Get()) : nullptr;
    auto* Source=Find(FieldPack,ItemId) ? &FieldPack : Find(FieldPouch,ItemId) ? &FieldPouch :
        External && Find(*External,ItemId) ? External : nullptr;
    if (!Source) return 0;
    auto Part=*Find(*Source,ItemId);
    if (BlockHomeCash(*this,Source==External || Zone==EZone::External,Part.Kind==Cash)) return 0;
    if (Count>=Part.Count || Part.Count>StackLimit(Part.Kind)) return 0;
    auto* Box=Source==External ? Cast<APryorsFieldCache>(FieldTarget.Get()) : nullptr;
    if (Box && Box->IsHidden(ItemId)) return 0;
    // Loot of a house keeps its identity while it is inside. Only what leaves can be a part.
    const bool bFurniture=Box && Box->FurnitureIndex!=INDEX_NONE;
    if (bFurniture && Zone==EZone::External) return 0;
    if (Source==&FieldPouch && Zone==EZone::Pouch && Cell==INDEX_NONE)
    {
        for (int32 Space=0;Space<FieldPouchSpaces() && Cell==INDEX_NONE;Space+=PouchSize(Part.Kind))
            if (!FieldPouch.ContainsByPredicate([&](const FPryorsFieldItem& P)
                { return Space<P.Cell+PouchSize(P.Kind) && P.Cell<Space+PouchSize(Part.Kind); })) Cell=Space;
        if (Cell==INDEX_NONE || Cell>=FieldPouchSpaces()) return 0;
    }

    // The part becomes an object of its own over the stack, moves by the usual rules and, if refused, joins it again.
    Part.Id=Game->AllocateFieldItem();
    Part.Count=Count;
    const int32 PartId=Part.Id;
    const bool bTake=Source==External && Zone!=EZone::External;
    Find(*Source,ItemId)->Count-=Count;
    Source->Add(Part);
    auto* Missions=FindComponentByClass<UHeistMissions>();
    if (!bFurniture && Missions) Missions->MoveUnits(ItemId,Part.Id,Count);
    int32 Received=0;
    {
        TGuardValue<int32> Origin(FieldOrigin,bFurniture ? ItemId : 0);
        Received=MoveFieldItem(Request,Part.Id,RawZone,Cell);
    }
    if (const auto* Left=Find(*Source,Part.Id); Left && Received!=Part.Id)
    {
        // Refused, or only some of the units found room in the other stack.
        const int32 Back=Left->Count;
        if (Received && bTake && Count>Back) ClientPickup(Part.Kind,Count-Back,Part.Level);
        Remove(*Source,Part.Id);
        for (int32& Key : FieldShortcuts) if (Key==Part.Id) Key=0;
        if (auto* Whole=Find(*Source,ItemId)) Whole->Count+=Back;
        else
        {
            Part.Id=ItemId;
            Part.Count=Back;
            Source->Add(Part);
        }
        if (!bFurniture && Missions) Missions->MoveUnits(PartId,ItemId,Back);
    }
    else if (Received && bTake) ClientPickup(Part.Kind,Count,Part.Level);
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
    ForceNetUpdate();
    return Received;
}

void APryorsPlayerController::ServerFieldUse_Implementation(int32 ItemId,double ObservedReloadEnd)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (bVaultRejected || !bFieldReady || !Bay(GetWorld(),AdminMode()) || !Runner || Runner->Out() || Runner->Swimming() ||
        Runner->Surrendered() || Runner->InCustody() || Runner->HasCase()) return;
    // Wheel requests carry a negated item ID. A delayed repeat must never toggle the grenade off.
    const bool bWheel=ItemId<0;
    if (bWheel)
    {
        if (ItemId==MIN_int32 || !Runner->Utility || Runner->Ride || Runner->WindingUp() || FieldAuthorityMode) return;
        ItemId=-ItemId;
        const auto* Target=FindCarried(ItemId);
        if (!Target || !IsUtility(Target->Kind) || Target->Kind==UtilityBase+Runner->Utility-1) return;
    }
    // Zero requests the first remaining grenade in the same order as the scroll column.
    if (!ItemId)
    {
        constexpr int32 Key=4;
        if (!FieldShortcuts.IsValidIndex(Key) || FieldShortcuts[Key] || Runner->Ride || Runner->Downed() ||
            Runner->WindingUp() || FieldAuthorityMode) return;
        for (const auto Type : Caldera::Active)
        {
            const auto Matches=[&](const FPryorsFieldItem& Entry)
            {
                return Entry.Kind==UtilityBase+Type && Entry.Count>0;
            };
            auto* Reserve=FieldPack.FindByPredicate(Matches);
            const bool InPack=Reserve!=nullptr;
            if (!Reserve) Reserve=FieldPouch.FindByPredicate(Matches);
            if (!Reserve) continue;
            const bool Bound=FieldShortcuts.Contains(Reserve->Id);
            if (!Bound) FieldShortcuts[Key]=Reserve->Id;
            Runner->ServerUtility(Type+1);
            if (!Bound)
            {
                if (Runner->Utility!=Type+1) FieldShortcuts[Key]=0;
                else if (InPack) Reserve->Cell=HotbarCell;
                ForceNetUpdate();
            }
            return;
        }
        return;
    }
    const FPryorsFieldItem* Item=Find(FieldEquipment,ItemId);
    if (!Item) Item=FindCarried(ItemId);
    if (!Item) return;
    // Knocked: only the syringe.
    if (Runner->Downed() && Item->Kind!=PryorsTrade::Syringe) return;
    const bool Portable=(Item->Kind>PryorsTrade::RepairKit && Item->Kind<PryorsTrade::Count) ||
        PryorsTrade::FieldSupply(Item->Kind) || IsWeapon(Item->Kind);
    if (Runner->Ride && !Portable) return;
    if (IsBankContainer(Item->Kind))
    {
        if (FieldAuthorityMode!=Mode(EMode::Player) || Applying || Runner->WindingUp() ||
            Item->Count!=1 || Item->EnclosedCash<=0 || Item->EnclosedCash>CashStack || !Find(FieldPack,ItemId)) return;
        auto* BankGame=GetWorld()->GetAuthGameMode<APryorsGameMode>();
        if (!BankGame) return;
        auto Next=FieldPack;
        if (Next.RemoveAll([ItemId](const FPryorsFieldItem& Entry){return Entry.Id==ItemId;})!=1) return;
        if (!AddUnits(Next,Cash,Item->EnclosedCash,false,[BankGame]{return BankGame->AllocateFieldItem();},FieldPackCells())) return;
        FieldPack=MoveTemp(Next);
        for (auto& Key : FieldShortcuts) if (Key==ItemId) Key=0;
        ForceNetUpdate();
        return;
    }
    if (IsUtility(Item->Kind))
    {
        if (Item->Count<=0) return;
        // When quick-cycling from another active grenade, swap the chosen inventory grenade into its hotbar slot.
        if (!FieldShortcuts.Contains(ItemId) && FieldAuthorityMode!=Mode(EMode::Player) && Runner->Utility>0 && !Runner->WindingUp())
        {
            int32 ActiveKey=INDEX_NONE;
            const uint8 CurrentKind=uint8(UtilityBase+Runner->Utility-1);
            for (int32 K=0;K<FieldShortcuts.Num();++K)
            {
                if (const auto* Bound=FindCarried(FieldShortcuts[K]); Bound && Bound->Kind==CurrentKind)
                {
                    ActiveKey=K;
                    break;
                }
            }
            if (ActiveKey!=INDEX_NONE)
            {
                auto* Old=Find(FieldPack,FieldShortcuts[ActiveKey]);
                if (Old && Applying && FieldApplying==Old->Id) return;
                const int32 Free=Old ? FirstFit(FieldPack,*Old,ItemId,FieldPackCells()) : INDEX_NONE;
                if (Old && Free==INDEX_NONE) return;

                // CanSelectUtility needs the binding. Commit the cell moves only after acceptance.
                const int32 Previous=FieldShortcuts[ActiveKey];
                const uint8 Requested=Item->Kind-UtilityBase+1;
                FieldShortcuts[ActiveKey]=ItemId;
                Runner->ServerUtility(Requested);
                if (Runner->Utility!=Requested)
                {
                    FieldShortcuts[ActiveKey]=Previous;
                    return;
                }
                if (Old) Old->Cell=uint8(Free);
                if (auto* Held=Find(FieldPack,ItemId)) Held->Cell=HotbarCell;
                ForceNetUpdate();
                return;
            }
        }
        const uint8 Slot=Item->Kind-UtilityBase+1;
        Runner->ServerUtility(Runner->Utility==Slot ? 0 : Slot);
        return;
    }
    if (Item->Kind<PryorsTrade::RepairKit && !FieldShortcuts.Contains(ItemId) && FieldAuthorityMode!=Mode(EMode::Player)) return;
    if (IsWeapon(Item->Kind))
    {
        if (FieldOwnsDesign(Item->Kind-WeaponBase))
        {
            const int32 From=Runner->DesignIndex();
            const bool Sidearm=Runner->bCompact;
            const bool WasReloading=Runner->ReloadUntil>0;
            Runner->SelectDesign(Item->Kind-WeaponBase,true);
            if (Runner->DesignIndex()==From) return;

            // A reliable shortcut can arrive after the server filled the magazine.
            // Match the exact replicated cycle once, only after an accepted swap.
            auto& Receipt=ReloadReceipt;
            const double End=Receipt.End;
            Receipt.End=0;
            int32& Loaded=Sidearm ? Runner->SpareCharge : Runner->Charge;
            if (WasReloading || End<=0 || End!=ObservedReloadEnd || Runner->Clock()-End>1. ||
                Receipt.Owner.Get()!=Runner || Receipt.Weapon==0 || Receipt.Weapon!=MagazineItem[Sidearm ? 1 : 0] ||
                Receipt.Taken<=0 || Loaded!=Receipt.Loaded+Receipt.Taken) return;

            // Replay the debit on copies. Never overwrite an intervening inventory change.
            auto Pack=Receipt.Pack;
            auto Pouch=Receipt.Pouch;
            const int32 Spent=TakeUnits(Pack,AmmoOf(From),Receipt.Taken);
            TakeUnits(Pouch,AmmoOf(From),Receipt.Taken-Spent);
            if (Pack!=FieldPack || Pouch!=FieldPouch) return;
            FieldPack=MoveTemp(Receipt.Pack);
            FieldPouch=MoveTemp(Receipt.Pouch);
            Loaded=Receipt.Loaded;
            SyncMagazines(*Runner);
            Runner->ForceNetUpdate();
            ForceNetUpdate();
            UE_LOG(LogTemp,Display,TEXT("Interrupted completed reload design=%d delay=%.3f"),From,Runner->Clock()-End);
        }
        else if (FieldAuthorityMode) ClientFieldResult(FieldAuthorityRequest,ItemId,false);
        else CityNotice(TEXT("Equip the weapon before using it"),true);
        return;
    }
    if (Applying) return;
    if (PryorsTrade::FieldSupply(Item->Kind))
    {
        // A purchased kit is a physical item in the local backpack, never a wallet entry.
        if (Item->bPersonal || (GetNetMode()!=NM_Standalone && !PryorsArena::Active(GetWorld()) && !(AdminMode() && !SavedAdminSession()))) return;
        StartUse(*Runner,Item->Kind);
        FieldApplying=Applying ? ItemId : 0;
        return;
    }
    if (!Supplies(Item->Kind)) return;
    if (Item->Kind==PryorsTrade::RepairKit && FieldAuthorityMode) return;
    if (Item->bPersonal && !GetWorld()->GetGameState<APryorsGameState>()->Block)
    {
        ProcessTrade(Item->Kind,false,true,ItemId);
        return;
    }
    // TestZone uses a temporary wallet, independent of the city account.
    if (Item->bPersonal && ((!AdminMode() && !PryorsAlpha::Active(GetWorld()) && !APryorsGameState::Peaceful(GetWorld())) || !PryorsTrade::Amount(Wallet.Carry,Item->Kind))) return;
    StartUse(*Runner,Item->Kind);
    FieldApplying=Applying ? ItemId : 0;
}


// The inventory shows whose car it is: the garage owner's guild tag and name, as the nametag reads them.
void APryorsPlayerController::FieldCarOwner(const APryorsCar& Car)
{
    const auto* CarController=Cast<APlayerController>(Car.GetOwner());
    const auto* State=CarController ? CarController->GetPlayerState<APryorsPlayerState>() : nullptr;
    FieldOwnerTag=State && !State->GuildTag.IsEmpty() ? FString::Printf(TEXT("[%s]"),*State->GuildTag) : FString();
    FieldOwner=State ? State->GetPlayerName() : FString();
}

bool APryorsPlayerController::SpendHeistTool(uint8 Kind)
{
    if (!HasAuthority() || !bFieldReady || ((Kind<100 || Kind>108) && !PryorsPortoItems::IsCredential(Kind))) return false;
    const int32 Slot=FieldPack.IndexOfByPredicate([this,Kind](const FPryorsFieldItem& Item)
        {return Item.Kind==Kind && Item.Count>0 &&
            (!Item.bAdminSample || (Item.SampleOwner.Get()==this && AdminMode() && !SavedAdminSession()));});
    if (Slot==INDEX_NONE) return false;
    if (Kind==BayHeists::CrowbarKind) return true;
    if (Kind!=BayHeists::DrillKind || ++FieldPack[Slot].DrillUses>=3)
    {
        if (auto* Board=FindComponentByClass<UHeistMissions>()) Board->MoveUnits(FieldPack[Slot].Id,0,1);
        if (--FieldPack[Slot].Count==0)
        {
            for (auto& Shortcut:FieldShortcuts) if (Shortcut==FieldPack[Slot].Id) Shortcut=0;
            FieldPack.RemoveAt(Slot);
        }
    }
    ForceNetUpdate();
    return true;
}
