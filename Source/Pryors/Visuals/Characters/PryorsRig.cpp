#include "Misc/CommandLine.h"
#include "PryorsRewind.h"
#include "PryorsHideLocker.h"
#include "PryorsDumpster.h"
#include "PryorsArc.h"
#include "PryorsShoulderCover.h"
#include "PryorsSCView.h"
#include "PryorsZingut.h"
#include "PryorsWeaponLevels.h"
#include "PryorsGetaway.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "Components/DynamicMeshComponent.h"
#include "PryorsHomeMode.h"
#include "PryorsWeaponAccess.h"
#include "PryorsBodyMesh.h"
#include "PryorsPullReload.h"
#include "PryorsDownClip.h"
#include "PryorsConnection.h"
#include "PryorsBlockShop.h"
#include "PryorsTradeRules.h"
#include "PryorsAccessories.h"
#include "PryorsCasings.h"
#include "PryorsMuzzle.h"
#include "PryorsBulletMarks.h"
#include "PryorsFieldGrid.h"
#include "PryorsCaldera.h"
#include "PryorsCity.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsWeaponBank.h"
#include "Sound/SoundBase.h"
#include "PryorsTrialFit.h"
#include "PryorsCylinderReload.h"
#include "PryorsPlateMotion.h"
#include "PryorsConsume.h"
#include "PryorsMedkit.h"
#include "PryorsLootGesture.h"
#include "PryorsWearPack.h"
#include "PryorsCarryStudy.h"
#include "PryorsRunnerAppearance.h"
#include "PryorsStreet.h"
#if !UE_BUILD_SHIPPING
void PryorsStreetRunTick(class APryorsCharacter& Runner);
#endif
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "PryorsContact.h"
#include "PryorsBulletSurface.h"
#include "PryorsSfx.h"
#include "PryorsPanelAudio.h"
#include "PryorsWeaponAudio.h"
#include "TimerManager.h"
#if !UE_BUILD_SHIPPING
namespace PryorsGestureTest { void Network(APryorsCharacter&,const FPryorsGesture10&,bool,bool,bool); void Tick(APryorsCharacter&,const FPryorsGesture10&,UStaticMeshComponent&,UStaticMesh*); }
namespace PryorsConsumeTest { void Tick(APryorsCharacter&); }
namespace PryorsPoseSkin { void Dump(APryorsCharacter&,USkeletalMeshComponent&,const FString&,const TCHAR*,int32,double); }
namespace PryorsPoseMotionTest { void Tick(APryorsCharacter&); void LowFire(APryorsCharacter&); }
namespace PryorsDownPoseTest { void Tick(APryorsCharacter&); }
namespace PryorsAimPoseTest
{
    void Tick(APryorsCharacter&);
}
#endif

void APryorsCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsCharacter,bAimPose,COND_SkipOwner);
    DOREPLIFETIME_CONDITION(APryorsCharacter,bLeftHold,COND_SkipOwner);
    DOREPLIFETIME(APryorsCharacter,bHolstered);
    DOREPLIFETIME(APryorsCharacter,BoxingStamp);
    DOREPLIFETIME(APryorsCharacter,WeaponStrikeStamp);
    DOREPLIFETIME(APryorsCharacter,bCompact);
    DOREPLIFETIME(APryorsCharacter,PrimaryDesign);
    DOREPLIFETIME(APryorsCharacter,SidearmDesign);
    DOREPLIFETIME(APryorsCharacter,PrimaryLevel);
    DOREPLIFETIME(APryorsCharacter,SecondaryLevel);
    DOREPLIFETIME(APryorsCharacter,AdminWeaponSlots);
    DOREPLIFETIME(APryorsCharacter,Pendant);
    DOREPLIFETIME(APryorsCharacter,AccessorySet);
    DOREPLIFETIME(APryorsCharacter,Utility);
    DOREPLIFETIME(APryorsCharacter,ThrowAt);
    DOREPLIFETIME(APryorsCharacter,ThrowReleaseAt);
    DOREPLIFETIME(APryorsCharacter,HeldUtility);
    DOREPLIFETIME_CONDITION(APryorsCharacter,PreparedUtility,COND_SkipOwner);
    DOREPLIFETIME(APryorsCharacter,BlindUntil);
    DOREPLIFETIME(APryorsCharacter,GasUntil);
    DOREPLIFETIME(APryorsCharacter,BurnUntil);
    DOREPLIFETIME_CONDITION(APryorsCharacter,Charge,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(APryorsCharacter,SpareCharge,COND_OwnerOnly);
    DOREPLIFETIME(APryorsCharacter,ReloadUntil);
    DOREPLIFETIME(APryorsCharacter,bReloadChain);
    DOREPLIFETIME_CONDITION(APryorsCharacter,bReloadEmpty,COND_OwnerOnly);
    DOREPLIFETIME(APryorsCharacter,EquipUntil);
    DOREPLIFETIME(APryorsCharacter,BotNumber);
    DOREPLIFETIME(APryorsCharacter,bBotEast);
    DOREPLIFETIME(APryorsCharacter,HP);
    DOREPLIFETIME(APryorsCharacter,TemporaryHP);
    DOREPLIFETIME_CONDITION(APryorsCharacter,TemporaryUntil,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(APryorsCharacter,AdrenalineReady,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(APryorsCharacter,RegeneratorStart,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(APryorsCharacter,PainkillerRecoveryStart,COND_OwnerOnly);
    DOREPLIFETIME(APryorsCharacter,Armor);
    DOREPLIFETIME(APryorsCharacter,PlateVest);
    DOREPLIFETIME(APryorsCharacter,KOs);
    DOREPLIFETIME_CONDITION(APryorsCharacter,ArenaBank,COND_OwnerOnly);
    DOREPLIFETIME(APryorsCharacter,ArenaDeaths);
    DOREPLIFETIME(APryorsCharacter,ReturnAt);
    DOREPLIFETIME(APryorsCharacter,bKnocked);
    DOREPLIFETIME(APryorsCharacter,DownHP);
    DOREPLIFETIME(APryorsCharacter,DownAt);
    DOREPLIFETIME(APryorsCharacter,bSurrendered);
    DOREPLIFETIME(APryorsCharacter,CustodyUntil);
    DOREPLIFETIME(APryorsCharacter,Rescuer);
    DOREPLIFETIME(APryorsCharacter,RescueStart);
    DOREPLIFETIME(APryorsCharacter,RescueEnd);
    DOREPLIFETIME(APryorsCharacter,Patient);
    DOREPLIFETIME(APryorsCharacter,ShieldUntil);
    DOREPLIFETIME(APryorsCharacter,UseStart);
    DOREPLIFETIME(APryorsCharacter,Dumpster);
    DOREPLIFETIME(APryorsCharacter,bInLocker);
    DOREPLIFETIME(APryorsCharacter,LockerStart);
    DOREPLIFETIME(APryorsCharacter,LockerAction);
    DOREPLIFETIME(APryorsCharacter,LockerOutside);
    DOREPLIFETIME(APryorsCharacter,LockerFacing);
    DOREPLIFETIME(APryorsCharacter,Consuming);
    DOREPLIFETIME(APryorsCharacter,ConsumeStart);
    DOREPLIFETIME(APryorsCharacter,ConsumeEnd);
    DOREPLIFETIME(APryorsCharacter,UnlockStart);
    DOREPLIFETIME(APryorsCharacter,UnlockEnd);
    DOREPLIFETIME(APryorsCharacter,UnlockAt);
    DOREPLIFETIME(APryorsCharacter,UnlockGlass);
    DOREPLIFETIME(APryorsCharacter,Ride);
    DOREPLIFETIME(APryorsCharacter,RideSeat);
}

double APryorsCharacter::Clock() const
{
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

void APryorsCharacter::BeginUnlock(const FVector& Handle,double Seconds,uint8 Glass)
{
    if (!HasAuthority() || Seconds<(Glass ? PryorsSmash::Shortest : PryorsUnlock::Shortest)) return;
    // The lock takes both hands.
    if (auto* User=Cast<APryorsPlayerController>(Controller)) User->DropUse(*this);
    if (Utility) ServerUtility_Implementation(0);
    UnlockAt=Handle;
    UnlockGlass=Glass;
    UnlockStart=Clock();
    UnlockEnd=UnlockStart+Seconds;
    ForceNetUpdate();
}
void APryorsCharacter::EndUnlock()
{
    if (!HasAuthority() || UnlockStart<=0.) return;
    UnlockStart=UnlockEnd=0;
    ForceNetUpdate();
}

void APryorsCharacter::RefreshPractice()
{
    bAimPose=false;
    bHolstered=false;
    ReloadUntil=EquipUntil=SwapReady=ServerReady=BoltReady=0;
    bReloadChain=bReloadEmpty=bReloadCommitted=false;
    ReloadCancelDesign=INDEX_NONE;
    ReloadCancelExpire=0.;
    DrawClock={};
    Charge=PryorsFps::Magazine(PrimaryDesign,PrimaryLevel);
    SpareCharge=PryorsFps::Magazine(SidearmDesign,SecondaryLevel);
}
void APryorsCharacter::Swap(){ ServerSwap(); }
void APryorsCharacter::Reload()
{
    if (Swimming()) return;
    // In a raid the same key forces doors and leaves with the car. An empty weapon always reloads.
    const auto* Home=GetWorld()->GetAuthGameMode<APryorsHomeMode>();
    if (!Home || Ammo()<=0 || !Home->Raid.HoldsReload()) ServerReload();
}
// Fit the remaining draw to the exit on both the server clock and the visible rig.
// Sample by phase so late replication never adds a second draw after the door.
static double LockerDrawDelta(const APryorsCharacter& Player,const FPryorsGesture10& Draw,int32 Target,double Dt)
{
    if (Player.LockerAction!=5 || Target==INDEX_NONE) return Dt;
    const double Seconds=Player.LockerStart+(Player.Dumpster ? APryorsDumpster::ExitTime : APryorsHideLocker::ExitTime)-Player.Clock();
    FPryorsGesture10 Full;
    Full.Model=Target;
    const double Left=Full.Duration()*FMath::Clamp(Seconds/APryorsHideLocker::DrawTime,0.,1.);
    return FMath::Max(0.,Draw.Remaining(Target)-Left);
}

// The hand reaches the belt at 36% on the reversed draw. Match both weapon lengths.
static double FastStowDelta(const FPryorsGesture10& Gesture,double Dt)
{
    return Dt*Gesture.Gesture()*.64/.28;
}

void APryorsCharacter::TickDrawClock(float Dt)
{
    if (!HasAuthority()) return;
    const double Now=Clock();
    // These poses own the hands and give the weapon back without the draw gesture.
    if (Utility || HasCase() || Patient || ReloadUntil || HandsTaken() ||
        Now-ThrowAt<UPryorsBodyMesh::FThrowPose::End-UPryorsBodyMesh::FThrowPose::Release)
    {
        DrawClock={};
        // A weapon chosen meanwhile starts from the one in the hand.
        if (Dt>0.f) return;
    }
    const auto* Identity=GetPlayerState<APryorsPlayerState>();
    const int32 Target=Swimming() || FPryorsBlockShop::EmptyHands(*this) ||
        (Identity && Identity->Profile==PryorsCity::Civil) ? INDEX_NONE : DesignIndex();
    DrawClock.Tick(Target,(Swimming() || Surrendered()) ? FastStowDelta(DrawClock,Dt) : LockerDrawDelta(*this,DrawClock,Target,Dt));
    // Covers the draws that start without a weapon key, such as the first weapon taken with empty hands.
    // LockerAction already gates the shot until the server releases the character.
    // A second replicated deadline can outlive that release on a lagging client.
    if (LockerAction==5) return;
    const double Left=DrawClock.Remaining(Target);
    if (Dt>0.f && Left>0. && EquipUntil<Now+Left-.05)
    {
        EquipUntil=Now+Left;
        ForceNetUpdate();
    }
}
void APryorsCharacter::ServerSwap_Implementation()
{
    if (Swimming()) return;
    if (Utility) { ServerUtility_Implementation(0); return; }
    if (const auto* Shop=FPryorsBlockShop::For(*this); Shop && !Shop->bLab) return;
    if (!OnFootNow() || HasCase() || SwapLocked()) return;
    if (const auto* PC=Cast<APryorsPlayerController>(GetController()); PC && PC->FieldReady() &&
        !PC->FieldOwnsDesign(bCompact ? PrimaryDesign : SidearmDesign)) return;
    const double Now=Clock();
    const bool bFromCommittedReload=ReloadUntil>0 && bReloadCommitted;
    TickDrawClock(0.f);
    CancelReload();
    if (auto* User=Cast<APryorsPlayerController>(Controller)) User->DropUse(*this);
    const int32 Before=DesignIndex();
    bCompact=!bCompact;
    SwapCadence(Before);
    bHolstered=false;
    const int32 After=DesignIndex();
    const bool bCancelReturn=!bFromCommittedReload && After==ReloadCancelDesign && Now<=ReloadCancelExpire;
    if (bFromCommittedReload)
    {
        ReloadCancelDesign=Before;
        ReloadCancelExpire=Now+1.;
        SwapReady=Now+PryorsFps::ReloadCancelSwapLock;
        EquipUntil=Now+DrawClock.Remaining(After);
    }
    else
    {
        ReloadCancelDesign=INDEX_NONE;
        ReloadCancelExpire=0.;
        SwapReady=Now+.47;
        const double Left=DrawClock.Remaining(After);
        EquipUntil=Now+(bCancelReturn ? FMath::Max(Left,PryorsFps::ReloadCancelMinDraw(After)) : Left);
    }
    ForceNetUpdate();
}
void APryorsCharacter::ServerDesign_Implementation(uint8 Choice,bool bToggle)
{
    if (Swimming()) return;
    const auto* OwnerPC=Cast<APryorsPlayerController>(GetController());
    // Trial equipment must already have been granted to the field inventory by K.
    if (WeaponDesigns::IsTrial(Choice) && (!OwnerPC || !OwnerPC->FieldReady())) return;
    if (OwnerPC && !OwnerPC->FieldOwnsDesign(Choice)) return;
    if (const auto* S=FPryorsBlockShop::For(*this); S && !S->bLab && !S->Slots.Contains(Choice) &&
        !(OwnerPC && OwnerPC->AdminMode() && OwnerPC->FieldReady())) return;
    // Inside a hiding place only select the carried weapon. The exit owns the draw.
    if (bInLocker)
    {
        if (LockerMoving() || Out() || Downed() || Ride || HasCase() || Utility || SwapLocked() ||
            Choice>=WeaponDesigns::Count || (Choice!=PrimaryDesign && Choice!=SidearmDesign)) return;
        const int32 PreviousDesign=DesignIndex();
        bCompact=Choice==SidearmDesign;
        if (PreviousDesign!=DesignIndex()) SwapCadence(PreviousDesign);
        bLockerStowed=true;
        ForceNetUpdate();
        return;
    }
    // Choosing a weapon puts the utility away, ready or recharging, and always draws the weapon.
    const bool bStow=Utility!=0;
    const bool bSeat=Ride && !Out() && !bKnocked;
    if (Choice>=WeaponDesigns::Count || (!PryorsWeaponAccess::CanPrepare(*this) && !(bSeat && Ride->IsMotorcycle())) || HasCase() || (ReloadUntil && Choice==DesignIndex()) || (!bStow && SwapLocked())) return;
    if (bStow) ServerUtility_Implementation(0);
    else TickDrawClock(0.f);
    {
        if (!bStow && Choice==DesignIndex())
        {
            // In a seat there is nothing to holster: the same key keeps the weapon and its reload.
            // Until the throwing arm returns, the current slot means draw, never holster.
            if (bSeat || (!bHolstered && (!bToggle || Clock()-ThrowAt<ThrowRecovery))) return;
            CancelReload();
            if (auto* User=Cast<APryorsPlayerController>(Controller)) User->DropUse(*this);
            bHolstered=!bHolstered;
            if (bHolstered) { bAimPose=false; EndAim(); }
            else
            {
                SwapReady=Clock()+.15;
                EquipUntil=Clock()+DrawClock.Remaining(Choice);
            }
            ForceNetUpdate();
            return;
        }
        const double Now=Clock();
        const bool bFromCommittedReload=!bStow && !bSeat && ReloadUntil>0 && bReloadCommitted;
        CancelReload();
        // The hands change weapon or use the supply, never both. In a seat neither has a gesture.
        if (auto* User=Cast<APryorsPlayerController>(Controller); User && !bSeat) User->DropUse(*this);
        const int32 Before=DesignIndex();
        bCompact=WeaponDesigns::IsPistol(Choice);
        (bCompact ? SidearmDesign : PrimaryDesign)=Choice;
        if (!bStow) SwapCadence(Before);
        int32& Loaded=bCompact ? SpareCharge : Charge;
        Loaded=FMath::Min(Loaded,Capacity());
        bHolstered=false;
        const bool bCancelReturn=!bStow && !bSeat && !bFromCommittedReload && Choice==ReloadCancelDesign && Now<=ReloadCancelExpire;
        if (bFromCommittedReload)
        {
            ReloadCancelDesign=Before;
            ReloadCancelExpire=Now+1.;
            SwapReady=Now+PryorsFps::ReloadCancelSwapLock;
            EquipUntil=Now+DrawClock.Remaining(Choice);
        }
        else
        {
            ReloadCancelDesign=INDEX_NONE;
            ReloadCancelExpire=0.;
            SwapReady=Now+.47;
            // A grenade put away leaves the weapon in the hand with the throw pose, in 0.25 s.
            const double Left=bStow ? UPryorsBodyMesh::FThrowPose::DrawSeconds : DrawClock.Remaining(Choice);
            EquipUntil=Now+(bCancelReturn ? FMath::Max(Left,PryorsFps::ReloadCancelMinDraw(Choice)) : Left);
        }
        ForceNetUpdate();
        return;
    }
}
void APryorsCharacter::ServerPendant_Implementation()
{
    if (!OnFootNow() || HasCase()) return;
    Pendant=(Pendant+1)%UE_ARRAY_COUNT(WeaponDesigns::Tags);
    ForceNetUpdate();
}
// The AWX's long interval stays with the AWX: the next weapon waits only for its draw, and coming back does not skip the bolt.
void APryorsCharacter::SwapCadence(int32 From)
{
    if (From==DesignIndex()) return;
    if (From==PryorsBolt::Design) ServerReady=0;
    else if (DesignIndex()==PryorsBolt::Design) ServerReady=FMath::Max(ServerReady,BoltReady);
}
// Another weapon, the holster or a grenade cuts the reload short. Rounds committed past ReloadCommitPhase stay loaded.
void APryorsCharacter::CancelReload()
{
    ReloadUntil=0;
    bReloadChain=false;
    bReloadEmpty=false;
    bReloadCommitted=false;
}
bool APryorsCharacter::CanBreakReload() const
{
    return ReloadUntil>0 && !IsBot() && Ammo()>0 && PryorsFps::LoadsByShell(DesignIndex());
}
void APryorsCharacter::ServerReload_Implementation()
{
    if (Swimming()) return;
    // In a seat the hands hold nothing, so a selected grenade does not get in the way.
    const bool bSeat=Ride && !Out() && !bKnocked;
    if ((Utility && !bSeat) || FPryorsBlockShop::EmptyHands(*this)) return;
    if ((!PryorsWeaponAccess::CanPrepare(*this) && !(bSeat && Ride->IsMotorcycle())) || HasCase() || ReloadUntil || Clock()<EquipUntil || Ammo()>=Capacity() || WeaponStrikeBlockingShot()) return;
    if (!Reserve()) return;
    // A supply in use keeps the hands: the automatic reload would otherwise cut it short.
    if (Consuming && !bSeat) return;
    bReloadEmpty=Ammo()==0;
    bReloadCommitted=false;
    bReloadChain=PryorsFps::LoadsByShell(DesignIndex()) && bReloadEmpty && ShellFollows();
    ReloadUntil=Clock()+PryorsFps::ReloadSeconds(DesignIndex(),WeaponLevel());
    ForceNetUpdate();
}
namespace
{
    constexpr float ReloadReachCm=2000.f;

    float ReloadVolume(const APryorsCharacter& Source)
    {
        const auto* PC=Source.GetWorld()->GetFirstPlayerController();
        const APawn* Listener=PC ? PC->GetPawnOrSpectator() : nullptr;
        if (!Listener || Listener==&Source) return 0.f;
        const double Distance=FVector::Dist(Listener->GetActorLocation(),Source.GetActorLocation());
        return .75f*FMath::Max(0.f,1.f-float(Distance/ReloadReachCm));
    }

    void TraceReload(const APryorsCharacter& Source,const TCHAR* Event,float Gain)
    {
#if !UE_BUILD_SHIPPING
        static const bool Probe=FParse::Param(FCommandLine::Get(),TEXT("PryorsReloadAudioProbe"));
        if (Probe && !Source.IsBot())
            UE_LOG(LogTemp,Display,TEXT("PRYORS_RELOAD_AUDIO event=%s local=%d design=%d gain=%.6f"),
                Event,int32(Source.IsLocallyControlled()),Source.DesignIndex(),Gain);
#endif
    }
}

void APryorsCharacter::TickReload()
{
    const double Now=Clock();
    if (HasAuthority() && ReloadUntil>0)
    {
        const int32 Design=DesignIndex();
        const bool bShells=PryorsFps::LoadsByShell(Design);
        const double Length=PryorsFps::ReloadSeconds(Design,WeaponLevel());
        const double CommitAt=ReloadUntil-Length*(1.-PryorsFps::ReloadCommitPhase(Design,bReloadEmpty));
        if (!HasCase() && !bShells && !bReloadCommitted && Now>=CommitAt)
        {
            int32& Loaded=bCompact ? SpareCharge : Charge;
            const int32 Rounds=PryorsFps::ReloadAmount(Loaded,Capacity(),Reserve());
            auto* Shooter=Cast<APryorsPlayerController>(GetController());
            Loaded+=Shooter && Shooter->FieldReady() ? Shooter->TakeFieldAmmo(Design,Rounds) : Rounds;
            bReloadCommitted=true;
            ForceNetUpdate();
        }
        if (HasCase() || Now>=ReloadUntil)
        {
            if (!HasCase() && !bReloadCommitted)
            {
                int32& Loaded=bCompact ? SpareCharge : Charge;
                const int32 Rounds=PryorsFps::ReloadAmount(Loaded,bShells ? FMath::Min(Loaded+1,Capacity()) : Capacity(),Reserve());
                auto* Shooter=Cast<APryorsPlayerController>(GetController());
                Loaded+=Shooter && Shooter->FieldReady() ? Shooter->TakeFieldAmmo(Design,Rounds) : Rounds;
                bReloadChain=bReloadChain && bShells && Rounds>0 && Reserve()>0;
            }
            else bReloadChain=false;
            ReloadUntil=bReloadChain ? FMath::Max(ReloadUntil,Now-.1)+PryorsFps::ReloadSeconds(Design,WeaponLevel()) : 0;
            bReloadChain=bReloadChain && ShellFollows();
            if (!ReloadUntil) { bReloadEmpty=false; bReloadCommitted=false; }
            ForceNetUpdate();
        }
    }
    // The next shell starts on the shared clock, without waiting for the server's update.
    if (!HasAuthority() && bReloadChain && ReloadUntil>0 && Now>=ReloadUntil && PryorsFps::LoadsByShell(DesignIndex()))
        ReloadUntil+=PryorsFps::ReloadSeconds(DesignIndex(),WeaponLevel());

    // Both standing and seated players use the replicated end time, including each new shell.
    if (GetNetMode()==NM_DedicatedServer || (IsLocallyControlled() && !IsBot())) return;
    if (ReloadUntil<=Now && !ReloadAudioStart.IsValid() && !ReloadAudio.IsValid()) return;
    const float Volume=ReloadVolume(*this);
    if (Volume<=0.f || (ReloadUntil<=Now && Now<ReloadAudioUntil))
    {
        if (ReloadAudioStart.IsValid() || ReloadAudio.IsValid()) StopReloadAudio();
        ReloadAudioUntil=0;
        return;
    }
    if (ReloadUntil>Now && ReloadUntil!=ReloadAudioUntil)
    {
        const float Seconds=PryorsFps::ReloadSeconds(DesignIndex(),WeaponLevel());
        // A remote magazine stays at phase zero until the replicated start.
        // Preserve negative phase for its audio timer. Shell hands instead
        // start on receipt (UpdateShells compensates the clock with Load.Lag).
        const float Phase=1.f-float(ReloadUntil-Now)/Seconds;
        PlayReloadAudio(DesignIndex(),PryorsFps::LoadsByShell(DesignIndex()) ? FMath::Max(Phase,0.f) : Phase,Seconds);
    }
    else if (auto* Voice=ReloadAudio.Get()) Voice->SetVolumeMultiplier(Volume*PryorsWeaponBank::Gain(DesignIndex(),PryorsWeaponBank::ECue::ReloadWorld));
}
void APryorsCharacter::SeatTick(float Dt)
{
    TickReload();
    // Whatever was in the hand on the way in goes away: the hands belong to the wheel.
    PryorsDrink::Update(*this,Dt);
    if (bSupplyShown) UpdateConsume(false);
    if (!IsLocallyControlled() || IsBot()) return;
    if (SeatModel!=INDEX_NONE && SeatModel!=DesignIndex()) FootAudio.Play(this,FPryorsFootAudio::Equip);
    SeatModel=DesignIndex();
    const double Now=Clock();
    if (ReloadUntil>Now)
    {
        const double Seconds=PryorsFps::ReloadSeconds(DesignIndex(),WeaponLevel());
        if (ReloadUntil!=ReloadCycleUntil)
            PlayReloadAudio(DesignIndex(),FMath::Clamp(1.f-float((ReloadUntil-Now)/Seconds),0.f,1.f),float(Seconds));
    }
    else if ((ReloadAudioStart.IsValid() || ReloadAudio.IsValid()) && Now<ReloadAudioUntil) StopReloadAudio();
    ReloadCycleUntil=ReloadUntil;
}
void APryorsCharacter::LoadRig()
{
    auto Sound=[](const TCHAR* Name)
    {
        return PryorsSfx::Load(Name);
    };
    for (const auto& Style:WeaponDesigns::Designs)
    {
        Models.Add(LoadObject<UStaticMesh>(nullptr,*Style.MeshPath()));
        ModelSounds.Add(Sound(Style.Id));
    }
    if (PryorsWeaponLevels::Open(GetWorld()))
        for (int32 Weapon=0;Weapon<WeaponDesigns::Count;++Weapon)
            for (int32 Level=0;PryorsWeaponLevels::Has(Weapon) && Level<PryorsWeaponLevels::Count;++Level)
                LevelModels.Add(LoadObject<UStaticMesh>(nullptr,*PryorsWeaponLevels::Path(Weapon,Level)));
    Click=Sound(TEXT("Latch"));
    for (const TCHAR* Name : {TEXT("Knock_Damage_A"),TEXT("Knock_Damage_B"),TEXT("Knock_Damage_C")})
        HurtCues.Add(Sound(Name));
    Ping=Sound(TEXT("Ping"));
    if (PryorsSfx::CanPlay(GetWorld()))
        if (auto* Bank=GetWorld()->GetSubsystem<UPryorsPanelAudio>()) Bank->Prepare();
    if (GetNetMode()!=NM_DedicatedServer)
    {
        PryorsWeaponBank::Load(WeaponTakes);
        for (const TCHAR* Key : PryorsWeaponAudio::PulpImpacts[0])
            PulpImpacts.Add(PryorsSfx::Load(Key));
    }
    auto* Body=LoadObject<USkeletalMesh>(nullptr,PryorsStreet::Driver,nullptr,LOAD_NoWarn);
    // A public checkout has no street characters: the Epic mannequin stands in for the driver.
    if (!Body) Body=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple"));
    GetMesh()->SetSkeletalMesh(Body);
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender() && PryorsStreet::Available())
        PryorsStreet::Hide(*GetMesh());
    OuterProp->AttachToComponent(GetMesh(),FAttachmentTransformRules::SnapToTargetNotIncludingScale,TEXT("HandGrip_R"));
    for (const FString Name : {FString("Rifle"),FString("Pistol")})
    {
        const FString Base=TEXT("/Game/Characters/Mannequins/Anims/")+Name+TEXT("/");
        for (const FString& Clip : {TEXT("MF_")+Name+TEXT("_Idle_ADS"),TEXT("Jog/MF_")+Name+TEXT("_Jog_Fwd"),
                                    TEXT("MM_")+Name+TEXT("_Reload"),TEXT("MM_")+Name+TEXT("_Equip")})
            Motions.Add(LoadObject<UAnimSequence>(nullptr,*(Base+Clip)));
    }
    Motions.Add(LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")));
    Motions.Add(LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd")));
}

double APryorsCharacter::ThrowPoseAge() const
{
    return HasAuthority() ? Clock()-ThrowAt : GetWorld()->GetTimeSeconds()-LocalReleaseTime;
}

void APryorsCharacter::UpdateRig(float Dt)
{
    const auto* Identity=GetPlayerState<APryorsPlayerState>();
    const bool Local=IsLocallyControlled() && !IsBot(), Carry=Swimming() || HasCase() || FPryorsBlockShop::EmptyHands(*this) ||
        (Identity && Identity->Profile==PryorsCity::Civil);
#if !UE_BUILD_SHIPPING
    static const bool bTestConsume=FParse::Param(FCommandLine::Get(),TEXT("PryorsConsumeTest"));
    if (bTestConsume) PryorsConsumeTest::Tick(*this);
    static const bool bTestLowFire=FParse::Param(FCommandLine::Get(),TEXT("PoseLowFire"));
    if (bTestLowFire && Local && GetNetMode()==NM_Standalone) PryorsPoseMotionTest::LowFire(*this);
    static const bool bTestAim=FParse::Param(FCommandLine::Get(),TEXT("PryorsAimPoseTest"));
    static const bool bFilmNetTest=FParse::Param(FCommandLine::Get(),TEXT("GetawayNetTest"));
    if (Local && ((bTestAim && GetNetMode()==NM_Standalone) || (bFilmNetTest && GetNetMode()!=NM_Standalone)))
        PryorsAimPoseTest::Tick(*this);
    static const bool bTestMotion=FParse::Param(FCommandLine::Get(),TEXT("PryorsPoseMotionTest"));
    static FString SwitchFolder;
    static const bool RecordSwitch=FParse::Value(FCommandLine::Get(),TEXT("SwitchSkin="),SwitchFolder);
    if (RecordSwitch && Local && GetNetMode()==NM_Standalone)
        PryorsPoseSkin::Dump(*this,*GetMesh(),SwitchFolder,PerspectiveOptions.PreferredSide()<0.f ? TEXT("switch_l") : TEXT("switch"),DesignIndex(),GetWorld()->GetTimeSeconds());
    if (bTestMotion && Local && GetNetMode()==NM_Standalone) PryorsPoseMotionTest::Tick(*this);
    static const bool bTestDown=FParse::Param(FCommandLine::Get(),TEXT("PryorsDownPoseTest"));
    if (bTestDown && Local && GetNetMode()==NM_Standalone) PryorsDownPoseTest::Tick(*this);
    if (Local && GetNetMode()==NM_Standalone) PryorsStreetRunTick(*this);
#endif
    const bool bStreet=PryorsStreet::Available();
    if (bStreet) UpdateStreet(Local);
    // Also on the server: it judges head shots against the pose.
    PryorsDrink::Update(*this,Dt);
    PryorsUnlock::Update(*this,Dt);
    PryorsHackGesture::Update(*this,Dt);
    PryorsSmash::Update(*this,Dt);
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender())
    {
        PryorsLootGesture::Update(*this,Dt);
        const bool bLooting=PryorsLootGesture::Phase(*this)>=0.;
        const uint8 Equipped=Identity ? Identity->MarketPack : 0;
        if (Identity && VisiblePack!=Equipped)
        {
            PryorsWearPack::Apply(this,Equipped);
            VisiblePack=Equipped;
            if (Local && Equipped && FootAudio.Started)
                FootAudio.Play(this,FPryorsFootAudio::Pack);
        }
        if (bLooting)
            if (auto* Duffel=FindComponentByClass<UPryorsDuffelPart>(); Duffel && Duffel->GetComponentTickInterval()>0)
                Duffel->SetComponentTickIntervalAndCooldown(0.f);
        if (Local) PryorsRunnerAppearance::Atelier(Eyes.Get());
    }
    const double Now=Clock();
    const float Speed=GetVelocity().Size2D();
    const bool Running=Speed>85;
    const double LocalTime=GetWorld()->GetTimeSeconds();
    if (!HasAuthority())
    {
        if (WindingUp())
        {
            if (LocalSweepStart<0.)
                LocalSweepStart=LocalTime-(ThrowPull>.75f ? ThrowWindup-ThrowForward : 0.);
        }
        else LocalSweepStart=-1.;
        if (SeenThrowAt!=ThrowAt)
        {
            SeenThrowAt=ThrowAt;
            const bool bSawPreparation=ThrowPull>0.f || ThrowSwing>0.f;
            LocalReleaseTime=ThrowAt>=0. && (bSawPreparation || FMath::Abs(Now-ThrowAt)<1.) ? LocalTime : -10.;
        }
    }
    const double Age=ThrowPoseAge();
    const bool Releasing=!Utility && !Carry && Age>=0. && Age<.36;
    // Keep the locomotion sample running. Only the arm layer follows the release clock.
    double Swing=!Utility && Age>=0. && Age<ThrowRecovery ? ThrowForward+Age : -1.;
    if (WindingUp())
    {
        const double Phase=HasAuthority() ? ThrowWindup-FMath::Clamp(ThrowReleaseAt-Now,0.,ThrowWindup) :
            FMath::Clamp(LocalTime-LocalSweepStart,0.,ThrowWindup);
        const double Sweep=FMath::SmoothStep(ThrowWindup-ThrowForward,ThrowWindup,Phase);
        ThrowPull=float(FMath::Max(double(ThrowPull),FMath::Min(1.,Phase/(ThrowWindup-ThrowForward)))*(1.-Sweep));
        ThrowSwing=float(Sweep);
        ThrowRate=0.f;
        if (Phase>ThrowWindup-ThrowForward) Swing=Phase-(ThrowWindup-ThrowForward);
    }
    else if (Releasing)
    {
        ThrowPull=0.f;
        ThrowSwing=float(1.-FMath::SmoothStep(.035,.36,Age));
    }
    else
    {
        // The arm starts at once, but takes 50 ms to turn round when a throw is cancelled halfway.
        const float Target=HoldingThrow() ? 1.f : PreparingThrow() ? .82f : 0.f;
        constexpr float Pace=float(1./(ThrowWindup-ThrowForward));
        const float Way=Target>ThrowPull ? Pace : Target<ThrowPull ? -Pace : 0.f;
        ThrowRate=ThrowPull<=0.f || ThrowPull>=1.f || Way==0.f ? Way : FMath::FInterpConstantTo(ThrowRate,Way,Dt,Pace/.05f);
        const float Next=ThrowPull+ThrowRate*Dt;
        ThrowPull=Way*ThrowRate>0.f && (Target-Next)*Way<=0.f ? Target : FMath::Clamp(Next,0.f,1.f);
        ThrowSwing=0.f;
    }
    // A supply in use stows the weapon and takes the free-hand pose of the compact clip.
    // Reviving a squad mate also stows the weapon and frees both hands.
    const bool bReviving=OnFootNow() && Patient!=nullptr;
    // So does a lock: the pick and the wrench take both.
    const bool bRescueStow=bReviving && Patient->RescueStart>0. && Now-Patient->RescueStart<PryorsDownClip::StowSeconds;
    const bool bConsuming=HandsTaken() || (bReviving && !bRescueStow);
    // A dry press leaves the carry alone. The last real shot keeps its normal hold time.
    const bool bSightRequested=Local ? (bAiming || (bFiring && Ammo()>0)) : bAimPose;
    auto& Throw=CastChecked<UPryorsBodyMesh>(GetMesh())->Throw;
    {
        const bool bBusy=!StandingOnFoot() || Downed() || HasCase() || bConsuming;
        // Shooting, aiming or reloading takes the weapon at once.
        const bool bWeapon=!Utility && (ReloadUntil>Now || Now-(Local ? LastShotAt : RemoteAt)<.3 || bSightRequested);
        if (!Throw.Active()) Throw.bGun=!bThrowCarry;
        if (Throw.Tick(Utility,Swing,ThrowPull,bBusy || (bWeapon && Swing<0.),Dt))
            CastChecked<UPryorsBodyMesh>(GetMesh())->BeginPoseBlend(.14);
        if (!Utility) bThrowCarry=Carry;
    }
    // The grenade is shown until the hand reaches the belt, also while it is being put away.
    const uint8 Held=Throw.Shown;
    const int32 Model=Utility || Releasing || bConsuming || bCompact ? 1 : 0;
    // The body clip under the draw gesture leaves before the gesture ends, so the arms land on the weapon hold.
    if (EquipSeen!=EquipUntil)
    {
        EquipSeen=EquipUntil;
        const double Left=EquipUntil-Now;
        EquipShown=Now+(Left>.58 ? .47 : Left>.26 ? .15 : Left);
    }
    // The compact reload clip exchanges a magazine. The R-38 stays in its normal carry and its cylinder gesture goes over it.
    const bool bCylinder=ReloadUntil>Now && FPryorsCylinder::Loads(DesignIndex());
    const bool bShowReload=ReloadUntil>Now && !bCylinder;
    const int32 Action=Releasing && !Running ? 0 : bShowReload ? 2 : EquipShown>Now ? 3 : Running ? 1 : 0;
    const int32 BasePose=Model*4;
    // The sniff's own windows fade out before and after the hand reaches the nose: underneath, the arms take the
    // empty-handed clips, not the compact hold, which would grip a hidden weapon with both hands.
    const bool bFreeHands=Carry || Unlock.bHands || HackGesture.bHands || (bConsuming && (SupplyInHand()==PryorsTrade::Cocaine || PryorsTrade::Wear(SupplyInHand())));
    const int32 Pose=bFreeHands ? (Speed>100 ? 9 : 8) : BasePose+Action;
    const int32 Design=DesignIndex();
    const auto& Style=WeaponDesigns::Designs[Design];
    const bool bGun=!Utility && !Releasing && !Held && !Carry && !bConsuming;
    // The sights are up while firing or aiming, for the owner and for everyone watching.
    // The free hand is busy with the vial or the glass: only a shot raises the weapon.
    // Drawn in beside a wall, it goes down as soon as the sights are let go: held on after the last shot, the support arm stayed
    // up beside the head. The pump and the bolt still finish their work.
    double& SightAsked=CastChecked<UPryorsBodyMesh>(GetMesh())->SightAskedAt;
    if (Local ? bAiming : bAimPose) SightAsked=Now;
    const double ShownShot=Local ? LastShotAt : RemoteAt;
    const bool bLetGo=DrawIn>4.f && SightAsked<Now && SightAsked>ShownShot && Now-ShownShot>PryorsFps::ShotAimLock+.1 &&
        Design!=PryorsPump::Design && Design!=PryorsBolt::Design;
    const bool bSightUp=!Sprinting() && !Drinking() && !Smashing() && ((!bLetGo && Now-ShownShot<PryorsFps::ShotHoldSeconds(Design,bIsCrouched)) ||
        // Fired in a row, the AWX came down and jumped back to the shoulder with every shot.
        (!bLetGo && Design==PryorsBolt::Design && Now-ShownShot<1.9 && FMath::Abs(FRotator::NormalizeAxis(GetBaseAimRotation().Yaw-GetActorRotation().Yaw))<20.) ||
        bSightRequested);
    // A raised weapon that does not fit ahead is drawn in to the chest instead of going through the obstacle.
    float Barrel=bCompact ? 30.f : 62.f;
    if (bGun && bSightUp && OuterProp && OuterProp->GetStaticMesh())
    {
        // From the hand to the muzzle of the real model, suppressor included.
        const FBox Box=OuterProp->GetStaticMesh()->GetBoundingBox();
        const FVector Tip=OuterProp->GetComponentTransform().TransformPosition(FVector(Box.Max.X,Box.GetCenter().Y,Box.GetCenter().Z));
        const FVector Fist=GetMesh()->GetSocketLocation(Shoulder.Side()<0.f && OuterProp->GetAttachSocketName()==NAME_None ? TEXT("hand_l") : TEXT("hand_r"));
        Barrel=FMath::Clamp(float(FVector::DotProduct(Tip-Fist,OuterProp->GetForwardVector())),Barrel*.6f,Barrel*1.7f);
    }
    const float SightReach=Barrel+(bCompact ? 48.f : 38.f);
    float Room=SightReach;
    if (bGun && Action<2 && bSightUp)
    {
        // Along the weapon as the body shows it. The ground is no wall: looking down, it would draw the weapon in.
        FRotator Facing=GetBaseAimRotation();
        Facing.Pitch=UPryorsBodyMesh::ShownPitch(Facing.Pitch);
        const FVector Chest=ShotOrigin()-FVector(0,0,12)+FRotationMatrix(Facing).GetUnitAxis(EAxis::Y)*12.*Shoulder.Side();
        FHitResult Near;
        if (GetWorld()->SweepSingleByChannel(Near,Chest,Chest+Facing.Vector()*SightReach,FQuat::Identity,ECC_Visibility,
            FCollisionShape::MakeSphere(4.),FCollisionQueryParams(SCENE_QUERY_STAT(WeaponDrawIn),false,this)) && Near.ImpactNormal.Z<.7) Room=Near.Distance;
    }
    DrawIn=FMath::FInterpConstantTo(DrawIn,SightReach-Room,Dt,SightReach-Room>DrawIn ? 600.f : 240.f);
    float WallTurn=0.f;
    if (bGun && ReloadUntil-Now>.05 && !PryorsFps::LoadsByShell(Design))
    {
        FRotator Facing=GetBaseAimRotation();
        Facing.Pitch=0.;
        const float Whole=WeaponDesigns::IsPistol(Design) ? 72.f : 98.f;
        const FVector Chest=ShotOrigin()-FVector(0,0,12);
        FHitResult Near;
        if (GetWorld()->SweepSingleByChannel(Near,Chest,Chest+Facing.Vector()*Whole,FQuat::Identity,ECC_Visibility,
            FCollisionShape::MakeSphere(6.),FCollisionQueryParams(SCENE_QUERY_STAT(ReloadRoom),false,this)) && Near.ImpactNormal.Z<.7)
            WallTurn=FMath::Min(62.f,FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Near.Distance/Whole,0.f,1.f))));
    }
    CastChecked<UPryorsBodyMesh>(GetMesh())->SetWallTurn(WallTurn,Dt,bGun && WeaponDesigns::IsPistol(Design));
    const float ActionSeconds=Action==2 ? float(PryorsFps::ReloadSeconds(Design,WeaponLevel())) : .47f;
    const double ActionEnd=Action==2 ? ReloadUntil : EquipShown;
    const float Phase=Action>=2 ? FMath::Clamp(1.f-float(ActionEnd-Now)/ActionSeconds,0.f,1.f) : 0.f;
    const int32 DisplayId=Releasing ? 100 : Held ? 100+Held : Design;
    const uint8 Kit=Held || Releasing ? 0 : ActiveKit();
    auto& Gesture=CastChecked<UPryorsBodyMesh>(GetMesh())->HandGesture;
    const bool bWorldGesture=StandingOnFoot() && !HasCase() &&
        !Utility && !Releasing && !Held && !bConsuming && Action!=2 && GetNetMode()!=NM_DedicatedServer;
    // A grenade that interrupts a draw or a holster starts from the pose on screen.
    if (Utility && Gesture.Active()) CastChecked<UPryorsBodyMesh>(GetMesh())->BeginPoseBlend(.14);
    if ((!bWorldGesture && Gesture.Initialized) || LastPose==INDEX_NONE)
    {
        Gesture={};
        // A supply in use leaves the hand empty: afterwards the weapon is drawn again with the same gesture
        // as a weapon switch, instead of reappearing already held.
        if (bConsuming) Gesture.Initialized=true;
        else OuterProp->SetVisibility(!Carry,true);
    }
#if !UE_BUILD_SHIPPING
    // Utility and release models leave the hand empty. Re-enter through
    // the normal draw clock, with the new model attached at hand-over.
    if (bWorldGesture && LastModel>=100 && PryorsCarryLayers::WeightFor(this)>.001)
    {
        Gesture={};
        Gesture.Initialized=true;
    }
#endif
    const bool bJustShot=Now-(Local ? LastShotAt : RemoteAt)<.3;
    // A shot that interrupts a supply needs the weapon in the hand at once, without the draw.
    if (bWorldGesture && bJustShot && !Gesture.Visible() && (bSupplyShown || Unlock.Start>=0. || PryorsHackGesture::Busy(*this) || PryorsConsume::ShotCancels(Consuming)))
        Gesture.Initialized=false;
    // A reload pauses this gesture. Cut short by another weapon, it resumes from the one still in the hand,
    // which goes back to the holster instead of vanishing.
    if (bWorldGesture && !Gesture.Initialized && LastPose>=0 && LastPose<8 && LastPose%4==2 && Models.IsValidIndex(LastModel))
        Gesture.Tick(LastModel,0.);
    const auto Beat=PryorsConsume::GestureBeat(Consuming,ConsumeStart,ConsumeEnd,Now);
    const bool bPutAway=Consuming && !bJustShot && Now<ConsumeEnd && Beat!=PryorsConsume::EBeat::Draw &&
        (Beat==PryorsConsume::EBeat::Stow || Now-(Local ? LastShotAt : RemoteAt)<=PryorsConsume::ShotPause(Consuming));
    // The holster gesture takes .406 s at the pace of a weapon switch: the hand leaves the holster just as the gesture takes it.
    if (bWorldGesture) Gesture.Tick(Carry || bRescueStow || bPutAway || Unlock.bStow || HackGesture.bStow ? INDEX_NONE : Design,
        (Swimming() || Surrendered()) ? FastStowDelta(Gesture,Dt) :
        LockerAction==4 ? (Dumpster ? Dt*.406/.28 : Dt*Gesture.Duration()/.10) :
        LockerAction==5 && !Carry ? LockerDrawDelta(*this,Gesture,Design,Dt) :
        bRescueStow ? Dt*.406/PryorsDownClip::StowSeconds :
        bPutAway ? Dt*.406/PryorsConsume::StowTime(Consuming) : Unlock.bStow ? Dt*.406/PryorsUnlock::Stow : HackGesture.bStow ? Dt*.406/PryorsHackGesture::Stow : Dt);
    // The recorded hands start and end over a moving arm, also with the weapons that share their clip.
    if (bSupplyShown!=bConsuming && !bReviving && Consuming &&
        (PryorsConsume::For(Consuming)==PryorsConsume::EGesture::Plate || PryorsConsume::HasBeats(Consuming)))
        CastChecked<UPryorsBodyMesh>(GetMesh())->BeginPoseBlend(.14);
    // Keep the outgoing world mesh and its attachments until the hand is empty.
    const int32 WorldDesign=Gesture.Model==INDEX_NONE ? Design : Gesture.Model;
    const uint8 WorldKit=WorldDesign==Design ? Kit : PryorsAccessories::Kit(AccessorySet,WorldDesign);
    const FTransform GrenadeGrip=Throw.Grip();
    // The weapon still leaving the hand keeps the level of its own slot.
    const uint8 WorldLevel=WorldDesign==Design ? WeaponLevel() : bCompact ? PrimaryLevel : SecondaryLevel;
    const int32 LevelShown=PryorsWeaponLevels::Index(WorldDesign,PryorsWeaponLevels::Shown(GetWorld(),WorldDesign,WorldLevel,
        PryorsWeaponLevels::KeepsModel(WorldDesign,Local ? PryorsZingut::Selected() : Identity && Identity->bZingut,
            Local ? PryorsGetaway::Selected() : Identity && Identity->bGetaway),AdminWeapon(WorldDesign)));
    if (DisplayId!=LastModel || Pendant!=LastPendant || LastKit!=Kit || Gesture.Shown!=WorldDesign || LastLevelShown!=LevelShown)
    {
        Gesture.Shown=WorldDesign;
        LastLevelShown=LevelShown;
        if (LevelShown>=0 && !LevelModels.IsValidIndex(LevelShown)) LevelModels.SetNum(LevelShown+1);
        if (LevelShown>=0 && !LevelModels[LevelShown])
            LevelModels[LevelShown]=LoadObject<UStaticMesh>(nullptr,*PryorsWeaponLevels::Path(WorldDesign,WorldLevel));
        OuterProp->SetStaticMesh(LevelModels.IsValidIndex(LevelShown) && LevelModels[LevelShown] ? LevelModels[LevelShown] : Models[WorldDesign]);
        PryorsSCView::Dress(*OuterProp,Held || Releasing ? INDEX_NONE : WorldDesign,Local);
        WeaponDesigns::AttachModel(OuterProp,WorldDesign,true);
        WeaponDesigns::SetTag(RemoteTag,WorldDesign,Pendant);
        if (Held || Releasing)
        {
            RemoteTag->SetStaticMesh(nullptr);
            OuterProp->SetStaticMesh(Releasing ? nullptr : Caldera::Model(Held-1));
            OuterProp->SetRelativeTransform(GrenadeGrip);
        }
        if (GetNetMode()!=NM_DedicatedServer)
            PryorsAccessories::Apply(OuterProp,WorldDesign,WorldKit);
        LastKit=Kit;
        LastModel=DisplayId;
        LastPendant=Pendant;
    }
    if ((ReloadAudioStart.IsValid() || ReloadAudio.IsValid()) &&
        (!OnFootNow() || !bGun || (Action!=2 && !bCylinder && Now<ReloadAudioUntil))) StopReloadAudio();
    if (Local || Design==PryorsPump::Design)
        if (const int32 Cue=CastChecked<UPryorsBodyMesh>(GetMesh())->TakePumpCue()) PlayPumpAudio(Cue>0 && bGun ? Design : INDEX_NONE);
    if (Pose!=LastPose)
    {
        const int32 PreviousPose=LastPose;
        AnimStart=Now;
        LastPose=Pose;
        // A new weapon clip (reload, equip, the other weapon model) starts in one frame. Ease the upper body
        // into it; the empty-handed carry clips are eased by the motion player.
        // The grenade's own layer already joins both holds.
        // The gait and the 215 ms aim envelope already blend a start or stop.
        // Replaying the previous upper body here leaves the barrel upright while
        // the support hand reaches for the firing grip after a long frame.
        const bool bStrideOnly=bGun && OnFootNow() && !Gesture.Active() && Action<2 &&
            PreviousPose==BasePose+1-Action;
        // The gesture drives the arm through the whole draw and holster, and the clip underneath does not show. Blending
        // from the last pose held the arm still in the middle of the movement and then drew it a second time.
        const bool bGestureOnly=bWorldGesture && Gesture.Initialized && (Gesture.Moving || Gesture.Rise<1.) &&
            !bSupplyShown && Unlock.Start<0. && !PryorsHackGesture::Busy(*this) &&
            (PreviousPose<4 ? PreviousPose!=2 : PreviousPose>=8) && (Action==3 || PreviousPose==3 || (Carry && Gesture.bAway));
        if (!bStrideOnly && !bGestureOnly && PreviousPose>=0 && (PreviousPose<8 || Pose<8) && !Throw.Active())
        {
            auto* Joined=CastChecked<UPryorsBodyMesh>(GetMesh());
            // Behind the sights there is no lower hold to pass through.
            const bool bEnds=PreviousPose==BasePose+2 && Action<2;
            if (bGun && !bRagdoll && !HasCase() && !PryorsFps::LoadsByShell(Design) && !bSightUp && bEnds)
                Joined->JoinHolds(WeaponDesigns::IsPistol(Design) ? .4 : .32);
            else Joined->BeginPoseBlend(PreviousPose%4==2 && PreviousPose<8 ? .22 : .16);
        }
        OuterProp->SetVisibility(!Carry,true);
        if (Local && bGun && Action==2)
            PlayReloadAudio(Design,Phase,ActionSeconds);
        else if (Local && !Carry && Action==3)
            FootAudio.Play(this,FPryorsFootAudio::Equip);
        for (USkeletalMeshComponent* Part : {GetMesh()})
        {
            // Share the compact jog. Keep the logical pose per model so the transition back to its own idle still blends.
            const bool bWorldJog=bGun && Action==1 && Motions[5].Get();
            const int32 ClipIndex=bWorldJog ? 5 : Pose;
            const bool bStride=Gesture.Active() && Action==3;
            auto* Clip=Motions[bStride ? 8+int32(Running) : ClipIndex].Get();
            if (!Clip) continue;
            if (Action<2 && !Carry && PreviousPose==BasePose+1-Action)
                CastChecked<UPryorsBodyMesh>(Part)->BeginStrideBlend();
            // Preserve the foot cycle when switching between the two jogging clips.
            float CycleTime=-1.f;
            if (Gesture.Active() && (Clip==Motions[5].Get() || Clip==Motions[9].Get()))
            {
                if (auto* Node=Part->GetSingleNodeInstance())
                {
                    auto* Prior=Node->GetCurrentAsset();
                    if (Prior==Clip) continue;
                    if (Prior && (Prior==Motions[5].Get() || Prior==Motions[9].Get()))
                        CycleTime=FMath::Fmod(Part->GetPosition(),.6f);
                }
            }
            Part->PlayAnimation(Clip,Action<2 || Carry || bStride);
            if (CycleTime>=0.f) Part->SetPosition(CycleTime,false);
            if (Action>=2 && !Carry && !bStride) Part->SetPosition(Phase*Clip->GetPlayLength(),false);
            const float Rate=Action>=2 ? Clip->GetPlayLength()/ActionSeconds : 1.f;
            Part->SetPlayRate(Carry || bStride ? 1.f : Rate);
        }
    }
    else if (Action==2 && bGun && ReloadUntil!=ReloadCycleUntil && PryorsFps::LoadsByShell(Design))
    {
        // The next shell: UPryorsBodyMesh drives the hands through the new cycle.
        if (Local) PlayReloadAudio(Design,Phase,ActionSeconds);
    }
    // A pistol stays low while the hand works its slide, and the clip waits with it.
    if (const auto* Pulled=Action==2 && bGun && !Carry ? PryorsPull::Of(Design) : nullptr; Pulled && Pulled->Wait>0.)
        if (const auto* Clip=Motions[Pose].Get())
        {
            GetMesh()->SetPlayRate(0.f);
            GetMesh()->SetPosition(float(PryorsPull::Body(*Pulled,Phase))*Clip->GetPlayLength(),false);
        }
    const float CylinderPhase=bCylinder ? FMath::Clamp(1.f-float((ReloadUntil-Now)/PryorsFps::ReloadSeconds(Design,WeaponLevel())),0.f,1.f) : -1.f;
    // The server may correct the end of this reload by a few frames. The sound only starts once.
    if (Local && bGun && bCylinder && FMath::Abs(ReloadUntil-ReloadCycleUntil)>.3)
        PlayReloadAudio(Design,CylinderPhase,float(PryorsFps::ReloadSeconds(Design,WeaponLevel())));
    ReloadCycleUntil=ReloadUntil;
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender())
    {
        const float State=!bGun ? -1.f : Action==2 ? Phase : WorldDesign==Design ? CylinderPhase : -1.f;
        // Only the owner knows the magazine count, so the others always see the partial reload.
        const bool bFilm=WorldDesign==PryorsGetaway::Design &&
            (Local ? PryorsGetaway::Selected() : Identity && Identity->bGetaway);
        const bool bFruit=WorldDesign==PryorsZingut::Design &&
            (Local ? PryorsZingut::Selected() : Identity && Identity->bZingut);
        if ((bFilm || bFruit) && !Held && !Releasing)
        {
            const auto* Viewer=GetWorld()->GetFirstPlayerController();
            const bool Near=Local || (Viewer && Viewer->PlayerCameraManager &&
                FVector::DistSquared(Viewer->PlayerCameraManager->GetCameraLocation(),GetActorLocation())<FMath::Square(900.));
            const int32 Load=Local && Design==WorldDesign ? Ammo() : INDEX_NONE;
            const double Fired=Local ? LastShotAt : RemoteAt;
            if (bFilm) WorldReload.UpdateGetaway(*OuterProp,State,Dt,Load,Fired,Near);
            else WorldReload.UpdateZingut(*OuterProp,State,Dt,Load,Fired,Near);
        }
        else WorldReload.Update(*OuterProp,WorldDesign,State,Local && (bReloadEmpty || Ammo()==0));
    }
    if (Running && Action==1 && !HasCase()) GetMesh()->SetPlayRate(FMath::Clamp(float(Speed/257.),.55f,1.85f));
    // Headless listen servers also need the downed pose for shot history.
    bool bEvaluateBody=FApp::CanEverRender() || (HasAuthority() && Downed());
#if !UE_BUILD_SHIPPING
    static const bool bMotionCheck=FParse::Param(FCommandLine::Get(),TEXT("PryorsMotionCheck"));
    // The standalone pose test samples the local skeleton even under NullRHI.
    static const bool bCustodyPose=FParse::Param(FCommandLine::Get(),TEXT("PryorsCustodyPose"));
    bEvaluateBody|=bMotionCheck || bCustodyPose || (bTestAim && Local && GetNetMode()==NM_Standalone);
#endif
    // The dedicated server judges head shots against this pose (PryorsShot::HeadVolume), so it holds the
    // weapon the way every client draws it. Left out, it tested an idle with the weapon down: the head sat
    // ~15 cm from where the shooter saw it and shots at its edge missed.
    if (bEvaluateBody || GetNetMode()==NM_DedicatedServer)
    {
        auto* FreeBody=CastChecked<UPryorsBodyMesh>(GetMesh());
        FreeBody->bMotionFree=Carry && !HasCase() && !bConsuming && !Gesture.Active() && !Throw.Active();
        FreeBody->BoxingWeight=FreeBody->bMotionFree ? FMath::FInterpConstantTo(FreeBody->BoxingWeight,BoxingGuard(),Dt,1.f/.12f) : 0.f;
        // Empty hands and a lowered weapon share the gait's torso. Keeping it through the draw and the holster
        // stops the chest from swapping clips at the start of a draw and snapping back when the holster ends.
        // A grenade leaves the other arm free, so it takes the same gait instead of a two-handed clip.
        const bool bThrowing=(Utility || Releasing || Held) && !bConsuming;
        CastChecked<UPryorsBodyMesh>(GetMesh())->SetCarry((bGun || Carry || bThrowing) && !HasCase() && Action!=2 && !bRagdoll,
            // The GR-12's drum swings on a path tied to the weapon that would cross a leaning head.
            Utility || Releasing || (Action==2 && Design==PryorsDrum::Design),Dt);
        UpdateLowPose(Dt);
        // The held model follows the view pitch, so the shoulder view and other players
        // see the barrel on the line of fire instead of the idle clip's level hold.
        const bool bReady=bGun && Action<2 && !bRagdoll;
        auto* Body=CastChecked<UPryorsBodyMesh>(GetMesh());
        // Over the left shoulder the body holds the weapon left-handed. Consumables and the case keep their right-hand poses.
        const bool bHandHold=!HandsTaken() && !HasCase();
        // A combat strike or loot/drink gesture keeps the weapon in the hand it started with.
        const float LeftHold=(PryorsSmash::Active(*this) && Smash.bCombat && !Body->bMotionFree) ? (Smash.bMirror ? 1.f : 0.f) :
            PryorsDrink::Active(*this) && !Body->bMotionFree ? (Drink.bMirror ? 1.f : 0.f) :
            PryorsLootGesture::Phase(*this)>=0. && !Body->bMotionFree ? (Loot.bMirror ? 1.f : 0.f) : bHandHold ? (Local ? .5f*(1.f-Shoulder.Side()) : bLeftHold ? 1.f : 0.f) : 0.f;
        Body->SetHandMirror(LeftHold,Dt,false);
        // While mirrored the body places the model itself (see UPryorsBodyMesh::HeldModel).
        bool bPlaced=LeftHold>0.f || Body->HandMirror()>0.f;
        // The AWX stays put through the fitted grip and bolt operation.
        bPlaced|=bGun && WorldDesign==PryorsBolt::Design;
        // The R-880 stays put while its hand moves to the stock.
        FTransform Stock;
        bPlaced|=bGun && WeaponDesigns::StockGrip(WorldDesign,Stock);
        // The K trials close their own hand on the grip in every hold, so the model stays put under it.
        bPlaced|=bGun && WeaponDesigns::IsTrial(WorldDesign);
        // Behind the sights the firing hand turns on the grip while the model stays put.
        bPlaced|=bGun && ((bReady && bSightUp) || Body->FiringShare>0.f);
        // Over the strides the hands close on the grip while the model stays put. At a glass they change hold on it.
        Body->bCarryPlaced=!bPlaced && bGun && (Body->bCarryHands || (Smash.Weapon!=INDEX_NONE && PryorsSmash::Active(*this)));
        bPlaced|=Body->bCarryPlaced;
#if !UE_BUILD_SHIPPING
        // The study calibrates both grips on the final pose, including the
        // right shoulder which normally bypasses PlaceHeldModel via its socket.
        bPlaced|=(bGun || bThrowing) && PryorsCarryLayers::WeightFor(this)>.001;
#endif
        Body->HeldGrip=Held || Releasing ? GrenadeGrip : WeaponDesigns::BodyGrip(WorldDesign);
        Body->bPalmsReady=bReady;
        Body->AimChest=Model ? 12.f : 30.f;
        if (bPlaced!=(OuterProp->GetAttachSocketName()==NAME_None))
        {
            Body->HeldModel=OuterProp;
            if (bPlaced) OuterProp->AttachToComponent(GetMesh(),FAttachmentTransformRules::KeepRelativeTransform,NAME_None);
            else
            {
                OuterProp->AttachToComponent(GetMesh(),FAttachmentTransformRules::SnapToTargetNotIncludingScale,TEXT("HandGrip_R"));
                if (Held || Releasing) OuterProp->SetRelativeTransform(GrenadeGrip);
                else WeaponDesigns::AttachModel(OuterProp,WorldDesign,true);
            }
        }
        Body->SetAim(FRotator::NormalizeAxis(GetBaseAimRotation().Pitch),bReady ? 1.f : 0.f,
            WeaponDesigns::BodyGrip(WorldDesign).GetRotation(),Dt,Local);
        // The camera stands beside the shoulder. Far away that is nothing, but on the ground a step ahead the round lands well to
        // the side of a barrel that only follows the view. Through the sights the two lines are already the same.
        const FRotator Look=GetBaseAimRotation();
        const float Near=bReady && bSightUp && OnFootNow() ? FMath::SmoothStep(20.f,45.f,-float(FRotator::NormalizeAxis(Look.Pitch)))*(1.f-IronAlpha) : 0.f;
        Body->AimSpotShare=Near;
        if (Near>0.f)
        {
            const FVector Eye=ShotOrigin(), Lens=ShoulderCamera(Eye,Look,Aim,Shoulder.Side()), Way=Look.Vector();
            Body->AimSpot=GetMesh()->GetComponentTransform().InverseTransformPosition(PryorsPerspective::Focus(*GetWorld(),this,
                Lens+Way*FMath::Max(0.,FVector::DotProduct(Eye-Lens,Way)),Look));
        }
        Body->SightReach=SightReach;
        Body->SightBarrel=Barrel;
        Body->SightRoom=SightReach-DrawIn;
        // Shooting on the move: the torso holds the sight pose over the stepping legs.
        // The simulated proxy must also raise and lower the pose without a shot.
        const double ShotAt=Local ? LastShotAt : RemoteAt;
        const bool bShooting=bReady && bSightUp;
        // Short visible kick for the shoulder view and other players, scaled by the model's recoil.
        const float Recoil=bReady ? Style.Motion*FMath::Square(FMath::Clamp(1.f-float(Now-ShotAt)/.13f,0.f,1.f)) : 0.f;
        Body->SetShootPose(Motions[Model*4].Get(),bShooting ? 1.f : 0.f,Recoil,Dt,bJustShot);
        // Carry: the up carry lets go for reloads and the ragdoll. Draws and holsters follow the
        // world gesture's clock in the body (UPryorsBodyMesh, UpGesture).
        // After a throw it starts early, to be up when the arm gets there.
        Body->SetUpCarry((bGun || (Held && !Utility && !Carry) || (Releasing && Age>.32)) && !bRagdoll && !HasCase() && Action!=2,Dt);
    }
    // The weapon comes back once the runner is up again, not while still on one knee.
    const bool bStow=Downed() || Tumbling() || (bReviving && !bRescueStow) ||
        (!bJustShot && CastChecked<UPryorsBodyMesh>(GetMesh())->IsRising(Now+PryorsDownClip::DrawLead));
    UpdateConsume(Carry);
    // Keep the weapon on the sling during Arco. Restore the canonical socket on
    // every exit, including a shot, damage, an item switch or a live A/B change.
    if (GetNetMode()!=NM_DedicatedServer && OuterProp)
    {
        static const FName SlingTag(TEXT("PlateArcSling"));
        const bool Sling=bConsuming && !bReviving && !Carry && !Utility && !Releasing && !bStow &&
            SupplyInHand()==PryorsTrade::Plate && PryorsConsume::PlateB() &&
            OuterProp->GetAttachSocketName()==TEXT("HandGrip_R") && OuterProp->GetStaticMesh();
        if (Sling)
        {
            const double PlateAge=Now-ConsumeStart;
            const double Stowed=FMath::SmoothStep(0.,.24,PlateAge)*(1.-FMath::SmoothStep(1.73,2.,PlateAge));
            const FTransform Socket=GetMesh()->GetSocketTransform(TEXT("HandGrip_R"));
            const FTransform Grip=WeaponDesigns::BodyGrip(WorldDesign);
            const FVector Side=GetActorRightVector();
            const FVector Anchor=GetMesh()->GetSocketLocation(TEXT("spine_03"))+Side*27.-GetActorForwardVector()*22.;
            const FQuat SlingTurn=GetActorQuat()*FRotator(-68.,0.,90.).Quaternion();
            OuterProp->SetRelativeLocationAndRotation(
                FMath::Lerp(Grip.GetLocation(),Socket.InverseTransformPosition(Anchor),Stowed),
                FQuat::Slerp(Grip.GetRotation(),Socket.GetRotation().Inverse()*SlingTurn,Stowed));
            OuterProp->ComponentTags.AddUnique(SlingTag);
            // The final return is already in this clip. The next carry tick adopts
            // the equipped model directly instead of starting another draw.
            Gesture.Initialized=false;
            if (!OuterProp->GetVisibleFlag()) OuterProp->SetVisibility(true,true);
        }
        else if (OuterProp->ComponentTags.Remove(SlingTag) && !Utility && !Releasing &&
            OuterProp->GetAttachSocketName()==TEXT("HandGrip_R"))
            WeaponDesigns::AttachModel(OuterProp,WorldDesign,true);
    }
    if (GetNetMode()!=NM_DedicatedServer)
    {
        auto* Stowing=CastChecked<UPryorsBodyMesh>(GetMesh());
        if (bStow)
        {
            if (OuterProp->GetVisibleFlag()) OuterProp->SetVisibility(false,true);
            if (BodySupply && !ShowConsumeGesture() && BodySupply->IsVisible()) BodySupply->SetVisibility(false);
        }
        // The draw has already run under the recovery. Restore the selected
        // model on this tick without invalidating the next pose or its gesture.
        else if (Stowing->bStowed && !bConsuming && !Carry && !Releasing)
        {
            if (bWorldGesture && !Gesture.Visible() && !Gesture.Active())
            {
                Gesture.Initialized=false;
                Gesture.Tick(Design,0.);
            }
            if (bGun || Held || Throw.bGun) OuterProp->SetVisibility(true,true);
        }
        Stowing->bStowed=bStow;
    }
    // Until the hand is at the belt the weapon stays in it, if there was one. A grenade put away goes back there.
    if (!bStow && !bConsuming && (Held || Utility))
        if (const bool bShow=Held || Throw.bGun; OuterProp->GetVisibleFlag()!=bShow) OuterProp->SetVisibility(bShow,true);
    // Seen from halfway, the weapon never went through the holster.
    if ((Unlock.bHands || HackGesture.bHands) && OuterProp->GetVisibleFlag()) OuterProp->SetVisibility(false,true);
    // Knocked, reviving or rising: the draw gesture must not bring the weapon back early.
    if (bWorldGesture && !bStow && OuterProp->GetVisibleFlag()!=Gesture.Visible())
        OuterProp->SetVisibility(Gesture.Visible(),true);
    // Both hands are free only after the actual model has reached the belt.
    // On release the first part of the draw takes the hands back to the holster.
    auto& HandsUp=CastChecked<UPryorsBodyMesh>(GetMesh())->SurrenderLift;
    if (Surrendered() || HandsUp>0.f)
    {
        if (!StandingOnFoot() || OuterProp->GetVisibleFlag() || Throw.Active() || bConsuming || HasCase()) HandsUp=0.f;
        else HandsUp=FMath::Clamp(HandsUp+(Surrendered() ? Dt/.56f : -Dt/(Carry ? .45f : .16f)),0.f,1.f);
    }
#if !UE_BUILD_SHIPPING
    static FString CustodySkin;
    static const bool bRecordCustody=FParse::Value(FCommandLine::Get(),TEXT("CustodySkin="),CustodySkin);
    if (bRecordCustody && Local && (Surrendered() || CastChecked<UPryorsBodyMesh>(GetMesh())->bTraceSurrender))
        PryorsPoseSkin::Dump(*this,*GetMesh(),CustodySkin,TEXT("surrender"),Design,LocalTime);
    static const bool bTraceRecovery=FParse::Param(FCommandLine::Get(),TEXT("DownTraceRecovery"));
    if (bTraceRecovery && Local)
        UE_LOG(LogTemp,Display,TEXT("DOWN_HANDS t=%.3f down=%d stowed=%d shown=%d gun=%d held=%d supply=%d syringe=%d"),
            Now,int32(Downed()),int32(bStow),int32(OuterProp->IsVisible() && OuterProp->GetStaticMesh()),
            int32(bGun),int32(Held),int32(BodySupply && BodySupply->IsVisible()),int32(Consuming==PryorsTrade::Syringe));
    static const bool bNetTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsGestureNet"));
    if (bNetTest) PryorsGestureTest::Network(*this,Gesture,OuterProp->IsVisible(),Local ? bAiming : bAimPose,Action==3);
#endif
    if (!Local) return;
#if !UE_BUILD_SHIPPING
    static const bool bGestureTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsGestureTest"));
    if (bGestureTest && GetNetMode()==NM_Standalone)
        PryorsGestureTest::Tick(*this,Gesture,*OuterProp,LevelModels.IsValidIndex(LevelShown) && LevelModels[LevelShown] ? LevelModels[LevelShown] : Models[WorldDesign]);
#endif
    // The third-person leg cycle remains active while walking with the sight raised.
    const bool Zoom=(PreparingThrow() || (bAiming && (Action==0 || Action==1))) && !Carry && !bConsuming && !Drinking() && !Smashing();
    Aim=FMath::Lerp(Aim,Zoom ? 1.f : 0.f,1.f-FMath::Exp(float(-19.f*PryorsFps::AimMultiplier(DesignIndex(),WeaponLevel())*Dt)));
    if (Aim>.999f) Aim=1;
    if (Aim<.001f) Aim=0;
    CrouchBlend=FMath::Lerp(CrouchBlend,bIsCrouched ? 1.f : 0.f,1.f-FMath::Exp(-15*Dt));
    const bool Grounded=GetCharacterMovement()->IsMovingOnGround();
    const float Stride=Grounded ? FMath::Min(1.f,float(Speed/PryorsFps::Pace(1))) : 0.f;
    FootWeight=FMath::Lerp(FootWeight,Stride,1.f-FMath::Exp(-12*Dt));
    if(Grounded) Gait=FMath::Fmod(Gait+Dt*2*PI*PryorsLocomotion::Cadence(Speed),2*PI);
    const float Weight=FootWeight*(1-Aim)*(1-.47f*CrouchBlend);
    const float Lift=Weight*(FMath::Cos(2*Gait)-.18f*FMath::Sin(4*Gait));
    // Critically damped return, integrated analytically so the kick survives low frame rates.
    const float Frequency=4.08f/Style.Recovery;
    const float Impulse=KickSpeed+Frequency*Kick;
    const float Damping=FMath::Exp(-Frequency*Dt);
    Kick=(Kick+Impulse*Dt)*Damping;
    KickSpeed=(KickSpeed-Frequency*Impulse*Dt)*Damping;
    float EyeZ=FMath::FInterpTo(float(Eyes->GetRelativeLocation().Z),
        LowEyeHeight()+(MovementSpread()>0 ? Lift*.7f+Kick*.7f : 0.f),Dt,20);
    {
        // Knocked, standing up or kneeling to revive: the eyes follow the body, measured from the floor.
        const auto* Standing=GetClass()->GetDefaultObject<ACharacter>();
        const float Upright=Standing->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()+68.f;
        const float Floor=CastChecked<UPryorsBodyMesh>(GetMesh())->DownEye(*this,Upright);
        if (Floor>=0.f) EyeZ=Floor-GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
    }
    // Lying, kneeling or standing back up, the head is off the capsule's axis: the eyes go with it.
    const FVector Ahead=CastChecked<UPryorsBodyMesh>(GetMesh())->DownEyeAhead();
    Eyes->SetRelativeLocation(FVector(Ahead.X,Ahead.Y,EyeZ));
    if (bGun) Flash->SetWorldLocation(MuzzlePoint());
    Flash->SetIntensity(bGun && Pulse>.44f ? 7.f*PryorsMuzzle::LightScale(DesignIndex(),ActiveKit(),OuterProp->GetStaticMesh())*FMath::Square((Pulse-.44f)/.56f) : 0.f);
}

