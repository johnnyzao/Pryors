#include "PryorsCaseWatch.h"
#include "HeistCatalog.h"
#include "Security/HeistSecurity.h"
#include "PryorsAlpha.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsHouse.h"
#include "PryorsMaps.h"
#include "PryorsPlayerState.h"
#include "PryorsPort.h"
#include "PryorsProgress.h"
#include "PryorsRecord.h"

namespace
{
    // Centimetres. Far from an alarm or a robbed place, beside the dock, and the two quays of Porto/Gaia: the river lies between them.
    constexpr double Clear=20000,Quay=2500,PortoQuay=41800,GaiaQuay=63200,Island=-45000;
}

UPryorsCaseWatch::UPryorsCaseWatch()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.TickInterval=.5f;
    SetIsReplicatedByDefault(true);
}

void UPryorsCaseWatch::BeginPlay()
{
    Super::BeginPlay();
    SetComponentTickEnabled(GetOwner()->HasAuthority());
}

APryorsPlayerController* UPryorsCaseWatch::Controller() const { return Cast<APryorsPlayerController>(GetOwner()); }

UPryorsCaseWatch* UPryorsCaseWatch::Of(const AController* Player)
{
    const auto* PC=Cast<APryorsPlayerController>(Player);
    if (!PC || !PC->HasAuthority() || !PC->bHasBase) return nullptr;
    const auto* PS=PC->GetPlayerState<APryorsPlayerState>();
    const auto* GS=PC->GetWorld()->GetGameState<APryorsGameState>();
    if (!PS || PS->Profile!=PryorsCity::Thief || !GS || !GS->bCity || GS->Block || GS->bAlpha ||
        PryorsAlpha::Equips(PC->GetWorld())) return nullptr;
    return PC->FindComponentByClass<UPryorsCaseWatch>();
}

UPryorsCaseWatch* UPryorsCaseWatch::Of(const APryorsCharacter& Runner) { return Of(Runner.GetController()); }

void UPryorsCaseWatch::Raised(APryorsHouse& Home)
{
    int32 Squad=0;
    for (auto It=Home.GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        const auto* PC=It->Get();
        const auto* PS=PC ? PC->GetPlayerState<APryorsPlayerState>() : nullptr;
        if (!PS || PS->GetPlayerId()!=Home.Cycle.Alert.Offender) continue;
        Squad=PS->Squad;
        if (auto* Dossier=Of(PC))
        {
            Dossier->Night.Raise(Home.SiteId,Home.LootCycle);
            Dossier->Alarm=Dossier->Flight=&Home;
        }
        break;
    }
    for (auto It=Home.GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        auto* Dossier=Of(It->Get());
        if (!Dossier) continue;
        Dossier->Night.Hear(Home.SiteId,Home.LootCycle);
        const auto* Runner=Cast<APryorsCharacter>(It->Get()->GetPawn());
        if (Squad && Runner && Runner->SquadId()==Squad && FVector::DistSquared2D(Runner->GetActorLocation(),Home.SitePoint)<FMath::Square(Clear))
            Dossier->Flight=&Home;
    }
}

void UPryorsCaseWatch::Took(APryorsHouse& Home,APryorsFieldCache& Box,uint8 Kind)
{
    if (Home.SiteId<0 || Home.SiteId>=BayHeists::SiteCount || Box.FurnitureIndex==INDEX_NONE) return;
    FTaken& Entry=Taken.AddDefaulted_GetRef();
    Entry.Home=&Home;
    Entry.Box=&Box;
    Entry.What.Site=Home.SiteId;
    Entry.What.Box=Box.FurnitureIndex;
    Entry.What.Kind=Kind;
    Places.Add(Home.SiteId,&Home);
    Entry.What.Cycle=Home.LootCycle;
    Entry.What.bAlarm=Home.Told();
    Entry.What.bCamerasOff=Home.CamerasOffUntil>GetWorld()->GetTimeSeconds();
    // A drilled box opens by itself: taking from it counts as opening it.
    Night.Open(Home.SiteId,Box.FurnitureIndex,Home.LootCycle);
    Entry.What.bAlone=Home.Security.IsValid() && Home.Security->Entered()==1;
}

