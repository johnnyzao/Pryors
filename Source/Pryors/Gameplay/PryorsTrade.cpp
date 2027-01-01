#include "PryorsTrade.h"
#include "PryorsInteraction.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsPurpleJeweller.h"
#include "PryorsMarket.h"
#include "Heists/PryorsJewellerDisplay.h"
#include "PryorsMaps.h"
#include "PryorsRiver.h"
#include "PryorsHomeStore.h"
#include "PryorsCar.h"
#include "PryorsVault.h"
#include "PryorsRoles.h"
#include "Heists/HouseRules.h"
#include "Heists/Missions/HeistMissions.h"
#include "Heists/PryorsCaseWatch.h"
#include "PryorsSfx.h"
#include "PryorsAlpha.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsPort.h"
#include "PryorsProgress.h"
#include "PryorsOnline.h"
#if !UE_BUILD_SHIPPING
#include "../Tests/PryorsPlateDeadline.h"
#endif
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"

APryorsConsignment::APryorsConsignment()
{
    bReplicates=true;
    SetReplicateMovement(true);
    auto* Parcel=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mercadoria"));
    SetRootComponent(Parcel);
    Parcel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Parcel->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
    Parcel->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Palette/M_timber.M_timber")));
    Parcel->SetRelativeScale3D(FVector(.43,.36,.25));
    auto* Band=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cinta"));
    Band->SetupAttachment(Parcel);
    Band->SetStaticMesh(Parcel->GetStaticMesh());
    Band->SetRelativeScale3D(FVector(.24,1.02,1.02));
    Band->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Palette/M_bag.M_bag")));
    Band->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    InitialLifeSpan=120;
}

bool APryorsConsignment::CanTake(const APryorsCharacter& Runner) const
{
    if (!Runner.OnFootNow() || FVector::DistSquared(Runner.GetActorLocation(),GetActorLocation())>FMath::Square(185.)) return false;
    FCollisionQueryParams Trace(SCENE_QUERY_STAT(TradeParcel),false,&Runner);
    return !GetWorld()->LineTraceTestByChannel(Runner.GetPawnViewLocation(),GetActorLocation(),ECC_Visibility,Trace);
}

APryorsConsignment* APryorsConsignment::Nearby(APryorsCharacter* Runner)
{
    const FPryorsInteractionRay Ray(*Runner);
    double Best=DBL_MAX;
    APryorsConsignment* Found=nullptr;
    for (TActorIterator<APryorsConsignment> It(Runner->GetWorld());It;++It)
    {
        const double Score=Ray.Score(It->GetActorLocation(),FVector(21.5,18,12.5),It->GetActorQuat());
        if (Score>=Best || !It->CanTake(*Runner)) continue;
        Found=*It;
        Best=Score;
    }
    return Found;
}

void APryorsPlayerController::ServerUseMarket_Implementation(int32 Revision,int32 Slot)
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || State->Revision!=Revision || FieldAuthorityMode ||
        OpeningFurniture.IsValid() || EmptyingShelf.IsValid() || RecordsOpening.IsValid() || SaleStart>=0) return;
    if (!State->Block)
    {
        const auto* Runner=Cast<APryorsCharacter>(GetPawn());
        if (!State->bCity || !PryorsMaps::IsTwin(GetWorld()) || !Runner || !PryorsRoles::CanRob(*Runner)) return;
    }
    const int32 Site=APryorsMarket::SiteForSlot(Slot);
    if (auto* Market=APryorsMarket::Find(GetWorld(),Site))
        Market->Use(*this,Slot-APryorsMarket::SlotBase(Site));
}

void APryorsPlayerController::ServerUseJeweller_Implementation(int32 Revision,int32 Slot)
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || !State->Block || State->Revision!=Revision || FieldAuthorityMode ||
        OpeningFurniture.IsValid() || EmptyingShelf.IsValid() || RecordsOpening.IsValid() || SaleStart>=0) return;
    if (auto* Shop=APryorsPurpleJeweller::Find(GetWorld())) Shop->Use(*this,Slot);
}