void APryorsCharacter::PlayReloadAudio(int32 Design,float Phase,float Seconds)
{
    // The next shell never cuts the tail of the last one.
    if (PryorsFps::LoadsByShell(Design) && ReloadAudioUntil>0. && !ReloadAudioStart.IsValid() &&
        FMath::IsNearlyEqual(double(ReloadUntil-ReloadAudioUntil),double(Seconds),.1)) ReloadAudio.Reset();
    StopReloadAudio();
    if (!PryorsSfx::CanPlay(GetWorld())) return;
    const bool Local=IsLocallyControlled() && !IsBot();
    // Only the owner receives the round count. Observers use the standard take.
    // The empty flag lasts through the chain. The local shell clock can also
    // advance before the owner's updated ammo arrives from the server.
    const bool FollowingShell=PryorsFps::LoadsByShell(Design) && ReloadCycleUntil>0. &&
        FMath::IsNearlyEqual(double(ReloadUntil-ReloadCycleUntil),double(Seconds),.1);
    const bool Empty=Local && !FollowingShell && (bReloadEmpty || Ammo()==0);
    using PryorsWeaponBank::ECue;
    ECue Kind=!Local ? ECue::ReloadWorld : Empty ? ECue::ReloadEmpty : ECue::Reload;
    USoundBase* Cue=PryorsWeaponBank::Take(WeaponTakes,Design,Kind);
    if (!Cue && Kind==ECue::ReloadEmpty) Cue=PryorsWeaponBank::Take(WeaponTakes,Design,Kind=ECue::Reload);
    ReloadAudioUntil=ReloadUntil;
    if (Cue)
    {
        // Every take starts with the cycle, at its own speed. Its tail may outlast the gesture.
        PlayReloadPiece(Cue,PryorsWeaponBank::Gain(Design,Kind),Design,Kind==ECue::ReloadEmpty,Seconds,Seconds*Phase,0);
        return;
    }
    if (Local && Click) UGameplayStatics::PlaySound2D(this,Click,.74f);
}

