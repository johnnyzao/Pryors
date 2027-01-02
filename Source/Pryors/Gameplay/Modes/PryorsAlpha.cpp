#include "PryorsAlpha.h"
#include "PryorsArena.h"
#include "PryorsCombatKits.h"
#include "PryorsBlock.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsCaldera.h"
#include "PryorsSettings.h"
#include "PryorsTradeRules.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "IPAddress.h"
#include "Misc/ConfigCacheIni.h"
#include "SocketSubsystem.h"
#include "TimerManager.h"

namespace
{
    constexpr TCHAR Section[]=TEXT("Pryors.Alpha"), AddressKey[]=TEXT("Address");
}

bool PryorsAlpha::Active(const UWorld* World)
{
    const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
    return State && State->bAlpha;
}

bool PryorsAlpha::IsPracticeTarget(const APryorsCharacter& Runner)
{
    return Runner.BotNumber>=FPryorsBlock::LabFirst && Runner.BotNumber<=FPryorsBlock::RigLast && Active(Runner.GetWorld());
}

bool PryorsAlpha::Equips(const UWorld* World)
{
    if (Active(World)) return true;
    const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
    return State && State->Block && State->Block->Shop.bLab && !State->Block->bLobby && World->GetNetMode()==NM_Standalone &&
        (State->Block->bHome || World->URL.HasOption(TEXT("Kit")));
}

TArray<const APryorsPlayerState*> PryorsAlpha::Members(const UWorld* World,int32 Choice)
{
    TArray<const APryorsPlayerState*> Found;
    const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
    if (!State) return Found;
    for (const auto& Entry : State->PlayerArray)
        if (const auto* Player=Cast<APryorsPlayerState>(Entry.Get()); Player && !Player->IsInactive() && !Player->IsABot() &&
            (Choice==SoloChoice ? Player->RoomTeam>=FirstSolo : Player->RoomTeam==FirstTeam+Choice)) Found.Add(Player);
    Found.Sort([](const APryorsPlayerState& A,const APryorsPlayerState& B){ return A.GetPlayerId()<B.GetPlayerId(); });
    return Found;
}

void PryorsAlpha::JoinTeam(const UWorld& World,APryorsPlayerState& Player,int32 Choice)
{
    if (PryorsArena::Active(&World) && Choice!=SoloChoice) return;
    if (Choice<0 || Choice>SoloChoice) return;
    int32 Team=FirstTeam+Choice;
    if (Choice==SoloChoice)
    {
        TSet<int32> Taken;
        for (const auto* Other : Members(&World,SoloChoice)) if (Other!=&Player) Taken.Add(Other->RoomTeam);
        Team=FMath::Max<int32>(Player.RoomTeam,FirstSolo);
        if (Taken.Contains(Team)) for (Team=FirstSolo;Taken.Contains(Team);++Team) {}
    }
    Player.RoomTeam=Team;
    // The two sides of the rest of the game stay valid: even teams are East.
    Player.bEast=Team%2==0;
    Player.Profile=Player.bEast ? PryorsCity::Police : PryorsCity::Thief;
    Player.ForceNetUpdate();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_ALPHA team=%d player=%d solo=%d"),Team,Player.GetPlayerId(),int32(Team>=FirstSolo));
}

bool PryorsAlpha::SameTeam(const APryorsCharacter& A,const APryorsCharacter& B)
{
    if (PryorsArena::Active(A.GetWorld())) return &A==&B;
    if (!Active(A.GetWorld())) return A.East()==B.East();
    const auto* Mine=A.GetPlayerState<APryorsPlayerState>();
    const auto* Theirs=B.GetPlayerState<APryorsPlayerState>();
    return Mine && Theirs && Mine->RoomTeam && Theirs->RoomTeam ? Mine->RoomTeam==Theirs->RoomTeam : A.SquadMate(B);
}

