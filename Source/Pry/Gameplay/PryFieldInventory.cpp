#include "PryConnection.h"
#include "PryBlock.h"
#include "PryFieldCache.h"
#include "PryBahia.h"
#include "PryFieldInventoryUI.h"
#include "PryGame.h"
#include "PryCar.h"
#include "PryEstaleiro.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace
{
    using namespace PryFieldGrid;
    using PryFieldInventoryUI::EMode;
    using PryFieldInventoryUI::EZone;
    constexpr int32 MissionId=MAX_int32;
    constexpr uint8 Mode(EMode Value) { return static_cast<uint8>(Value); }

    FPryFieldItem NewItem(APryGameMode& Game,uint8 Kind,bool bPersonal=false)
    {
        return {Game.AllocateFieldItem(),Kind,0,bPersonal};
    }

    FPryFieldItem* Find(TArray<FPryFieldItem>& Items,int32 Id)
    {
        return Items.FindByPredicate([Id](const FPryFieldItem& Item){return Item.Id==Id;});
    }

    const FPryFieldItem* Find(const TArray<FPryFieldItem>& Items,int32 Id)
    {
        return Items.FindByPredicate([Id](const FPryFieldItem& Item){return Item.Id==Id;});
    }

    void Remove(TArray<FPryFieldItem>& Items,int32 Id)
    {
        Items.RemoveAll([Id](const FPryFieldItem& Item){return Item.Id==Id;});
    }

    TArray<FPryFieldItem>* Stock(AActor* Source)
    {
        if (auto* Box=Cast<APryFieldCache>(Source)) return &Box->Stock;
        if (auto* Car=Cast<APryCar>(Source)) return &Car->FieldStock;
        return nullptr;
    }

    void SyncCase(TArray<FPryFieldItem>& Grid,bool bHasCase)
    {
        if (!bHasCase) Remove(Grid,MissionId);
        else if (!Find(Grid,MissionId)) Insert(Grid,{MissionId,Case,0,false});
    }

    bool Bay(const UWorld* World)
    {
        const auto* State=World ? World->GetGameState<APryGameState>() : nullptr;
        return State && State->bCity && (!State->Block || State->Block->Shop.bLab);
    }

    bool CanUseCar(const APryCharacter& Runner,const APryCar& Car)
    {
        if (Runner.Out() || !Car.Running()) return false;
        if (Runner.Ride) return Runner.Ride==&Car;
        if (!Runner.OnFootNow() || FMath::Abs(Car.Speed)>=60 ||
            FVector::DistSquared(Runner.GetActorLocation(),Car.Boot())>FMath::Square(225.)) return false;
        if (FVector::DotProduct(Runner.GetActorLocation()-Car.GetActorLocation(),Car.GetActorForwardVector())>=-55.)
            return false;
        FHitResult Hit;
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(FieldBootUse),false,&Runner);
        return !Runner.GetWorld()->LineTraceSingleByChannel(Hit,Runner.GetPawnViewLocation(),Car.Boot(),
            ECC_Visibility,Trace) || Hit.GetActor()==&Car;
    }

    bool Supplies(uint8 Kind)
    {
        return Kind>=PryTrade::Escuta && Kind<PryTrade::Count;
    }

    TArray<FPryFieldItem> Seed(APryGameMode& Game,const TArray<uint8>& Kinds)
    {
        TArray<FPryFieldItem> Result;
        for (const uint8 Kind : Kinds) Insert(Result,NewItem(Game,Kind));
        return Result;
    }
}

