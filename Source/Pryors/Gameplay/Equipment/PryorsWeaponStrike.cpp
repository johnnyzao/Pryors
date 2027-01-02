#include "PryorsWeaponStrike.h"
#include "PryorsCharacter.h"
#include "PryorsArena.h"
#include "PryorsBout.h"
#include "PryorsBlockShop.h"
#include "PryorsBodyMesh.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsLootGesture.h"
#include "PryorsPlayerState.h"
#include "PryorsShot.h"
#include "PryorsShopGlass.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

bool APryorsCharacter::CanWeaponStrike() const
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    const auto* Move=GetCharacterMovement();
    if (!State || State->Elapsed()<0 || !Move || Smash.StepIn>0.f || !OnFootNow() || Swimming() || !Move->IsMovingOnGround() ||
        LockerAction || bInLocker || LockerMoving() || Utility || HasCase() || Patient || Consuming ||
        UseStart || UnlockStart || HandsTaken() || IsBot() ||
        APryorsGameState::Peaceful(GetWorld()) || PryorsArena::Protected(*this) || APryorsBout::Of(*this)) return false;
    if (bHolstered || FPryorsBlockShop::EmptyHands(*this)) return false;
    if (ReloadUntil>0. && !CanBreakReload()) return false;
    if (GetNetMode()!=NM_DedicatedServer && PryorsLootGesture::Phase(*this)>=0.) return false;
    const auto& Draw=HasAuthority() ? DrawClock : CastChecked<UPryorsBodyMesh>(GetMesh())->HandGesture;
    if (Draw.Initialized && (Draw.Moving || Draw.Model!=DesignIndex())) return false;
    if (const auto* PS=GetPlayerState<APryorsPlayerState>(); PS && PS->Profile==PryorsCity::Civil) return false;
    const auto* PC=Cast<APryorsPlayerController>(Controller);
    if (!PC || PC->HasHeistGold() || PC->bCashTaking || PC->bHoldingLoot || PC->Trading() || PC->FieldOpen()) return false;
    if (IsLocallyControlled() && (PC->SettingsOpen() || PC->bRoomOpen || PC->MapOpen() || PC->bShowMouseCursor)) return false;
    if (IsLocallyControlled())
        if (const auto* Shop=FPryorsBlockShop::For(*this); Shop && Shop->Open()) return false;
    const double Now=Clock();
    return Now>=EquipUntil && Now-ThrowAt>=ThrowRecovery;
}

double APryorsCharacter::WeaponStrikeAge() const
{
    if (bWeaponStrikePredicted) return GetWorld()->GetTimeSeconds()-WeaponStrikeVisualStart;
    if (HasAuthority()) return WeaponStrikeStamp>0. ? Clock()-WeaponStrikeStamp : -1.;
    return WeaponStrikeVisualToken>0. ? GetWorld()->GetTimeSeconds()-WeaponStrikeVisualStart : -1.;
}

double APryorsCharacter::WeaponStrikeToken() const
{
    if (bWeaponStrikePredicted) return WeaponStrikeVisualToken;
    return HasAuthority() ? WeaponStrikeStamp : WeaponStrikeVisualToken;
}

bool APryorsCharacter::WeaponStrikeActive() const
{
    const double Age=WeaponStrikeAge();
    return Age>=0. && Age<PryorsWeaponStrike::HandsBackSeconds;
}

bool APryorsCharacter::WeaponStrikeBlockingShot() const
{
    if (WeaponStrikeActive()) return true;
    return HasAuthority() && WeaponStrikeStamp>0. && Clock()-WeaponStrikeStamp<PryorsWeaponStrike::HandsBackSeconds;
}

void APryorsCharacter::CancelAimForStrike()
{
    if (bAiming) { bAiming=false; UpdatePace(); }
}