void APryorsPlayerController::ServerUseLoose_Implementation(int32 Revision,AActor* Target)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (auto* Entrance=Cast<APryorsLegendaryEntrance>(Target))
    {
        const auto* State=GetWorld()->GetGameState<APryorsGameState>();
        if (Runner && GM && IsValid(Entrance) && State && State->Revision==Revision && !FieldAuthorityMode &&
            !OpeningFurniture.IsValid() && !EmptyingShelf.IsValid() && !RecordsOpening.IsValid() && SaleStart<0)
            Entrance->Use(*this);
        return;
    }
    if (auto* LoosePiece=Cast<APryorsJewellerDisplay>(Target))
    {
        const auto* State=GetWorld()->GetGameState<APryorsGameState>();
        if (Runner && GM && IsValid(LoosePiece) && State && (State->Block || PryorsMaps::IsTwin(GetWorld())) &&
            State->Revision==Revision && !FieldAuthorityMode &&
            !OpeningFurniture.IsValid() && !EmptyingShelf.IsValid() && !RecordsOpening.IsValid() && SaleStart<0)
            LoosePiece->Use(*this);
        return;
    }
    if (Runner && GM && IsValid(Target)) GM->Interact(Runner,Revision,false,Target);
}

void APryorsPlayerController::ClientAskBase_Implementation()
{
    PryorsOnline::Practice();
    if (PryorsAlpha::Equips(GetWorld()) || VaultSession || bVaultRejected) return;
    VaultSession=MakeShared<FPryorsVaultSession>();
    if (!VaultSession->Open())
    {
        const bool Busy=!VaultSession->Locked();
        const bool Recovery=VaultSession->NeedsRecovery();
        VaultSession.Reset();
        ServerVaultResult(-1,false);
        CityNotice(Busy ? TEXT("Vault in use / Close the other session") :
            Recovery ? TEXT("Vault transaction pending / Keep the receipt") :
            TEXT("Vault unreadable / Purchases and deposits stopped"),false,true);
        return;
    }
    LastSavedBase=VaultSession->Journal.Current;
    ServerEnterCity(LastSavedBase);
}

void APryorsPlayerController::ServerEnterCity_Implementation(const FString& Data)
{
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    // On our match servers the profile only comes from the service, never from the player.
    if (UPryorsProgress::Of(GetWorld()) || !GS || !GS->bCity || GS->Block || !bAskedForBase || bHasBase || bVaultRejected ||
        VaultPicks || !Wallet.Decode(Data)) return;
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (Runner && Wallet.MissionPicks>0 && PryorsRoles::CanRob(*Runner))
    {
        // No field inventory or economic actions until the owner confirms the debit.
        VaultPicks=FMath::Min(5,Wallet.MissionPicks);
        auto Debited=Wallet;
        Debited.MissionPicks-=VaultPicks;
        Statement(Debited.Encode(),PryorsVault::Reserve,VaultPicks);
        return;
    }
    bHasBase=true;
    if (auto* PS=GetPlayerState<APryorsPlayerState>()) PS->MarketPack=uint8(Wallet.Pack);
    if (Runner) UpdateMarketVest(*Runner,uint8(Wallet.Vest),true);
    Statement(Wallet.Encode(),-1,0);
}

void APryorsPlayerController::ServerVaultResult_Implementation(int32 Operation,bool Saved)
{
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    if (UPryorsProgress::Of(GetWorld()) || !GS || !GS->bCity || GS->Block || !bAskedForBase || bVaultRejected) return;
    if (!Saved)
    {
        bVaultRejected=true;
        bHasBase=false;
        VaultSale=VaultPicks=0;
        SaleStart=-1;
        return;
    }
    if (Operation==PryorsVault::Quote && VaultSale>0 && bHasBase)
    {
        // TradeStep rechecks the cargo, position and hold before accepting this quote.
        VaultSale=-VaultSale;
        return;
    }
    if (Operation!=PryorsVault::Reserve || bHasBase || VaultPicks<=0 || VaultPicks>Wallet.MissionPicks) return;
    Wallet.MissionPicks-=VaultPicks;
    bHasBase=true;
    if (auto* PS=GetPlayerState<APryorsPlayerState>()) PS->MarketPack=uint8(Wallet.Pack);
    if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) UpdateMarketVest(*Runner,uint8(Wallet.Vest),true);
    Statement(Wallet.Encode(),-1,0);
}

