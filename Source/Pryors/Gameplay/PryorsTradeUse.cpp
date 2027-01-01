#include "Heists/Missions/HeistMissions.h"
#include "PryorsTrade.h"
#include "PryorsBout.h"
#include "PryorsMaps.h"
#include "PryorsShops.h"
#include "PryorsRoles.h"
#include "Heists/PryorsRecords.h"
#include "Heists/TierTwo.h"
#include "PryorsConnection.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsCar.h"
#include "PryorsRepair.h"
#include "PryorsDownRules.h"
#include "PryorsConsume.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
    const TCHAR* Refusal(PryorsTrade::Result Result)
    {
        switch (Result)
        {
        case PryorsTrade::Full: return TEXT("No space. Store an item first.");
        case PryorsTrade::Poor: return TEXT("Insufficient balance");
        case PryorsTrade::Already: return TEXT("You already carry this item");
        case PryorsTrade::Missing: return TEXT("Item not in cargo");
        default: return TEXT("Invalid request");
        }
    }

    bool PaceAllowed(const APryorsCharacter& P,int32 Id)
    {
        // The syringe is the only supply a knocked runner can use, and only while knocked.
        if (Id==PryorsTrade::Syringe) return P.Downed();
        // In a seat every supply works, at any speed. The repair kit is only for outside the car.
        if (P.Ride) return !P.Out() && (PryorsTrade::FieldSupply(Id) || (Id>PryorsTrade::RepairKit && Id<PryorsTrade::Count));
        if (PryorsTrade::FieldSupply(Id)) return P.OnFootNow();
        return P.OnFootNow() && PryorsTrade::CanContinueUse(Id,
            P.GetCharacterMovement()->IsMovingOnGround(),P.GetVelocity().Size2D());
    }
}

void APryorsPlayerController::FinishOrder(int32 Id,bool Store)
{
    using namespace PryorsTrade;
    if (!Store && !Wear(Id) && !FieldFitsTradeItem(uint8(Id)))
    {
        CityNotice(TEXT("Backpack full"),true);
        return;
    }
    // Use the same carried notes as the city quote.
    const int32 AtHome=Wallet.Credits,Balance=Purse();
    Wallet.Credits=Balance;
    if (bFieldReady)
    {
        // A smaller backpack, or none, has to hold what is being carried.
        Kit Trial=Wallet;
        auto Carried=FieldPack;
        if (Order(Trial,Id,Goods().Load(),Store,true)==Ok && Trial.Capacity()<Wallet.Capacity() &&
            !PryorsFieldGrid::Repack(Carried,Trial.Capacity()))
        {
            Wallet.Credits=AtHome;
            CityNotice(TEXT("Backpack full"),true);
            return;
        }
    }
    const auto Result=Order(Wallet,Id,Goods().Load(),Store,bFieldReady);
    const int32 Cost=Balance-Wallet.Credits;
    Wallet.Credits=AtHome;
    if (Result!=Ok) { CityNotice(Refusal(Result),true); return; }
    SpendNotes(Cost);
    if (bFieldReady)
        if (auto* PawnRunner=Cast<APryorsCharacter>(GetPawn())) SyncFieldPack(*PawnRunner);
    if (auto* PS=GetPlayerState<APryorsPlayerState>())
    {
        PS->MarketPack=uint8(Wallet.Pack);
        PS->ForceNetUpdate();
    }
    if (Id>=Harbor && Id<=Riverside)
        if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) UpdateMarketVest(*Runner,uint8(Wallet.Vest),true);
    // What is worn or carried is already seen in the backpack.
    if (Store) CityNotice(FString::Printf(TEXT("%s   /   %s"),ItemName(Id),TEXT("Stored in the shop")));
    Statement(Wallet.Encode(),-2,Cost);
}

void APryorsPlayerController::ServerTrade_Implementation(int32 Id,bool Store,bool Use)
{
    ProcessTrade(Id,Store,Use,0);
}