void APryorsCharacter::FinishWeaponStrike()
{
    bWeaponStrikePredicted=bWeaponStrikeConfirmed=false;
    // A sprint pressed during recovery must not consume a queued tap in UpdatePace.
    if (bPressPending) bFireBreaksSprint=bShiftHeld;
    WeaponStrikeVisualStart=-10.;
    WeaponStrikeVisualToken=0.;
    const auto* PC=Cast<APryorsPlayerController>(Controller);
    if (!PC || !bAimButtonHeld || bAiming || !OnFootNow() || Swimming() || Utility || bHolstered ||
        HasCase() || FPryorsBlockShop::EmptyHands(*this) || PC->SettingsOpen() || PC->bRoomOpen ||
        PC->Trading() || PC->MapOpen() || PC->FieldOpen()) return;
    if (const auto* Shop=FPryorsBlockShop::For(*this); Shop && Shop->Open()) return;
    bAiming=true;
    UpdatePace();
}

void APryorsCharacter::StartStrike()
{
    if (bInLocker || LockerMoving() || Swimming()) return;
    if (const auto* PC=Cast<APryorsPlayerController>(Controller);
        PC && (PC->SettingsOpen() || PC->bRoomOpen || PC->Trading() || PC->MapOpen() || PC->FieldOpen() || PC->bShowMouseCursor)) return;
    if (const auto* Shop=FPryorsBlockShop::For(*this); Shop && Shop->Open()) return;
    // Empty hands throw the existing unarmed punch on the same key.
    if (FPryorsBlockShop::EmptyHands(*this))
    {
        if (CanBox())
        {
            PryorsLootGesture::Cancel(*this);
            ServerPunch();
        }
        return;
    }
    const double LocalNow=GetWorld()->GetTimeSeconds();
    if (WeaponStrikeActive() || LocalNow<LocalWeaponStrikeReady || !CanWeaponStrike()) return;
    PryorsLootGesture::Cancel(*this);
    if (auto* Taker=Cast<APryorsPlayerController>(Controller))
    {
        Taker->bCashTaking=false;
        Taker->CashAmount=0;
    }
    if (ReloadUntil>0. && CanBreakReload()) CancelReload();
    // Cancel aim for the strike while remembering a held aim button to restore it when hands return.
    CancelAimForStrike();
    // Starting a strike leaves sprint; legs keep normal locomotion.
    bFireBreaksSprint=bShiftHeld;
    if (PaceMode==1 || PaceMode==2) PaceMode=0;
    WeaponStrikeVisualStart=LocalNow;
    WeaponStrikeVisualToken=FMath::Max(LocalNow,.001);
    LocalWeaponStrikeReady=LocalNow+PryorsWeaponStrike::CooldownSeconds;
    WeaponStrikeWeapon=DesignIndex();
    bWeaponStrikePredicted=true;
    bWeaponStrikeConfirmed=HasAuthority();
    UpdatePace();
    UpdateFacing();
    ServerWeaponStrike();
}

void APryorsCharacter::OnRep_WeaponStrikeStamp()
{
    if (WeaponStrikeStamp<=0.)
    {
        if (!IsLocallyControlled())
        {
            WeaponStrikeVisualStart=-10.;
            WeaponStrikeVisualToken=0.;
        }
        else if (bWeaponStrikePredicted && bWeaponStrikeConfirmed) FinishWeaponStrike();
        else if (!bWeaponStrikePredicted && bAiming) ServerPace(PaceMode,true);
        return;
    }
    const double Age=FMath::Max(0.,Clock()-WeaponStrikeStamp);
    if (IsLocallyControlled() && bWeaponStrikePredicted)
    {
        bWeaponStrikeConfirmed=true;
        return;
    }
    // Late joiners preserve real age and never replay a finished strike; connected observers catch up briefly.
    const double CatchUp=HasActorBegunPlay() ? FMath::Min(Age,.08) : Age;
    if (Age>=PryorsWeaponStrike::HandsBackSeconds)
    {
        WeaponStrikeVisualStart=-10.;
        WeaponStrikeVisualToken=0.;
        return;
    }
    WeaponStrikeVisualStart=GetWorld()->GetTimeSeconds()-CatchUp;
    WeaponStrikeVisualToken=WeaponStrikeStamp;
    WeaponStrikeWeapon=DesignIndex();
}