void APryorsPlayerController::DeliverReservedPicks(APryorsCharacter& Runner)
{
    if (!HasAuthority() || !bHasBase || bVaultRejected || VaultPicks<=0) return;
    const int32 Count=VaultPicks;
    VaultPicks=0;
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game || !PryorsRoles::CanRob(Runner) || !PryorsFieldGrid::AddUnits(
        FieldPack,BayHeists::PickKind,Count,false,[Game]{return Game->AllocateFieldItem();},FieldPackCells()))
        Wallet.MissionPicks+=Count;
    Statement(Wallet.Encode(),PryorsVault::Delivered,0);
}

void APryorsPlayerController::Statement(const FString& Data,int32 Job,int32 Value)
{
    // The lobby plays with a copy of what the player keeps, so nothing done there is written.
    if (APryorsGameState::Peaceful(GetWorld())) return;
    auto* Online=UPryorsProgress::Of(GetWorld());
    if (!Online) { ClientStatement(Data,Job,Value); return; }
    // The service refuses a sale that is out of order, so there is nothing to agree with the player's computer first.
    if (Job==PryorsVault::Quote) { VaultSale=-VaultSale; return; }
    if (Job==PryorsVault::Cancel) return;
    if (Job!=-1) Online->SaveSoon();
    ClientOnline(Data,Job,Value);
}

void APryorsPlayerController::EnterOnline(const PryorsCity::FBase& Profile)
{
    Wallet=Profile;
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (Runner && Wallet.MissionPicks>0 && PryorsRoles::CanRob(*Runner))
    {
        VaultPicks=FMath::Min(5,Wallet.MissionPicks);
        Wallet.MissionPicks-=VaultPicks;
    }
    bHasBase=true;
    if (auto* PS=GetPlayerState<APryorsPlayerState>()) PS->MarketPack=uint8(Wallet.Pack);
    if (Runner) UpdateMarketVest(*Runner,uint8(Wallet.Vest),true);
    ClientOnline(Wallet.Encode(),-1,0);
    // Authentication can finish after the pawn has received its starting equipment.
    if (FieldReady()) OpenHomePack();
}

void APryorsPlayerController::ClientOnline_Implementation(const FString& Data,int32 Job,int32 Value)
{
    PryorsCity::FBase Next;
    if (!Next.Decode(Data)) return;
    PryorsOnline::Enter();
    bHasBase=true;
    if (Job==-1) { Wallet=Next; return; }
    ShowStatement(Next,Job,Value);
}

void APryorsPlayerController::ClientStatement_Implementation(const FString& Data,int32 Job,int32 Value)
{
    // The free equipment of an Alpha-Tester room or the TestZone never reaches the vault on this computer.
    if (PryorsAlpha::Equips(GetWorld()) || !VaultSession) return;
    PryorsCity::FBase NewBase;
    auto& Journal=VaultSession->Journal;
    bool Valid=NewBase.Decode(Data) && NewBase.Encode()==Data;
    if (Job==PryorsVault::Reserve || Job==PryorsVault::Quote)
    {
        PryorsCity::FBase Expected;
        Valid=Valid && Expected.Decode(Journal.Current) && Value>0;
        if (Job==PryorsVault::Reserve && Valid && Value==FMath::Min(5,Expected.MissionPicks))
            Expected.MissionPicks-=Value;
        else if (Job==PryorsVault::Quote && Valid && Value<=PryorsTrade::Limit-Expected.Credits)
            Expected.Credits+=Value;
        else Valid=false;
        Valid=Valid && Expected.Encode()==Data;
    }
    if (Job==-1 && Valid && !Journal.Rejected && Data==Journal.Current)
    {
        Wallet=NewBase;
        bHasBase=true;
        return;
    }
    const bool Saved=Valid && Job!=-1 && Journal.Apply(*VaultSession,Data,Job);
    if (!Saved)
    {
        Journal.Reject();
        ServerVaultResult(Job,false);
        bVaultRejected=true;
        bHasBase=false;
        UE_LOG(LogTemp,Warning,TEXT("PRYORS_CITY payout=%d saved=0 credits=%d value=%d"),Job,NewBase.Credits,Value);
        CityNotice(Journal.Conflict && Journal.Pending ? TEXT("Vault transaction pending / Keep the receipt") :
            Journal.Pending ? TEXT("Vault payment pending / Rejoin to retry") :
            TEXT("Vault unavailable / Transaction not saved"),false,true);
        return;
    }
    LastSavedBase=Journal.Current;
    if (Job==PryorsVault::Reserve || Job==PryorsVault::Quote)
    {
        ServerVaultResult(Job,true);
        return;
    }
    if (Job==PryorsVault::Cancel) return;
    ShowStatement(NewBase,Job,Value);
}

