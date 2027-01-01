#include "PryorsConnection.h"
#include "PryorsHouse.h"
#include "PryorsRecords.h"
#include "Missions/HeistMissions.h"
#include "PryorsCaseWatch.h"
#include "PryorsCharacter.h"
#include "PryorsFieldCache.h"
#include "PryorsPortoLoot.h"
#include "PryorsPortoItems.h"
#include "PryorsInventoryTypes.h"
#include "PryorsRoles.h"
#include "PryorsPlayerState.h"
#include "TimerManager.h"

static void OpenHeistFurniture(APryorsFieldCache& Box)
{
    // Model 9 is the register in both free-standing and site-owned furniture.
    if (!Box.FurnitureState && Box.GlassModel()==9)
    {
        Box.FlushNetDormancy();
        Box.MulticastHeistContact(3);
    }
    Box.SetFurnitureState(Box.Stock.IsEmpty() ? 2 : 1);
}

// The gesture of whoever opens a piece with loot: the weapon or the fist through its glass, or the pick on its lock.
static void BeginGesture(APryorsFieldCache& Box,APryorsCharacter& Runner,double Seconds)
{
    if (!Box.HoldsLoot()) return;
    FVector At;
    if (!Box.HasGlass()) Runner.BeginUnlock(Box.Handle(),Seconds);
    else if (const uint8 Glass=Box.AimBlow(Runner,Seconds,At)) Runner.BeginUnlock(At,Seconds,Glass);
}

void APryorsPlayerController::ReleaseFurniture()
{
    GetWorldTimerManager().ClearTimer(FurnitureTimer);
    if (auto* Cabinet=RecordsOpening.Get()) Cabinet->Hold(*this,false);
    if (auto* Runner=OpeningRunner.Get()) Runner->EndUnlock();
    if (auto* Box=OpeningFurniture.Get())
    {
        if (Box->FurnitureIndex==INDEX_NONE && Box->OpeningBy.Get()==this)
        {
            Box->OpeningBy.Reset();
            Box->SetOpening(0);
        }
        if (auto* Home=Cast<APryorsHouse>(Box->GetOwner()))
        {
            const int32 Index=Box->FurnitureIndex;
            if (Home->Opening[Index].Get()==this)
            {
                Home->Opening[Index].Reset();
                if (!Box->bDrilling)
                {
                    Box->SetOpening(0);
                }
                Home->Cycle.Locks[Index].Release(GetWorld()->GetTimeSeconds());
            }
        }
    }
    OpeningFurniture.Reset();
    OpeningRunner.Reset();
}