void APryorsCharacter::ClientWeaponStrikeRefused_Implementation()
{
    if (bWeaponStrikePredicted && !bWeaponStrikeConfirmed)
    {
        LocalWeaponStrikeReady=0.;
        FinishWeaponStrike();
    }
}

void APryorsCharacter::ServerWeaponStrike_Implementation()
{
    const double Now=Clock();
    if (Now<WeaponStrikeReady || bWeaponStrikePending || !CanWeaponStrike())
    {
        if (!HasAuthority() || !IsLocallyControlled()) ClientWeaponStrikeRefused();
        else
        {
            LocalWeaponStrikeReady=0.;
            FinishWeaponStrike();
        }
        return;
    }
    if (ReloadUntil>0.) CancelReload();
    StrikeTrigger.Reset();
    ShieldUntil=0.;
    if (PaceMode==1 || PaceMode==2)
    {
        PaceMode=0;
        ApplyPaceLimit(0);
    }
    bAimPose=false;
    WeaponStrikeStamp=FMath::Max(Now,.001);
    WeaponStrikeReady=Now+PryorsWeaponStrike::CooldownSeconds;
    WeaponStrikeWeapon=DesignIndex();
    bWeaponStrikePending=true;
    UpdateFacing();
    ForceNetUpdate();
}

FVector APryorsCharacter::WeaponStrikeLens(const FRotator& View) const
{
    // Match TraceAttempt at hip fire, including the settled eye height on a dedicated server.
    const float Height=GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+LowEyeHeight();
    const float Offset=CastChecked<UPryorsBodyMesh>(GetMesh())->ShoulderHeight()-Height;
    FRotator Rotation;
    return PryorsPerspective::Place(*GetWorld(),this,ShotOrigin(),View,0.f,Rotation,Offset,bLeftHold ? -1.f : 1.f);
}