void APryorsPlayerController::ProcessTrade(int32 Id,bool Store,bool Use,int32 ItemId)
{
    if (Use && Id==PryorsTrade::RepairKit && !ItemId) return;
    using namespace PryorsTrade;
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    auto* P=Cast<APryorsCharacter>(GetPawn());
    const double Now=GetWorld()->GetTimeSeconds();
    // Check the full RPC id before narrowing it to a field kind.
    const bool bTool=Id==BayHeists::PickKind || Id==BayHeists::CrowbarKind || Id==BayHeists::DrillKind ||
        Id==BayHeists::PolicePass || Id==BayHeists::BankPass;
    if (!GS || !GS->bCity || GS->Block || !bHasBase || !P || P->Out() ||
        (P->Ride && (!Use || Store || Id<=RepairKit || Id>=Count)) ||
        (!P->Ride && !(P->OnFootNow() || (Use && Id==Syringe && P->Downed()))) ||
        (!Valid(Id) && !bTool) || Applying || Now<NextTrade) return;
    if (bTool && (!HasAuthority() || Store || Use || ItemId || bVaultRejected || VaultSale || VaultPicks ||
        !bFieldReady || GS->bAlpha || !PryorsRoles::CanRob(*P) || !Wallet.Check())) return;
    NextTrade=Now+.15;
    if (Use)
    {
        if (!Store && Amount(Wallet.Carry,Id))
        {
            StartUse(*P,Id);
            FieldApplying=Applying==Id ? ItemId : 0;
        }
        return;
    }
    if (!PryorsMaps::AtMarket(GetWorld(),P->GetActorLocation())) return;
    if (Wear(Id) && !LegalWear(Id) && !Wallet.Has(Id)) return;
    if (bTool)
    {
        const uint8 Kind=uint8(Id);
        const auto Def=PryorsFieldGrid::Describe(Kind);
        int32 Cost=PryorsShops::Price(PryorsShops::EShop::Legal,Kind,Def.Rarity);
        if (const auto* Board=FindComponentByClass<UHeistMissions>()) Cost=Board->TradePrice(Kind,Cost);
        if (Cost<=0) return;
        if (Purse()<Cost) { CityNotice(Refusal(Poor),true); return; }
        // Grant is all-or-nothing, including partial stacks. Only the debit belongs in the vault.
        if (!GrantHeistItem(Kind)) { CityNotice(TEXT("Backpack full"),true); return; }
        SpendNotes(Cost);
        Statement(Wallet.Encode(),-2,Cost);
        return;
    }
    if (Id>=Harbor && Id<=Riverside && !Store)
    {
        if (Wallet.Vest==Id) { CityNotice(TEXT("You are already wearing this vest"),true); return; }
        Kit Trial=Wallet;
        Trial.Credits=Purse();
        const auto Result=Order(Trial,Id,Goods().Load(),false,bFieldReady);
        if (Result!=Ok) { CityNotice(Refusal(Result),true); return; }
        StartUse(*P,Id);
        return;
    }
    FinishOrder(Id,Store);
}

void APryorsPlayerController::BeginSyringeHold(APryorsCharacter& Runner)
{
    using namespace PryorsTrade;
    if (!HasAuthority() || GetPawn()!=&Runner || !Runner.Downed() || Runner.InCustody() || Runner.Rescuer || Applying || Runner.Consuming) return;
    const bool bPersonal=Amount(Wallet.Carry,Syringe)>0;
    const auto Carried=FieldCarried();
    const auto* Item=Carried.FindByPredicate([bPersonal](const FPryorsFieldItem& Entry)
        { return Entry.Kind==Syringe && (!Entry.bPersonal || bPersonal); });
    if (!Item && !bPersonal) return;
    // While idle after a release, ConsumeEnd is the server time when progress reaches zero.
    const double Saved=Runner.ConsumeStart==0 ? FMath::Clamp(Runner.ConsumeEnd-Runner.Clock(),0.,PryorsDown::SyringeSeconds) : 0.;
    StartUse(Runner,Syringe);
    if (Applying!=Syringe) return;
    FieldApplying=Item ? Item->Id : 0;
    Runner.ConsumeStart-=Saved;
    Runner.ConsumeEnd-=Saved;
    ApplyEnd=Runner.ConsumeEnd;
    bHoldingSyringe=true;
}