void APryorsPlayerController::ShowStatement(const PryorsCity::FBase& Next,int32 Job,int32 Value)
{
    Wallet=Next;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_CITY payout=%d saved=1 credits=%d value=%d pack=%d"),Job,Wallet.Credits,Value,Wallet.Pack);
    if (Job==-2 && Value>0) PryorsSfx::PurchaseCue(this);
    if (Job==-2 && Value==-PryorsRoles::SalaryPay) CityNotice(FString::Printf(TEXT("Police salary   +%d"),-Value));
    if (Job==-9)
    {
        if (GetNetMode()!=NM_ListenServer)
            UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("Base"));
        else bRiverLeaving=false;
        return;
    }
    if (Job<0) return;
    if (Job==PryorsCity::Thief && GetNetMode()!=NM_ListenServer)
    {
        GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastSale=
            FString::Printf(TEXT("Dock sale   +$%d   ·   Balance updated"),Value);
        UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("Base"));
        return;
    }
    CityNotice(FString::Printf(TEXT("%s   +%d"),Job==PryorsCity::Civil ? TEXT("Package delivered") :
        Job==PryorsCity::Police ? TEXT("Arrest confirmed") : TEXT("Dock sale"),Value));
}

void APryorsPlayerController::CityReward(uint8 Job,int32 Sale,bool Bank)
{
    using namespace PryorsCity;
    if (!HasAuthority() || !bHasBase || Job>Civil) return;
    const int32 Value=Job==Thief ? Sale+(Bank ? 1200 : 0) : Job==Police ? 450 : 300;
    if (Value<=0) return;
    if (Bank && Wallet.Hauls<PryorsTrade::Limit) ++Wallet.Hauls;
    if (Job==Police && DutyPoints<PryorsTrade::Limit) ++DutyPoints;
    if (Job==Police && Wallet.Arrests<PryorsTrade::Limit) ++Wallet.Arrests;
    if (Job==Civil && Wallet.Deliveries<PryorsTrade::Limit) ++Wallet.Deliveries;
    auto* Online=UPryorsProgress::Of(GetWorld());
    int32 Paid=FMath::Min(Value,PryorsTrade::Limit-Wallet.Credits);
    if (Online && Job==Thief) Paid=Online->Sell(*this,Value);
    else if (Job==Thief) Wallet.Credits+=Paid;
    else EarnNotes(Paid);
    Statement(Wallet.Encode(),Job,Paid);
}