void APryorsCharacter::TickWeaponStrike()
{
    const double Now=Clock();
    const double Age=Now-WeaponStrikeStamp;
    const auto* Move=GetCharacterMovement();
    const bool bKeep=Move && OnFootNow() && !Swimming() && Move->IsMovingOnGround() &&
        !LockerAction && !bInLocker && !LockerMoving() && !Utility && !HasCase() && !Patient && !Consuming &&
        !UnlockStart && !bHolstered && !FPryorsBlockShop::EmptyHands(*this) && DesignIndex()==WeaponStrikeWeapon &&
        !APryorsGameState::Peaceful(GetWorld()) && !PryorsArena::Protected(*this) && !APryorsBout::Of(*this);
    if (Age>=PryorsWeaponStrike::HandsBackSeconds || !bKeep)
    {
        WeaponStrikeStamp=0.;
        bWeaponStrikePending=false;
        if (IsLocallyControlled() && bWeaponStrikePredicted) FinishWeaponStrike();
        if (StrikeTrigger)
        {
            const auto Press=StrikeTrigger.GetValue();
            StrikeTrigger.Reset();
            if (bKeep && Press.Design==DesignIndex() && Press.bSecondary==bCompact &&
                !HandsTaken() && !UseStart && !Consuming)
                ServerViewAttempt_Implementation(Press.Look,Press.Zoom,Press.Side,Press.Seen,Press.Prediction,Press.Iron);
        }
        ForceNetUpdate();
        return;
    }
    if (!bWeaponStrikePending || Age<PryorsWeaponStrike::ContactSeconds) return;
    bWeaponStrikePending=false;

    // The dot chooses the actor and zone. As for shots, skip bodies behind the eye.
    const FRotator Look=GetBaseAimRotation();
    const FVector View=Look.Vector(),Eye=ShotOrigin();
    const FVector Lens=WeaponStrikeLens(Look);
    const double Skip=FMath::Max(0.,FVector::DotProduct(Eye-Lens,View));
    const auto BodyPoints=PryorsShot::SightPoints(*this);
    const FVector Chest(GetActorLocation().X,GetActorLocation().Y,FMath::Lerp(BodyPoints.Points[2].Z,BodyPoints.Points[1].Z,.6));
    const double Reach=PryorsWeaponStrike::ReachCm;
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(WeaponStrike),false,this);
    const auto Trace=[&](FVector From,FVector To,double IgnoreDistance,APryorsCharacter* Ignore)
    {
        FCollisionQueryParams Params=Query;
        if (Ignore) Params.AddIgnoredActor(Ignore);
        FHitResult Hit;
        uint8 Kind=0;
        uint64 Address=0;
        PryorsShot::Resolve(GetWorld(),From,To,Params,Hit,Kind,Address,0.,IgnoreDistance);
        return Hit;
    };
    const FVector Ray=View*(Skip+Reach+FVector::Distance(Chest,Eye));
    const auto Sight=Trace(Lens,Lens+Ray,Skip,nullptr);
    if (auto* ShopGlass=Cast<APryorsShopGlass>(Sight.GetActor()))
    {
        if (FVector::Distance(Chest,Sight.ImpactPoint)<=Reach+45.)
        {
            ShopGlass->BreakAt(Sight.GetComponent(),Sight.ImpactPoint,this);
            return;
        }
    }
    else
    {
        const auto Ahead=Trace(Chest,Chest+View*Reach,0.,nullptr);
        if (auto* AheadGlass=Cast<APryorsShopGlass>(Ahead.GetActor()))
        {
            AheadGlass->BreakAt(Ahead.GetComponent(),Ahead.ImpactPoint,this);
            return;
        }
    }
    auto* Seen=Cast<APryorsCharacter>(Sight.GetActor());
    APryorsCharacter* Victim=nullptr;
    FVector Contact;
    double Nearest=Reach;
    const auto TryContact=[&](APryorsCharacter* Target,FVector Point)
    {
        const FVector Path=Point-Chest;
        // Ignore the intended body so its near surface cannot hide cover before the aimed point.
        const auto Block=Trace(Chest,Point,0.,Target);
        if (Block.bBlockingHit)
        {
            Target=Cast<APryorsCharacter>(Block.GetActor());
            if (!Target || Target->Ride || APryorsBout::Of(*Target)) return;
            Point=Block.ImpactPoint;
            if (PryorsShot::IsLegs(Block) && !Target->Downed() &&
                (!Target->bIsCrouched || !PryorsShot::StrikeContact(*Target,Chest,Path,0.,Point) ||
                 Trace(Chest,Point,0.,Target).bBlockingHit)) return;
        }
        const double Distance=FVector::Distance(Chest,Point);
        if (Distance>Nearest) return;
        Nearest=Distance;
        Victim=Target;
        Contact=Point;
    };
    if (Seen)
    {
        if (Seen->Ride || APryorsBout::Of(*Seen)) return;
        FVector Point=Sight.ImpactPoint;
        if (PryorsShot::IsLegs(Sight) && !Seen->Downed() &&
            (!Seen->bIsCrouched || !PryorsShot::StrikeContact(*Seen,Lens,Ray,0.,Point) ||
             Trace(Lens,Point,Skip,Seen).bBlockingHit)) return;
        TryContact(Seen,Point);
    }
    else
    {
        // The shoulder ray and the chest can diverge at close range. Only constrain assistance.
        const double Cone=FMath::Cos(FMath::DegreesToRadians(PryorsWeaponStrike::MaxAngleDegrees));
        for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
        {
            auto* Other=*It;
            if (Other==this || !Other->Present() || !Other->GetActorEnableCollision() || Other->Ride || APryorsBout::Of(*Other)) continue;
            FVector Point;
            if (PryorsShot::StrikeContact(*Other,Chest,View*Reach,PryorsWeaponStrike::RadiusCm,Point) &&
                FVector::DotProduct((Point-Chest).GetSafeNormal(),View)>=Cone)
                TryContact(Other,Point);
        }
    }
    if (!Victim) return;
    const bool bHead=Victim==Seen && PryorsShot::IsHead(Sight);
    const FVector Points[]={Contact};
    HitRunner(Victim,Points,bHead ? 1 : 0,0.,0,bHead ? PryorsWeaponStrike::HeadDamage : PryorsWeaponStrike::BodyDamage);
}