void APryorsPlayerController::EndSyringeHold(APryorsCharacter& Runner)
{
    if (!bHoldingSyringe || Applying!=PryorsTrade::Syringe || GetPawn()!=&Runner) return;
    bHoldingSyringe=false;
    const double Now=Runner.Clock();
    if (Now>=ApplyEnd) return;
    Runner.ConsumeEnd=Now+FMath::Clamp(Now-Runner.ConsumeStart,0.,PryorsDown::SyringeSeconds);
    Applying=FieldApplying=0;
    ApplyEnd=Runner.ConsumeStart=0;
    Runner.Consuming=0;
    Runner.ForceNetUpdate();
    ForceNetUpdate();
}

void APryorsPlayerController::ClientUseInterrupted_Implementation(int32 ItemId,uint8 Kind)
{
    InterruptedItemId=ItemId;
    InterruptedKind=Kind;
    InterruptedAt=GetWorld()->GetTimeSeconds();
}

void APryorsPlayerController::CancelUseOnShot(APryorsCharacter& Runner)
{
    if (!HasAuthority() || GetPawn()!=&Runner) return;
    // The hands leave the lock, so the piece stays closed.
    if (auto* Cabinet=RecordsOpening.Get()) Cabinet->Hold(*this,false);
    if (Runner.UnlockStart>0. && OpeningFurniture.IsValid())
    {
        ReleaseFurniture();
        ClientFieldAccess(FieldAuthorityRequest,0);
    }
    if (PryorsConsume::ShotCancels(Applying)) InterruptUse(Runner);
}

void APryorsPlayerController::DropUse(APryorsCharacter& Runner)
{
    if (HasAuthority() && GetPawn()==&Runner && Applying && Applying!=PryorsTrade::Syringe) InterruptUse(Runner);
}

void APryorsPlayerController::InterruptUse(APryorsCharacter& Runner)
{
    ClientUseInterrupted(FieldApplying,Applying);
    Applying=FieldApplying=0;
    ApplyEnd=Runner.ConsumeStart=Runner.ConsumeEnd=0;
    Runner.Consuming=0;
    Runner.ForceNetUpdate();
    ForceNetUpdate();
}

double APryorsCharacter::RecoveryWait(int32 Id,double Now,float& Duration) const
{
    using namespace PryorsTrade;
    double End=0.;
    Duration=0;
    if (Id==Adrenaline) { End=AdrenalineReady; Duration=float(AdrenalineCooldown); }
    else if (Id==Regenerator && RegeneratorStart>=0.)
    {
        End=RegeneratorStart+RegenDuration;
        Duration=float(RegenDuration);
    }
    else if (Id==Pills && RecoveringFromPainkillers())
    {
        End=PainkillerRecoveryStart+PillsDuration;
        Duration=float(PillsDuration);
    }
    return FMath::Max(0.,End-Now);
}

