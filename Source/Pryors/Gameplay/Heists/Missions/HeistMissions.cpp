#ifndef PRYORS_PROVENANCE_TEST
#include "HeistMissions.h"
#include "Campaign.h"
#include "KillContracts.h"
#include "PryorsText.h"
#include "../TierThreeLayout.h"
#include "../TierFourLayout.h"
#include "PryorsCar.h"
#include "Heists/PryorsCaseWatch.h"
#include "Heists/PryorsHouse.h"
#include "PryorsCharacter.h"
#include "PryorsCity.h"
#include "PryorsMaps.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsGameState.h"
#include "PryorsPlayerState.h"
#include "PryorsPort.h"
#include "PryorsRoles.h"
#include "PryorsProgress.h"
#include "PryorsTrust.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#endif

#include "MissionRules.h"
#include <vector>

namespace Jobs=BayHeists::Missions;

namespace BayHeists::Missions
{
    constexpr int ShoppingKinds[]={67,100,64};
    constexpr int ShoppingSlot(int Kind)
    {
        for (int I=0;I<3;++I) if (ShoppingKinds[I]==Kind) return I;
        return -1;
    }

    struct Origin
    {
        int Site, Kind, Item;
        unsigned long long Cycle;

        bool Matches(int SiteId,int Type,int Id,unsigned long long Generation) const
        {
            return Site==SiteId && Kind==Type && Item==Id && Cycle==Generation;
        }
    };

    struct Reservation
    {
        Origin Source;
        int Index;
        bool Added;

        bool Outstanding(int Site,int Box,int Kind,int Id,unsigned long long Cycle,int Originals) const
        {
            return Added && Index==Box && Originals==1 && Source.Matches(Site,Kind,Id,Cycle);
        }
    };

    struct StockEntry
    {
        Origin Source;
        int Remaining;

        // Other players may have taken some units since our last observation.
        bool Debit(int Site,int Kind,int Id,unsigned long long Cycle,int Left,int Units)
        {
            if (!Source.Matches(Site,Kind,Id,Cycle) || Units<=0 || Left<0 || Units>Remaining-Left) return false;
            Remaining=Left;
            return true;
        }
    };

    // A run owns the history, not the player who first picked up the stack.
    // Field IDs are unique in the world. Intact transfers change only the
    // holder, checked against the live inventory when evaluating the mission.
    struct Provenance
    {
        struct Lot { Origin Source; int Stack, Units; };
        std::vector<Lot> Lots;

        int Units(int Stack) const
        {
            int Total=0;
            for (const auto& Part : Lots) if (Part.Stack==Stack) Total+=Part.Units;
            return Total;
        }

        bool Add(Origin Source,int Stack,int Count,int Capacity)
        {
            if (Source.Item<=0 || Stack<=0 || Count<=0 || Count>Capacity-Units(Stack)) return false;
            Lots.push_back({Source,Stack,Count});
            return true;
        }

        // Move tracked units first, oldest arrival first. Return the unused
        // budget so a mixed stack cannot move Count units for each crew.
        int Move(int From,int To,int Count)
        {
            if (From<=0 || To<0 || From==To || Count<=0) return Count;
            for (std::size_t I=0;I<Lots.size() && Count>0;++I)
            {
                if (Lots[I].Stack!=From) continue;
                const int N=Count<Lots[I].Units ? Count : Lots[I].Units;
                const Origin Source=Lots[I].Source;
                Count-=N;
                Lots[I].Units-=N;
                if (To) Lots.push_back({Source,To,N});
            }
            std::erase_if(Lots,[](const Lot& Part){return !Part.Units;});
            return Count;
        }

        template<class Inventory>
        bool Held(const Inventory& Items,List* Shopping=nullptr) const
        {
            bool Found=false;
            for (const auto& Item : Items)
            {
                if (Item.bPersonal || Item.Count<=0 || Units(Item.Id)>Item.Count) continue;
                for (const auto& Part : Lots)
                {
                    if (Part.Stack!=Item.Id || Part.Source.Kind!=Item.Kind) continue;
                    if (!Shopping) return true;
                    const int Slot=ShoppingSlot(Item.Kind);
                    if (Slot<0) continue;
                    Found=true;
                    Shopping->Sites[Slot]|=Bit(Part.Source.Site);
                }
            }
            return Found;
        }
    };
}

// Only the runs hold strong references. Failed preparation, cancellation,
// completion and disconnect all release the same reservation on last exit.
struct FHeistMissionReservation : Jobs::Reservation
{
    TWeakObjectPtr<APryorsHouse> Home;
    TWeakObjectPtr<APryorsFieldCache> Box;
    bool bWasBare=false;

    static TSharedPtr<FHeistMissionReservation> Acquire(APryorsHouse& Site,APryorsFieldCache& Cache,
        int32 Kind,int32 Item)
    {
        const int32 FixtureIndex=Cache.FurnitureIndex;
        auto Existing=Site.MissionProp.Pin();
        if (Existing && Existing->Source.Cycle==Site.LootCycle)
        {
            if (Existing->Box.Get()!=&Cache || !Existing->Source.Matches(Site.SiteId,Kind,Item,Site.LootCycle)) return {};
            return Existing;
        }
        const bool Inserted=!Item, bWasBare=Cache.bBare;
        if (Inserted)
        {
            if (!Site.AddEventLoot(FixtureIndex,uint8(Kind),1)) return {};
            Item=Cache.Stock.Last().Id;
        }
        auto Prop=MakeShared<FHeistMissionReservation>();
        Prop->Home=&Site;
        Prop->Box=&Cache;
        Prop->Source={Site.SiteId,Kind,Item,Site.LootCycle};
        Prop->Index=FixtureIndex;
        Prop->Added=Inserted;
        Prop->bWasBare=bWasBare;
        Site.MissionProp=Prop;
        return Prop;
    }

    ~FHeistMissionReservation()
    {
        auto* Site=Home.Get();
        auto* Cache=Box.Get();
        if (!Added || !Site || !Cache || Cache->GetOwner()!=Site || Cache->HeistSite!=Site->SiteId) return;
        const int32 Originals=Site->OriginalUnits.FindRef(Source.Item);
        const int32 Removed=Cache->Stock.RemoveAll([&](const FPryorsFieldItem& Item)
        {
            return !Item.bPersonal && Item.Count==1 &&
                Outstanding(Site->SiteId,Cache->FurnitureIndex,Item.Kind,Item.Id,Site->LootCycle,Originals);
        });
        if (!Removed) return;
        Cache->Expose();
        Site->OriginalUnits.Remove(Source.Item);
        if (Site->Cycle.Locks[Index].Open && Cache->Stock.IsEmpty()) Cache->SetFurnitureState(2);
        else if (bWasBare && Cache->Stock.IsEmpty()) Cache->SetBare(true);
        Cache->ForceNetUpdate();
    }
};

#ifndef PRYORS_PROVENANCE_TEST
#include "PortoRoutes.inl"

namespace
{
    static_assert(PryorsCity::Thief==0 && PryorsCity::Police==1 && PryorsCity::Civil==2);
    static_assert(BayHeists::SiteCount>=37 && BayHeists::SiteCount<=63);
    static_assert(Jobs::ShoppingSlot(PryorsFieldGrid::Cash)==0 && Jobs::ShoppingSlot(BayHeists::PickKind)==1 &&
        Jobs::ShoppingSlot(PryorsFieldGrid::Silk)==2);

    // Controllers are replaced on reconnect. Keep deadlines in this server world only.
    // Never use an IP address or a display name as a shared identity for guests.
    double CancellationDeadline(APryorsPlayerController* PC,double Time,double SaveUntil)
    {
        const auto* PS=PC->GetPlayerState<APryorsPlayerState>();
        if (!PS) return SaveUntil;
        const FString& Id=PS->SocialPlayerId.IsEmpty() ? PS->ExpectedPlayer : PS->SocialPlayerId;
        if (Id.IsEmpty()) return SaveUntil;
        static TMap<TWeakObjectPtr<UWorld>,TMap<FString,double>> Worlds;
        for (auto It=Worlds.CreateIterator();It;++It)
            if (!It.Key().IsValid()) It.RemoveCurrent();
        auto& Deadlines=Worlds.FindOrAdd(PC->GetWorld());
        if (SaveUntil>Time)
        {
            for (auto It=Deadlines.CreateIterator();It;++It)
                if (It.Value()<=Time) It.RemoveCurrent();
            Deadlines.Add(Id,SaveUntil);
        }
        return Deadlines.FindRef(Id);
    }

