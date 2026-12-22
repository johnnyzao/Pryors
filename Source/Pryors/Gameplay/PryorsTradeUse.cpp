#include "PryorsTrade.h"
#include "PryorsMaps.h"
#include "PryorsShops.h"
#include "PryorsRoles.h"
#include "Heists/TierTwo.h"
#include "PryorsConnection.h"
#include "PryorsAlpha.h"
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
        if (PryorsTrade::TrialKit(Id)) return !P.Ride && P.OnFootNow();
        if (P.Ride && !P.Out() && Id>PryorsTrade::RepairKit && Id<PryorsTrade::Count) return true;
        return P.OnFootNow() && PryorsTrade::CanContinueUse(Id,
            P.GetCharacterMovement()->IsMovingOnGround(),P.GetVelocity().Size2D());
    }
}

void APryorsPlayerController::FinishOrder(int32 Id,bool Store)
{
    using namespace PryorsTrade;
    if (!Store && !Wear(Id) && !FieldFitsTradeItem(uint8(Id)))
    {
        CityNotice(TEXT("No space in backpack"),true);
        return;
    }
    const int32 Balance=Wallet.Credits;
    const auto Result=Order(Wallet,Id,Goods().Load(),Store,bFieldReady);
    if (Result!=Ok) { CityNotice(Refusal(Result),true); return; }
    if (bFieldReady)
        if (auto* PawnRunner=Cast<APryorsCharacter>(GetPawn())) SyncFieldPack(*PawnRunner);
    if (auto* PS=GetPlayerState<APryorsPlayerState>())
    {
        PS->MarketPack=uint8(Wallet.Pack);
        PS->ForceNetUpdate();
    }
    if (Id>=Harbor && Id<=Riverside)
        if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) UpdateMarketVest(*Runner,uint8(Wallet.Vest),true);
    CityNotice(FString::Printf(TEXT("%s   /   %s"),ItemName(Id),Store ? TEXT("Stored in the shop") :
        Wear(Id) ? TEXT("Equipped") : TEXT("Added to cargo")));
    ClientStatement(Wallet.Encode(),-2,Balance-Wallet.Credits);
}

void APryorsPlayerController::ServerTrade_Implementation(int32 Id,bool Store,bool Use)
{
    ProcessTrade(Id,Store,Use,0);
}