void APryorsCharacter::PlayReloadPiece(USoundBase* Cue,float Level,int32 Design,bool bEmpty,double Seconds,double Elapsed,int32 Index)
{
    PryorsFps::FReloadPiece Piece, Next;
    if (!Cue || !PryorsFps::ReloadPiece(Design,bEmpty,Seconds,Index,Piece)) return;
    const bool bNext=PryorsFps::ReloadPiece(Design,bEmpty,Seconds,Index+1,Next);
    if (bNext && Elapsed>=Next.Start) { PlayReloadPiece(Cue,Level,Design,bEmpty,Seconds,Elapsed,Index+1); return; }
    if (Elapsed<Piece.Start)
    {
        GetWorldTimerManager().SetTimer(ReloadAudioStart,FTimerDelegate::CreateWeakLambda(this,[=,this]()
        {
            ReloadAudioStart.Invalidate();
            // The server may correct the end of the reload by a few frames.
            if ((OnFootNow() || Ride) && ReloadUntil>0. && FMath::Abs(ReloadUntil-ReloadAudioUntil)<.3)
                PlayReloadPiece(Cue,Level,Design,bEmpty,Seconds,Piece.Start,Index);
        }),float(Piece.Start-Elapsed),false);
        return;
    }
    const bool Local=IsLocallyControlled() && !IsBot();
    const float Offset=float(Piece.Offset+Elapsed-Piece.Start), Gain=Local ? Level : Level*ReloadVolume(*this);
    if (Index>0)
        if (auto* Voice=ReloadAudio.Get()) Voice->FadeOut(.012f,0.f);
    if (Gain>0.f && Offset<Cue->GetDuration())
    {
        ReloadAudio=Local ? UGameplayStatics::SpawnSound2D(this,Cue,Gain,1.f,Offset) :
            UGameplayStatics::SpawnSoundAttached(Cue,GetRootComponent(),NAME_None,FVector::ZeroVector,
                EAttachLocation::KeepRelativeOffset,true,Gain,1.f,Offset,PryorsSfx::Direction());
        if (ReloadAudio.IsValid())
        {
            if (!Index) TraceReload(*this,TEXT("start"),Gain);
#if !UE_BUILD_SHIPPING
            if (FParse::Param(FCommandLine::Get(),TEXT("PryorsReloadAudioProbe")))
                UE_LOG(LogTemp,Display,TEXT("RELOAD_WAVE name=%s local=%d time=%.6f until=%.6f offset=%.6f piece=%d seconds=%.3f"),
                    *Cue->GetName(),int32(Local),Clock(),ReloadAudioUntil,Offset,Index,Seconds);
#endif
        }
    }
    if (bNext) PlayReloadPiece(Cue,Level,Design,bEmpty,Seconds,Elapsed,Index+1);
}

