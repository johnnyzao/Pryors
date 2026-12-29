// Squads inside a room, knockdown, revive and the legendary syringe.
#include "PryorsArena.h"
#include "PryorsPlayerState.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsShot.h"
#include "LotFourAudio.h"
#include "PryorsConnection.h"
#include "PryorsDownRules.h"
#include "PryorsTradeRules.h"
#include "PryorsCity.h"
#include "PryorsCaldera.h"
#include "PryorsAlpha.h"
#include "PryorsKeys.h"
#include "EngineUtils.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
    APryorsPlayerController* RunnerOwner(const APryorsCharacter* Runner)
    {
        return Runner ? Cast<APryorsPlayerController>(Runner->GetController()) : nullptr;
    }

    void Notice(const APryorsCharacter* Runner,const FString& Text)
    {
        if (auto* PC=RunnerOwner(Runner)) PC->CityNotice(Text);
    }

    // Standing members keep a squad alive: on foot or in a car, but not knocked or out.
    bool Standing(const APryorsCharacter& Runner) { return !Runner.Out() && !Runner.bKnocked; }
}

int32 APryorsCharacter::SquadId() const
{
    const auto* PS=GetPlayerState<APryorsPlayerState>();
    return PS ? PS->Squad : 0;
}

bool APryorsCharacter::SquadMate(const APryorsCharacter& Other) const
{
    const int32 Squad=SquadId();
    return Squad && &Other!=this && Other.SquadId()==Squad;
}

bool APryorsCharacter::CanSurrender() const
{
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    const auto* PS=GetPlayerState<APryorsPlayerState>();
    const auto* PC=RunnerOwner(this);
    return GS && GS->bCity && !GS->Block && !GS->bPeaceful && !GS->bLobby &&
        PS && PS->Profile==PryorsCity::Thief && !PS->bReturning && !IsBot() && PC && (!HasAuthority() || PC->bHasBase) &&
        OnFootNow() && GetCharacterMovement()->IsMovingOnGround() && !LockerAction && !WindingUp() &&
        !Patient && !UseStart && !UnlockStart && PC->SaleStart<0.;
}

void APryorsCharacter::OnRep_Surrendered()
{
    if (bSurrendered)
    {
        SuspendFieldPointer();
        StopJumping();
        GetCharacterMovement()->StopMovementImmediately();
        PryorsLootGesture::Cancel(*this);
    }
    ApplyPaceLimit(PaceMode);
}

void APryorsCharacter::ClearSurrender()
{
    if (!HasAuthority() || !bSurrendered) return;
    bSurrendered=false;
    bHolstered=bBeforeSurrenderHolstered;
    OnRep_Surrendered();
    ForceNetUpdate();
}

void APryorsCharacter::ServerSurrender_Implementation(bool bStart)
{
    if (!bStart)
    {
        if (!Surrendered()) return;
        ClearSurrender();
        // A release can reverse a stow. The same draw clock gates the next shot.
        if (!bHolstered && !HasCase())
        {
            TickDrawClock(0.f);
            EquipUntil=FMath::Max(EquipUntil,Clock()+DrawClock.Remaining(DesignIndex()));
        }
        return;
    }
    if (!CanSurrender()) return;
    RunnerOwner(this)->DropUse(*this);
    CancelReload();
    if (Utility) ServerUtility_Implementation(0);
    bBeforeSurrenderHolstered=bHolstered;
    bHolstered=true;
    bAimPose=false;
    ServerBurstLeft=0;
    bSurrendered=true;
    OnRep_Surrendered();
    TickDrawClock(0.f);
    ForceNetUpdate();
}

bool APryorsCharacter::CanRescue(const APryorsCharacter& Other) const
{
    if (!Other.InCustody()) return SquadMate(Other);
    const auto* Identity=GetPlayerState<APryorsPlayerState>();
    const auto* PC=Cast<APryorsPlayerController>(GetController());
    return Identity && Identity->Profile==PryorsCity::Thief && PC &&
        FVector::DistSquared(GetActorLocation(),Other.GetActorLocation())<=FMath::Square(PryorsDown::ReviveKeep) &&
        Caldera::CanSee(*this,Other.GetActorLocation()) && PC->LineOfSightTo(&Other,GetPawnViewLocation());
}