void APryGameMode::SpawnFieldCaches()
{
    using namespace PryTrade;
    using namespace PryFieldGrid;
    const TArray<uint8> House={Conserva,Fonte,Cafe,Dobra,Silk,Conserva,Calafate,Silk,Posto,Fonte,
        Norteiro,Escuta,Bica,Dobra,Fonte,Conserva};
    const TArray<uint8> Locker={Lota,Dobra,Fonte,Calafate,Dobra,Conserva,Silk,Fonte,Cafe,Escuta,
        Posto,Dobra,Conserva,Norteiro,Fonte,Conserva};
    const TArray<uint8> Crate={Conserva,Bica,Fonte,Dobra,Vazante,Silk,Cafe,Fonte,Dobra,Watch,
        Escuta,Conserva,Silk,Fonte,Dobra,Conserva};
    for (const auto& Entry:PryBahia::LootSites)
    {
        FVector Box=Entry.Loot();
        FHitResult Floor;
        if (GetWorld()->LineTraceSingleByObjectType(Floor,Box+FVector(0,0,100),Box-FVector(0,0,80),
            FCollisionObjectQueryParams(ECC_WorldStatic))) Box.Z=Floor.ImpactPoint.Z+22.;
        APryFieldCache::Create(*GetWorld(),APryFieldCache::Crate,Box,Entry.Name,Seed(*this,Crate));
    }
    const auto& City=PryCity::Raids;
    APryFieldCache::Create(*GetWorld(),APryFieldCache::House,City[0]+FVector(-120,-255,-50),
        TEXT("Varanda"),Seed(*this,House));
    APryFieldCache::Create(*GetWorld(),APryFieldCache::Locker,
        PryCity::Dispatch+FVector(-280,-230,-35),TEXT("Banco da Baía"),Seed(*this,Locker));
    APryFieldCache::Create(*GetWorld(),APryFieldCache::Crate,
        PryCity::Exchange+FVector(-390,-275,-52),TEXT("Cais de descarga"),Seed(*this,Crate));

}

void APryPlayerController::ResetPatioInventory(APryCharacter& Runner)
{
    if (!AdminMode() || !GetWorld()->GetGameState<APryGameState>()->Block) return;
    CloseFieldInventory();
    FieldPack.Reset();
    FieldEquipment.Reset();
    FieldShortcuts.Init(0,5);
    bFieldReady=true;
    SyncFieldPack(Runner);
}

bool APryPlayerController::EquipPatioItem(APryCharacter& Runner,int32 Design)
{
    if (!GetWorld()->GetGameState<APryGameState>()->Block || !IsWeapon(WeaponBase+Design)) return false;
    bool Allowed=AdminMode();
#if !UE_BUILD_SHIPPING
    if (HasAuthority() && GetPawn()==&Runner && FParse::Param(FCommandLine::Get(),TEXT("PryWalkthrough")) &&
        FParse::Param(FCommandLine::Get(),TEXT("PryDuel")))
    {
        if (!bFieldReady) BeginField(Runner);
        Allowed=true;
    }
#endif
    if (!Allowed || !bFieldReady) return false;
    const uint8 Kind=WeaponBase+Design;
    const auto Same=[Kind](const FPryFieldItem& Item){return Item.Kind==Kind;};
    if (!FieldEquipment.ContainsByPredicate(Same))
    {
        // Stage the swap so a full pack never loses the previous item.
        auto Pack=FieldPack;
        auto* Existing=Pack.FindByPredicate(Same);
        FPryFieldItem Next=Existing ? *Existing : NewItem(*GetWorld()->GetAuthGameMode<APryGameMode>(),Kind,true);
        if (Existing) Remove(Pack,Next.Id);
        Next.Cell=Design==1 ? 1 : 0;
        auto* Old=FieldEquipment.FindByPredicate([&](const FPryFieldItem& Item){return Item.Cell==Next.Cell;});
        if (Old && !Insert(Pack,*Old)) return false;
        if (Old)
        {
            const bool AlreadyBound=FieldShortcuts.Contains(Next.Id);
            for (auto& Slot:FieldShortcuts) if (Slot==Old->Id) Slot=AlreadyBound ? 0 : Next.Id;
            *Old=Next;
        }
        else FieldEquipment.Add(Next);
        FieldPack=MoveTemp(Pack);
        if (!FieldShortcuts.Contains(Next.Id))
        {
            const int32 Free=FieldShortcuts[Next.Cell] ? FieldShortcuts.IndexOfByKey(0) : Next.Cell;
            if (Free!=INDEX_NONE) FieldShortcuts[Free]=Next.Id;
        }
    }
    if (Runner.Utility) Runner.ServerUtility(0);
    Runner.ReloadUntil=Runner.EquipUntil=0;
    Runner.SelectDesign(Design);
    return true;
}