void APryorsCharacter::RunnerImpact_Implementation(APryorsCharacter* Victim,FVector_NetQuantize10 Point,bool bHead,uint8 Take)
{
    // The server only reports applied damage. Invisible armour and health hits share the same mist.
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender())
        if (auto* State=GetWorld()->GetGameState<APryorsGameState>())
            State->ShowBloodMist(Point,GetActorLocation()-Point,bHead);
    if (!PryorsSfx::CanPlay(GetWorld()) || Take>1) return;
    // The local attacker already hears the reliable 2D confirmation. Layering
    // the spatial body impact on top made nearby hits louder than distant ones.
    if (bConfirmSound && IsLocallyControlled() && !IsBot()) return;
    // Whoever is hit hears React's own sound and nothing on top of it.
    if (Victim && Victim->IsLocallyControlled() && !Victim->IsBot()) return;
    const int32 Slot=Take;
    if (!PulpImpacts.IsValidIndex(Slot) || !PulpImpacts[Slot]) return;
    const auto* PC=GetWorld()->GetFirstPlayerController();
    const auto* Listener=PC ? PC->GetPawnOrSpectator() : nullptr;
    if (!Listener) return;
    const float Gain=1.05f*FMath::Clamp(1.f-float(FVector::Distance(Listener->GetActorLocation(),Point))/5000.f,0.f,1.f);
    if (Gain>0.f) UGameplayStatics::PlaySoundAtLocation(this,PulpImpacts[Slot],Point,Gain,1.f,0.f,PryorsSfx::Direction());
}