    const TCHAR* Title(int32 Task)
    {
        switch (Task)
        {
        case Jobs::ContractA: case Jobs::ContractB: case Jobs::ContractC: return KillContracts::Name(Task);
        case Jobs::FirstNight: return TEXT("First Night");
        case Jobs::ShoppingList: return TEXT("Shopping List");
        case Jobs::QuietHands: return TEXT("Quiet Hands");
        case Jobs::Patrol: return TEXT("Patrol");
        case Jobs::AlarmResponse: return TEXT("Alarm Response");
        case Jobs::PharmacyRun: return TEXT("Pharmacy Run");
        case Jobs::SmashAndRun: return TEXT("Smash and Run");
        case Jobs::NightShift: return TEXT("Night Shift");
        case Jobs::WrongPainting: return TEXT("The Wrong Painting");
        case Jobs::SpecialDelivery: return TEXT("Special Delivery");
        case Jobs::LostEvidence: return TEXT("Lost Evidence");
        case Jobs::InsideJob: return TEXT("Inside Job");
        case Jobs::CaptainsSafe: return TEXT("Captain's Safe");
        case Jobs::RecoveredGoods: return TEXT("Recovered Goods");
        case Jobs::Stakeout: return TEXT("Stakeout");
        case Jobs::BankParcel: return TEXT("Bank Parcel");
        case Jobs::ShopRestock: return TEXT("Shop Restock");
        case Jobs::GoodWitness: return TEXT("Good Witness");
        default: return TEXT("");
        }
    }

    // The yacht is moored at the marina. Elsewhere its place goes to the first job.
    Jobs::Job OfferAt(const UWorld* World,int32 Profile,int32 Slot,int32 Page)
    {
        const auto Task=Jobs::Offer(Profile,Slot,Page==PortoRoutes::Page ? 0 : Page);
        return PryorsMaps::Offers(World,Task) ? Task : Jobs::FirstNight;
    }

    FString Houses(unsigned long long Mask)
    {
        TArray<FString> Names;
        for (int32 I=0;I<6;++I)
            if (Mask & Jobs::Bit(I)) Names.Add(FString::Printf(TEXT("H%d"),I+1));
        return FString::Join(Names,TEXT(", "));
    }

    bool Near(const FVector& Here,const FVector& Point,double Radius)
    {
        return FVector::DistSquared(Here,Point)<=Radius*Radius;
    }

    // Both house layouts anchor SitePoint at the drawer, (-300,-180,22)
    // relative to the floor. Deliver outside the doorway on the negative Y side.
    FVector Door(const APryorsHouse& Home)
    {
        return Home.SitePoint+PryorsMaps::Turn(Home.GetWorld(),Home.SiteId,FVector(300,-640,75));
    }

    bool CanDeliver(const APryorsCharacter& Body,const FVector& Point)
    {
        if (!Body.OnFootNow() || !Near(Body.GetActorLocation(),Point,PryorsCity::Reach)) return false;
        const FCollisionQueryParams Trace(SCENE_QUERY_STAT(HeistDelivery),false,&Body);
        return !Body.GetWorld()->LineTraceTestByChannel(Body.GetPawnViewLocation(),Point,ECC_Visibility,Trace);
    }

    bool HasCargo(const TArray<FPryorsFieldItem>& Items,int32 Id)
    {
        return Items.ContainsByPredicate([Id](const FPryorsFieldItem& Item)
            {return Item.Id==Id && Item.Kind==Jobs::Cargo && Item.Count==1 && !Item.bPersonal;});
    }

    static_assert(Jobs::CargoVan==APryorsCar::ProxityVariant);
    APryorsCar* FindVan(UWorld* World)
    {
        for (TActorIterator<APryorsCar> It(World);It;++It)
            if (It->FleetIndex()==Jobs::CargoVan && It->Running()) return *It;
        return nullptr;
    }
}

// Server only. No global session state or owning leader. Losing a controller
// removes just that participant, and the last participant releases the run.
struct FHeistMissionRun
{
    struct FMember
    {
        TWeakObjectPtr<UHeistMissions> Board;
        bool bMedicines=false;
        bool bStock=false, bLastDisplay=false, bMountedDrill=false;
        int32 Seized=0;
    };
    TArray<TSharedPtr<FHeistMissionReservation>> Reservations;
    uint64 Cycles[BayHeists::SiteCount]={};
    TMap<int32,Jobs::StockEntry> Sources;
    Jobs::Provenance Loot;
    TArray<FMember> Members;
    TArray<FString> Victims;
    Jobs::Job Task=Jobs::None;
    int32 Slot=0, Squad=0, House=INDEX_NONE;
    bool bFinished=false;
    Jobs::Route Route;
    PortoRoutes::FMarkers Landmarks;
    Jobs::Response Response;
    unsigned long long Fresh=0;
    TWeakObjectPtr<APryorsHouse> Sites[BayHeists::SiteCount];
    TArray<TWeakObjectPtr<APryorsFieldCache>> Boxes;
    Jobs::List Stock;
    int32 InitialUnits[6]={};
    int32 ClearedUnits=0;
    Jobs::Displays Glass;
    Jobs::Insider Lead;
    Jobs::Watch Guard;
    Jobs::Delivery Freight;
    TWeakObjectPtr<APryorsCar> Van;
    TWeakObjectPtr<APryorsCharacter> Suspect;
    double ReportUntil=0;
    double RefillDue=0;
    int32 TargetKind=0;

    APryorsFieldCache* Fixture(int32 Id,int32 Index) const
    {
        if (Id<0 || Id>=BayHeists::SiteCount || !Sites[Id].IsValid()) return nullptr;
        for (const auto& Weak : Boxes)
            if (auto* Box=Weak.Get(); Box && Box->HeistSite==Id && Box->FurnitureIndex==Index &&
                Box->GetOwner()==Sites[Id].Get()) return Box;
        return nullptr;
    }

    int32 Original(int32 Id,int32 Index,int32 Kind) const
    {
        if (const auto* Box=Fixture(Id,Index))
            for (const auto& Item : Box->Stock)
                if (!Item.bPersonal && Item.Kind==Kind && Item.Count>0 && Sites[Id]->OriginalUnits.FindRef(Item.Id)>0)
                    return Item.Id;
        return 0;
    }

    int32 Reserve(int32 Id,int32 Index,int32 Kind)
    {
        auto* Box=Fixture(Id,Index);
        if (!Box || Sites[Id]->LootCycle!=Cycles[Id]) return 0;
        auto Prop=FHeistMissionReservation::Acquire(*Sites[Id].Get(),*Box,Kind,Original(Id,Index,Kind));
        if (!Prop) return 0;
        Reservations.Add(Prop);
        return Prop->Source.Item;
    }

    int32 ReservedId(int32 Kind) const
    {
        for (const auto& Prop : Reservations)
            if (Prop->Source.Kind==Kind) return Prop->Source.Item;
        return 0;
    }

    // Keep the paintings in the actual wardrobes. Reuse an existing set on
    // acceptance by another crew, never restock a robbed house or add copies.
    bool PlanPaintings()
    {
        int32 Origins[3]={-1,-1,-1};
        unsigned long long Free=Fresh & 63;
        for (int32 Id=0;Id<6;++Id)
        {
            if (!Sites[Id].IsValid()) continue;
            // A robbed wardrobe cannot be replaced in a fourth house while
            // another crew still holds its reservation for this cycle.
            if (auto Prop=Sites[Id]->MissionProp.Pin(); Prop && Prop->Source.Cycle==Cycles[Id] &&
                (!(Free & Jobs::Bit(Id)) || Original(Id,1,Prop->Source.Kind)!=Prop->Source.Item)) return false;
            if (!(Free & Jobs::Bit(Id))) continue;
            for (int32 I=0;I<3;++I)
                if (Original(Id,1,Jobs::FirstPainting+I))
                {
                    if (Origins[I]<0) Origins[I]=Id;
                    Free&=~Jobs::Bit(Id);
                    break;
                }
        }
        int32 Missing=0;
        for (int32 Id : Origins) if (Id<0) ++Missing;
        if (Jobs::Count(Free)<Missing) return false;
        const int32 Start=FMath::RandRange(0,5);
        for (int32 I=0;I<3;++I)
        {
            const int32 Kind=Jobs::FirstPainting+I;
            if (Origins[I]>=0)
            {
                if (!Reserve(Origins[I],1,Kind)) return false;
            }
            else
                for (int32 J=0;J<6;++J)
                {
                    const int32 Id=(Start+J)%6;
                    if (!(Free & Jobs::Bit(Id)) || !Reserve(Id,1,Kind)) continue;
                    Free&=~Jobs::Bit(Id);
                    Origins[I]=Id;
                    break;
                }
            if (Origins[I]<0) return false;
            Route.Targets|=Jobs::Bit(Origins[I]);
        }
        const int32 Choice=FMath::RandRange(0,2);
        TargetKind=Jobs::FirstPainting+Choice;
        House=Origins[Choice];
        return true;
    }