APryorsCharacter* PryorsAlpha::ArrestTarget(const APryorsCharacter& Officer)
{
    const auto* Identity=Officer.GetPlayerState<APryorsPlayerState>();
    const auto* PC=Cast<APryorsPlayerController>(Officer.GetController());
    if (!Active(Officer.GetWorld()) || !Identity || Identity->Profile!=PryorsCity::Police ||
        !Officer.OnFootNow() || !PC || PC->bArrivalChoice || PC->bAwaitingReturn) return nullptr;
    APryorsCharacter* Target=nullptr;
    double Closest=210.;
    for (TActorIterator<APryorsCharacter> It(Officer.GetWorld());It;++It)
    {
        const auto* Suspect=It->GetPlayerState<APryorsPlayerState>();
        if (!Suspect || Suspect->Profile!=PryorsCity::Thief || !Suspect->IsWanted() ||
            !It->OnFootNow() || SameTeam(Officer,**It)) continue;
        const double Distance=FVector::Dist(Officer.GetActorLocation(),It->GetActorLocation());
        if (Distance>Closest || !Caldera::CanSee(Officer,It->GetActorLocation()) ||
            !PC->LineOfSightTo(*It,Officer.GetPawnViewLocation())) continue;
        if (Officer.HasAuthority())
        {
            const auto* Other=Cast<APryorsPlayerController>(It->GetController());
            if (!Other || Other->bArrivalChoice || Other->bAwaitingReturn ||
                PryorsFieldGrid::Units(Other->SeizablePack(),PryorsFieldGrid::Cash)<=0) continue;
        }
        Target=*It;
        Closest=Distance;
    }
    return Target;
}

FVector PryorsAlpha::EntryCentre(bool bEast)
{
    // Mirror the two rings across the old shared entrance.
    return FPryorsBlock::Origin+FVector(-4200+(bEast ? 650 : -650),0,100);
}

FTransform PryorsAlpha::Entry(const APryorsPlayerState& Player,int32 Index)
{
    // The ring leaves the capsule inside the circle and 250 cm between neighbours.
    const FVector Arm=FRotator(0,30+Index*360./EntryCount,0).Vector()*(EntryRadius-80);
    // Three rings for every team: one per side and the old shared entrance between them. Taken places are skipped.
    const bool bMiddle=(Player.RoomTeam-1)%4>=2;
    const FVector Centre=bMiddle ? (EntryCentre(false)+EntryCentre(true))*.5 : EntryCentre(Player.bEast);
    return FTransform(FRotator::ZeroRotator,Centre+Arm);
}

void APryorsPlayerController::ClientChooseReturn_Implementation(int32 Kit)
{
    auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || !State->Block || !GetPawn())
    {
        // On arrival the room itself may still be loading.
        FTimerHandle Retry;
        GetWorldTimerManager().SetTimer(Retry,FTimerDelegate::CreateWeakLambda(this,[this,Kit]{ ClientChooseReturn_Implementation(Kit); }),.2f,false);
        return;
    }
    CloseFieldInventory();
    RoomKit=Kit;
    bChoosingReturn=true;
    // Alone in the TestZone there are no teams to choose.
    if (PryorsAlpha::Active(GetWorld())) State->Block->Shop.OpenTeams(*this);
    else State->Block->Shop.OpenKits(*this);
}

void APryorsPlayerController::ServerJoinTeam_Implementation(int32 Choice)
{
    auto* Identity=GetPlayerState<APryorsPlayerState>();
    auto* Mode=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if ((!bAwaitingReturn && !bArrivalChoice) || !Identity || !Mode || !PryorsAlpha::Active(GetWorld())) return;
    const int32 Before=Identity->RoomTeam;
    PryorsAlpha::JoinTeam(*GetWorld(),*Identity,Choice);
    // A squad never spans two rival teams.
    if (Identity->RoomTeam!=Before) Mode->LeaveSquad(Identity);
}

void APryorsPlayerController::ServerChooseReturn_Implementation(int32 Kit)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    auto* Mode=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (PryorsArena::Active(GetWorld())) return;
    const bool bReturn=bAwaitingReturn && Runner && Runner->Out();
    if ((!bReturn && !bArrivalChoice) || !Runner || !Mode || !PryorsAlpha::Equips(GetWorld()) ||
        !PryorsCombatKits::Valid(Kit)) return;
    RoomKit=Kit;
    Mode->ResetRunner(Runner,true);
    if (Runner->Out()) return;
    // ResetRunner already equipped a returning room player, including the protected pouch.
    if (!bReturn || !PryorsAlpha::Active(GetWorld())) ResetTestZoneInventory(*Runner);
    bAwaitingReturn=bArrivalChoice=false;
    ClientReturnReady();
}

void APryorsPlayerController::ClientReturnReady_Implementation()
{
    bChoosingReturn=false;
    auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || !State->Block) return;
    auto& Shop=State->Block->Shop;
    if (Shop.PendingDrawCar!=INDEX_NONE)
    {
        const int32 Model=Shop.PendingDrawCar;
        Shop.PendingDrawCar=INDEX_NONE;
        const auto* Runner=Cast<APryorsCharacter>(GetPawn());
        if (!Runner || !FPryorsBlockShop::Available(*Runner))
        {
            CityNotice(TEXT("Car delivery unavailable"),true);
            return;
        }
        const int32 Skin=UPryorsConnection::CarSkin(Model);
        if (HasAuthority()) Shop.DeliverCar(*this,Model,INDEX_NONE,true,Skin);
        else ServerTestZoneCar(Model,INDEX_NONE,true,Skin);
        return;
    }
    Shop.BeginCarDraw(*this);
}