void APryorsPlayerController::ProcessTrade(int32 Id,bool Store,bool Use,int32 ItemId)
{
    if (Use && Id==PryorsTrade::RepairKit && (!ItemId || !FieldShortcuts.Contains(ItemId))) return;
    using namespace PryorsTrade;
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    auto* P=Cast<APryorsCharacter>(GetPawn());
    const double Now=GetWorld()->GetTimeSeconds();
    // Check the full RPC id before narrowing it to a field kind.
    const bool bTool=Id==BayHeists::PickKind || Id==BayHeists::CrowbarKind || Id==BayHeists::DrillKind;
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
    if (bTool)
    {
        const uint8 Kind=uint8(Id);
        const auto Def=PryorsFieldGrid::Describe(Kind);
        const int32 Cost=PryorsShops::Price(PryorsShops::EShop::Legal,Kind,Def.Rarity);
        if (Cost<=0) return;
        if (Wallet.Credits<Cost) { CityNotice(Refusal(Poor),true); return; }
        // Grant is all-or-nothing, including partial stacks. Only the debit belongs in the vault.
        if (!GrantHeistItem(Kind)) { CityNotice(TEXT("No space in backpack"),true); return; }
        Wallet.Credits-=Cost;
        CityNotice(FString::Printf(TEXT("%s   /   %s"),*Def.Name,TEXT("Added to cargo")));
        ClientStatement(Wallet.Encode(),-2,Cost);
        return;
    }
    if (Id>=Harbor && Id<=Riverside && !Store)
    {
        if (Wallet.Vest==Id) { CityNotice(TEXT("You are already wearing this vest"),true); return; }
        Kit Trial=Wallet;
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
    if (!HasAuthority() || GetPawn()!=&Runner || !Runner.Downed() || Runner.Rescuer || Applying || Runner.Consuming) return;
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
    const bool bInterrupted=Runner.DownHP<HealthAtUse || Runner.Armor<ArmorAtUse;
    Runner.ConsumeEnd=bInterrupted ? 0. : Now+FMath::Clamp(Now-Runner.ConsumeStart,0.,PryorsDown::SyringeSeconds);
    Applying=FieldApplying=0;
    ApplyEnd=Runner.ConsumeStart=0;
    Runner.Consuming=0;
    Runner.ForceNetUpdate();
    ForceNetUpdate();
}

void APryorsPlayerController::CancelUseOnShot(APryorsCharacter& Runner)
{
    if (!HasAuthority() || GetPawn()!=&Runner || !PryorsConsume::ShotCancels(Applying)) return;
    Applying=FieldApplying=0;
    ApplyEnd=Runner.ConsumeStart=Runner.ConsumeEnd=0;
    Runner.Consuming=0;
    Runner.ForceNetUpdate();
    ForceNetUpdate();
    CityNotice(TEXT("Interrupted   /   Item and balance kept"));
}

void APryorsPlayerController::StartUse(APryorsCharacter& Runner,int32 Id)
{
    using namespace PryorsTrade;
    const double Now=GetWorld()->GetGameState()->GetServerWorldTimeSeconds();
    if (Id==Syringe && (!Runner.Downed() || Runner.Rescuer))
    {
        CityNotice(Runner.Downed() ? TEXT("A squad mate is reviving you") : TEXT("Use the syringe when knocked"),!Runner.Downed());
        return;
    }
    if (TrialKit(Id) && !PaceAllowed(Runner,Id)) return;
    if (Id==Adrenaline && Now<Runner.AdrenalineReady)
    {
        CityNotice(TEXT("ADREX cooling down"),true);
        return;
    }
    if ((TrialKit(Id) || Id==Pills || Id==MedicKit) &&
        (Now<Runner.TemporaryUntil || (Runner.RecoveringFromPainkillers() && (TrialKit(Id) || Runner.bRegeneratorRecovery))))
    {
        CityNotice(TEXT("Recovery in progress"),true);
        return;
    }
    if (Id==MedicKit || Id==Pills || Id==Regenerator)
    {
        if (Runner.HP>=100) { CityNotice(TEXT("Health full"),true); return; }
        if (Id==Pills && Runner.RecoveringFromPainkillers())
        {
            CityNotice(TEXT("Recovery in progress"),true);
            return;
        }
    }
    // The shortcut already displays the remaining cooldown.
    if (Id==Cocaine && Now<CocaineReady) return;
    if (Id==Plate && (!PryorsRules::VestPlates(Runner.PlateVest) ||
        Runner.Armor>=PryorsRules::PlateCapacity(Runner.PlateVest)))
    {
        CityNotice(!PryorsRules::VestPlates(Runner.PlateVest) ? TEXT("Put on a vest first") : TEXT("Protection full"),true);
        return;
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
    double Seconds=TrialKit(Id) ? KitSeconds : Id==Syringe ? PryorsDown::SyringeSeconds : Id==RepairKit ? 6. : Id==MedicKit ? 5. : Id==Plate ? PryorsRules::PlateSeconds :
        Id==Cocaine ? PryorsTrade::CocaineSeconds : 2.;
    if (!TrialKit(Id) && Id!=Plate && Id!=Syringe && !Wear(Id) && Wallet.Pack==Duffel4 && Wallet.Used()+Goods().Load()>6) Seconds+=.5;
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
    // The syringe watches knock health: any damage interrupts it.
    HealthAtUse=Id==Syringe ? Runner.DownHP : Runner.HP;
    ArmorAtUse=Runner.Armor;
}

void APryorsCharacter::StartPainkillerRecovery(double Now)
{
    if (!HasAuthority() || RecoveringFromPainkillers()) return;
    bRegeneratorRecovery=false;
    PainkillerRecoveryStart=Now;
    PainkillerRecoveryGranted=0;
}

int32 APryorsCharacter::TickPainkillerRecovery(double Now)
{
    if (!HasAuthority() || !RecoveringFromPainkillers()) return 0;
    if (HP<=0 || Downed() || Out())
    {
        PainkillerRecoveryStart=-1.;
        return 0;
    }

    const double Duration=bRegeneratorRecovery ? PryorsTrade::RegenDuration : 4.;
    const int32 Total=bRegeneratorRecovery ? PryorsTrade::RegenTotal : 50;
    const double Progress=FMath::Clamp((Now-PainkillerRecoveryStart)/Duration,0.,1.);
    const int32 Due=FMath::FloorToInt(Progress*Total);
    const int32 Recovered=FMath::Min(100-HP,Due-PainkillerRecoveryGranted);
    HP+=Recovered;
    PainkillerRecoveryGranted=Due;
    if (Due==Total || (bRegeneratorRecovery && HP>=100)) PainkillerRecoveryStart=-1.;
    return Recovered;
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
    const int32 Watched=Applying==Syringe ? Runner->DownHP : Runner->HP;
    if (!PaceAllowed(*Runner,Applying) || Watched<HealthAtUse || Runner->Armor<ArmorAtUse ||
        (Wear(Applying) && !PryorsMaps::AtMarket(GetWorld(),Runner->GetActorLocation())) ||
        (Applying==RepairKit && (!Car || PryorsRepair::Distance(*Car,*Runner)>PryorsRepair::Reach || !PryorsRepair::CanRepair(*Car))))
    {
        Applying=FieldApplying=0;
        FinishGesture();
        CityNotice(TEXT("Interrupted   /   Item and balance kept"));
        return;
    }
    HealthAtUse=Watched;
    ArmorAtUse=Runner->Armor;
    if (Now<ApplyEnd) return;
    const int32 Id=Applying;
    Applying=0;
    FinishGesture();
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
        CityNotice(TEXT("Health full   /   Item kept"),true); return;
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
        Runner->StartPainkillerRecovery(Now);
        Runner->bRegeneratorRecovery=true;
        break;
    case MedicKit: Runner->HP=100; break;
    case Pills: Runner->StartPainkillerRecovery(Now); break;
    case Cocaine: CocaineUntil=Now+PryorsTrade::CocaineBoost; CocaineReady=Now+PryorsTrade::CocaineWait; break;
    case Plate: if (!Runner->ApplyArmorPlate()) { FieldApplying=0; return; } break;
    case RepairKit: if (!RepairTarget->RepairInPlace()) return; break;
    case Syringe: if (!Runner->Downed()) { FieldApplying=0; return; } Runner->StandUp(PryorsDown::SyringeHealth); break;
    default: return;
    }
    if (bFieldSupply)
    {
        ConsumeFieldSupply(Id);
        return;
    }
    Wallet.Carry-=Unit(Id);
    if (FieldItem && FieldItem->Count>1)
    {
        // The rest of the stack keeps its cell and its key.
        --FieldItem->Count;
        FieldApplying=0;
    }
    if (FieldApplying)
    {
        int32 Next=0;
        // In a duel the key keeps serving the same supply until it runs out.
        if (PryorsAlpha::Equips(GetWorld()))
            if (const auto* Spare=FieldPack.FindByPredicate([this,Id](const FPryorsFieldItem& Item)
                { return Item.bPersonal && Item.Kind==Id && Item.Id!=FieldApplying && !FieldShortcuts.Contains(Item.Id); })) Next=Spare->Id;
        if (Next && FieldShortcuts.Contains(FieldApplying))
            for (auto& Entry : FieldPack) if (Entry.Id==Next) Entry.Cell=PryorsFieldGrid::HotbarCell;
        for (int32& Key : FieldShortcuts) if (Key==FieldApplying) Key=Next;
        FieldPack.RemoveAll([this](const FPryorsFieldItem& Item){return Item.Id==FieldApplying;});
        FieldApplying=0;
    }
    if (!GetWorld()->GetGameState<APryorsGameState>()->Block) ClientStatement(Wallet.Encode(),-2,0);
}