bool APryorsCharacter::CarriesSyringe() const
{
    const auto* PC=Cast<APryorsPlayerController>(GetController());
    if (!PC) return false;
    return PryorsTrade::Amount(PC->Wallet.Carry,PryorsTrade::Syringe) || PC->FieldCarries(PryorsTrade::Syringe);
}

bool APryorsPlayerController::FieldCarries(uint8 Kind) const
{
    return FieldCarried().ContainsByPredicate([Kind](const FPryorsFieldItem& Item) { return Item.Kind==Kind; });
}

void APryorsCharacter::RescueContact_Implementation(bool bCompleted,FVector_NetQuantize10 At)
{
    if (GetNetMode()!=NM_DedicatedServer)
        LotFourAudio::Play(*this,bCompleted ? LotFourAudio::AidFinish : LotFourAudio::AidStart,At);
}

void APryorsCharacter::StopRescue(bool bNotice)
{
    if (!HasAuthority()) return;
    // Called on either side of a revive. Clears both ends.
    APryorsCharacter* Down=Patient ? Patient.Get() : this;
    APryorsCharacter* Helper=Down->Rescuer;
    if (!Helper && !Patient) return;
    if (bNotice && Down->bKnocked)
    {
        Notice(Down,TEXT("Revive interrupted"));
        Notice(Helper,TEXT("Revive interrupted"));
    }
    Down->Rescuer=nullptr;
    Down->RescueStart=Down->RescueEnd=0;
    Down->ForceNetUpdate();
    if (Helper)
    {
        Helper->Patient=nullptr;
        Helper->ForceNetUpdate();
    }
    Patient=nullptr;
}

void APryorsCharacter::DownTick(float Dt)
{
    auto* Move=GetCharacterMovement();
    // Capsule and pace follow the replicated state on the server and on the owner.
    if (HasAuthority() || IsLocallyControlled())
    {
        if (Downed())
        {
            Move->MaxWalkSpeedCrouched=PryorsDown::CrawlSpeed;
            if (!bIsCrouched) SetLowHeight(PryorsLocomotion::CrouchHalfHeight);
        }
        else if (bWasDown && !Out() && bIsCrouched)
        {
            UnCrouch();
            ApplyPaceLimit(PaceMode);
        }
    }
    bWasDown=Downed();
    if (!HasAuthority()) return;
    if (auto* PS=GetPlayerState<APryorsPlayerState>(); PS && PS->SquadInviteFrom && Clock()>PS->SquadInviteUntil)
    {
        PS->SquadInviteFrom=0;
        PS->ForceNetUpdate();
    }

    // A reviver who stops standing, leaves or fights drops the revive.
    if (Patient && (!OnFootNow() || !Patient->Downed() || Patient->Rescuer!=this)) StopRescue(true);
    if (!Downed()) return;

    const double Now=Clock();
    if (InCustody() && !ArrestingOfficer.IsValid())
    {
        StopRescue(false);
        ClearCustody();
        ForceNetUpdate();
    }
    if (InCustody() && Now>=CustodyUntil && (!Rescuer || RescueEnd>=CustodyUntil))
    {
        if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>()) GM->CompleteArrest(this,nullptr);
        return;
    }
    if (APryorsCharacter* Helper=Rescuer)
    {
        const bool bClose=FVector::Dist(Helper->GetActorLocation(),GetActorLocation())<=PryorsDown::ReviveKeep;
        if (!Helper->OnFootNow() || Helper->Patient!=this || !bClose || (InCustody() && !Helper->CanRescue(*this)))
        {
            StopRescue(true);
        }
        else if (Now>=RescueEnd)
        {
            const FVector Chest=PryorsShot::SightPoints(*this).Points[1];
            StopRescue(false);
            StandUp(PryorsDown::ReviveHealth);
            RescueContact(true,Chest);
            return;
        }
    }
    if (InCustody()) return;
    // Bleeding pauses while a squad mate revives or the syringe is going in.
    if (Rescuer || Consuming==PryorsTrade::Syringe)
    {
        UseStart=0;
        return;
    }
    if (UseStart && Now-UseStart>=PryorsDown::GiveUpSeconds)
    {
        if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>()) GM->Eliminate(this);
        return;
    }
    BleedCarry+=Dt*float(PryorsDown::BleedRate);
    const int32 Loss=FMath::FloorToInt32(BleedCarry);
    if (Loss<=0) return;
    BleedCarry-=Loss;
    DownHP=FMath::Max(0,DownHP-Loss);
    if (!DownHP)
    {
        if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>()) GM->Eliminate(this);
        return;
    }
    ForceNetUpdate();
}