// The approved take of the cycle, at its own speed: back and forward with the fore-end (PryorsPump::Cue).
void APryorsCharacter::PlayPumpAudio(int32 Design)
{
    if (auto* Voice=PumpAudio.Get()) Voice->FadeOut(.025f,0.f);
    PumpAudio.Reset();
    if (Design==PryorsBolt::Design)
    {
        if (!PryorsSfx::CanPlay(GetWorld()) || !IsLocallyControlled() || IsBot()) return;
        if (auto* Cue=PryorsWeaponBank::Take(WeaponTakes,Design,PryorsWeaponBank::ECue::Cycle))
            PumpAudio=UGameplayStatics::SpawnSound2D(this,Cue,PryorsWeaponBank::Gain(Design,PryorsWeaponBank::ECue::Cycle));
        return;
    }
    if (Design==PryorsPump::Design && PryorsSfx::CanPlay(GetWorld()))
    {
        const bool Local=IsLocallyControlled() && !IsBot();
        const auto Kind=Local ? PryorsWeaponBank::ECue::Cycle : PryorsWeaponBank::ECue::CycleWorld;
        const float Gain=PryorsWeaponBank::Gain(Design,Kind)*(Local ? 1.f : ReloadVolume(*this));
        auto* PumpCycle=Gain>0.f ? PryorsWeaponBank::Take(WeaponTakes,Design,Kind) : nullptr;
        if (!PumpCycle) return;
        PumpAudio=Local ? UGameplayStatics::SpawnSound2D(this,PumpCycle,Gain) :
            UGameplayStatics::SpawnSoundAttached(PumpCycle,GetRootComponent(),NAME_None,FVector::ZeroVector,
                EAttachLocation::KeepRelativeOffset,true,Gain,1.f,0.f,PryorsSfx::Direction());
#if !UE_BUILD_SHIPPING
        if (PumpAudio.IsValid() && FParse::Param(FCommandLine::Get(),TEXT("PryorsReloadAudioProbe")))
            UE_LOG(LogTemp,Display,TEXT("RELOAD_PUMP local=%d time=%.6f gain=%.6f"),int32(Local),Clock(),Gain);
#endif
    }
}