void APryorsPlayerController::AdvanceFurniture()
{
    auto* Box=OpeningFurniture.Get();
    auto* Runner=OpeningRunner.Get();
    auto* Home=Box ? Cast<APryorsHouse>(Box->GetOwner()) : nullptr;
    auto* State=GetPlayerState<APryorsPlayerState>();
    const auto Cancel=[this]()
    {
        ReleaseFurniture();
        ClientFieldAccess(FieldAuthorityRequest,0);
    };
    // Standalone furniture uses the same hold and interruption rules with
    // or without a Porto credential. The first operator owns the whole hold.
    if (Box && Box->FurnitureIndex==INDEX_NONE)
    {
        if (!Runner || GetPawn()!=Runner || Runner->Out() || Runner->Downed() ||
            Runner->HP+Runner->Armor<OpeningHealth || !Box->CanReach(*Runner))
        {
            Cancel();
            return;
        }
        if (!Box->FurnitureState && Box->OpeningBy.IsValid() && Box->OpeningBy.Get()!=this) { Cancel(); return; }
        const auto* Access=Cast<APryorsPortoLock>(Box);
        if (Access && (!PryorsRoles::CanRob(*Runner) || Runner->Surrendered() || Runner->InCustody() ||
            bVaultRejected || !bFieldReady || !PryorsPortoItems::IsCredential(Access->AccessKind)))
        {
            Cancel();
            return;
        }
        if (Access && !Box->FurnitureState && !PryorsFieldGrid::Units(FieldPack,Access->AccessKind))
        {
            CityNotice(PryorsPortoItems::Find(Access->AccessKind)->Name,true);
            Cancel();
            return;
        }
        const double Now=GetWorld()->GetTimeSeconds();
        if (!Box->FurnitureState && Box->OpeningBy.Get()!=this)
        {
            Box->OpeningBy=this;
            Box->SetOpening(Now+Box->OpenSeconds());
            BeginGesture(*Box,*Runner,Box->OpenSeconds());
        }
        if (!Box->FurnitureState && Now<Box->OpeningUntil) return;
        if (!Box->FurnitureState)
        {
            // Both the debit and the state change happen on this server tick.
            if (Access && (Box->Stock.IsEmpty() || !SpendHeistTool(Access->AccessKind)))
            {
                Cancel();
                return;
            }
            OpenHeistFurniture(*Box);
        }
        ServerFieldAccess_Implementation(FieldAuthorityRequest,uint8(PryorsInventory::EMode::Loot),Box);
        return;
    }
    if (!Home || !Runner || GetPawn()!=Runner || !State || Runner->Out() || Runner->Downed() ||
        Runner->HP+Runner->Armor<OpeningHealth || !Box->CanReach(*Runner) || !Home->Permitted(*Runner) || !PryorsRoles::CanRob(*Runner))
    {
        Cancel();
        return;
    }
    const int32 Index=Box->FurnitureIndex;
    auto& Holder=Home->Opening[Index];
    if (Holder.IsValid() && Holder.Get()!=this) { Cancel(); return; }
    auto Spec=BayHeists::ContainerAt(Home->SiteId,Index);
    const bool bOneTouch=BayHeists::OneTouch(Home->SiteId,Index);
    if (bOneTouch) Spec.OpenSeconds=0;
    if (Spec.RequiredItem==109 && Home->DispatchCode!=0 &&
        Home->KnownCodes.FindRef(State->GetPlayerId())==Home->DispatchCode) Spec.RequiredItem=0;
    if (Box->bDrilling || Home->Cycle.Locks[Index].Open) Spec.RequiredItem=0;
    int32 Pick=FieldPack.IndexOfByPredicate([&](const FPryorsFieldItem& Item)
        {return Item.Kind==Spec.RequiredItem && Item.Count>0;});
    if (Pick==INDEX_NONE && Spec.RequiredItem==BayHeists::MedicalPass)
    {
        Pick=FieldPack.IndexOfByPredicate([](const FPryorsFieldItem& Item)
            {return Item.Kind==BayHeists::CrowbarKind && Item.Count>0;});
        if (Pick!=INDEX_NONE) Spec.RequiredItem=BayHeists::CrowbarKind;
    }
    if (Pick==INDEX_NONE && (Spec.RequiredItem==BayHeists::PolicePass || Spec.RequiredItem==109))
    {
        Pick=FieldPack.IndexOfByPredicate([](const FPryorsFieldItem& Item)
            {return Item.Kind==BayHeists::DrillKind && Item.Count>0;});
        if (Pick!=INDEX_NONE) Spec.RequiredItem=BayHeists::DrillKind;
    }
    if (Spec.RequiredItem && Pick==INDEX_NONE)
    {
        CityNotice(Spec.RequiredItem==BayHeists::PickKind ? TEXT("Lockpick required") :
            Spec.RequiredItem==BayHeists::CrowbarKind ? TEXT("Crowbar required") :
            Spec.RequiredItem==109 ? TEXT("Shipping code or drill required") :
            Spec.RequiredItem==BayHeists::MedicalPass ? TEXT("Medical pass or crowbar required") :
            Spec.RequiredItem==BayHeists::DrillKind ? TEXT("Drill required") :
            Spec.RequiredItem==BayHeists::PolicePass ? TEXT("Police pass or drill required") : TEXT("Matching safe key required"),true);
        Cancel();
        return;
    }
    const double Now=GetWorld()->GetTimeSeconds();
    auto& Lock=Home->Cycle.Locks[Index];
    if (!Holder.IsValid())
    {
        if (Lock.User>=0) Lock.Release(Now);
        Holder=this;
        Home->Crime(*Runner);
    }
    if (Box->bDrilling && Now<Box->OpeningUntil) return;
    const auto Hold=[&]
    {
        return Lock.Hold(Spec,State->GetPlayerId(),Now,true,[this](int Kind){return SpendHeistTool(uint8(Kind));});
    };
    // The first call only takes the lock. One press opens it in the same instant.
    if (!Hold() && !(bOneTouch && Hold()))
    {
        if (!Box->OpeningUntil)
        {
            Box->SetOpening(Now+Spec.OpenSeconds-Lock.Progress);
            // A drill does the work by itself, and panels and switches have no lock to pick.
            if (!Box->bDrilling && Spec.RequiredItem!=BayHeists::DrillKind) BeginGesture(*Box,*Runner,Spec.OpenSeconds-Lock.Progress);
        }
        // The first second mounts the drill. The site owns the rest of the cycle.
        if (Spec.RequiredItem==BayHeists::DrillKind && Lock.Progress>=1)
        {
            if (!SpendHeistTool(BayHeists::DrillKind)) { Cancel(); return; }
            Box->SetDrilling(true);
            if (Home->SiteId==34 && Index==3)
                if (auto* Board=FindComponentByClass<UHeistMissions>()) Board->Opened(34,3);
        }
        return;
    }
    OpenHeistFurniture(*Box);
    if (auto* Dossier=UPryorsCaseWatch::Of(this))
    {
        Dossier->Night.Open(Home->SiteId,Index,Home->LootCycle);
        if (BayHeists::IsControl(Home->SiteId,Index))
        {
            if (Home->SiteId==29) Dossier->Night.SwitchCameras();
            // Too late once the police know.
            else if (!Home->Told()) Dossier->Night.Panel(Home->SiteId,Home->LootCycle);
        }
    }
    if (Home->SiteId==32 && Index<4)
        if (auto* Board=FindComponentByClass<UHeistMissions>()) Board->Opened(Home->SiteId,Index);
    Home->Crime(*Runner);
    if (BayHeists::IsControl(Home->SiteId,Index))
    {
        const bool Cameras=Home->SiteId==29;
        const auto Before=Home->Cycle.Alert.State;
        Home->DisableControl();
        if (Cameras || Home->Cycle.Alert.State!=Before)
        {
            Box->FlushNetDormancy();
            Box->MulticastHeistContact(Cameras ? 2 : 1);
        }
        CityNotice(Home->SiteId==29 ? TEXT("Cameras offline for 3 minutes") :
            Home->SiteStatus==2 ? TEXT("Police already notified") : TEXT("Alarm disabled"));
        Cancel();
        return;
    }
    ServerFieldAccess_Implementation(FieldAuthorityRequest,uint8(PryorsInventory::EMode::Loot),Box);
}