void APryorsCharacter::StandUp(int32 Health)
{
    if (!HasAuthority() || !Downed()) return;
    StopRescue(false);
    RescueStart=RescueEnd=0;
    ClearCustody();
    bKnocked=false;
    // A completed rescue or syringe closes the previous scoring life.
    const auto Credit=DownCredit;
    DownCredit={};
    DownHP=0;
    BleedCarry=0;
    HP=FMath::Clamp(Health,1,100);
    UseStart=0;
    RecordKill(*this,Credit,true);
    ForceNetUpdate();
}

void APryorsCharacter::Knock()
{
    if (!HasAuthority() || Out() || bKnocked) return;
    ClearSurrender();
    StopRescue(false);
    bKnocked=true;
    // Even the emergency relocation for a completely blocked car must
    // preserve this life and its inventory.
    if (Ride) Dismount(true);
    DownCredit={};
    DownHP=PryorsDown::Health;
    DownAt=Clock();
    RescueStart=RescueEnd=0;
    ConsumeStart=ConsumeEnd=0;
    BleedCarry=0;
    TemporaryHP=0;
    HP=0;
    PainkillerRecoveryStart=RegeneratorStart=-1.;
    ReloadUntil=EquipUntil=UseStart=0;
    bFiring=bAiming=false;
    ForceNetUpdate();
}

void APryorsGameMode::Fall(APryorsCharacter* Victim)
{
    if (!Victim || Victim->Out()) return;
    if (PryorsArena::Active(GetWorld()) || Victim->bKnocked) { Eliminate(Victim); return; }
    const int32 Squad=Victim->SquadId();
    bool bMate=false;
    if (Squad)
        for (TActorIterator<APryorsCharacter> It(GetWorld());It && !bMate;++It)
            bMate=*It!=Victim && It->SquadId()==Squad && Standing(**It);
    if (Holder.Get()==Victim) DropCase(false);
    Victim->Knock();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_KNOCK squad=%d mate=%d syringe=%d"),Squad,int32(bMate),int32(Victim->CarriesSyringe()));
}