void APryorsCharacter::StopReloadAudio()
{
    PlayPumpAudio(INDEX_NONE);
    if (ReloadAudioStart.IsValid()) GetWorldTimerManager().ClearTimer(ReloadAudioStart);
    if (auto* Voice=ReloadAudio.Get())
    {
        Voice->FadeOut(.025f,0.f);
        TraceReload(*this,TEXT("stop"),0.f);
    }
    ReloadAudio.Reset();
}

FVector APryorsCharacter::MuzzlePoint() const
{
    const FVector WorldMuzzle=PryorsAccessories::Muzzle(*OuterProp,DesignIndex());
    if (IronAlpha>.76f && IsLocallyControlled())
    {
        const USceneComponent* Local=IronWeapon && IronWeapon->IsVisible() ? static_cast<USceneComponent*>(IronWeapon.Get()) : IronModel.Get();
        if (Local && Local->IsVisible())
            return Local->GetComponentTransform().TransformPosition(OuterProp->GetComponentTransform().InverseTransformPosition(WorldMuzzle));
    }
    return WorldMuzzle;
}

namespace
{
    // A shot can arrive before the character has left the upright carry pose.
    // Wait for the rendered bore, without delaying traces, sound or damage.
    struct FPendingBarrelGas
    {
        TWeakObjectPtr<APryorsCharacter> Pawn;
        TWeakObjectPtr<UStaticMeshComponent> Gun;
        int32 Design;
        uint8 Kit;
        bool Local;
        double Expires, Since;
    };
    TArray<FPendingBarrelGas> PendingBarrelGas;
    // The streak of a first shot waits for the barrel as well, or it would leave from the hip. Three frames, and never longer.
    struct FPendingTrail
    {
        TWeakObjectPtr<UPryorsBodyMesh> Body;
        FVector Contact, Origin;
        int32 Design;
        double Expires;
    };
    TArray<FPendingTrail> PendingTrails;
    // So does the spent case, that leaves the port of the weapon as it is shown.
    struct FPendingCase
    {
        TWeakObjectPtr<APryorsCharacter> Pawn;
        TWeakObjectPtr<UStaticMeshComponent> Gun;
        int32 Design;
        double Expires;
    };
    TArray<FPendingCase> PendingCases;
    void DropCase(const APryorsCharacter& Shooter,const UStaticMeshComponent& Gun,int32 Design)
    {
        PryorsCasings::Eject(Shooter,PryorsAccessories::Port(Gun,Design),Gun.GetRightVector(),Design);
    }
    FDelegateHandle BarrelTick;

    void FlushBarrelGas(UWorld* World,ELevelTick,float)
    {
        TArray<APryorsCharacter*,TInlineAllocator<8>> Fired;
        PendingBarrelGas.RemoveAll([&](const FPendingBarrelGas& Event)
        {
            auto* Pawn=Event.Pawn.Get();
            auto* Gun=Event.Gun.Get();
            if (!Pawn || !Gun) return true;
            if (Pawn->GetWorld()!=World) return false;
            if (Pawn->IsHidden() || Pawn->DesignIndex()!=Event.Design ||
                !Gun->GetStaticMesh() || World->GetTimeSeconds()>Event.Expires) return true;
            if (!PryorsMuzzle::VisibleBore(*Gun,Event.Design)) return false;
            // A single packet can contain multiple shots. Render at most one per shooter per frame.
            if (Fired.Contains(Pawn)) return false;
            const FVector Axis=Gun->GetForwardVector();
            const float Alignment=float(FVector::DotProduct(Axis,Pawn->GetBaseAimRotation().Vector()));
            const auto* Shape=Cast<UPryorsBodyMesh>(Pawn->GetMesh());
            // On the way up the barrel is level before it is high enough, and the smoke stayed by the elbow.
            const bool bRising=Shape && !Shape->Raised() && Pawn->StandingOnFoot() && World->GetTimeSeconds()<Event.Since+.12;
            if (Alignment<.82f || bRising || (Shape && !Shape->Raised() && Alignment<.97f))
            {
                if (FParse::Param(FCommandLine::Get(),TEXT("MuzzleProbe")))
                    UE_LOG(LogTemp,Display,TEXT("MUZZLE_WAIT design=%d alignment=%.3f left=%.3f"),Event.Design,Alignment,Event.Expires-World->GetTimeSeconds());
                return false;
            }
            const FVector Barrel=PryorsAccessories::Muzzle(*Gun,Event.Design);
            const FCollisionQueryParams Query(SCENE_QUERY_STAT(MuzzleCover),false,Pawn);
            if (World->LineTraceTestByChannel(Pawn->ShotOrigin(),Barrel,ECC_Visibility,Query)) return true;
            Fired.Add(Pawn);
            if (PryorsMuzzle::Emit(Pawn,Gun,Event.Design,Barrel,Axis,Event.Kit) &&
                FParse::Param(FCommandLine::Get(),TEXT("MuzzleProbe")))
                UE_LOG(LogTemp,Display,TEXT("MuzzleVFX design=%d local=%d frame=%llu alignment=%.3f"),
                    Event.Design,int32(Event.Local),GFrameCounter,Alignment);
            return true;
        });
        PendingTrails.RemoveAll([&](const FPendingTrail& Event)
        {
            auto* Body=Event.Body.Get();
            if (!Body) return true;
            if (Body->GetWorld()!=World) return false;
            if (!Body->Raised() && World->GetTimeSeconds()<Event.Expires) return false;
            Body->DrawTrail(Event.Contact,Event.Origin,Event.Design);
            return true;
        });
        PendingCases.RemoveAll([&](const FPendingCase& Event)
        {
            auto* Pawn=Event.Pawn.Get();
            const auto* Gun=Event.Gun.Get();
            if (!Pawn || !Gun || Pawn->DesignIndex()!=Event.Design || Pawn->Utility) return true;
            if (Pawn->GetWorld()!=World) return false;
            const auto* Body=Cast<UPryorsBodyMesh>(Pawn->GetMesh());
            if (Body && !Body->Raised() && World->GetTimeSeconds()<Event.Expires) return false;
            DropCase(*Pawn,*Gun,Event.Design);
            return true;
        });
        if (PendingBarrelGas.IsEmpty() && PendingTrails.IsEmpty() && PendingCases.IsEmpty())
        {
            FWorldDelegates::OnWorldPostActorTick.Remove(BarrelTick);
            BarrelTick.Reset();
        }
    }