void APryPlayerController::BeginField(APryCharacter& Runner)
{
    auto* Game=GetWorld()->GetAuthGameMode<APryGameMode>();
    const auto* Identity=Runner.GetPlayerState<APryPlayerState>();
    if (!Game || !Identity) return;
    FieldShortcuts.Init(0,5);
    if (Identity->Profile!=PryCity::Civil)
    {
        FPryFieldItem Primary=NewItem(*Game,WeaponBase,true);
        FPryFieldItem Secondary=NewItem(*Game,WeaponBase+1,true);
        Secondary.Cell=1;
        FieldEquipment={Primary,Secondary};
        FieldShortcuts[0]=Primary.Id;
        FieldShortcuts[1]=Secondary.Id;
        for (uint8 Design=2; Design<Estaleiro::Count; ++Design)
            Insert(FieldPack,NewItem(*Game,WeaponBase+Design,true));
    }
    if (Wallet.Vest)
    {
        FPryFieldItem Vest=NewItem(*Game,uint8(Wallet.Vest),true);
        Vest.Cell=2;
        FieldEquipment.Add(Vest);
    }
    bFieldReady=true;
    SyncFieldPack(Runner);
    ForceNetUpdate();
}

void APryPlayerController::UpdateMarketVest(APryCharacter& Runner,uint8 Vest,bool bResetArmor)
{
    if (Vest && (Vest<PryTrade::Lota || Vest>PryTrade::Ribeira)) return;
    Wallet.Vest=Vest;
    Runner.SetPlateVest(Vest,bResetArmor);
    if (!bFieldReady) return;
    FieldEquipment.RemoveAll([](const FPryFieldItem& Item){ return IsVest(Item.Kind); });
    if (Vest)
    {
        FieldPack.RemoveAll([Vest](const FPryFieldItem& Item){ return Item.bPersonal && Item.Kind==Vest; });
        if (auto* Game=GetWorld()->GetAuthGameMode<APryGameMode>())
            FieldEquipment.Add({Game->AllocateFieldItem(),Vest,2,true});
    }
}

void APryPlayerController::SyncFieldPack(APryCharacter& Runner)
{
    auto* Game=GetWorld()->GetAuthGameMode<APryGameMode>();
    if (!Game) return;
    const auto Sync=[&](uint8 Kind,int32 Count)
    {
        int32 Present=0;
        for (int32 I=FieldPack.Num()-1;I>=0;--I)
        {
            if (!FieldPack[I].bPersonal || FieldPack[I].Kind!=Kind) continue;
            if (++Present<=Count) continue;
            for (int32& Key : FieldShortcuts) if (Key==FieldPack[I].Id) Key=0;
            FieldPack.RemoveAt(I);
        }
        for (int32 I=Present;I<Count;++I)
        {
            if (FirstFit(FieldPack,{1,Kind,0,true})==INDEX_NONE) break;
            Insert(FieldPack,NewItem(*Game,Kind,true));
        }
    };
    for (uint8 Kind=PryTrade::Escuta;Kind<PryTrade::Count;++Kind)
        Sync(Kind,PryTrade::Amount(Wallet.Carry,Kind));
    Sync(Silk,Cloth);
    Sync(Watch,Watches);
    SyncCase(FieldPack,Runner.HasCase());
}

APryCar* APryPlayerController::FieldNearbyBoot(APryCharacter& Runner)
{
    if (!Runner.OnFootNow()) return nullptr;
    APryCar* Nearest=nullptr;
    double Best=FMath::Square(225.);
    for (TActorIterator<APryCar> It(Runner.GetWorld());It;++It)
    {
        const double Distance=FVector::DistSquared(Runner.GetActorLocation(),It->Boot());
        if (Distance>=Best || !CanUseCar(Runner,**It)) continue;
        Nearest=*It;
        Best=Distance;
    }
    return Nearest;
}

bool APryPlayerController::CanAccessFieldTarget(const APryCharacter& Runner) const
{
    if (const auto* Box=Cast<APryFieldCache>(FieldTarget.Get())) return Box->CanReach(Runner);
    if (const auto* Car=Cast<APryCar>(FieldTarget.Get())) return CanUseCar(Runner,*Car);
    return false;
}

void APryPlayerController::SyncFieldTarget(APryCharacter& Runner)
{
    AActor* Target=FieldTarget.Get();
    if (Runner.Out())
    {
        FieldAuthorityMode=0;
        FieldTarget.Reset();
        FieldExternal.Reset();
        ClientFieldAccess(FieldAuthorityRequest,0);
        return;
    }
    if (!CanAccessFieldTarget(Runner))
    {
        FieldExternal.Reset();
        FieldSubtitle=TEXT("Fora de alcance");
        return;
    }
    if (const auto* Box=Cast<APryFieldCache>(Target)) FieldSubtitle=Box->Title;
    if (auto* Car=Cast<APryCar>(Target))
    {
        FieldSubtitle=TEXT("Maré GT");
        const auto* State=GetWorld()->GetGameState<APryGameState>();
        SyncCase(Car->FieldStock,State && State->Cargo==Car);
    }
    if (const auto* Items=Stock(Target); Items && *Items!=FieldExternal) FieldExternal=*Items;
}