    unsigned long long Registers() const
    {
        unsigned long long Available=0;
        for (int32 Id=6;Id<=8;++Id)
            if (Original(Id,0,PryorsFieldGrid::Cash)) Available|=Jobs::Bit(Id);
        return Available;
    }

    bool PlanNew(UWorld* World)
    {
        switch (Task)
        {
        case Jobs::SmashAndRun:
            for (int32 I=0;I<4;++I)
                if (!Fixture(32,I) || Sites[32]->Cycle.Locks[I].Open) return false;
            return true;
        case Jobs::NightShift: return Original(31,0,Jobs::Antibiotics)!=0;
        case Jobs::WrongPainting: return PlanPaintings();
        case Jobs::SpecialDelivery:
            Van=FindVan(World);
            if (!Fixture(33,3) || !Van.IsValid()) return false;
            Freight.ItemId=Reserve(33,3,Jobs::Cargo);
            return Freight.ItemId!=0;
        case Jobs::LostEvidence: return Original(35,0,Jobs::Evidence)!=0;
        case Jobs::InsideJob: return Registers()!=0 && Original(29,1,115)!=0;
        case Jobs::CaptainsSafe: return Fixture(34,3) && !Sites[34]->Cycle.Locks[3].Open;
        case Jobs::RecoveredGoods: return Sites[35].IsValid();
        case Jobs::Stakeout:
        {
            const int32 Start=FMath::RandRange(0,11);
            for (int32 I=0;I<12;++I)
            {
                const int32 Id=25+(Start+I)%12;
                if (Fresh & Jobs::Bit(Id)) { House=Id; return true; }
            }
            return false;
        }
        case Jobs::BankParcel: return Sites[36].IsValid();
        case Jobs::ShopRestock:
            for (int32 Id=6;Id<=8;++Id)
                if (const auto* Shop=Sites[Id].Get(); Shop && Shop->SiteStatus &&
                    Shop->Cycle.RefillAt>World->GetTimeSeconds())
                {
                    House=Id;
                    RefillDue=Shop->Cycle.RefillAt;
                    return true;
                }
            return false;
        case Jobs::GoodWitness: return true;
        default: return false;
        }
    }

    // Targets may vanish or be cleaned out by another crew after acceptance.
    unsigned long long AvailableHouses() const
    {
        int32 Containers[6]={}, Units[6]={};
        for (const auto& Weak : Boxes)
        {
            const auto* Box=Weak.Get();
            if (!Box || Box->HeistSite<0 || Box->HeistSite>=6) continue;
            const int32 Id=Box->HeistSite;
            const auto* Home=Sites[Id].Get();
            if (!Home || Box->GetOwner()!=Home || (Task==Jobs::FirstNight && Home->LootCycle!=Cycles[Id])) continue;
            ++Containers[Id];
            for (const auto& Item : Box->Stock)
                if (Task==Jobs::QuietHands || (Sources.Contains(Item.Id) && Home->OriginalUnits.FindRef(Item.Id)>0))
                    Units[Id]+=Item.Count;
        }
        unsigned long long Available=0;
        for (int32 I=0;I<6;++I)
            if (Sites[I].IsValid() && Units[I]>0 && (Task==Jobs::FirstNight ||
                (Containers[I]==BayHeists::BoxCount(I) && Units[I]>=InitialUnits[I]))) Available|=Jobs::Bit(I);
        return Available;
    }

    FMember* Find(const UHeistMissions* Board)
    {
        return Members.FindByPredicate([Board](const FMember& M){return M.Board.Get()==Board;});
    }

    bool Prepare(UWorld* World)
    {
        if (!Landmarks.IsEmpty())
        {
            Route.Targets=PortoRoutes::Targets(Task,Slot-PortoRoutes::FirstSlot);
            if (Task==Jobs::Patrol) return Route.Targets!=0;
        }
        unsigned long long HousesPresent=0;
        for (TActorIterator<APryorsHouse> It(World);It;++It)
        {
            const int32 Id=It->SiteId;
            if (Id<0 || Id>=BayHeists::SiteCount || It->SitePoint.IsZero()) continue;
            Sites[Id]=*It;
            Cycles[Id]=It->LootCycle;
            if (Id<6) HousesPresent|=Jobs::Bit(Id);
            if (!It->SiteStatus) Fresh|=Jobs::Bit(Id);
        }
        if (!Landmarks.IsEmpty()) return Route.Targets && Sites[31].IsValid();
        // Patrol and delivery target the public street, even if the shop or
        // house on it is empty. Only theft objectives need fresh stock.
        if (Task==Jobs::Patrol || Task==Jobs::PharmacyRun)
            return (Task!=Jobs::PharmacyRun || Sites[31].IsValid()) && Route.Plan(Task,Slot,HousesPresent);
        if (Task==Jobs::AlarmResponse) return HousesPresent!=0;
        if (Task>=Jobs::RecoveredGoods) return PlanNew(World);
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
        {
            const int32 Id=It->HeistSite;
            if (Id<0 || Id>=BayHeists::SiteCount || !(Fresh & Jobs::Bit(Id)) || It->GetOwner()!=Sites[Id].Get()) continue;
            if (Task!=Jobs::ShoppingList && Task<Jobs::SmashAndRun && Id>=6) continue;
            Boxes.Add(*It);
            if (Task>=Jobs::SmashAndRun) continue;
            for (const auto& Item : It->Stock)
            {
                if (Id<6) InitialUnits[Id]+=Item.Count;
                if (Task==Jobs::QuietHands) continue;
                const int32 Left=Sites[Id]->OriginalUnits.FindRef(Item.Id);
                if (Item.bPersonal || Left<=0 || Item.Count<=0) continue;
                if (Task==Jobs::FirstNight && !PryorsFieldGrid::IsValuable(Item.Kind)) continue;
                if (Task==Jobs::ShoppingList)
                {
                    const int32 SlotIndex=Jobs::ShoppingSlot(Item.Kind);
                    if (SlotIndex<0) continue;
                    Stock.Sites[SlotIndex]|=Jobs::Bit(Id);
                }
                if (Task==Jobs::ShoppingList || Task==Jobs::FirstNight)
                    Sources.Add(Item.Id,Jobs::StockEntry{{Id,Item.Kind,Item.Id,Cycles[Id]},Left});
            }
        }
        if (Task>=Jobs::SmashAndRun) return PlanNew(World);
        return Task==Jobs::ShoppingList ? Stock.Progress()==3 : AvailableHouses()!=0;
    }
};

UHeistMissions::UHeistMissions()
{
    SetIsReplicatedByDefault(true);
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.bStartWithTickEnabled=false;
    PrimaryComponentTick.TickInterval=.2f;
}

void UHeistMissions::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(UHeistMissions,Completed,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,Branch,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,TrustScores,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,Active,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,Serial,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,Status,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,ReadyAt,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,RespondBy,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(UHeistMissions,Destination,COND_OwnerOnly);
}

APryorsPlayerController* UHeistMissions::Controller() const
{
    return Cast<APryorsPlayerController>(GetOwner());
}

uint8 UHeistMissions::Profile() const
{
    const auto* PC=Controller();
    const auto* PS=PC ? PC->GetPlayerState<APryorsPlayerState>() : nullptr;
    return PS ? PS->Profile : 255;
}