void PryorsAlpha::Step(APryorsGameMode& Game)
{
    for (TActorIterator<APryorsPlayerController> It(Game.GetWorld());It;++It)
    {
        auto* Runner=Cast<APryorsCharacter>(It->GetPawn());
        if (!Runner) continue;
        const bool bArriving=!It->FieldReady();
        if (bArriving) It->EquipAlpha(*Runner);
        // The same opening protection as every return. It starts when the player takes control, not while their game loads.
        // It also lasts while the player is still choosing a team.
        if (bArriving || It->AcknowledgedPawn!=Runner || It->bArrivalChoice) Runner->ShieldUntil=Runner->Clock()+EntryProtection;
        if (It->bArrivalChoice && !It->bArrivalAsked && !bArriving && It->AcknowledgedPawn==Runner)
        {
            It->bArrivalAsked=true;
            It->ClientChooseReturn(It->RoomKit);
        }
        if (Runner->GetActorLocation().Z<-500 && !Runner->Out()) Game.ResetRunner(Runner);
        It->TradeTick(Runner);
        It->FieldTick(*Runner);
    }
}

void APryorsPlayerController::EquipAlpha(APryorsCharacter& Runner,bool bRoomRespawn)
{
    if (!HasAuthority() || !PryorsAlpha::Equips(GetWorld())) return;
    using namespace PryorsTrade;
    SaleStart=-1;
    Applying=FieldApplying=0;
    Runner.Consuming=0;
    // A room fills the kit again for every life. Alone in the TestZone, what a death took stays lost until a restart.
    const bool bFill=!bFieldReady || PryorsAlpha::Active(GetWorld());
    const uint64 Left=Wallet.Carry;
    // This wallet only exists in this session. The player's vault is neither read nor written.
    Wallet={};
    // Lookout: the two-plate vest, so a plate change happens early in every duel.
    Wallet.Vest=Lookout;
    // The travel backpack opens all six hotbar keys, so the kit's supplies have room next to the weapons.
    Wallet.Pack=Duffel5;
    Wallet.Owned=1<<Lookout|1<<Duffel5;
    if (auto* Identity=GetPlayerState<APryorsPlayerState>())
    {
        Identity->MarketPack=uint8(Duffel5);
        Identity->ForceNetUpdate();
    }
    const TPair<int32,int32> Kit[]={{Plate,PryorsAlpha::Plates},{MedicKit,PryorsAlpha::Kits},
        {Syringe,PryorsAlpha::Syringes},{Cocaine,PryorsAlpha::Cocaines},{RepairKit,PryorsAlpha::RepairKits}};
    Wallet.Carry=Left;
    if (bFill)
    {
        Wallet.Carry=0;
        // What the pouch kept counts as part of the new kit.
        for (const auto& Supply : Kit)
            Wallet.Carry+=Unit(Supply.Key)*FMath::Max(0,Supply.Value-PryorsFieldGrid::Units(FieldPouch,uint8(Supply.Key)));
    }
    // A fatal drop removed the weapons. Rebuild the selected kit without replacing the pouch.
    TOptional<FPryorsFieldItem> Pouch;
    if (bRoomRespawn)
    {
        if (const auto* Worn=FieldEquipment.FindByPredicate([](const FPryorsFieldItem& Item){ return PryorsFieldGrid::IsPouch(Item.Kind); }))
            Pouch=*Worn;
        bFieldReady=false;
    }
    const bool bFirstKit=!bFieldReady && (PryorsAlpha::Active(GetWorld()) || bAwaitingReturn) && RoomKit!=INDEX_NONE;
    if (!bFieldReady) BeginField(Runner);
    if (Pouch.IsSet()) FieldEquipment.Add(Pouch.GetValue());
    UpdateMarketVest(Runner,Lookout,true);
    Runner.Armor=PryorsRules::PlateCapacity(Runner.PlateVest);
    // A stack kept on the hotbar is filled there. Anything else added goes to the backpack and would split the supply in two.
    if (bFill)
        for (const auto& Supply : Kit)
            if (auto* Held=FieldPack.FindByPredicate([&](const FPryorsFieldItem& Entry)
                { return Entry.bPersonal && Entry.Kind==Supply.Key && Entry.Cell==PryorsFieldGrid::HotbarCell; }))
                Held->Count=FMath::Max<int32>(Held->Count,FMath::Min<int32>(Amount(Wallet.Carry,uint8(Supply.Key)),PryorsFieldGrid::StackLimit(uint8(Supply.Key))));
    SyncFieldPack(Runner);
    // Bind the kit's supplies to their keys, but never move a shortcut the player chose.
    for (const uint8 Kind : {uint8(Plate),uint8(MedicKit),uint8(Regenerator),uint8(PryorsFieldGrid::UtilityBase+Caldera::Shock)})
    {
        const bool bUtility=PryorsFieldGrid::IsUtility(Kind);
        const auto Bound=[&](const FPryorsFieldItem& Item)
        {
            return (bUtility ? PryorsFieldGrid::IsUtility(Item.Kind) : Item.Kind==Kind) && FieldShortcuts.Contains(Item.Id);
        };
        const auto Carried=FieldCarried();
        const auto* Item=Carried.FindByPredicate([Kind](const FPryorsFieldItem& Entry){ return Entry.Kind==Kind; });
        const int32 Free=PryorsFieldGrid::FreeShortcut(FieldShortcuts,Kind);
        if (Item && Free!=INDEX_NONE && !Carried.ContainsByPredicate(Bound))
        {
            FieldShortcuts[Free]=Item->Id;
            for (auto& Entry : FieldPack) if (Entry.Id==Item->Id) Entry.Cell=PryorsFieldGrid::HotbarCell;
        }
    }
    if (bFill)
    {
        TArray<FPryorsFieldItem> Sorted,Bag;
        for (const auto& Entry : FieldPack)
            if (Entry.Cell==PryorsFieldGrid::HotbarCell) Sorted.Add(Entry);
            else Bag.Add(Entry);
        bool bFit=true;
        for (auto& Entry : Bag) if (!PryorsFieldGrid::Insert(Sorted,Entry,INDEX_NONE,FieldPackCells())) { bFit=false; break; }
        if (bFit) FieldPack=MoveTemp(Sorted);
    }
    FieldDefaultWeapon(Runner);
    SyncLocalNotes(true);
    if (bFirstKit && !ApplyCombatKit(Runner,RoomKit))
        UE_LOG(LogTemp,Warning,TEXT("PRYORS_ALPHA failed to apply entry kit %d"),RoomKit);
    Runner.ForceNetUpdate();
    ForceNetUpdate();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_ALPHA kit player=%d east=%d pack=%d equipment=%d armor=%d at=%s"),
        PlayerState ? PlayerState->GetPlayerId() : -1,int32(Runner.East()),FieldPack.Num(),FieldEquipment.Num(),
        Runner.Armor,*Runner.GetActorLocation().ToCompactString());
}