void APryPlayerController::FieldTick(APryCharacter& Runner)
{
    if (!HasAuthority() || !Bay(GetWorld())) return;
    if (!bHasBase && !(AdminMode() && GetWorld()->GetGameState<APryGameState>()->Block)) return;
    if (!bFieldReady) BeginField(Runner);
    if (!bFieldReady) return;
    SyncFieldPack(Runner);
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(Runner);
    else if (FieldAuthorityMode && Runner.Out())
    {
        FieldAuthorityMode=0;
        ClientFieldAccess(FieldAuthorityRequest,0);
    }
}

void APryPlayerController::ServerFieldAccess_Implementation(int32 Request,uint8 Wanted,AActor* Target)
{
    FieldAuthorityRequest=Request;
    FieldAuthorityMode=0;
    FieldTarget.Reset();
    FieldExternal.Reset();
    FieldTitle.Reset();
    FieldSubtitle.Reset();
    auto* Runner=Cast<APryCharacter>(GetPawn());
    if (!Wanted || !Runner || Runner->Out() || !bFieldReady || !Bay(GetWorld()))
    {
        ClientFieldAccess(Request,0);
        return;
    }
    if (Wanted==Mode(EMode::Player)) FieldAuthorityMode=Wanted;
    else if (Wanted==Mode(EMode::Loot))
    {
        if (const auto* Box=Cast<APryFieldCache>(Target); Box && Box->CanReach(*Runner))
        {
            FieldAuthorityMode=Wanted;
            FieldTarget=Target;
            FieldTitle=APryFieldCache::Label(static_cast<APryFieldCache::EKind>(Box->Kind));
            FieldSubtitle=Box->Title;
        }
    }
    else if (Wanted==Mode(EMode::Vehicle))
    {
        if (auto* Car=Cast<APryCar>(Target); Car && Runner->OnFootNow() && CanUseCar(*Runner,*Car))
        {
            FieldAuthorityMode=Wanted;
            FieldTarget=Target;
            FieldTitle=TEXT("Bagageira");
            FieldSubtitle=TEXT("Maré GT");
            if (GetWorld()->GetGameState<APryGameState>()->Cargo!=Car)
            {
                Car->bOpen=true;
                Car->ForceNetUpdate();
            }
        }
    }
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
    if (!FieldAuthorityMode) CityNotice(TEXT("Origem fora de alcance"));
    ForceNetUpdate();
    ClientFieldAccess(Request,FieldAuthorityMode);
}

bool APryPlayerController::FieldFitsCase() const
{
    return !bFieldReady || FirstFit(FieldPack,{MissionId,Case,0,false},MissionId)!=INDEX_NONE;
}

bool APryPlayerController::FieldFitsTradeItem(uint8 Kind) const
{
    return !bFieldReady || FirstFit(FieldPack,{1,Kind,0,true})!=INDEX_NONE;
}

bool APryPlayerController::FieldOwnsDesign(uint8 Design) const
{
    return !bFieldReady || FieldEquipment.ContainsByPredicate([Design](const FPryFieldItem& Item)
        { return Item.Kind==WeaponBase+Design; });
}

bool APryPlayerController::ConsumeFieldSupply(int32 Kind)
{
    const auto* P=Find(FieldPack,FieldApplying);
    if (!P || P->Kind!=Kind || P->bPersonal) return false;
    for (int32& Key : FieldShortcuts) if (Key==FieldApplying) Key=0;
    Remove(FieldPack,FieldApplying);
    FieldApplying=0;
    ForceNetUpdate();
    return true;
}

int32 APryPlayerController::FieldLootValue() const
{
    PryTrade::Goods Loot;
    for (const auto& Item : FieldPack)
    {
        if (Item.bPersonal) continue;
        if (Item.Kind==Silk) ++Loot.Cloth;
        if (Item.Kind==Watch) ++Loot.Watches;
    }
    return Loot.Value();
}