int32 UPryorsCaseWatch::Gold() const
{
    int32 Count=0;
    for (const auto& Item : Controller()->SeizablePack()) if (Item.Kind==PryorsRecord::GoldBar && !Item.bPersonal) Count+=Item.Count;
    return Count;
}

void UPryorsCaseWatch::Sold(int32 Credits)
{
    const auto* Runner=Cast<APryorsCharacter>(Controller()->GetPawn());
    // Still wearing the vest, with nothing left in it.
    Night.Sell(Credits,Gold(),Runner && bHadArmour && Runner->PlateVest && !Runner->Armor);
    // The sale takes the player out of the city before the next tick.
    Flush();
}

bool UPryorsCaseWatch::Full(const APryorsCar& Car)
{
    // Not one small thing more fits, and all of it is loot.
    FPryorsFieldItem Small;
    Small.Kind=PryorsFieldGrid::Watch;
    Small.Count=1;
    return PryorsFieldGrid::FirstFit(Car.FieldStock,Small)==INDEX_NONE &&
        !Car.FieldStock.ContainsByPredicate([](const FPryorsFieldItem& Item) { return !PryorsFieldGrid::IsValuable(Item.Kind); });
}

void UPryorsCaseWatch::Stowed(const APryorsCar& Car) { if (Full(Car)) Night.Trunk(); }

// Far enough from the robbery: on foot nothing is written, at the wheel it is a getaway.
void UPryorsCaseWatch::Run(const APryorsCharacter& Runner)
{
    const auto* Home=Flight.Get();
    if (!Home || FVector::DistSquared2D(Runner.GetActorLocation(),Home->SitePoint)<=FMath::Square(Clear)) return;
    Flight=nullptr;
    const auto* Car=Runner.Ride.Get();
    if (!Car || Car->Driver!=&Runner) return;
    PryorsRecord::FChase Chase;
    Chase.Site=Home->SiteId;
    Chase.Cycle=Home->LootCycle;
    Chase.Model=Car->FleetIndex();
    Chase.Gold=Gold();
    Chase.bMotorcycle=Car->IsMotorcycle();
    Chase.bTrunk=!Chase.bMotorcycle && Full(*Car);
    int32 Mates=0,Aboard=0;
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
        if (const auto* Mate=It->IsValid() ? Cast<APryorsCharacter>(It->Get()->GetPawn()) : nullptr;Mate && Runner.SquadMate(*Mate))
        {
            ++Mates;
            Aboard+=Mate->Ride.Get()==Car && !Mate->Out();
        }
    Chase.bSquad=Mates>0 && Aboard==Mates;
    Night.Chase(Chase);
}

void UPryorsCaseWatch::Follow(APryorsCar& Car,const APryorsCharacter& Runner)
{
    if (Car.Driver!=&Runner) return;
    Night.Drive(Car.FleetIndex(),Car.CoatIndex());
    const auto* Owner=Cast<APlayerController>(Car.GetOwner());
    const auto* Theirs=Owner ? Owner->GetPlayerState<APryorsPlayerState>() : nullptr;
    Night.Steal(Theirs && Owner!=GetOwner() && Theirs->Profile==PryorsCity::Police);
    if (!Car.IsMotorcycle() && FVector::DistSquared2D(PryorsPort::Destination(GetWorld(),Car.GetActorLocation()),Car.GetActorLocation())<FMath::Square(Quay))
    {
        const auto Flats=Car.TyreFlats();
        bool bRims=true;
        for (const float Flat : {Flats.FrontLeft,Flats.FrontRight,Flats.RearLeft,Flats.RearRight}) bRims&=Flat>=1;
        Night.Dock(bRims,Controller()->Goods().Any() || Controller()->FieldLootValue()>0 ||
            Car.FieldStock.ContainsByPredicate([](const FPryorsFieldItem& Item) { return PryorsFieldGrid::IsValuable(Item.Kind); }));
    }
    if (Car.IsMotorcycle() && Alarm.IsValid()) Night.Ride(FVector::DistSquared2D(Car.GetActorLocation(),Alarm->SitePoint)>FMath::Square(Clear));
}