    void EmitBarrelGas(APryorsCharacter& Shooter,UStaticMeshComponent& Weapon,int32 Design,uint8 Kit,bool Local)
    {
        if (Design<0 || Design>=WeaponDesigns::Count || PendingBarrelGas.Num()>=128) return;
        PendingBarrelGas.Add(FPendingBarrelGas{&Shooter,&Weapon,Design,Kit,Local,Shooter.GetWorld()->GetTimeSeconds()+PryorsFps::ShotHoldSeconds(Design,Shooter.bIsCrouched),Shooter.GetWorld()->GetTimeSeconds()});
        if (!BarrelTick.IsValid())
            BarrelTick=FWorldDelegates::OnWorldPostActorTick.AddStatic(&FlushBarrelGas);
    }
}

void UPryorsBodyMesh::DrawTrail(const FVector& Contact,const FVector& Origin,int32 Design) const
{
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (Runner && State) State->ShowTrail(PryorsShoulderCover::TrailStart(Runner->MuzzlePoint(),Contact,Origin),Contact,Design);
}

void UPryorsBodyMesh::ShowTrail(const FVector& Contact,const FVector& Origin)
{
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    if (!Runner) return;
    if (Raised() || Runner->Utility || !Runner->StandingOnFoot() || PendingTrails.Num()>=128)
    {
        DrawTrail(Contact,Origin,Runner->DesignIndex());
        return;
    }
    PendingTrails.Add({this,Contact,Origin,Runner->DesignIndex(),GetWorld()->GetTimeSeconds()+.12});
    if (!BarrelTick.IsValid())
        BarrelTick=FWorldDelegates::OnWorldPostActorTick.AddStatic(&FlushBarrelGas);
}

void APryorsCharacter::EmitPulse()
{
    UPryorsPanelAudio::NoteLocalShot(GetWorld());
    Pulse=1;
    LastShotAt=Clock();
    const int32 Index=DesignIndex();
    if (FApp::CanEverRender() && GetNetMode()!=NM_DedicatedServer && !Utility)
        EmitBarrelGas(*this,*OuterProp,Index,ActiveKit(),true);
    const auto& Design=WeaponDesigns::Designs[Index];
    const float Motion=MovementSpread();
    constexpr float RecoilControl[]={.88f,.90f,.88f,.88f,.84f,.88f,.90f,.86f,.85f,.88f,.85f,.88f,.90f};
    if (Motion==0) { Kick*=.18f; KickSpeed*=.18f; }
    KickSpeed+=63.f*Design.Motion*(.17f/Design.Recovery)*FMath::Lerp(1.f,RecoilControl[Index],float(WeaponLevel()>=1))*(1-.46f*Aim)*PryorsFps::VisualKick(Motion);
    const float Gain=PryorsAccessories::Gain(ActiveKit());
    using PryorsWeaponBank::ECue;
    const ECue Kind=Gain<1.f || PryorsWeaponLevels::Silencer(GetWorld(),Index,WeaponLevel(),AdminWeapon(Index)) ? ECue::Silenced : ECue::Shot;
    if (auto* Cue=PryorsWeaponBank::Take(WeaponTakes,Index,Kind))
    {
        UGameplayStatics::PlaySound2D(this,Cue,PryorsWeaponBank::Gain(Index,Kind),1.f,0.f,PryorsWeaponBank::Tails(true),this,false);
#if UE_BUILD_DEVELOPMENT
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsAdminMapTest")))
            UE_LOG(LogTemp,Display,TEXT("ADMIN_PLAY design=%d level=%d silenced=%d cue=%s"),Index,int32(WeaponLevel()),int32(Kind==ECue::Silenced),*Cue->GetPathName());
#endif
        // Called before the round leaves the magazine.
        if (Ammo()==1)
            if (auto* Last=PryorsWeaponBank::Take(WeaponTakes,Index,ECue::Last))
                UGameplayStatics::PlaySound2D(this,Last,PryorsWeaponBank::Gain(Index,ECue::Last));
        return;
    }
    USoundBase* Cue=ModelSounds[Index];
    if (!Cue) return;
    // The original cue uses a separate reflection inside the garage.
    const FVector Here=GetActorLocation();
    const float Room=FMath::Clamp(float((-11300-Here.X)/420.),0.f,1.f)*
        FMath::Clamp(float((1300-FMath::Abs(FMath::Abs(Here.Y)-11500))/270.),0.f,1.f);
    if (Room>0 && Clock()-LastEcho>.09)
    {
        LastEcho=Clock();
        FTimerHandle Tail;
        GetWorldTimerManager().SetTimer(Tail,FTimerDelegate::CreateWeakLambda(this,[this,Room,Cue,Gain](){
            if (IsLocallyControlled()) UGameplayStatics::PlaySound2D(this,Cue,.09f*Room*Gain,.86f);
        }),.067f,false);
    }
    UGameplayStatics::PlaySound2D(this,Cue,.9f*Gain,FMath::FRandRange(.974f,1.026f));
}

void APryorsCharacter::RemotePulse_Implementation(const TArray<FVector_NetQuantize>& EndPoints)
{
    if (GetNetMode()==NM_DedicatedServer) return;
    PryorsLootGesture::Cancel(*this);
    const bool Local=IsLocallyControlled() && !IsBot();
    if (FApp::CanEverRender())
    {
        auto* Camera=GetWorld()->GetFirstPlayerController();
        const auto* Viewer=Camera ? Cast<APryorsCharacter>(Camera->GetPawn()) : nullptr;
        auto* State=GetWorld()->GetGameState<APryorsGameState>();
        if (Viewer && State)
        {
            if (!Local)
            {
                // Remote poses can differ from the firing frame. Keep the server endpoint.
                const FVector Eye=ShotOrigin();
                if (!Utility) EmitBarrelGas(*this,*OuterProp,DesignIndex(),ActiveKit(),false);
                for (const auto& EndPoint:EndPoints)
                    CastChecked<UPryorsBodyMesh>(GetMesh())->ShowTrail(EndPoint,Eye);
            }
            else if (PryorsRewind::Testing())
                UE_LOG(LogTemp,Display,TEXT("PRYORS_TRAIL_TEST event=echo frame=%llu"),GFrameCounter);
            if (DesignIndex()!=PryorsTrialFit::R38)
            {
                const auto* Body=Cast<UPryorsBodyMesh>(GetMesh());
                if (!Body || Body->Raised() || Utility || !StandingOnFoot() || PendingCases.Num()>=128) DropCase(*this,*OuterProp,DesignIndex());
                else
                {
                    PendingCases.Add({this,OuterProp.Get(),DesignIndex(),GetWorld()->GetTimeSeconds()+.12});
                    if (!BarrelTick.IsValid()) BarrelTick=FWorldDelegates::OnWorldPostActorTick.AddStatic(&FlushBarrelGas);
                }
            }
            const uint8 Ammo=PryorsFieldGrid::AmmoOf(DesignIndex());
            if (Ammo==PryorsFieldGrid::AmmoBase+PryorsFieldGrid::ShotgunShells)
            {
                // Impact reports one contact per object. Every pellet leaves its own hole, found again at its endpoint.
                const FCollisionQueryParams Query(SCENE_QUERY_STAT(PryorsPelletMark),false,this);
                for (const FVector EndPoint:EndPoints)
                {
                    if (FVector::DistSquared(Viewer->GetActorLocation(),EndPoint)>FMath::Square(5400.)) continue;
                    const FVector Travel=(EndPoint-ShotOrigin()).GetSafeNormal();
                    FHitResult Hit;
                    uint8 Kind=PryorsContact::Stone;
                    uint64 Address=0;
                    PryorsContact::Resolve(GetWorld(),EndPoint-Travel*30.,EndPoint+Travel*6.,Query,Hit,Kind,Address);
                    if (Hit.bBlockingHit && PryorsContact::Keeps(Hit.GetActor()))
                        PryorsBulletMarks::Add(GetWorld(),Hit.ImpactPoint,Hit.ImpactNormal,Travel,PryorsContact::Look(Kind),Ammo);
                }
            }
        }
    }
    if (Local) return;
    RemoteAt=Clock();
    auto* PC=GetWorld()->GetFirstPlayerController();
    const APawn* Listener=PC ? PC->GetPawnOrSpectator() : nullptr;
    if (!Listener) return;
    const float Distance=FVector::Distance(Listener->GetActorLocation(),GetActorLocation());
    const float Muzzle=PryorsAccessories::Gain(ActiveKit());
    const bool bSilencer=PryorsWeaponLevels::Silencer(GetWorld(),DesignIndex(),WeaponLevel(),AdminWeapon(DesignIndex()));
    const float Reach=bSilencer ? PryorsWeaponLevels::SilencerReach : Muzzle<1.f ? PryorsWeaponAudio::SilencedReach : PryorsWeaponAudio::ShotReach;
    if (Distance>=Reach) return;
    FPryorsArc::Emit(*this,EPryorsCue::Gunfire,GetActorLocation(),Reach);
    if (!PryorsSfx::CanPlay(GetWorld())) return;
    const int32 Index=DesignIndex();
    const float Gain=.7f*PryorsWeaponAudio::ShotLevel(Distance,Reach);
    const auto Kind=bSilencer || Muzzle<1.f ? PryorsWeaponBank::ECue::SilencedWorld : PryorsWeaponBank::ECue::ShotWorld;
    if (auto* Cue=PryorsWeaponBank::Take(WeaponTakes,Index,Kind))
        UGameplayStatics::PlaySoundAtLocation(this,Cue,GetActorLocation(),FRotator::ZeroRotator,Gain*PryorsWeaponBank::Gain(Index,Kind),1.f,0.f,
            PryorsSfx::Direction(true),PryorsWeaponBank::Tails(false),this);
    else if (ModelSounds.IsValidIndex(Index) && ModelSounds[Index])
        UGameplayStatics::PlaySoundAtLocation(this,ModelSounds[Index],GetActorLocation(),Gain*Muzzle,FMath::FRandRange(.95f,1.02f),0.f,PryorsSfx::Direction(true));
}

void APryorsCharacter::Impact_Implementation(FVector_NetQuantize10 Point,FVector_NetQuantizeNormal Normal,uint8 Surface,bool bFixed,bool bCarPanel,bool bTyre,bool bLamp)
{
    if (GetNetMode()==NM_DedicatedServer) return;
    const uint8 Debris=PryorsBulletSurface::Debris(Surface);
    Surface=PryorsBulletSurface::Original(Surface);
    const uint8 Visual=PryorsContact::Look(Surface);
    if (Visual>=PryorsContact::Count) return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    const auto* Viewer=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!Viewer || FVector::DistSquared(Viewer->GetActorLocation(),Point)>FMath::Square(5400.)) return;
    PryorsContact::Show(GetWorld(),Point,Normal,Debris,bCarPanel,bTyre,bLamp);
    // The pellets of a shotgun are marked one by one in RemotePulse.
    const uint8 Ammo=PryorsFieldGrid::AmmoOf(DesignIndex());
    if (bFixed && Ammo!=PryorsFieldGrid::AmmoBase+PryorsFieldGrid::ShotgunShells)
        PryorsBulletMarks::Add(GetWorld(),Point,Normal,Point-ShotOrigin(),Visual,Ammo);
    if (Surface==PryorsContact::GlassDebris) return;
    if (IsLocallyControlled() && Visual!=PryorsContact::Glass && !bLamp)
        UPryorsPanelAudio::Play(this,Surface,bTyre,bLamp,bCarPanel,UPryorsPanelAudio::OwnLevel(float(FVector::Dist(Viewer->GetActorLocation(),Point))));
    else
        UPryorsPanelAudio::PlayAt(this,Point,Surface,bTyre,bLamp,bCarPanel);
}