void APryPlayerController::ClearFieldLoot(APryCharacter* Runner,bool bDrop)
{
    if (!HasAuthority() || !bFieldReady) return;
    TArray<FPryFieldItem> Loss;
    for (const auto& Item : FieldPack)
        if (!Item.bPersonal && Item.Kind!=Case) Loss.Add(Item);
    for (const auto& Item : FieldEquipment)
        if (!Item.bPersonal)
        {
            FPryFieldItem Dropped=Item;
            if (Runner && IsVest(Item.Kind)) Dropped.StoredArmor=Runner->Armor;
            Insert(Loss,Dropped);
        }
    if (bDrop && Runner && !Loss.IsEmpty())
    {
        const FVector Origin=Runner->GetActorLocation();
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(FieldDropFloor),false,Runner);
        FHitResult Floor;
        if (GetWorld()->LineTraceSingleByChannel(Floor,Origin,Origin-FVector(0,0,350),ECC_WorldStatic,Trace))
            APryFieldCache::Create(*GetWorld(),APryFieldCache::Person,Floor.ImpactPoint+FVector(0,0,18),
                PlayerState ? PlayerState->GetPlayerName() : TEXT("Operador"),Loss);
    }
    for (int32& Key : FieldShortcuts) if (Find(Loss,Key)) Key=0;
    FieldPack.RemoveAll([](const FPryFieldItem& Item){ return !Item.bPersonal; });
    if (Runner && FieldEquipment.ContainsByPredicate([](const FPryFieldItem& Item)
        { return !Item.bPersonal && IsVest(Item.Kind); }))
        Runner->SetPlateVest(0,true);
    FieldEquipment.RemoveAll([](const FPryFieldItem& Item){ return !Item.bPersonal; });
    FieldApplying=0;
    if (Runner) FieldDefaultWeapon(*Runner);
    ForceNetUpdate();
}

void APryPlayerController::FieldDefaultWeapon(APryCharacter& Runner)
{
    const int32 Current=Runner.DesignIndex();
    if (FieldOwnsDesign(uint8(Current))) return;
    if (const auto* Weapon=FieldEquipment.FindByPredicate([](const FPryFieldItem& Item){return IsWeapon(Item.Kind);}))
        Runner.SelectDesign(Weapon->Kind-WeaponBase);
}