double UHeistMissions::Now() const
{
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

bool UHeistMissions::Eligible() const
{
    const auto* PC=Controller();
    if (!PC || !PC->HasAuthority() || !PC->bHasBase || PC->IsActorBeingDestroyed()) return false;
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    const auto* PS=PC->GetPlayerState<APryorsPlayerState>();
    const auto* Body=Cast<APryorsCharacter>(PC->GetPawn());
    if (!GS || !GS->bCity || GS->Block || GS->bAlpha || !PS || PS->bReturning ||
        !Body || Body->Out() || PS->Profile>PryorsCity::Civil) return false;
    if (PS->Profile==PryorsCity::Thief && !PryorsRoles::CanRob(*Body)) return false;
    if (!Run) return true;
    if (!Jobs::Allowed(PS->Profile,Run->Task)) return false;
    return Run->Members.Num()==1 || (PS->Squad && PS->Squad==Run->Squad);
}

uint8 UHeistMissions::PageForProfile() const
{
    if (OfferPage==PortoRoutes::Page && PortoRoutes::Supports(Profile())) return OfferPage;
    return OfferPage<=Jobs::Pages(Profile()) ? OfferPage : 0;
}

void UHeistMissions::NextOffers()
{
    if (Active) return;
    const uint8 Current=PageForProfile();
    PortoRoutes::FMarkers Markers;
    if (Journal() && PortoRoutes::Supports(Profile()) && PortoRoutes::Find(GetWorld(),Markers))
        OfferPage=PortoRoutes::Page;
    else OfferPage=Current<Jobs::Pages(Profile()) ? uint8(Current+1) : 0;
}

FString UHeistMissions::MissionName(int32 Id)
{
    return Title(Id);
}

FString UHeistMissions::OfferName(int32 Slot) const
{
    if (Journal()) return Slot==0 ? TEXT("The missing ledger") : Slot==1 ? TEXT("Trader standing") : TEXT("Perks");
    return Title(OfferAt(GetWorld(),Profile(),Slot,PageForProfile()));
}

FString UHeistMissions::OfferDetail(int32 Slot) const
{
    if (Journal()) return JournalDetail(Slot);
    const Jobs::Job Task=OfferAt(GetWorld(),Profile(),Slot,PageForProfile());
    if (PageForProfile()==PortoRoutes::Page && (Task==Jobs::Patrol || Task==Jobs::PharmacyRun))
        return PortoRoutes::Detail(Task,Slot);
    if (Task>=Jobs::ContractA) return KillContracts::Detail(Task);
    if (BayHeists::Campaign::Record{Completed,Branch}.Chapter()==3)
    {
        if (Task==Jobs::InsideJob) return TEXT("Steal cash, take a phone and visit the bank counter. Permanently side with Ksum and lose Vera's passes.");
        if (Task==Jobs::RecoveredGoods) return TEXT("Return seized loot to the Police Station. Permanently side with Vera and lose Ksum's passes.");
    }
    switch (Task)
    {
    case Jobs::FirstNight:
        return TEXT("Steal from a fresh small house and sell at the dock.");
    case Jobs::ShoppingList:
        return TEXT("Carry cash, a lockpick and silk from three different sites.");
    case Jobs::QuietHands:
        return TEXT("Empty the drawers, wardrobe and safe in one fresh small house without an alarm.");
    case Jobs::Patrol:
        return FString::Printf(TEXT("Visit H%d to H%d in any order, on foot or by car."),Slot+1,Slot+4);
    case Jobs::AlarmResponse:
        return FString::Printf(TEXT("Reach the next alarm in under %d seconds."),Jobs::ResponseSeconds);
    case Jobs::PharmacyRun:
        return FString::Printf(TEXT("Collect medicine at the hospital and deliver on foot to H%d and H%d."),Slot*2+1,Slot*2+2);
    case Jobs::SmashAndRun:
        return FString::Printf(TEXT("Break four jewelry displays and escape in %d s. Bring a crowbar."),Jobs::SmashSeconds);
    case Jobs::NightShift:
        return TEXT("Take hospital antibiotics unseen by cameras.");
    case Jobs::WrongPainting:
        return TEXT("Find the painting that matches the clue in one of three wardrobes.");
    case Jobs::SpecialDelivery:
        return TEXT("Drive special cargo from the warehouse to the dock in a Proxity Hauler without damage.");
    case Jobs::LostEvidence:
        return TEXT("Take the evidence bag from the Police Station. Bring a police pass.");
    case Jobs::InsideJob:
        return TEXT("Steal cash, take a phone and visit the bank counter.");
    case Jobs::CaptainsSafe:
        return TEXT("Open the yacht safe and leave via the marina. Bring a lockpick and a drill.");
    case Jobs::RecoveredGoods:
        return TEXT("Return seized loot to the Police Station.");
    case Jobs::Stakeout:
        return FString::Printf(TEXT("Guard the marked site continuously for %d minutes."),Jobs::GuardSeconds/60);
    case Jobs::BankParcel:
        return TEXT("Collect the bank parcel and deliver it to the dock.");
    case Jobs::ShopRestock:
        return TEXT("Take supplies from the dock to a robbed corner store to speed up restocking.");
    case Jobs::GoodWitness:
        return FString::Printf(TEXT("Report a wanted thief. Police must arrest them within %d seconds."),Jobs::ReportSeconds);
    default: return {};
    }
}

FString UHeistMissions::ActiveName() const
{
    return Title(Active);
}

FString UHeistMissions::ProgressText() const
{
    if (!Active && ReadyAt>0)
    {
        const int32 Seconds=FMath::CeilToInt32(ReadyAt-Now());
        return Seconds>0 ? FString::Printf(TEXT("Mission cancelled. Wait %d s."),Seconds) : FString();
    }
    if (ContractId()) return PryorsText::Show(KillContracts::Detail(Active))+TEXT(" ")+Status;
    FString Line=Status;
    if (RespondBy>0) Line+=FString::Printf(TEXT("   ·   %d s"),FMath::Max(0,FMath::CeilToInt32(RespondBy-Now())));
    // Local direction follows the map axes (+X north, +Y east). No periodic
    // RPCs and no overwriting the police's independent civilian report marker.
    const auto* PC=Controller();
    if (!Destination.IsZero() && PC && PC->GetPawn())
    {
        const FVector Delta=Destination-PC->GetPawn()->GetActorLocation();
        const int32 North=FMath::RoundToInt32(Delta.X*.01), East=FMath::RoundToInt32(Delta.Y*.01);
        Line+=FString::Printf(TEXT("   ·   %d m %s, %d m %s"),FMath::Abs(North),North>=0 ? TEXT("N") : TEXT("S"),
            FMath::Abs(East),East>=0 ? TEXT("E") : TEXT("W"));
    }
    return Line;
}

void UHeistMissions::Choose(int32 Slot)
{
    if (!Journal() && !Active && Slot>=0 && Slot<3) ServerChoose(Slot,Profile(),PageForProfile());
}

void UHeistMissions::AdminMission(int32 Id)
{
    if (!Active && Id>Jobs::None && Id<=Jobs::ContractC) ServerAdminMission(Id);
}

void UHeistMissions::ServerAdminMission_Implementation(int32 Id)
{
    const auto* PC=Controller();
    if (PC && Jobs::CanAdminister(PC->HasAuthority(),PC->AdminMode(),Profile(),Id)) BeginMission(Id,0);
}

void UHeistMissions::CancelMission()
{
    if (Active) ServerCancel(Serial);
}

void UHeistMissions::ServerChoose_Implementation(int32 Slot,uint8 OfferedProfile,uint8 Page)
{
    if (OfferedProfile!=Profile() || Slot<0 || Slot>=3) return;
    const bool Interior=Page==PortoRoutes::Page && PortoRoutes::Supports(OfferedProfile);
    if (Interior || Page<Jobs::Pages(OfferedProfile))
        BeginMission(OfferAt(GetWorld(),OfferedProfile,Slot,Page),Interior ? Slot+PortoRoutes::FirstSlot : Slot);
}

void UHeistMissions::BeginMission(int32 Id,int32 Slot)
{
    if (Run || !Eligible() || !Jobs::Allowed(Profile(),Id) || !PryorsMaps::Offers(GetWorld(),Id)) return;
    const auto Task=Jobs::Job(Id);
    const double Time=Now();
    ReadyAt=FMath::Max(ReadyAt,CancellationDeadline(Controller(),Time,0.));
    if (Time<ReadyAt || Time<NextChoice) return;
    NextChoice=Time+.2;
    auto* PC=Controller();
    const auto* Body=Cast<APryorsCharacter>(PC->GetPawn());
    if (Body->Downed()) return;
    PortoRoutes::FMarkers Markers;
    if (Slot>=PortoRoutes::FirstSlot && !PortoRoutes::Find(GetWorld(),Markers)) return;
    const int32 Squad=Body->SquadId();
    // Only the two original multi-route jobs distinguish identical offers by slot.
    if (Task!=Jobs::Patrol && Task!=Jobs::PharmacyRun) Slot=0;
    if (Squad && Task<Jobs::ContractA)
    {
        for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
        {
            const auto* Mate=It->FindComponentByClass<UHeistMissions>();
            if (!Mate || !Mate->Run || Mate->Run->bFinished || Mate->Run->Slot!=Slot ||
                Mate->Run->Task!=Task || Mate->Run->Squad!=Squad || !Mate->Eligible() ||
                It->GetPlayerState<APryorsPlayerState>()->Squad!=Squad) continue;
            Run=Mate->Run;
            break;
        }
    }
    ReadyAt=0;
    if (!Run)
    {
        Run=MakeShared<FHeistMissionRun>();
        Run->Task=Task;
        Run->Slot=Slot;
        Run->Squad=Squad;
        if (Slot>=PortoRoutes::FirstSlot) Run->Landmarks=MoveTemp(Markers);
        if (Task<Jobs::ContractA && !Run->Prepare(GetWorld())) { Leave(TEXT("Target unavailable")); return; }
    }
    Run->Members.AddDefaulted_GetRef().Board=this;
    Status.Reset();
    Active=uint8(Task);
    ++Serial;
    SetComponentTickEnabled(true);
    Update();
    PC->ForceNetUpdate();
}

void UHeistMissions::ContractProgress(const FString& VictimId,int32 Goal)
{
    if (!ContractId() || !Run || !Eligible() || Goal!=KillContracts::Goal(Active) || VictimId.IsEmpty()) return;
    if (!BayHeists::Campaign::Register(Run->Victims,VictimId)) return;
    const int32 Count=Run->Victims.Num();
    if (Count>=Goal) { Finish(); return; }
    Status=FString::Printf(TEXT("%d/%d"),Count,Goal);
}

void UHeistMissions::ServerCancel_Implementation(int32 Revision)
{
    if (!Run || Run->bFinished || Serial!=Revision) return;
    const double Time=Now();
    ReadyAt=Time+(BayHeists::Campaign::Record{Completed,Branch}.FastCalls() ? 60 : Jobs::CancelSeconds);
    CancellationDeadline(Controller(),Time,ReadyAt);
    Tell(JobDropped);
    Leave(TEXT("Mission cancelled"));
}

void UHeistMissions::Tell(EOutcome Outcome)
{
    if (Run) ResolveCampaign(Run->Task,Outcome==JobDone);
    if (!Run || !PryorsTrust::IsKsum(Run->Task)) return;
    if (auto* Online=UPryorsProgress::Of(GetWorld()); Online && Outcome!=JobDropped) Online->Trust(*Controller(),Outcome==JobDone);
    ClientOutcome(uint8(Run->Task),Outcome);
}

void UHeistMissions::ClientOutcome_Implementation(uint8 Task,uint8 Outcome)
{
    PryorsTrust::Change([Task,Outcome](PryorsTrust::FContact& Ksum)
    {
        return Outcome==JobDropped ? Ksum.Cancel(Task) : Ksum.Close(Task,Outcome==JobDone);
    });
}

void UHeistMissions::BeginPlay()
{
    Super::BeginPlay();
    if (GetOwner()->HasAuthority())
    {
        GetWorld()->GetTimerManager().SetTimer(IdentityTimer,this,&UHeistMissions::LoadCampaign,2.f,true);
        LoadCampaign();
    }
    if (GetNetMode()==NM_DedicatedServer) return;
    PryorsTrust::Reload();
    GetWorld()->GetTimerManager().SetTimer(Phone,this,&UHeistMissions::PhoneJob,3.f,true);
}

void UHeistMissions::PhoneJob()
{
    const int32 Task=PryorsTrust::Ksum().Taken;
    const auto* PC=Controller();
    if (!Task || Active || !PC || !PC->IsLocalController() || !PC->bHasBase || Now()<FMath::Max(ReadyAt,NextPhone)) return;
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    const auto* Body=Cast<APryorsCharacter>(PC->GetPawn());
    if (!GS || !GS->bCity || GS->Block || GS->bAlpha || Profile()!=PryorsCity::Thief ||
        !Body || Body->Out() || Body->Downed() || !PryorsRoles::CanRob(*Body)) return;
    // The server may find no target right now, for example with every house robbed. Ask again later.
    NextPhone=Now()+20;
    for (int32 Slot=0;Slot<3;++Slot)
        if (Jobs::Offer(PryorsCity::Thief,Slot)==Task) ServerChoose(Slot,PryorsCity::Thief,0);
}

void UHeistMissions::EndPlay(const EEndPlayReason::Type Reason)
{
    GetWorld()->GetTimerManager().ClearTimer(IdentityTimer);
    GetWorld()->GetTimerManager().ClearTimer(Phone);
    if (Run) Leave({});
    Super::EndPlay(Reason);
}

void UHeistMissions::Leave(const FString& Result)
{
    if (Run)
    {
        Run->Members.RemoveAll([this](const FHeistMissionRun::FMember& M){return !M.Board.IsValid() || M.Board.Get()==this;});
        if (Run->Members.IsEmpty()) Run->Reservations.Reset();
    }
    Run.Reset();
    SetComponentTickEnabled(false);
    Active=0;
    Status=Result;
    Destination=FVector::ZeroVector;
    RespondBy=0;
    if (auto* PC=Controller()) PC->ForceNetUpdate();
}

void UHeistMissions::Finish(const TCHAR* Failure)
{
    if (!Run || Run->bFinished || !GetOwner()->HasAuthority()) return;
    const auto Ending=Run;
    Ending->bFinished=true;
    TArray<UHeistMissions*> Participants;
    for (const auto& Member : Ending->Members)
        if (auto* Board=Member.Board.Get(); Board && Board->Run==Ending)
            Participants.Add(Board);

    // Freeze eligibility before changing squad membership.
    TArray<UHeistMissions*> Qualified;
    for (auto* Board : Participants)
        if (Board->Eligible()) Qualified.Add(Board);

    for (auto* Board : Participants)
    {
        const int32 Index=Qualified.IndexOfByKey(Board);
        if (Failure || Index==INDEX_NONE)
        {
            // A target emptied by somebody else is nobody's fault: the job stays open.
            if (!Failure || FCString::Strcmp(Failure,TEXT("Target unavailable"))) Board->Tell(JobLost);
            Board->Leave(Failure ? Failure : TEXT("Mission failed"));
            continue;
        }
        auto* PC=Board->Controller();
        Board->Tell(JobDone);
        if (auto* Dossier=UPryorsCaseWatch::Of(PC)) Dossier->Night.Finish();
        if (Ending->Task==Jobs::BankParcel && Board==this && PC->Wallet.Deliveries<PryorsTrade::Limit)
        {
            ++PC->Wallet.Deliveries;
            PC->Statement(PC->Wallet.Encode(),-2,0);
        }
        Board->Leave(TEXT("Mission complete"));
    }
}

void UHeistMissions::MoveUnits(int32 FromId,int32 ToId,int32 Count)
{
    if (Count<=0 || FromId<=0 || ToId<0 || FromId==ToId || !GetOwner() || !GetOwner()->HasAuthority()) return;
    // A non-participant can merge loot left in a trunk. Visit each active run
    // once, including when several controllers are sharing the same mission.
    TArray<FHeistMissionRun*,TInlineAllocator<4>> Visited;
    for (auto It=GetWorld()->GetPlayerControllerIterator();It && Count>0;++It)
    {
        const auto* PC=It->Get();
        const auto* Board=PC ? PC->FindComponentByClass<UHeistMissions>() : nullptr;
        auto* Other=Board ? Board->Run.Get() : nullptr;
        if (!Other || Other->bFinished || Other->Loot.Lots.empty() || Visited.Contains(Other)) continue;
        Visited.Add(Other);
        Count=Other->Loot.Move(FromId,ToId,Count);
    }
}

void UHeistMissions::Record(int32 SiteId,int32 Kind,int32 Count,int32 Value,int32 ItemId,int32 IntoId)
{
    if (!Run || Run->bFinished || !Eligible() || Count<=0 || Kind<=0 || Kind>255 ||
        SiteId<0 || SiteId>=BayHeists::SiteCount || ItemId<=0 || IntoId<=0 || !(Run->Fresh & Jobs::Bit(SiteId))) return;
    const auto* Home=Run->Sites[SiteId].Get();
    const auto* Body=Cast<APryorsCharacter>(Controller()->GetPawn());
    if (!Home || !Body || !Body->OnFootNow() || !PryorsRoles::CanRob(*Body) || !Run->Find(this)) return;
    const auto* Arrival=Controller()->FindCarried(IntoId);
    if (!Arrival || Arrival->bPersonal || Arrival->Kind!=Kind || Arrival->Count<Count) return;
    if (Jobs::Matches(Run->Task,SiteId,Kind,Run->House,Run->TargetKind))
    {
        if (Run->Task==Jobs::WrongPainting && (Home->LootCycle!=Run->Cycles[SiteId] ||
            ItemId!=Run->ReservedId(Kind) || IntoId!=ItemId)) return;
        Finish();
        return;
    }
    if (Run->Task==Jobs::SpecialDelivery && SiteId==33 && Kind==Jobs::Cargo && Home->LootCycle==Run->Cycles[SiteId] &&
        ItemId==Run->Freight.ItemId && IntoId==ItemId && Arrival->Count==1)
        Run->Freight.Taken=true;
    else if (Run->Task==Jobs::InsideJob)
    {
        if (!Run->Lead.Take(SiteId,Kind)) return;
    }
    else if (Run->Task==Jobs::FirstNight || Run->Task==Jobs::ShoppingList)
    {
        if (Run->Task==Jobs::FirstNight && (SiteId>=6 || Value<=0)) return;
        auto* Entry=Run->Sources.Find(ItemId);
        const int32* Left=Home->OriginalUnits.Find(ItemId);
        if (!Entry || !Left || !Entry->Debit(SiteId,Kind,ItemId,Home->LootCycle,*Left,Count) ||
            !Run->Loot.Add(Entry->Source,IntoId,Count,Arrival->Count)) return;
    }
    else if (Run->Task==Jobs::QuietHands && SiteId<6 && (Run->House==INDEX_NONE || Run->House==SiteId))
    {
        Run->House=SiteId;
        Run->ClearedUnits=FMath::Min(Run->InitialUnits[SiteId],Run->ClearedUnits+Count);
    }
    else return;
    // A stack can still be in the process of leaving the cache. Quiet Hands
    // counts empty containers on the next server tick after that move commits.
    if (Run->Task!=Jobs::QuietHands) Update();
}

void UHeistMissions::Sale(int32 Value)
{
    if (!Run || Run->Task!=Jobs::FirstNight || Run->bFinished || Value<=0 || !Eligible()) return;
    const auto* PC=Controller();
    const auto* Body=Cast<APryorsCharacter>(PC->GetPawn());
    const FVector Here=Body->GetActorLocation();
    if (!Body->OnFootNow() || (!PryorsMaps::AtExchange(GetWorld(),Here) && !PryorsPort::AtQuay(GetWorld(),Here))) return;
    if (Run->Find(this) && Run->Loot.Held(PC->SeizablePack()) && Value==PC->Goods().Value()+PC->FieldLootValue()) Finish();
}

void UHeistMissions::Alarm(int32 SiteId)
{
    if (!Run || Run->bFinished || !Eligible() || SiteId<0 || SiteId>=BayHeists::SiteCount) return;
    const auto* Home=Run->Sites[SiteId].Get();
    if (!Home || Home->SiteStatus!=2) return;
    if (Run->Task==Jobs::AlarmResponse && Run->Response.Start(SiteId,Now())) Update();
    else if (Run->Task==Jobs::QuietHands && Run->House==SiteId) Finish(TEXT("Mission failed. Alarm raised."));
}

void UHeistMissions::Opened(int32 SiteId,int32 Index)
{
    if (!Run || Run->bFinished || !Eligible() || Index<0 || Index>3 ||
        !Run->Fixture(SiteId,Index)) return;
    auto* Member=Run->Find(this);
    if (!Member) return;
    if (Run->Task==Jobs::SmashAndRun && SiteId==32 && Run->Sites[32]->Cycle.Locks[Index].Open &&
        Run->Glass.Smash(Index,Now()))
        Member->bLastDisplay=Run->Glass.Mask==15;
    else if (Run->Task==Jobs::CaptainsSafe && SiteId==34 && Index==3)
        Member->bMountedDrill=true;
}

void UHeistMissions::Seen(int32 SiteId)
{
    if (SiteId==31 && Run && Run->Task==Jobs::NightShift && Eligible())
        Finish(TEXT("Mission failed. A hospital camera spotted you."));
}

void UHeistMissions::Reported(APryorsCharacter* Suspect)
{
    if (!Run || Run->bFinished || Run->Task!=Jobs::GoodWitness || !Eligible() || !Suspect ||
        Suspect->GetWorld()!=GetWorld()) return;
    const auto* PS=Suspect->GetPlayerState<APryorsPlayerState>();
    if (!PS || !PS->IsWanted() || PS->Profile!=PryorsCity::Thief) return;
    Run->Suspect=Suspect;
    Run->ReportUntil=Now()+Jobs::ReportSeconds;
    Update();
}

void UHeistMissions::Arrested(APryorsPlayerController* Officer,APryorsCharacter* Suspect,int32 SeizedValue)
{
    if (!Officer || !Officer->HasAuthority() || !Suspect || Suspect->GetWorld()!=Officer->GetWorld()) return;
    const auto* OfficerPS=Officer->GetPlayerState<APryorsPlayerState>();
    const auto* SuspectPS=Suspect->GetPlayerState<APryorsPlayerState>();
    if (!OfficerPS || OfficerPS->Profile!=PryorsCity::Police || !SuspectPS ||
        !SuspectPS->IsWanted() || SuspectPS->Profile!=PryorsCity::Thief) return;
    for (TActorIterator<APryorsPlayerController> It(Officer->GetWorld());It;++It)
    {
        auto* Board=It->FindComponentByClass<UHeistMissions>();
        if (!Board || !Board->Run || Board->Run->bFinished || !Board->Eligible()) continue;
        auto& Job=*Board->Run;
        if (Job.Task==Jobs::GoodWitness && Jobs::Witnessed(Job.Suspect.Get()==Suspect,Job.ReportUntil,Board->Now()))
            Board->Finish();
        else if (*It==Officer && Job.Task==Jobs::RecoveredGoods && SeizedValue>0)
        {
            if (auto* Member=Job.Find(Board); Member && !Member->Seized) Member->Seized=SeizedValue;
        }
    }
}

bool UHeistMissions::DeliverParcel()
{
    if (!Run || Run->bFinished || !Eligible()) return false;
    const auto* Body=Cast<APryorsCharacter>(Controller()->GetPawn());
    if (!Jobs::ParcelDelivery(Run->Task,Controller()->bParcel,Body->OnFootNow(),
        Near(Body->GetActorLocation(),PryorsMaps::Depot(GetWorld(),Body->GetActorLocation()),PryorsCity::Reach))) return false;
    // The contract consumes this delivery before the ordinary courier payout.
    Finish();
    return true;
}

void UHeistMissions::TickComponent(float Delta,ELevelTick Type,FActorComponentTickFunction* Tick)
{
    Super::TickComponent(Delta,Type,Tick);
    if (Run && GetOwner()->HasAuthority()) Update();
}

void UHeistMissions::Update()
{
    if (!Run || Run->bFinished) return;
    if (!Eligible())
    {
        // Going home with the job open does not lose it.
        const auto* PS=Controller() ? Controller()->GetPlayerState<APryorsPlayerState>() : nullptr;
        if (PS && !PS->bReturning) Tell(JobLost);
        Leave(TEXT("Mission failed"));
        return;
    }
    auto* Member=Run->Find(this);
    if (!Member) { Leave(TEXT("Mission failed")); return; }
    const auto* Body=Cast<APryorsCharacter>(Controller()->GetPawn());
    const FVector Here=Body->GetActorLocation();
    const auto Lost=TEXT("Target unavailable");
    const auto* Timeout=TEXT("Mission failed. Time ran out.");
    Destination=FVector::ZeroVector;
    RespondBy=0;
    if (ContractId())
    {
        if (Status.IsEmpty()) Status=FString::Printf(TEXT("0/%d"),KillContracts::Goal(Active));
        return;
    }

    switch (Run->Task)
    {
    case Jobs::FirstNight:
    {
        for (auto& Participant : Run->Members)
        {
            const auto* Board=Participant.Board.Get();
            if (!Board || !Board->Eligible() || !Run->Loot.Held(Board->Controller()->SeizablePack())) continue;
            Status=TEXT("Sell the stolen goods at the dock.");
            Destination=PryorsMaps::Exchange(GetWorld(),Here);
            return;
        }
        const unsigned long long Available=Run->AvailableHouses();
        if (!Available) { Finish(Lost); return; }
        Status=FString::Printf(TEXT("Take valuables from a small house. %s"),*Houses(Available));
        return;
    }
    case Jobs::ShoppingList:
    {
        Jobs::List Owned;
        for (auto& Participant : Run->Members)
        {
            const auto* Board=Participant.Board.Get();
            if (!Board || !Board->Eligible()) continue;
            Run->Loot.Held(Board->Controller()->FieldCarried(),&Owned);
        }
        const int32 Progress=Owned.Progress();
        if (Progress==3) { Finish(); return; }
        Jobs::List Possible=Owned;
        for (const auto& Weak : Run->Boxes)
        {
            const auto* Box=Weak.Get();
            if (!Box || Box->HeistSite<0 || Box->HeistSite>=BayHeists::SiteCount || !Run->Sites[Box->HeistSite].IsValid()) continue;
            const auto* Site=Run->Sites[Box->HeistSite].Get();
            if (Site->LootCycle!=Run->Cycles[Box->HeistSite] || Box->GetOwner()!=Site) continue;
            for (const auto& Item : Box->Stock)
            {
                if (!Run->Sources.Contains(Item.Id) || Site->OriginalUnits.FindRef(Item.Id)<=0) continue;
                const int32 SlotIndex=Jobs::ShoppingSlot(Item.Kind);
                if (SlotIndex>=0 && Item.Count>0) Possible.Sites[SlotIndex]|=Jobs::Bit(Box->HeistSite);
            }
        }
        if (Possible.Progress()<3) { Finish(Lost); return; }
        Status=FString::Printf(TEXT("%d/3 sites. Cash, lockpick and silk must each come from a different site."),Progress);
        return;
    }
    case Jobs::QuietHands:
    {
        if (Run->House==INDEX_NONE)
        {
            const unsigned long long Available=Run->AvailableHouses();
            for (int32 I=0;I<6;++I)
            {
                const auto* Site=Run->Sites[I].Get();
                if (!Site || !(Run->Fresh & Jobs::Bit(I))) continue;
                if (Site->Cycle.Alert.State==BayHeists::Alarm::Silent &&
                    Site->Cycle.Alert.Offender==Controller()->GetPlayerState<APryorsPlayerState>()->GetPlayerId())
                {
                    Finish(TEXT("Mission failed. Alarm raised."));
                    return;
                }
            }
            if (!Available) { Finish(Lost); return; }
            Status=FString::Printf(TEXT("Empty one house without an alarm. %s"),*Houses(Available));
            return;
        }
        const auto* Home=Run->Sites[Run->House].Get();
        if (!Home || !Home->SiteStatus) { Finish(Lost); return; }
        int32 Boxes=0, Empty=0, Remaining=0;
        for (const auto& Weak : Run->Boxes)
            if (const auto* Box=Weak.Get(); Box && Box->GetOwner()==Home)
            {
                ++Boxes;
                if (Box->Stock.IsEmpty()) ++Empty;
                for (const auto& Item : Box->Stock) Remaining+=Item.Count;
            }
        switch (Jobs::CheckHouse(Home->Cycle.AlarmRaised ? BayHeists::Alarm::Silent : Home->Cycle.Alert.State,BayHeists::BoxCount(Run->House),Boxes,Empty,
            Run->InitialUnits[Run->House],Run->ClearedUnits,Remaining))
        {
        case Jobs::QuietResult::Alarmed: Finish(TEXT("Mission failed. Alarm raised.")); return;
        case Jobs::QuietResult::Unavailable: Finish(Lost); return;
        case Jobs::QuietResult::Cleared: Finish(); return;
        case Jobs::QuietResult::Continue: break;
        }
        Status=FString::Printf(TEXT("H%d · %d/3 containers empty. Stay quiet."),Run->House+1,Empty);
        return;
    }
    case Jobs::AlarmResponse:
    {
        const int32 Id=Run->Response.Site;
        if (Id==INDEX_NONE) { Status=TEXT("Wait for a new alarm."); return; }
        const auto* Site=Run->Sites[Id].Get();
        if (!Site || Site->SiteStatus!=2) { Finish(Lost); return; }
        if (Run->Response.Expired(Now())) { Finish(Timeout); return; }
        RespondBy=Run->Response.Deadline;
        Destination=Site->SitePoint;
        if (!Body->Downed() && Near(Here,Destination,Jobs::VisitCm)) { Finish(); return; }
        Status=FString::Printf(TEXT("Reach the alarm at %s."),UTF8_TO_TCHAR(BayHeists::Location(Id).Name));
        return;
    }
    case Jobs::SmashAndRun:
    {
        const auto& Glass=Run->Glass;
        if (Glass.Expired(Now())) { Finish(Timeout); return; }
        for (int32 I=0;I<4;++I)
            if (!Run->Fixture(32,I) || Run->Sites[32]->Cycle.Locks[I].Open!=bool(Glass.Mask & (1u<<I)))
            {
                Finish(Lost);
                return;
            }
        RespondBy=Glass.Deadline;
        const FTransform Shop=FTierThreeLayout::Pose(GetWorld(),32);
        const double Aisle=Shop.InverseTransformPosition(Here).Y;
        Destination=Shop.TransformPosition(FVector(0,0,95));
        if (Glass.Mask!=15)
        {
            Status=FString::Printf(TEXT("%d/4 displays broken at the Jewelry Store."),Jobs::Count(Glass.Mask));
            return;
        }
        if (!Run->Members.ContainsByPredicate([](const auto& M){return M.bLastDisplay;})) { Finish(Lost); return; }
        const bool bGallery=PryorsMaps::IsTwin(GetWorld());
        if (Member->bLastDisplay && Body->OnFootNow() && Glass.Escaped(Now(),FMath::Abs(Aisle)>(bGallery ? 1290. : 540.)))
        {
            Finish();
            return;
        }
        Destination=Shop.TransformPosition(FVector(0,(Aisle<0 ? -1 : 1)*(bGallery ? 1400 : 650),95));
        Status=TEXT("Leave through either door after the fourth display.");
        return;
    }
    case Jobs::NightShift:
    case Jobs::LostEvidence:
    {
        const bool Night=Run->Task==Jobs::NightShift;
        const int32 Id=Night ? 31 : 35;
        if (!Run->Original(Id,0,Night ? Jobs::Antibiotics : Jobs::Evidence)) { Finish(Lost); return; }
        Destination=Run->Sites[Id]->SitePoint;
        Status=Night ? TEXT("Avoid cameras. Take the antibiotics from the pharmacy.") :
            TEXT("Take the bag from the Police Station evidence box.");
        return;
    }
    case Jobs::WrongPainting:
    {
        const auto* Home=Run->Sites[Run->House].Get();
        if (!Home || Home->LootCycle!=Run->Cycles[Run->House] ||
            Run->Original(Run->House,1,Run->TargetKind)!=Run->ReservedId(Run->TargetKind)) { Finish(Lost); return; }
        Status=FString::Printf(TEXT("Search the wardrobes in %s for %s."),*Houses(Run->Route.Targets),
            *PryorsFieldGrid::Describe(uint8(Run->TargetKind)).Name);
        return;
    }
    case Jobs::SpecialDelivery:
    {
        auto& Freight=Run->Freight;
        const FVector Warehouse=FTierThreeLayout::Pose(GetWorld(),33).GetLocation();
        // The garage van may leave the server while the crew is still on foot.
        // Cache one candidate until we can bind the precise trunk by item ID.
        if (!Freight.InitialIntegrity &&
            (!Run->Van.IsValid() || !Run->Van->Running() || Run->Van->FleetIndex()!=Jobs::CargoVan))
        {
            Run->Van=FindVan(GetWorld());
            if (!Run->Van.IsValid()) { Finish(Lost); return; }
        }
        if (!Freight.Taken)
        {
            if (!Run->Sites[33].IsValid() || Run->Sites[33]->LootCycle!=Run->Cycles[33] ||
                Run->Original(33,3,Jobs::Cargo)!=Freight.ItemId) { Finish(Lost); return; }
            Destination=Run->Fixture(33,3)->GetActorLocation();
            Status=TEXT("Take the special cargo from the warehouse pallet.");
            return;
        }
        if (!Freight.InitialIntegrity)
        {
            bool Held=false;
            for (const auto& Participant : Run->Members)
                if (auto* Board=Participant.Board.Get(); Board && Board->Eligible() &&
                    HasCargo(Board->Controller()->FieldCarried(),Freight.ItemId)) { Held=true; break; }
            if (Held)
            {
                Destination=Warehouse;
                Status=TEXT("Load the cargo into a Proxity Hauler within 25 m of the warehouse.");
                return;
            }
            Run->Van.Reset();
            for (TActorIterator<APryorsCar> It(GetWorld());It;++It)
                if (HasCargo(It->FieldStock,Freight.ItemId) && It->Running() &&
                    Freight.Load(Freight.ItemId,It->FleetIndex(),It->Integrity,Near(It->GetActorLocation(),Warehouse,2500.)))
                {
                    Run->Van=*It;
                    break;
                }
        }
        auto* Car=Run->Van.Get();
        if (!Car || Car->FleetIndex()!=Jobs::CargoVan || !HasCargo(Car->FieldStock,Freight.ItemId)) { Finish(Lost); return; }
        if (!Freight.Intact(Freight.ItemId,Car->Integrity))
        {
            Finish(TEXT("Mission failed. The van took damage."));
            return;
        }
        Destination=PryorsMaps::Depot(GetWorld(),Here);
        if (Car->Driver.Get()==Body && Near(Car->GetActorLocation(),Destination,900.))
        {
            Car->FieldStock.RemoveAll([&Freight](const FPryorsFieldItem& Item){return Item.Id==Freight.ItemId;});
            Finish();
            return;
        }
        Status=TEXT("Drive the loaded Proxity Hauler to the dock without damage.");
        return;
    }
    case Jobs::InsideJob:
    {
        if (Run->Lead.Step<2 && !Run->Original(29,1,115)) { Finish(Lost); return; }
        if (!Run->Lead.Step)
        {
            const auto Registers=Run->Registers();
            if (!Registers) { Finish(Lost); return; }
            for (int32 Id=6;Id<=8;++Id)
                if (Registers & Jobs::Bit(Id)) { Destination=Run->Sites[Id]->SitePoint; break; }
            Status=TEXT("1/3 Take cash from a corner store.");
        }
        else if (Run->Lead.Step==1)
        {
            Destination=Run->Fixture(29,1)->GetActorLocation();
            Status=TEXT("2/3 Take a phone from the Electronics Store.");
        }
        else
        {
            Destination=PryorsMaps::Dispatch(GetWorld());
            if (Body->OnFootNow() && Near(Here,Destination,PryorsCity::Reach)) { Finish(); return; }
            Status=TEXT("3/3 Walk to the bank counter to collect the pass.");
        }
        return;
    }
    case Jobs::CaptainsSafe:
    {
        const auto* Safe=Run->Fixture(34,3);
        if (!Safe) { Finish(Lost); return; }
        const bool Mounted=Run->Members.ContainsByPredicate([](const auto& M){return M.bMountedDrill;});
        const bool Open=Run->Sites[34]->Cycle.Locks[3].Open;
        if ((!Mounted && (Open || Safe->bDrilling)) || (Mounted && !Open && !Safe->bDrilling)) { Finish(Lost); return; }
        if (!Open)
        {
            Destination=Safe->GetActorLocation();
            Status=Mounted ? TEXT("Wait for the yacht safe to open.") : TEXT("Mount a drill on the yacht safe.");
            return;
        }
        Destination=FTierThreeLayout::Pose(GetWorld(),34).TransformPosition(FVector(-705,-530,94));
        if (Jobs::YachtExit(Open,Member->bMountedDrill,Body->OnFootNow(),Near(Here,Destination,145.))) { Finish(); return; }
        Status=TEXT("Leave the yacht by the marina gangway.");
        return;
    }
    case Jobs::RecoveredGoods:
    {
        if (!Run->Sites[35].IsValid()) { Finish(Lost); return; }
        if (!Member->Seized)
        {
            Status=TEXT("Arrest a wanted thief carrying valuables.");
            return;
        }
        Destination=FTierFourLayout::Pose(GetWorld(),35).TransformPosition(FVector(0,-640,94));
        if (CanDeliver(*Body,Destination))
        {
            Finish();
            return;
        }
        Status=TEXT("Return seized goods to the Police Station entrance.");
        return;
    }
    case Jobs::Stakeout:
    {
        const auto* Site=Run->Sites[Run->House].Get();
        if (!Site) { Finish(Lost); return; }
        Destination=Site->SitePoint;
        bool Occupied=false;
        for (const auto& Participant : Run->Members)
        {
            const auto* Board=Participant.Board.Get();
            if (!Board || !Board->Eligible()) continue;
            const auto* Guard=Cast<APryorsCharacter>(Board->Controller()->GetPawn());
            if (!Guard->Downed() && Near(Guard->GetActorLocation(),Destination,Jobs::VisitCm)) { Occupied=true; break; }
        }
        if (Run->Guard.Guard(Now(),Occupied)) { Finish(); return; }
        RespondBy=Run->Guard.Until;
        Status=FString::Printf(TEXT("Guard %s. Stay within 15 m for three minutes."),
            UTF8_TO_TCHAR(BayHeists::Location(Run->House).Name));
        return;
    }
    case Jobs::BankParcel:
    {
        if (!Run->Sites[36].IsValid()) { Finish(Lost); return; }
        const bool Carrying=Controller()->bParcel;
        Destination=Carrying ? PryorsMaps::Depot(GetWorld(),Here) : PryorsMaps::Dispatch(GetWorld());
        Status=Carrying ? TEXT("Deliver the parcel at the dock with E.") :
            Run->Sites[36]->SiteStatus==2 ? TEXT("Wait for the bank alarm to end.") : TEXT("Collect the parcel at the bank with E.");
        return;
    }
    case Jobs::ShopRestock:
    {
        auto* Shop=Run->Sites[Run->House].Get();
        const double Time=GetWorld()->GetTimeSeconds();
        if (!Shop || !Shop->SiteStatus || Shop->Cycle.RefillAt<=Time || Shop->Cycle.RefillAt<Run->RefillDue)
        {
            Finish(Lost);
            return;
        }
        Run->RefillDue=Shop->Cycle.RefillAt;
        if (!Member->bStock)
        {
            Destination=PryorsMaps::Depot(GetWorld(),Here);
            if (!Body->OnFootNow() || !Near(Here,Destination,PryorsCity::Reach))
            {
                Status=TEXT("Collect replacement stock on foot at the dock.");
                return;
            }
            Member->bStock=true;
        }
        // K1 has a rear cross aisle between the shelving and the chilled cases.
        if (Shop->SiteId==7 && PryorsMaps::IsTwin(GetWorld()))
            Destination=PryorsMaps::Site(GetWorld(),7,FVector::ZeroVector).TransformPosition(FVector(0,880,94.5));
        else if (Shop->SiteId==6 && PryorsMaps::IsTwin(GetWorld()))
            Destination=PryorsMaps::Site(GetWorld(),6,FVector::ZeroVector).TransformPosition(FVector(0,-660,98));
        else
            Destination=Shop->SitePoint+PryorsMaps::Turn(GetWorld(),Shop->SiteId,FVector(220,590,44));
        if (CanDeliver(*Body,Destination))
        {
            Shop->Cycle.RefillAt=Jobs::RestockAt(Shop->Cycle.RefillAt,Time);
            Finish();
            return;
        }
        Status=FString::Printf(TEXT("Deliver stock to the back of Corner Store %d."),Run->House-5);
        return;
    }
    case Jobs::GoodWitness:
    {
        if (!Run->ReportUntil) { Status=TEXT("Report a wanted thief to the police."); return; }
        const auto* Suspect=Run->Suspect.Get();
        const auto* PS=Suspect ? Suspect->GetPlayerState<APryorsPlayerState>() : nullptr;
        if (!PS || !PS->IsWanted() || Suspect->Out()) { Finish(Lost); return; }
        if (Now()>=Run->ReportUntil) { Finish(Timeout); return; }
        RespondBy=Run->ReportUntil;
        Status=TEXT("Report sent. Wait for the arrest.");
        return;
    }
    case Jobs::Patrol:
    case Jobs::PharmacyRun:
    {
        const bool Delivery=Run->Task==Jobs::PharmacyRun;
        const bool Interior=!Run->Landmarks.IsEmpty();
        auto& Route=Run->Route;
        for (int32 I=0;I<6;++I)
            if ((Route.Targets & ~Route.Visited & Jobs::Bit(I)) &&
                !(Interior ? Run->Landmarks[I].IsValid() : Run->Sites[I].IsValid()))
            {
                Finish(Lost);
                return;
            }
        if (Delivery && !Member->bMedicines)
        {
            if (!Run->Sites[31].IsValid()) { Finish(Lost); return; }
            Destination=FTierThreeLayout::Pose(GetWorld(),31).TransformPosition(FVector(0,-390,94));
            if (!Body->OnFootNow() || !Near(Here,Destination,PryorsCity::Reach))
            {
                Status=TEXT("Collect medicine on foot at hospital reception.");
                return;
            }
            Member->bMedicines=true;
        }
        Destination=FVector::ZeroVector;
        double Best=0;
        int32 Nearest=INDEX_NONE;
        for (int32 I=0;I<6;++I)
        {
            if (!(Route.Targets & ~Route.Visited & Jobs::Bit(I))) continue;
            const FVector Point=Interior ? Run->Landmarks[I]->GetActorLocation() :
                Delivery ? Door(*Run->Sites[I].Get()) : Run->Sites[I]->SitePoint;
            const double Distance=FVector::DistSquared(Here,Point);
            if ((Delivery || Interior) ? CanDeliver(*Body,Point) : (!Body->Downed() && Near(Here,Point,Jobs::VisitCm)))
                Route.Visit(I);
            else if (Destination.IsZero() || Distance<Best)
            {
                Destination=Point;
                Best=Distance;
                Nearest=I;
            }
        }
        if (Route.Complete()) { Finish(); return; }
        const auto Remaining=Route.Targets & ~Route.Visited;
        const FString Left=Interior ? PortoRoutes::Names(Remaining,Nearest) : Houses(Remaining);
        const int32 Done=Jobs::Count(Route.Visited);
        if (Interior && Delivery)
        {
            Status=FString::Printf(TEXT("%d/2   ·   "),Done)+TEXT("Deliveries")+TEXT("   ·   ")+Left;
            return;
        }
        Status=Delivery ?
            FString::Printf(TEXT("%d/2 delivered. Walk to the front door of %s."),Done,*Left) :
            FString::Printf(TEXT("%d/4 visited. Patrol %s."),Done,*Left);
        return;
    }
    default: Leave(Lost); return;
    }
}
#endif