void APryorsPlayerController::LoseGoods(APryorsCharacter* Runner,bool Drop,bool bDeath,bool bSold)
{
    if (!HasAuthority()) return;
    if (bSold && !Drop && !bDeath && UPryorsProgress::Of(GetWorld()))
    {
        // Online weapons are saved from the live inventory. Only consume the goods in the quote.
        FieldPack.RemoveAll([this](const FPryorsFieldItem& Item)
        {
            using namespace PryorsFieldGrid;
            if (Item.bPersonal ? Item.Kind!=Silk && Item.Kind!=Watch : !IsValuable(Item.Kind)) return false;
            for (int32& Key:FieldShortcuts) if (Key==Item.Id) Key=0;
            return true;
        });
        ForceNetUpdate();
    }
    else ClearFieldLoot(Runner,Drop,bDeath);
    // Personal watches and silk are already in the death bag via SyncFieldPack.
    if (Drop && !(bDeath && bFieldReady) && Goods().Any() && Runner && !Runner->Ride)
    {
        FVector Point=Runner->GetActorLocation();
        FHitResult Floor;
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(TradeFloor),false,Runner);
        if (GetWorld()->LineTraceSingleByChannel(Floor,Point,Point-FVector(0,0,350),ECC_Visibility,Trace))
        {
            Point=Floor.ImpactPoint+FVector(0,0,14);
            if (auto* Box=GetWorld()->SpawnActor<APryorsConsignment>(Point,FRotator::ZeroRotator))
                Box->Contents=Goods();
        }
    }
    Cloth=Watches=0;
    SaleStart=-1;
    Applying=0;
    RepairTarget.Reset();
}

bool APryorsGameMode::TradeAction(APryorsCharacter* Player,bool Drop,AActor* Target)
{
    using namespace PryorsCity;
    auto* PC=Cast<APryorsPlayerController>(Player->GetController());
    auto* PS=Player->GetPlayerState<APryorsPlayerState>();
    if (!PC || !PS || PC->bVaultRejected) return false;
    const FVector Here=Player->GetActorLocation();
    if (Drop)
    {
        if (Holder.Get()==Player || !PC->Goods().Any()) return false;
        PC->LoseGoods(Player,true);
        return true;
    }
    if (!PC->bHasBase) return true;
    if (!Target && PryorsMaps::AtMarket(GetWorld(),Here))
    {
        PC->ClientMarket();
        return true;
    }
    if (PS->Profile!=Thief) return false;
    if (auto* Box=Cast<APryorsConsignment>(Target); Box && Box->CanTake(*Player))
    {
        if (!PC->CanPickUpNow()) return true;
        // Simulate the same insertion order as SyncFieldPack, including fragmented rows.
        PC->FieldTick(*Player);
        auto Grid=PC->SeizablePack();
        int32 TemporaryId=MAX_int32;
        const auto Fit=[&](uint8 Kind,int32 Available)
        {
            int32 Taken=0;
            while (Taken<Available && PryorsFieldGrid::Insert(Grid,{TemporaryId--,Kind,0,true},INDEX_NONE,PC->FieldPackCells())) ++Taken;
            return Taken;
        };
        const int32 W=Fit(PryorsFieldGrid::Watch,Box->Contents.Watches);
        const int32 C=Fit(PryorsFieldGrid::Silk,Box->Contents.Cloth);
        if (!C && !W)
        {
            PC->CityNotice(TEXT("No space for the goods"),true);
            return true;
        }
        PC->RecordPickup();
        PC->Watches+=W;
        PC->Cloth+=C;
        PC->FieldTick(*Player);
        Box->Contents.Watches-=W;
        Box->Contents.Cloth-=C;
        if (!Box->Contents.Any()) Box->Destroy();
        if (W) PC->ClientPickup(PryorsFieldGrid::Watch,W);
        if (C) PC->ClientPickup(PryorsFieldGrid::Silk,C);
        return true;
    }
    return false;
}