void APryPlayerController::ServerFieldMove_Implementation(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell)
{
    auto* Runner=Cast<APryCharacter>(GetPawn());
    if (Request!=FieldAuthorityRequest || !FieldAuthorityMode || !Runner || Runner->Out() ||
        !bFieldReady || !Bay(GetWorld())) return;
    if (FieldAuthorityMode>Mode(EMode::Player) && !CanAccessFieldTarget(*Runner))
    {
        SyncFieldTarget(*Runner);
        return;
    }
    if (Applying && FieldApplying==ItemId) { CityNotice(TEXT("Artigo em utilização")); return; }
    SyncFieldPack(*Runner);
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
    auto* External=Stock(FieldTarget.Get());
    auto* Source=Find(FieldPack,ItemId) ? &FieldPack : Find(FieldEquipment,ItemId) ? &FieldEquipment :
        External && Find(*External,ItemId) ? External : nullptr;
    if (!Source) return;
    FPryFieldItem Item=*Find(*Source,ItemId);
    if (Source==&FieldEquipment && IsVest(Item.Kind)) Item.StoredArmor=Runner->Armor;
    const EZone Zone=static_cast<EZone>(RawZone);
    if (Source==External && (Item.Kind==Silk || Item.Kind==Watch || Item.Kind==Case))
    {
        const auto* Identity=Runner->GetPlayerState<APryPlayerState>();
        if (!Identity || Identity->Profile!=PryCity::Thief)
        {
            CityNotice(TEXT("Só o ladrão pode recolher valores para extrair"));
            return;
        }
    }

    if (Zone==EZone::Hotbar)
    {
        if (FieldAuthorityMode!=Mode(EMode::Player) || Source==External || Item.Kind==Case) return;
        const int32 Previous=FieldShortcuts.IndexOfByKey(ItemId);
        if (Cell==INDEX_NONE)
        {
            if (Previous!=INDEX_NONE) FieldShortcuts[Previous]=0;
        }
        else
        {
            if (!FieldShortcuts.IsValidIndex(Cell)) return;
            if (Previous!=INDEX_NONE) Swap(FieldShortcuts[Previous],FieldShortcuts[Cell]);
            else FieldShortcuts[Cell]=ItemId;
        }
        ForceNetUpdate();
        return;
    }

    auto* Destination=Zone==EZone::Pack ? &FieldPack :
        Zone==EZone::Equipment && FieldAuthorityMode==Mode(EMode::Player) ? &FieldEquipment :
        Zone==EZone::External ? External : nullptr;
    if (!Destination || Cell<INDEX_NONE || Cell>=Capacity) return;
    if (Destination==External && Item.bPersonal && !Supplies(Item.Kind) && Item.Kind!=Silk && Item.Kind!=Watch)
    {
        CityNotice(TEXT("O equipamento de serviço fica contigo"));
        return;
    }

    if (IsVest(Item.Kind) && Source!=Destination &&
        (Source==&FieldEquipment || Destination==&FieldEquipment))
    {
        if (Applying) { CityNotice(TEXT("Termina a aplicação antes de trocar de colete")); return; }
        auto Next=Wallet;
        Next.Vest=Destination==&FieldEquipment && Item.bPersonal ? Item.Kind : 0;
        if (Next.Used()+Goods().Load()>Next.Capacity())
        {
            CityNotice(TEXT("Liberta espaço na carga antes de tirares o Lota"));
            return;
        }
    }

    if (Zone==EZone::Equipment)
    {
        if (Cell==INDEX_NONE)
        {
            if (IsVest(Item.Kind)) Cell=2;
            else Cell=FieldEquipment.ContainsByPredicate([](const FPryFieldItem& P){return P.Cell==0;}) ? 1 : 0;
        }
        if ((Cell!=2 || !IsVest(Item.Kind)) && ((Cell!=0 && Cell!=1) || !IsWeapon(Item.Kind)))
        {
            CityNotice(TEXT("Lugar de equipamento incompatível"));
            return;
        }
        if (Item.Cell==Cell && Source==Destination) return;
        const auto* Identity=Runner->GetPlayerState<APryPlayerState>();
        if (!Identity || (Identity->Profile==PryCity::Civil && IsWeapon(Item.Kind))) return;
        auto* Occupied=FieldEquipment.FindByPredicate([Cell](const FPryFieldItem& P){return P.Cell==Cell;});
        int32 ReplacedWeapon=0;
        if (Occupied)
        {
            if (Source==Destination)
            {
                if (IsVest(Item.Kind)!=IsVest(Occupied->Kind)) return;
                Occupied->Cell=Item.Cell;
                Find(FieldEquipment,Item.Id)->Cell=uint8(Cell);
            }
            else
            {
                if (!CanPlace(*Source,*Occupied,Item.Cell,Item.Id))
                {
                    CityNotice(TEXT("Sem espaço para a peça que sai"));
                    return;
                }
                FPryFieldItem Replaced=*Occupied;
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
        if (IsVest(Item.Kind))
        {
            // Keep the moved item and its identity, including for personal vests.
            Wallet.Vest=Item.bPersonal ? Item.Kind : 0;
            Runner->Armor=Item.StoredArmor;
            Runner->SetPlateVest(Item.Kind,false);
            Find(FieldEquipment,Item.Id)->StoredArmor=0;
            ClientStatement(Wallet.Encode(),-2,0);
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
                const int32 Free=FieldShortcuts.IsValidIndex(Cell) && !FieldShortcuts[Cell] ? Cell : FieldShortcuts.IndexOfByKey(0);
                if (Free!=INDEX_NONE) FieldShortcuts[Free]=Item.Id;
            }
        }
        if (IsWeapon(Item.Kind)) Runner->SelectDesign(Item.Kind-WeaponBase);
        ForceNetUpdate();
        return;
    }

    if (Cell==INDEX_NONE) Cell=FirstFit(*Destination,Item,Source==Destination ? ItemId : 0);
    if (!CanPlace(*Destination,Item,Cell,Source==Destination ? ItemId : 0))
    {
        CityNotice(TEXT("A peça não cabe nesse espaço"));
        return;
    }
    if (Source==Destination)
    {
        Find(*Source,ItemId)->Cell=uint8(Cell);
        if (Source==External) SyncFieldTarget(*Runner);
        ForceNetUpdate();
        return;
    }
    if (Source==&FieldEquipment && IsWeapon(Item.Kind) &&
        !FieldEquipment.ContainsByPredicate([ItemId](const FPryFieldItem& P){return P.Id!=ItemId && IsWeapon(P.Kind);}))
    {
        CityNotice(TEXT("Equipa outra arma antes de guardares esta"));
        return;
    }

    if (Item.Kind==Case)
    {
        auto* Car=Cast<APryCar>(FieldTarget.Get());
        auto* Game=GetWorld()->GetAuthGameMode<APryGameMode>();
        const auto* State=GetWorld()->GetGameState<APryGameState>();
        if (!Car || !Game || !State) return;
        if (Source==&FieldPack && Runner->HasCase()) Game->Store(Car);
        else if (Source==External && State->Cargo==Car)
        {
            Runner->UseRevision=State->Revision;
            Game->AssignCargo(Runner);
        }
        const bool bMoved=Destination==&FieldPack ? Runner->HasCase() : State->Cargo==Car;
        if (!bMoved) { CityNotice(TEXT("A mala continua no lugar")); return; }
        Remove(*Source,Item.Id);
        Item.Cell=uint8(Cell);
        Destination->Add(Item);
    }
    else
    {
        if (Destination==External && Item.bPersonal)
        {
            if (Item.Kind==Silk) { if (!Cloth) return; --Cloth; }
            else if (Item.Kind==Watch) { if (!Watches) return; --Watches; }
            else
            {
                if (!PryTrade::Amount(Wallet.Carry,Item.Kind)) return;
                Wallet.Carry-=PryTrade::Unit(Item.Kind);
                ClientStatement(Wallet.Encode(),-2,0);
            }
            Item.bPersonal=false;
        }
        Remove(*Source,Item.Id);
        Item.Cell=uint8(Cell);
        Destination->Add(Item);
        if (Destination==External)
            for (int32& Key : FieldShortcuts) if (Key==Item.Id) Key=0;
        if (Source==External && (Item.Kind==Silk || Item.Kind==Watch))
            if (auto* Identity=Runner->GetPlayerState<APryPlayerState>(); Identity && Identity->Profile==PryCity::Thief)
                Identity->bWanted=true;
    }
    if (Source==&FieldEquipment && IsVest(Item.Kind))
    {
        if (Item.bPersonal) UpdateMarketVest(*Runner,0,true);
        else
        {
            Wallet.Vest=0;
            Runner->SetPlateVest(0,true);
        }
        ClientStatement(Wallet.Encode(),-2,0);
    }
    if (FieldAuthorityMode>Mode(EMode::Player)) SyncFieldTarget(*Runner);
    FieldDefaultWeapon(*Runner);
    CityNotice(FString::Printf(TEXT("%s · %s"),*Describe(Item.Kind).Name,
        Destination==&FieldPack ? TEXT("Mochila") : *FieldTitle));
    ForceNetUpdate();
}

void APryPlayerController::ServerFieldUse_Implementation(int32 ItemId)
{
    auto* Runner=Cast<APryCharacter>(GetPawn());
    if (!bFieldReady || !Bay(GetWorld()) || !Runner || !Runner->OnFootNow() || Runner->HasCase()) return;
    const FPryFieldItem* Item=Find(FieldEquipment,ItemId);
    if (!Item) Item=Find(FieldPack,ItemId);
    if (!Item || (!FieldShortcuts.Contains(ItemId) && FieldAuthorityMode!=Mode(EMode::Player))) return;
    if (IsWeapon(Item->Kind))
    {
        if (FieldOwnsDesign(Item->Kind-WeaponBase)) Runner->SelectDesign(Item->Kind-WeaponBase,true);
        else CityNotice(TEXT("Equipa a arma antes de a usares"));
        return;
    }
    if (!Supplies(Item->Kind) || Applying) return;
    if (Item->bPersonal && !GetWorld()->GetGameState<APryGameState>()->Block)
    {
        ServerTrade(Item->Kind,false,true);
        if (Applying==Item->Kind) FieldApplying=Item->Id;
        return;
    }
    // The test yard uses a temporary wallet, independent of the city account.
    if (Item->bPersonal && (!AdminMode() || !PryTrade::Amount(Wallet.Carry,Item->Kind))) return;
    StartUse(*Runner,Item->Kind);
    FieldApplying=Applying ? ItemId : 0;
}