const TArray<FString>& PryorsAlpha::HostAddresses()
{
    static const TArray<FString> Found=[]
    {
        TArray<FString> Result;
        TArray<TSharedPtr<FInternetAddr>> Adapters;
        auto* Sockets=ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
        if (!Sockets || !Sockets->GetLocalAdapterAddresses(Adapters)) return Result;
        for (const auto& Adapter : Adapters)
        {
            uint32 Ip=0;
            if (!Adapter.IsValid() || Adapter->GetProtocolType()!=FNetworkProtocolTypes::IPv4) continue;
            Adapter->GetIp(Ip);
            // 100.64.0.0/10 is the range used by private mesh networks such as Tailscale.
            const bool bMesh=(Ip&0xFFC00000u)==0x64400000u;
            const bool bLocal=(Ip>>24)==10 || (Ip&0xFFF00000u)==0xAC100000u || (Ip>>16)==0xC0A8u;
            if (bMesh) Result.Insert(Adapter->ToString(false),0);
            else if (bLocal) Result.Add(Adapter->ToString(false));
        }
        return Result;
    }();
    return Found;
}

FString PryorsAlpha::LoadAddress(const FString& Fallback)
{
    FString Value;
    return GConfig && !GGameUserSettingsIni.IsEmpty() &&
        GConfig->GetString(Section,AddressKey,Value,GGameUserSettingsIni) && !Value.IsEmpty() ? Value : Fallback;
}

void PryorsAlpha::SaveAddress(const FString& Address)
{
    if (!GConfig || GGameUserSettingsIni.IsEmpty()) return;
    GConfig->SetString(Section,AddressKey,*Address,GGameUserSettingsIni);
    PryorsSettings::Commit();
}