bool APryorsPlayerController::LeavePorto(APryorsCharacter& Runner)
{
    if (bRiverLeaving) return true;
    APryorsCar* Car=Runner.Ride.Get();
    if (!Car || !HasAuthority() || !bFieldReady || Runner.Out() ||
        VaultSale || VaultPicks || !Car->Running() || !PryorsMaps::IsTwin(GetWorld()))
    {
        RiverVehicle.Reset();
        return false;
    }
    const double Now=GetWorld()->GetTimeSeconds();
    const FVector Position=Car->GetActorLocation();
    const bool Leaving=RiverVehicle.Get()==Car && Now-RiverTime<=.5 &&
        PryorsRiver::Crossed(RiverPrevious,Position);
    RiverVehicle=Car;
    RiverTime=Now;
    RiverPrevious=Position;
    if (!Leaving) return false;

    using namespace PryorsFieldGrid;
    auto Next=Wallet;
    const bool Driver=Car->Driver==&Runner;
    const auto Store=[&Next,Notes=UsesNotes()](const auto& Items,bool bTrunk)
    {
        for (const auto& Item:Items)
        {
            if (Item.bPersonal || Item.bAdminSample) continue;
            // TakeHome handles carried keys once. Only the driver takes trunk keys.
            if (bTrunk && IsPortoCredential(Item.Kind))
            {
                if (!(Notes ? PryorsHomeStore::Arrive(Next,Item) : PryorsHomeStore::StoreCargo(Next,Item))) return false;
                continue;
            }
            if (!IsValuable(Item.Kind)) continue;
            if (Notes && Item.Kind==Cash)
            {
                if (Item.Count>PryorsTrade::MostPackCells*CashStack-Next.PackNotes) return false;
                Next.PackNotes+=Item.Count;
            }
            else if (!PryorsHomeStore::StoreCargo(Next,Item)) return false;
        }
        return true;
    };
    const auto AddGoods=[&Next](uint8 Kind,int32 Count)
    {
        for (int32 I=0;I<Count;++I)
        {
            FPryorsFieldItem Item;
            Item.Kind=Kind;
            Item.Count=1;
            if (!PryorsHomeStore::StoreCargo(Next,Item)) return false;
        }
        return true;
    };
    const auto Before=Wallet;
    bool Fits=Store(FieldPack,false) && (!Driver || Store(Car->FieldStock,true)) &&
        AddGoods(Silk,Cloth) && AddGoods(Watch,Watches);
    if (Fits)
    {
        Wallet=Next;
        Fits=TakeHome(Runner,false);
    }
    if (!Fits || !TakeHome(Runner,true))
    {
        Wallet=Before;
        CityNotice(TEXT("No room at home for what you carry. Drop something first."));
        return false;
    }
    if (auto* State=Runner.GetPlayerState<APryorsPlayerState>()) State->ClearWanted();
    bRiverLeaving=true;
    const auto Cargo=[](const FPryorsFieldItem& Item){return !Item.bPersonal && !Item.bAdminSample && IsValuable(Item.Kind);};
    FieldPack.RemoveAll(Cargo);
    // The local cash pouch already has its own persistent balance.
    if (Driver) Car->FieldStock.RemoveAll([](const FPryorsFieldItem& Item)
        { return !Item.bPersonal && !Item.bAdminSample && PryorsHomeStore::IsCargo(Item.Kind); });
    Cloth=Watches=0;
    if (auto* Online=UPryorsProgress::Of(GetWorld())) Online->SaveDeparture(*this);
    else Statement(Wallet.Encode(),-9,0);
    return true;
}