void UPryorsCaseWatch::Look(APryorsCharacter& Runner)
{
    if (Body!=&Runner) { Body=&Runner; Bank=0; bHadArmour=false; Flight=nullptr; Night.Fall(); }
    if (Runner.Out()) { Bank=0; Flight=nullptr; Night.Fall(); return; }
    bHadArmour|=Runner.Armor>0;
    if (Runner.Ride) Follow(*Runner.Ride,Runner);
    Run(Runner);
    // Knocked down, the loot is not safe yet.
    if (!Runner.Downed()) Night.Escape([this,&Runner](int Site)
    {
        const auto* Home=Places.FindRef(Site).Get();
        return Home && FVector::DistSquared2D(Runner.GetActorLocation(),Home->SitePoint)>FMath::Square(Clear);
    });
    if (!PryorsMaps::IsTwin(GetWorld())) return;
    const FVector Here=Runner.GetActorLocation();
    const int32 Now=Here.X<Island ? 0 : Here.Y<PortoQuay ? 1 : Here.Y>GaiaQuay ? 2 : INDEX_NONE;
    if (Now==INDEX_NONE) return;    // over the river: the side it came from stays
    if (Now && Bank && Now!=Bank)
        Night.Bridge(Gold(),Alarm.IsValid() && Alarm->SiteStatus==2 && Alarm->Cycle.Alert.Offender==Runner.GetPlayerState()->GetPlayerId());
    Bank=Now;
}

void UPryorsCaseWatch::Digest()
{
    for (FTaken& Entry : Taken)
    {
        const auto* Home=Entry.Home.Get();
        const auto* Box=Entry.Box.Get();
        // A place filled again in the meantime says nothing about this robbery.
        if (Home && Box && Home->LootCycle==Entry.What.Cycle)
        {
            Entry.What.bBoxEmpty=Box->Stock.IsEmpty();
            Entry.What.bSiteEmpty=Entry.What.bBoxEmpty && Home->Emptied();
        }
        Night.Take(Entry.What);
    }
    Taken.Reset();
}

void UPryorsCaseWatch::TickComponent(float Delta,ELevelTick Type,FActorComponentTickFunction* Tick)
{
    Super::TickComponent(Delta,Type,Tick);
    Digest();
    if (Of(Controller()))
        if (auto* Runner=Cast<APryorsCharacter>(Controller()->GetPawn());Runner && Runner->GetPlayerState()) Look(*Runner);
    Flush();
}

void UPryorsCaseWatch::Flush()
{
    Digest();
    if (Night.Notes.empty()) return;
    TArray<FIntPoint> Notes;
    for (const auto& Note : Night.Notes) Notes.Emplace(Note.What,Note.Value);
    Night.Notes.clear();
    if (auto* Online=UPryorsProgress::Of(GetWorld())) Online->Note(*Controller(),Notes);
    ClientNotes(Notes);
}

void UPryorsCaseWatch::ClientNotes_Implementation(const TArray<FIntPoint>& Notes)
{
    const FDateTime Today=FDateTime::Now();
    const int32 Day=Today.GetMonth()*100+Today.GetDay();
    PryorsRecord::Change([&Notes,Day](PryorsRecord::FFile& File)
    {
        bool bChanged=false;
        for (const FIntPoint& Note : Notes) bChanged|=File.Write({Note.X,Note.Y},Day);
        return bChanged;
    });
    UE_LOG(LogTemp,Display,TEXT("PRYORS_RECORD notes=%d proven=%d fame=%d"),Notes.Num(),PryorsRecord::Current().ProvenCount(),PryorsRecord::Current().Fame);
}