void APryorsPlayerController::StartUse(APryorsCharacter& Runner,int32 Id)
{
    if (Id==PryorsTrade::MedicKit && APryorsBout::Of(Runner)) return;
    if (Runner.InCustody() || Runner.Surrendered()) return;
    if (Runner.Swimming()) return;
    using namespace PryorsTrade;
    const double Now=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();
    if (Id==Syringe && (!Runner.Downed() || Runner.Rescuer))
    {
        CityNotice(Runner.Downed() ? TEXT("A squad mate is reviving you") : TEXT("Use the syringe when knocked"),!Runner.Downed());
        return;
    }
    if (FieldSupply(Id) && !PaceAllowed(Runner,Id)) return;
    float Duration;
    if (Runner.RecoveryWait(Id,Now,Duration)>0.) return;
    if ((Id==MedicKit || Id==Pills || Id==Regenerator) && Runner.HP>=100) return;
    // The shortcut already displays the remaining cooldown.
    if ((Id==Cocaine || Id==Monstro) && Now<CocaineReady) return;
    if (Id==Plate)
    {
        if (!PryorsRules::VestPlates(Runner.PlateVest)) { CityNotice(TEXT("Put on a vest first"),true); return; }
        if (Runner.Armor>=PryorsRules::PlateCapacity(Runner.PlateVest)) return;
    }
    if (Id==RepairKit)
    {
        if (!PaceAllowed(Runner,Id)) { CityNotice(TEXT("Stand still to repair the car"),true); return; }
        double Best=PryorsRepair::Reach;
        RepairTarget.Reset();
        for (TActorIterator<APryorsCar> It(GetWorld());It;++It)
        {
            if (!PryorsRepair::CanRepair(**It)) continue;
            const double D=PryorsRepair::Distance(**It,Runner);
            if (D<=Best) { Best=D; RepairTarget=*It; }
        }
        if (!RepairTarget.IsValid()) { CityNotice(TEXT("Move close to a damaged, stopped car"),true); return; }
    }
    // One action at a time in the hands. In a seat they hold nothing.
    if (Id!=Syringe && !Runner.Ride)
    {
        // A held interaction or a throw already leaving the hand is not cut by a supply key.
        if (Runner.Patient || Runner.UnlockStart>0. || Runner.UseStart || Runner.WindingUp()) return;
        if (Runner.Utility) Runner.ServerUtility(0);
        Runner.ReloadUntil=0;
    }
    double Seconds=TrialKit(Id) ? KitSeconds : Id==Syringe ? PryorsDown::SyringeSeconds : Id==RepairKit ? 6. : Id==MedicKit ? 5. : Id==Plate ? PryorsRules::PlateSeconds :
        (Id==Cocaine || Id==Monstro) ? PryorsTrade::CocaineSeconds : 2.;
    if (!FieldSupply(Id) && Id!=Plate && Id!=Syringe && !Wear(Id) && Wallet.Pack==Duffel4 && Wallet.Used()+Goods().Load()>6) Seconds+=.5;
    bHoldingSyringe=false;
    Applying=Id;
    ApplyEnd=Now+Seconds;
    if (Id==RepairKit)
    {
        RepairTarget->bRepairHood=true;
        RepairTarget->ForceNetUpdate();
    }
    // Everyone sees the use: the controller state replicates to its owner only.
    if (Id==Syringe) Runner.UseStart=0;
    Runner.Consuming=uint8(Id);
    Runner.ConsumeStart=Now;
    Runner.ConsumeEnd=ApplyEnd;
    Runner.ForceNetUpdate();
    // Only other supplies use the health and armor baseline to detect damage.
    HealthAtUse=Runner.HP;
    ArmorAtUse=Runner.Armor;
}

void APryorsCharacter::StartPainkillerRecovery(double Now)
{
    if (!HasAuthority() || RecoveringFromPainkillers()) return;
    PainkillerRecoveryStart=Now;
    PainkillerRecoveryGranted=0;
}

int32 APryorsCharacter::TickPainkillerRecovery(double Now)
{
    if (!HasAuthority() || (!RecoveringFromPainkillers() && RegeneratorStart<0.)) return 0;
    if (HP<=0 || Downed() || Out())
    {
        PainkillerRecoveryStart=RegeneratorStart=-1.;
        return 0;
    }

    const int32 Before=HP;
    const auto Heal=[this,Now](double& Start,int32& Granted,double Duration,int32 Total)
    {
        if (Start<0.) return;
        const double Progress=FMath::Clamp((Now-Start)/Duration,0.,1.);
        const int32 Due=FMath::FloorToInt32(Progress*Total);
        HP+=FMath::Clamp(Due-Granted,0,100-HP);
        Granted=Due;
        if (Due==Total) Start=-1.;
    };
    Heal(PainkillerRecoveryStart,PainkillerRecoveryGranted,PryorsTrade::PillsDuration,50);
    Heal(RegeneratorStart,RegeneratorGranted,PryorsTrade::RegenDuration,PryorsTrade::RegenTotal);
    if (HP>=100) RegeneratorStart=-1.;
    return HP-Before;
}