void APryorsGameMode::TradeStep()
{
    auto* GS=GetGameState<APryorsGameState>();
    for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
    {
        // A slow listen host and a remote client can advance at different rates.
        // Expire the fixed report on the same clock that issued it.
        if (GS && GS->bCity && !GS->Block && It->ReportUntil>0)
        {
            const auto* Duty=It->GetPlayerState<APryorsPlayerState>();
            It->Dispatch.Step(**It,GS->GetServerWorldTimeSeconds(),Duty && Duty->bOnDuty && Duty->Profile==PryorsCity::Police);
        }
        auto* Runner=Cast<APryorsCharacter>(It->GetPawn());
        const auto* OfficerState=It->GetPlayerState<APryorsPlayerState>();
        if (It->Shift.Step(*It,GS,OfficerState && OfficerState->bOnDuty ? OfficerState : nullptr,Runner)>0 &&
            It->DutyPoints<PryorsTrade::Limit) ++It->DutyPoints;
        if (!Runner || It->bRiverLeaving) continue;
        if (!It->bAskedForBase)
        {
            It->bAskedForBase=true;
            // On our match servers the profile comes with the proof of identity (ServerSocialProof).
            if (UPryorsProgress::Of(GetWorld())) It->CityNotice(TEXT("Loading your online progress"));
            else It->ClientAskBase();
        }
        if (!It->bHasBase || It->bVaultRejected) continue;
#if !UE_BUILD_SHIPPING
        if (PryorsPlateDeadline::Subject.Get()==Runner &&
            GS && PryorsPlateDeadline::Ready(**It,GS->GetServerWorldTimeSeconds()))
            PryorsPlateDeadline::Tick(**It,*Runner,GS->GetServerWorldTimeSeconds());
        else
#endif
            It->TradeTick(Runner);
        It->FieldTick(*Runner);
        if (!It->bHasBase || It->bVaultRejected) continue;
        if (GS && !GS->Block && Holder.Get()!=Runner && It->LeavePorto(*Runner)) continue;
        const FVector Here=Runner->GetActorLocation();
        // Goods alone can be sold at the side desk or in the main extraction strip.
        // The bank case always uses the central delivery lane.
        const bool Desk=PryorsMaps::AtExchange(GetWorld(),Here);
        const int32 Sale=It->Goods().Value()+It->FieldLootValue();
        const bool AtDock=Sale>0 && Holder.Get()!=Runner && Runner->OnFootNow() &&
            Runner->GetCharacterMovement()->IsMovingOnGround() && (Desk || PryorsPort::AtQuay(GetWorld(),Here));
        const int32 Room=It->UsesNotes() ? It->Wallet.HomeLimit() : PryorsTrade::Limit;
        const bool OverLimit=AtDock && Sale>Room-It->Wallet.Credits;
        const bool bNoRoom=AtDock && !OverLimit && !It->TakeHome(*Runner,false);
        if (!AtDock || OverLimit || bNoRoom || (It->VaultSale<0 && (Sale!=-It->VaultSale || It->SaleStart<0)))
        {
            if (It->VaultSale<0)
            {
                It->VaultSale=0;
                It->Statement(It->Wallet.Encode(),PryorsVault::Cancel,0);
            }
            if (OverLimit && It->SaleStart!=-2) It->CityNotice(Room<PryorsTrade::Limit ?
                TEXT("The basement only holds 150 000. Buy a plot in My Base.") : TEXT("Balance limit reached. You kept the loot."));
            if (bNoRoom && It->SaleStart!=-2) It->CityNotice(TEXT("No room at home for what you carry. Drop something first."));
            It->SaleStart=OverLimit || bNoRoom ? -2 : -1;
            continue;
        }
        if (It->VaultSale>0) continue;
        const double Now=GS->GetServerWorldTimeSeconds();
        if (It->SaleStart<0) It->SaleStart=Now;
        if ((Now-It->SaleStart)*1000<PryorsRules::CaseState::Hold) continue;
        if (!It->VaultSale)
        {
            It->KeepPouch();
            auto Offer=It->Wallet;
            Offer.Credits+=Sale;
            It->VaultSale=Sale;
            It->Statement(Offer.Encode(),PryorsVault::Quote,Sale);
            continue;
        }
        It->VaultSale=0;
        // First Night may issue its own reliable statement inside Sale. It must
        // include the dock credit even if persistence fails before the next RPC.
        int32 Paid=Sale;
        if (auto* Online=UPryorsProgress::Of(GetWorld())) Paid=Online->Sell(**It,Sale);
        else It->Wallet.Credits+=Sale;
        It->TakeHome(*Runner,true);
        // A salary taken home is not a sale of stolen goods.
        const int32 Stolen=Sale-FMath::Min(It->CleanNotes,It->PocketCash());
        It->CleanNotes=0;
        if (auto* Missions=It->FindComponentByClass<UHeistMissions>(); Missions && Stolen>0) Missions->Sale(Sale);
        if (auto* Dossier=UPryorsCaseWatch::Of(*It)) Dossier->Sold(Stolen);
        if (auto* State=Runner->GetPlayerState<APryorsPlayerState>()) State->ClearWanted();
        ClearJob(Runner,false,true);
        if (GetNetMode()==NM_ListenServer && It->IsLocalController()) ResetRunner(Runner);
        It->Statement(It->Wallet.Encode(),PryorsCity::Thief,Paid);
    }
}