bool APryorsGameMode::SquadInteract(APryorsCharacter* Player)
{
    if (PryorsArena::Active(GetWorld()) || !Player || !Player->OnFootNow()) return false;
    const double Now=Player->Clock();
    // 1. Revive the nearest knocked squad mate in reach.
    APryorsCharacter* Best=nullptr;
    double BestDistance=PryorsDown::ReviveReach;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
    {
        if (!It->Downed() || !Player->CanRescue(**It) || It->Rescuer || It->Consuming==PryorsTrade::Syringe) continue;
        const double Distance=FVector::Dist(It->GetActorLocation(),Player->GetActorLocation());
        if (Distance<=BestDistance) { Best=*It; BestDistance=Distance; }
    }
    if (Best)
    {
        if (Player->Patient) Player->StopRescue(false);
        Best->UseStart=0;
        Best->Rescuer=Player;
        const double Saved=FMath::Clamp(Best->RescueEnd-Now,0.,PryorsDown::ReviveSeconds);
        Best->RescueStart=Now-Saved;
        Best->RescueEnd=Best->RescueStart+PryorsDown::ReviveSeconds;
        Player->Patient=Best;
        Player->ReloadUntil=0;
        // Reviving takes both hands.
        if (auto* User=Cast<APryorsPlayerController>(Player->GetController())) User->DropUse(*Player);
        if (Player->Utility) Player->ServerUtility(0);
        // Resuming an interrupted hold uses the dressing that was already opened.
        if (Saved<=0.) Best->RescueContact(false,PryorsShot::SightPoints(*Best).Points[1]);
        Best->ForceNetUpdate();
        Player->ForceNetUpdate();
        return true;
    }

    // 2. Invite the same-side player in front, or accept their invitation.
    auto* Mine=Player->GetPlayerState<APryorsPlayerState>();
    if (Player->IsBot() || !Mine || !Mine->PendingSquad.IsEmpty()) return false;
    const FVector View=Player->GetControlRotation().Vector().GetSafeNormal2D();
    APryorsCharacter* Target=nullptr;
    double Closest=250.;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
    {
        if (*It==Player || It->IsBot() || !It->OnFootNow() || !It->GetPlayerState<APryorsPlayerState>() || It->GetPlayerState<APryorsPlayerState>()->Profile!=Mine->Profile) continue;
        // Rival room teams never share a squad.
        if (!PryorsAlpha::SameTeam(*Player,**It)) continue;
        const FVector Offset=It->GetActorLocation()-Player->GetActorLocation();
        const double Distance=Offset.Size2D();
        if (Distance>Closest || FVector::DotProduct(Offset.GetSafeNormal2D(),View)<.85) continue;
        Target=*It;
        Closest=Distance;
    }
    auto* Theirs=Target ? Target->GetPlayerState<APryorsPlayerState>() : nullptr;
    if (!Theirs || !Theirs->PendingSquad.IsEmpty() || (Mine->Squad && Mine->Squad==Theirs->Squad)) return false;

    const auto Members=[this](int32 Squad)
    {
        int32 Count=0;
        if (Squad)
            for (const APlayerState* Entry:GetGameState<APryorsGameState>()->PlayerArray)
                if (const auto* Member=Cast<APryorsPlayerState>(Entry); Member && Member->Squad==Squad) ++Count;
        return Count;
    };
    if (Mine->SquadInviteFrom==Theirs->GetPlayerId() && Now<=Mine->SquadInviteUntil)
    {
        if (!Theirs->Squad) Theirs->Squad=NextSquad++;
        if (Members(Theirs->Squad)>=PryorsDown::SquadSize)
        {
            Notice(Player,TEXT("That squad is full"));
            return true;
        }
        LeaveSquad(Mine);
        Mine->Squad=Theirs->Squad;
        Mine->SquadProfile=Mine->Profile;
        Theirs->SquadProfile=Theirs->Profile;
        Mine->SquadInviteFrom=0;
        Mine->ForceNetUpdate();
        Theirs->ForceNetUpdate();
        Notice(Player,FString::Printf(TEXT("Joined %s's squad"),*Theirs->GetPlayerName()));
        Notice(Target,FString::Printf(TEXT("%s joined your squad"),*Mine->GetPlayerName()));
        return true;
    }
    if (Mine->Squad && Members(Mine->Squad)>=PryorsDown::SquadSize)
    {
        Notice(Player,TEXT("Your squad is full"));
        return true;
    }
    if (Now<Mine->NextLocalInvite || (Theirs->SquadInviteFrom==Mine->GetPlayerId() && Now<Theirs->SquadInviteUntil)) return true;
    Mine->NextLocalInvite=Now+10.;
    Theirs->SquadInviteFrom=Mine->GetPlayerId();
    Theirs->SquadInviteUntil=Now+20.;
    Theirs->ForceNetUpdate();
    Notice(Player,FString::Printf(TEXT("Squad invite sent to %s"),*Theirs->GetPlayerName()));
    Notice(Target,FString::Printf(TEXT("%s invites you to their squad   /   Face them and press %s"),
        *Mine->GetPlayerName(),*PryorsKeys::Name(EPryorsAction::Use)));
    return true;
}

void APryorsGameMode::LeaveSquad(APryorsPlayerState* PS)
{
    if (!PS || !PS->Squad) return;
    const int32 Squad=PS->Squad;
    PS->Squad=0;
    PS->ForceNetUpdate();
    if (auto* Runner=PS->GetPawn<APryorsCharacter>())
        Runner->StopRescue(false);
    // A squad of one is solo again.
    APryorsPlayerState* Last=nullptr;
    int32 Count=0;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
        if (It->SquadId()==Squad) { ++Count; Last=It->GetPlayerState<APryorsPlayerState>(); }
    if (Count==1 && Last)
    {
        Last->Squad=0;
        Last->ForceNetUpdate();
    }
}