void APryorsPlayerController::TradeTick(APryorsCharacter* Runner)
{
    using namespace PryorsTrade;
    const double Now=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();
#if !UE_BUILD_SHIPPING
    // The animation probe drives the host's replicated state without a purchase.
    static const bool bConsumeProbe=FParse::Param(FCommandLine::Get(),TEXT("PryorsConsumeTest"));
    if (bConsumeProbe && Runner->IsLocallyControlled()) return;
#endif
    // Finished, interrupted or reset elsewhere. The draw is part of the gesture (PryorsConsume::GestureBeat).
    const auto FinishGesture=[Runner]()
    {
        if (!Runner->Consuming) return;
        Runner->Consuming=0;
        Runner->ForceNetUpdate();
    };
    if (Runner->Consuming!=Applying) FinishGesture();
    if (Runner->TemporaryHP && Now>=Runner->TemporaryUntil) Runner->TemporaryHP=0;
    const int32 Recovered=Runner->TickPainkillerRecovery(Now);
    // Keep health gained this tick from masking damage that would interrupt an action.
    if (Applying && Applying!=Syringe) HealthAtUse+=Recovered;
    if (!Applying) return;
    const auto* Car=RepairTarget.Get();
    const bool bInterrupted=Applying==Syringe ? (!Runner->Downed() || Runner->DownHP<=0) :
        (Runner->HP<HealthAtUse || Runner->Armor<ArmorAtUse);
    if (!PaceAllowed(*Runner,Applying) || bInterrupted ||
        (Wear(Applying) && !PryorsMaps::AtMarket(GetWorld(),Runner->GetActorLocation())) ||
        (Applying==RepairKit && (!Car || PryorsRepair::Distance(*Car,*Runner)>PryorsRepair::Reach || !PryorsRepair::CanRepair(*Car))))
    {
        InterruptUse(*Runner);
        return;
    }
    HealthAtUse=Runner->HP;
    ArmorAtUse=Runner->Armor;
    if (Now<ApplyEnd) return;
    const int32 Id=Applying;
    Applying=0;
    FinishGesture();
    if (Id==MedicKit && APryorsBout::Of(*Runner)) { FieldApplying=0; return; }
    if (Wear(Id)) { FinishOrder(Id,false); return; }
    const auto InUse=[this](const FPryorsFieldItem& Item){return Item.Id==FieldApplying;};
    auto* FieldItem=FieldPack.FindByPredicate(InUse);
    if (!FieldItem) FieldItem=FieldPouch.FindByPredicate(InUse);
    const bool bFieldSupply=FieldItem && !FieldItem->bPersonal;
    if (bFieldSupply ? FieldItem->Kind!=Id : !Amount(Wallet.Carry,Id))
    {
        FieldApplying=0;
        return;
    }
    if ((Id==MedicKit || Id==Pills || Id==Regenerator) && Runner->HP>=100)
    {
        FieldApplying=0;
        return;
    }
    switch (Id)
    {
    case Adrenaline:
        Runner->HP=FMath::Min(100,Runner->HP+AdrenalineHeal);
        Runner->TemporaryHP=AdrenalineBonus;
        Runner->TemporaryUntil=Now+AdrenalineDuration;
        Runner->AdrenalineReady=Now+AdrenalineCooldown;
        break;
    case Regenerator:
        Runner->RegeneratorStart=Now;
        Runner->RegeneratorGranted=0;
        break;
    case MedicKit: Runner->HP=100; break;
    case Pills: Runner->StartPainkillerRecovery(Now); break;
    case Monstro:
    case Cocaine:
        SprintBoostItem=uint8(Id);
        CocaineUntil=Now+PryorsTrade::CocaineBoost;
        CocaineReady=Now+PryorsTrade::CocaineWait;
        break;
    case Plate: if (!Runner->ApplyArmorPlate()) { FieldApplying=0; return; } break;
    case RepairKit: if (!RepairTarget->RepairInPlace()) return; break;
    case Syringe: if (!Runner->Downed()) { FieldApplying=0; return; } Runner->StandUp(PryorsDown::SyringeHealth); break;
    default: return;
    }
    if (FieldItem) ConsumeFieldSupply(Id);
    else FieldApplying=0;
    if (bFieldSupply) return;
    Wallet.Carry-=Unit(Id);
    if (!GetWorld()->GetGameState<APryorsGameState>()->Block) Statement(Wallet.Encode(),-2,0);
}
