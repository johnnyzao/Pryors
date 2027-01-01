#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "PryorsRules.h"
#include "PryorsFpsRules.h"
#include "PryorsRecoil.h"
#include "PryorsPings.h"
#include "PryorsReloadView.h"
#include "PryorsPerspective.h"
#include "PryorsSettings.h"
#include "PryorsKeys.h"
#include "PryorsLocomotion.h"
#include "PryorsHitFeedback.h"
#include "PryorsFootAudio.h"
#include "PryorsCarLook.h"
#include "PryorsRoadAck.h"
#include "PryorsLootGesture.h"
#include "PryorsDrink.h"
#include "PryorsUnlock.h"
#include "PryorsHackGesture.h"
#include "PryorsSmash.h"
#include "PryorsGesture10.h"
#include "PryorsCharacter.generated.h"

class UAudioComponent;
class UCameraComponent;
class UInputMappingContext;
class USoundBase;
class UStaticMeshComponent;
class APryorsCar;
class APryorsCharacter;

// Who put a runner down and how. The server keeps it through the knockdown and the feed shows it on the elimination.
struct FPryorsKillCredit
{
    TWeakObjectPtr<APryorsCharacter> Killer,Helper;
    bool bHead=false,bSmoke=false,bBlind=false;
    uint8 WeaponId=255;
};

UCLASS()
class APryorsCharacter : public ACharacter
{
    GENERATED_BODY()
public:
    APryorsCharacter(const FObjectInitializer& ObjectInitializer);
    // The free hand collecting loot (PryorsLootGesture.cpp). Only drawn, never decides what is taken.
    FPryorsLootReach Loot;
    // ADREX and ORVEX, drunk with the free hand (PryorsDrink.cpp).
    FPryorsDrink Drink;
    bool Drinking() const { return Drink.Start>=0. && Drink.bOwns; }
    // Opening a locked piece of loot with the pick (PryorsUnlock.cpp). Zero while nothing is being opened.
    UPROPERTY(Replicated) double UnlockStart=0;
    UPROPERTY(Replicated) double UnlockEnd=0;
    // The handle of the piece, which the body turns to. For glass, the point of the blow.
    UPROPERTY(Replicated) FVector_NetQuantize UnlockAt=FVector::ZeroVector;
    // Model of a glass piece, which is broken instead, and whether the weapon does it (PryorsSmash::Armed).
    UPROPERTY(Replicated) uint8 UnlockGlass=0;
    FPryorsUnlock Unlock;
    // The Terminal at the gate device (PryorsHackGesture.cpp). Only for the player who hacks.
    FPryorsHackGesture HackGesture;
    FPryorsSmash Smash;
    // The arms are at the glass. The weapon stays in the hand.
    bool Smashing() const { return Smash.bOwns; }
    // Server only.
    void BeginUnlock(const FVector& Handle,double Seconds,uint8 Glass=0);
    void EndUnlock();
    // A supply, a lock or the Terminal has both hands, and the weapon is away.
    bool HandsTaken() const { return ShowConsumeGesture() || Unlock.bHands || HackGesture.bHands; }
    double ShownShotAt() const { return IsLocallyControlled() ? LastShotAt : RemoteAt; }
    // The weapon is over the left shoulder, so the right arm is free.
    bool LeftHold() const { return bLeftHold; }
    // An item left a container.
    UFUNCTION(NetMulticast,Unreliable) void ShowLoot(uint8 Kind);
    // A whole shelf or gold cart, with this many objects. One message for the whole gesture.
    // Kinds has the first object of each stroke.
    UFUNCTION(NetMulticast,Unreliable) void ShowSweep(uint8 Count,bool bCart,const TArray<uint8>& Kinds);
    // It ended before the last object.
    UFUNCTION(NetMulticast,Reliable) void StopSweep();
    int32 VisiblePack=0;
    virtual void Landed(const FHitResult& Hit) override;
    virtual void NotifyJumpApex() override;
    double GroundClearance=0.;
    TOptional<double> FallOriginZ;
    UFUNCTION(NetMulticast,Unreliable) void JumpLanding(FVector_NetQuantize10 At,float FallSpeed);
    // Cars are floor like any other, never a base: a moving car drives out from under whoever stands on it.
    using ACharacter::SetBase;
    virtual void SetBase(FMovementBaseInterfaceData* Base,const FName Bone=NAME_None,bool bNotify=true) override;
    virtual void PostNetReceiveLocationAndRotation() override;
    void ApplyImpactLoss(int32 Loss);
    float SprintSpeed() const;
    float ApplyPaceLimit(uint8 Mode);
    virtual void BeginPlay() override;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void OnMovementModeChanged(EMovementMode PreviousMode,uint8 PreviousCustomMode=0) override;
    FCollisionResponseContainer WalkingResponses;
    FVector LastClearPosition=FVector::ZeroVector;
    bool CanExitNoclip() const;
    // Noclip leaves the body behind: the camera arm closes onto the eyes, and opens again on the way back.
    float FlightArm=1.f;
    FVector FlightFrom=FVector::ZeroVector;
    bool HasCase() const;
    float MarkerSeconds = 0;
    bool bLastCleared = false, bHeadMarker = false;
    bool bShowGuide = true;
    bool bConfirmSound = true;
    bool bConfirmDelete = true;
    bool bAutoReload = true;
    float Pulse = 0;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    UPROPERTY(Replicated) bool bHolstered = false;
    UPROPERTY(Replicated) bool bCompact = false;
    UPROPERTY(Replicated) uint8 PrimaryDesign = 0;
    UPROPERTY(Replicated) uint8 SidearmDesign = 1; // The pistol in the second slot.
    UPROPERTY(Replicated) uint8 PrimaryLevel = 0;
    UPROPERTY(Replicated) uint8 SecondaryLevel = 0;
    UPROPERTY(Replicated) uint8 AdminWeaponSlots = 0;
    bool AdminWeapon(int32 Design) const
    {
        return (Design==PrimaryDesign && (AdminWeaponSlots&1)) || (Design==SidearmDesign && (AdminWeaponSlots&2));
    }
    uint8 WeaponLevel() const { return FMath::Min<uint8>(bCompact ? SecondaryLevel : PrimaryLevel,2); }
    UPROPERTY(Replicated) uint8 Pendant = 0;
    // Three two-bit choices per design. Selection is made in the training inventory.
    UPROPERTY(Replicated) uint64 AccessorySet = 0;
    uint8 ActiveKit() const;
    int32 DesignIndex() const { return bCompact ? SidearmDesign : PrimaryDesign; }
    // Picks a model through the server rules. Keys 1/2/3 are slots, so tests and menus choose models here.
    void SelectDesign(uint8 Choice,bool bToggle=false) { ServerDesign(Choice,bToggle); }
    void SuspendFieldPointer();
    UPROPERTY(Replicated) int32 Charge = 24;
    UPROPERTY(Replicated) int32 SpareCharge = 10;
    UPROPERTY(Replicated) double ReloadUntil = 0;
    // The R-880 was empty and another shell follows the one going in.
    UPROPERTY(Replicated) bool bReloadChain = false;
    // Whether the current reload started from an empty magazine (kept stable after mid-reload commit).
    UPROPERTY(Replicated) bool bReloadEmpty = false;
    // Server-only: rounds already committed at ReloadCommitPhase, and quick-switch cancel tracking.
    bool bReloadCommitted = false;
    int32 ReloadCancelDesign = INDEX_NONE;
    double ReloadCancelExpire = 0.;
    bool ShellFollows() const { return Ammo()+1<Capacity() && Reserve()>1; }
    // A shot may interrupt a reload that loads shell by shell. Bots always finish it.
    bool CanBreakReload() const;
    // No shot or reload before this: the weapon is still coming out of the holster.
    UPROPERTY(Replicated) double EquipUntil = 0;
    // The server's copy of the draw gesture, which decides EquipUntil. The body on screen runs the same one.
    FPryorsGesture10 DrawClock;
    void TickDrawClock(float Dt);
    // Another weapon or a grenade may be chosen before the draw ends: the gesture turns back from where it is.
    double SwapReady = 0;
    bool SwapLocked() const { return Clock()<FMath::Min(EquipUntil,SwapReady); }
    int32 Capacity() const;
    int32 Ammo() const { return bCompact ? SpareCharge : Charge; }
    // Rounds left to reload with. Bots and modes without a backpack never run out.
    int32 Reserve() const;
    double Clock() const;
    float Aim = 0;
    // What opens a dynamic crosshair: the movement spread and the time since the last local shot.
    FVector ShotOrigin() const { return GetActorLocation()+FVector(0,0,LowEyeHeight()); }
    float CrosshairSpread() const;
    // Looking through the AWX's scope, and the mouse scale that goes with its zoom.
    bool ScopeView() const;
    bool SupportsIronSight() const;
    bool IsIronAiming() const;
    void UpdateIronView(float Dt,FMinimalViewInfo& View);
    void ResetIronView();
    float IronAlpha=0.f;
    float KeptIron=0.f;
    UPROPERTY(Transient) TObjectPtr<class UDynamicMeshComponent> IronWeapon;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> IronModel;
    TArray<TWeakObjectPtr<UPrimitiveComponent>> IronHidden;
    TWeakObjectPtr<APlayerController> IronViewer;
    void StepScopeZoom(int32 Direction);
    float LookScale() const;
    double ShotAge() const { return Clock()-LastShotAt; }
    // Length of the raised weapon that does not fit before the obstacle ahead, in cm.
    float DrawIn = 0;
    FPryorsCarLook CarLook;
    float Sensitivity = PryorsSettings::MouseDefault;
    float BaseFov = 94;
    PryorsSettings::FPerspectiveOptions PerspectiveOptions;
    int32 MasterVolume = 100;
    bool AdjustMatchSetting(EPryorsSetting Setting,int32 Direction);
    void SuspendMatchInput();
    void RebindKeys();
    uint32 KeyRevision = 0;
    void RefreshPractice();
    virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;
    virtual FRotator GetBaseAimRotation() const override;
    UPROPERTY(Replicated) int32 BotNumber = 0;
    UPROPERTY(Replicated) bool bBotEast = false;
    UPROPERTY(Replicated) int32 HP = 100;
    UPROPERTY(Replicated) int32 TemporaryHP = 0;
    UPROPERTY(Replicated) double TemporaryUntil=0.;
    UPROPERTY(Replicated) double AdrenalineReady=0.;
    UPROPERTY(Replicated) double RegeneratorStart=-1.;
    int32 RegeneratorGranted=0;
    double RecoveryWait(int32 Id,double Now,float& Duration) const;
    int32 EffectiveHealth();
    void ApplyEffectiveDamage(int32 Remaining,int32 Protection);
    UPROPERTY(Replicated) int32 Armor = 0;
    mutable PryorsRules::PlateDisplay LocalPlateDisplay;
    UPROPERTY(Replicated) uint8 PlateVest = 0;
    int32 PlateRemainder = 0; // Server only, reset on vest replacement.
    UPROPERTY(Replicated) int32 KOs = 0;
    UPROPERTY(Replicated) int32 ArenaBank=0;
    UPROPERTY(Replicated) int32 ArenaDeaths = 0;
    UPROPERTY(Replicated) double ReturnAt = 0;
    UPROPERTY(Replicated) double ShieldUntil = 0;
    UPROPERTY(Replicated) double UseStart = 0;
    // Timed supply in use (PryorsTrade id), mirrored from the controller so every client animates it.
    uint8 SupplyInHand() const;
    bool ShowConsumeGesture() const;
    UPROPERTY(Replicated) uint8 Consuming = 0;
    UPROPERTY(Replicated) double ConsumeStart = 0;
    UPROPERTY(Replicated) double ConsumeEnd = 0;
    UPROPERTY(Replicated) TObjectPtr<APryorsCar> Ride;
    UPROPERTY(Replicated) uint8 RideSeat=0;
    FVector SeatedHead() const;
    static constexpr double SeatMeshHeight=172.;
    bool East() const;
    bool Out() const { return ReturnAt>0; }
    // Knockdown (PryorsSquad.cpp). A knocked runner crawls, cannot fight, drive or interact,
    // and keeps DownHP for an opponent to finish. Visuals read Downed(), Rescuer/Patient and Consuming.
    UPROPERTY(Replicated) bool bKnocked = false;
    UPROPERTY(Replicated) int32 DownHP = 0;
    UPROPERTY(Replicated) double DownAt = 0;
    // Voluntary surrender ends on release. Once cuffed, only the custody rules apply.
    UPROPERTY(ReplicatedUsing=OnRep_Surrendered) bool bSurrendered=false;
    UFUNCTION() void OnRep_Surrendered();
    UFUNCTION(Server,Reliable) void ServerSurrender(bool bStart);
    bool Surrendered() const { return bSurrendered; }
    bool CanSurrender() const;
    void ClearSurrender();
    virtual bool CanJumpInternal_Implementation() const override;
    UPROPERTY(Replicated) double CustodyUntil=0;
    TWeakObjectPtr<AActor> ArrestingOfficer;
    bool InCustody() const { return CustodyUntil>0 && Downed(); }
    void ClearCustody() { CustodyUntil=0; ArrestingOfficer.Reset(); }
    bool CanRescue(const APryorsCharacter& Other) const;
    // On the patient: the squad mate reviving it and the revive window (server clock).
    UPROPERTY(Replicated) TObjectPtr<APryorsCharacter> Rescuer;
    UPROPERTY(Replicated) double RescueStart = 0;
    UPROPERTY(Replicated) double RescueEnd = 0;
    // On the reviver: the knocked squad mate it is reviving.
    UPROPERTY(Replicated) TObjectPtr<APryorsCharacter> Patient;
    bool Downed() const { return bKnocked && !Out(); }
    // Standing or knocked: still in the fight and can be hit.
    friend class APryorsDumpster;
    UPROPERTY(ReplicatedUsing=OnRep_InLocker) class APryorsDumpster* Dumpster=nullptr;
    bool bDumpsterLocked=false;
    FVector LockerFocus() const { return GetActorLocation()+(Dumpster ? FVector(0,0,85) : FVector(-93,0,47)); }
    UPROPERTY(ReplicatedUsing=OnRep_InLocker) bool bInLocker=false;
    UFUNCTION() void OnRep_InLocker();
    UFUNCTION(Server,Reliable) void ServerLocker(uint8 Action);
    UPROPERTY(Replicated) double LockerStart=0;
    // 1/2 are cancellable holds, 4/5 are committed entry and exit.
    UPROPERTY(ReplicatedUsing=OnRep_InLocker) uint8 LockerAction=0;
    UPROPERTY(Replicated) FVector LockerOutside=FVector::ZeroVector;
    UPROPERTY(Replicated) float LockerFacing=0;
    bool LockerMoving() const { return LockerAction==4 || LockerAction==5; }
    bool bLockerStowed=false;
    bool bLockerLocked=false;
    FRotator LockerView=FRotator(-12,180,0);
    void LockerStep(float Dt);
    void StartLockerStep(bool Enter,const FVector& Outside);
    double LockerHold() const { return LockerAction==1 ? .28 : 1.; }
    uint8 LockerKey=0;
    bool NearLocker() const;
    void TickLocker();
    bool LeaveLocker();
    bool Present() const { return !LockerMoving() && !bInLocker && !Out() && !Ride; }
    // The standing body is still visible and vulnerable while its actions are locked.
    bool StandingOnFoot() const { return !bInLocker && !Out() && !Ride && !bKnocked && !Tumbling(); }
    bool OnFootNow() const { return !Surrendered() && StandingOnFoot(); }
    bool Swimming() const;
    // Knocked over by a car (PryorsRunOver.cpp): out of action for 2 s, then back on foot.
    double TumbleAt = -10;
    FVector TumbleDirection = FVector::ZeroVector;
    bool Tumbling() const;
    void TumbleTick();
    int32 SquadId() const;
    bool SquadMate(const APryorsCharacter& Other) const;
    bool CarriesSyringe() const;
    void DownTick(float Dt);
    bool RecoveringFromPainkillers() const { return PainkillerRecoveryStart >= 0.; }
    void StartPainkillerRecovery(double Now);
    int32 TickPainkillerRecovery(double Now);
    void SetHealthAfterDamage(int32 Health,int32 Protection);
    void StopRescue(bool bNotice);
    UFUNCTION(NetMulticast,Unreliable) void RescueContact(bool bCompleted,FVector_NetQuantize10 At);
    void Knock();
    void StandUp(int32 Health);
    float BleedCarry = 0;
    bool bWasDown = false;
    bool IsBot() const {return BotNumber!=0;}
    int32 Plates() const { return PryorsRules::PlateCount(Armor,PlateVest); }
    void SetPlateVest(uint8 Vest,bool bResetArmor);
    bool ApplyArmorPlate();
    FPryorsHitFeedback Feedback;
    double HurtAt = -10;
    double UseLength = 0;
    int32 UseRevision = -1;
    bool bRagdoll = false;
    void StartLife(FVector Where, FRotator Facing);
    void HitRunner(APryorsCharacter* Other,TConstArrayView<FVector> Points,uint16 HeadMask=0x8000,double ShotAge=0.,uint16 LegMask=0x8000,int32 PunchDamage=0);
    float BoxingGuard() const;
    float BoxingPhase() const;
    // Hands up in a fist fight, with the aim button. Stops part of a punch from the front (PryorsBout).
    bool FistGuard() const;
    bool BoxingCross() const { return BoxingStamp<0.; }
    // Hand-to-hand combat strike with the weapon in the hands (PryorsWeaponStrike.cpp).
    bool CanWeaponStrike() const;
    bool WeaponStrikeActive() const;
    bool WeaponStrikeBlockingShot() const;
    double WeaponStrikeAge() const;
    double WeaponStrikeToken() const;
    int32 WeaponStrikeDesign() const { return WeaponStrikeWeapon; }
    void StartStrike();
    friend struct FPryorsGuards;
    friend struct FPryorsAdminMenu;
    friend class UPryorsBodyMesh;
    friend class APryorsCaveWalker;
    friend struct FPryorsDamageTest;
    friend struct FPryorsSeatTest;
    friend struct FPryorsDamageNet;
    friend struct FPryorsStreetRun;
    friend struct FPryorsLowShotTest;
    friend struct FPryorsAimPoseTest;
    friend struct FPryorsScopeTest;
    friend struct FPryorsPoseMotionTest;
    friend struct FPryorsConsumeTest;
    friend struct FPryorsLobbySafeProbe;
    // Caldera. Slot zero leaves the previous loadout in the player's hands.
    UPROPERTY(Replicated) uint8 Utility = 0;
    TWeakObjectPtr<APryorsCharacter> FlashSource;
    // Server only, while knocked: the last opponent to knock or finish this runner.
    FPryorsKillCredit DownCredit;
    FPryorsKillCredit KillCredit(const APryorsCharacter& Victim,bool bHead,bool bSmoke,uint8 WeaponId) const;
    static void RecordKill(const APryorsCharacter& Victim,const FPryorsKillCredit& Credit,bool bRevived=false);
    UPROPERTY(Replicated) double BlindUntil = 0;
    UPROPERTY(Replicated) double GasUntil = 0;
    UPROPERTY(Replicated) double BurnUntil = 0;
    UPROPERTY(Replicated) double ThrowAt = -10;
    UFUNCTION(Server,Reliable) void ServerUtility(uint8 Slot);
    UFUNCTION(Server,Reliable) void ServerCast(uint8 Slot);
    void UtilityInput();
    void UtilityTick();
    void ResetUtilities();
    void UtilityDamage(int32 Amount, APryorsCharacter* Source, FVector Origin,uint8 Kind=255);
    bool PreparingThrow() const { return PreparedUtility!=0 && PreparedUtility==Utility; }
    UPROPERTY(Replicated) double ThrowReleaseAt=-1.;
    static constexpr double ThrowWindup=.45;
    static constexpr double ThrowForward=.15;
    // From the release: weapon ready again, then the next grenade.
    static constexpr double ThrowRecovery=.60;
    static constexpr double ThrowCooldown=1.;
    // Local sound of the pin, for every character this client sees.
    bool bCockingHeard=false;
    TWeakObjectPtr<class UAudioComponent> PinSound;
    bool HoldingThrow() const { return HeldUtility && HeldUtility==Utility; }
    FVector GrenadeHandPosition() const;
    bool WindingUp() const { return Utility && ThrowReleaseAt>=0.; }
    float ThrowPull=0, ThrowSwing=0, ThrowRate=0;
    // Hands empty before the grenade was taken out.
    bool bThrowCarry=false;
    // Presentation only. Server time estimates can jump during the first seconds of a connection.
    double SeenThrowAt=-10., LocalSweepStart=-1., LocalReleaseTime=-10.;
    double ThrowPoseAge() const;
    uint8 LastUtility = 1;
    double UtilitySwitch = -10;
    double LastBurnTick = -10;
    double LastGasTick = -10;
    double LuredUntil = -10;
    FVector LurePoint = FVector::ZeroVector;
    void Think(float Dt);
    void Dismount(bool bForce,FRotator ExitView=FRotator::ZeroRotator);
    void UpdateState(float Dt);
    void UseCar();
    // The local exit ring and door opening share the same hold duration.
    void PressCar();
    void ReleaseCar();
    void CarHoldTick();
    float CarHoldFraction() const;
    // Seat picker (PryorsSeats.cpp). True when the key or the mouse movement belongs to it.
    bool SeatInput(const struct FKey& Key);
    bool MoveSeatPointer(float DX,float DY);
    UFUNCTION(Server,Reliable) void ServerChangeSeat(uint8 Seat);
    static constexpr double CarHoldSeconds = .55;
    // Interact key. When the car shares it: on foot, a nearby interaction comes before the car.
    // Inside, a tap works the trunk and a longer press starts the exit hold.
    void PressUse();
    void ReleaseUseKey();
    void CancelUseTap();
    static constexpr double UseTapSeconds = .2;
    void Pass();
    void ReleaseUse();
    void ServerUseCar(FRotator ExitView);
    UFUNCTION(Server,Reliable) void ServerUseVehicle(APryorsCar* Target,FRotator ExitView);
    UFUNCTION(Server,Reliable) void ServerExitHold(bool Start);
    UFUNCTION(Server,Reliable) void ServerHatch(APryorsCar* Target=nullptr);
    UFUNCTION(Server,Reliable) void ServerPass(int32 ExpectedRevision);
    UFUNCTION(Server,Reliable) void ServerRelease();
    UFUNCTION(Server,Reliable) void ServerVehicleHorn(APryorsCar* Vehicle,bool bHeld);
    UFUNCTION(Server,Reliable) void ServerVehicleSiren(APryorsCar* Vehicle);
    UFUNCTION(Server,Unreliable) void ServerDrive(int8 Throttle,int8 Steer,bool bBrake,int8 PitchInput);
    UFUNCTION(NetMulticast,Unreliable) void React(FVector_NetQuantizeNormal Direction);
    UFUNCTION(NetMulticast,Unreliable) void RemotePulse(const TArray<FVector_NetQuantize>& EndPoints);
    double RemoteAt=-10;
    UFUNCTION(Client,Reliable) void ConfirmOpponent(bool bDown,bool bHead,int32 Damage,int32 ArmorDamage,bool bArmorBreak,bool bRaven=false);
    UFUNCTION(Client,Reliable) void ConfirmKnock();
    void RecordKnock(const FPryorsKillCredit& Credit);
    UFUNCTION(Client,Reliable) void ResetView(FVector Place);
    // Struck by a car: the server launches the body, the owning client predicts the same launch.
    void Strike(const FVector& Launch);
    UFUNCTION(Client,Reliable) void ClientStrike(FVector_NetQuantize10 Launch);
    // Knocked over by a car, never hurt (PryorsImpact::RunOver). Every machine starts the 2 s fall.
    void KnockOver(const FVector& Direction);
    UFUNCTION(NetMulticast,Reliable) void Tumble(FVector_NetQuantizeNormal Direction);
private:
    // Server only. Restore the player's choice when their feet reach land again.
    bool bBeforeSwimHolstered=false;
    void ChangeSwimState(bool Entering);
    friend void TickBoxingNet(APryorsCharacter& Runner);
    friend void TickWeaponStrikeNet(APryorsCharacter& Runner);
    friend void TickWeaponStrikeRules(APryorsCharacter& Runner);
    friend void TickSwimNet(APryorsCharacter& Runner);
    // Signed server start time keeps the hand and its animation clock in one update.
    UPROPERTY(ReplicatedUsing=OnRep_BoxingStamp) double BoxingStamp=0.;
    UFUNCTION() void OnRep_BoxingStamp();
    double BoxingVisualStart=0.;
    double BoxingAge() const;
    double BoxingReady=0.;
    bool bPunchPending=false;
    bool CanBox() const;
    void TickBoxing();
    UFUNCTION(Server,Reliable) void ServerPunch();
    UFUNCTION(NetMulticast,Unreliable) void PunchContact(APryorsCharacter* Victim,FVector_NetQuantize10 Point,uint8 Take);
    // Server start time of an armed melee strike; zero when idle.
    UPROPERTY(ReplicatedUsing=OnRep_WeaponStrikeStamp) double WeaponStrikeStamp=0.;
    UFUNCTION() void OnRep_WeaponStrikeStamp();
    double WeaponStrikeVisualStart=-10.;
    double WeaponStrikeVisualToken=0.;
    double WeaponStrikeReady=0.;
    double LocalWeaponStrikeReady=0.;
    int32 WeaponStrikeWeapon=INDEX_NONE;
    bool bWeaponStrikePending=false;
    bool bWeaponStrikePredicted=false;
    bool bWeaponStrikeConfirmed=false;
    bool bAimButtonHeld=false;
    void CancelAimForStrike();
    void FinishWeaponStrike();
    FVector WeaponStrikeLens(const FRotator& View) const;
    struct FStrikeTrigger
    {
        FRotator Look;
        uint8 Zoom;
        int8 Side;
        uint16 Seen;
        uint32 Prediction;
        uint8 Iron;
        int32 Design;
        bool bSecondary;
    };
    TOptional<FStrikeTrigger> StrikeTrigger;
    void TickWeaponStrike();
    UFUNCTION(Server,Reliable) void ServerWeaponStrike();
    UFUNCTION(Client,Reliable) void ClientWeaponStrikeRefused();
    UPROPERTY(Replicated) double PainkillerRecoveryStart=-1.;
    int32 PainkillerRecoveryGranted=0;
    void LoadMatchSettings();
    PryorsPerspective::FShoulder Shoulder;
    void UpdateScopeZoom(float DeltaSeconds);
    int32 ScopeZoomLevel=0;
    float ScopeCurrentFov=PryorsPerspective::ScopeFov;
    void UpdateShoulder(float DeltaSeconds);
    // Tight corners pull the lens into the head: the own body is hidden from the owner until it clears.
    void SetOwnBodyHidden(bool bHide);
    // Camera rig of the last aimed frame. Changing shoulder zoom or side keeps that world point under the reticle.
    float KeptAim=-1.f,KeptSide=1.f;
    FVector ShoulderCamera(const FVector& Eye,const FRotator& Look,float ShoulderAim,float Side) const;
    void KeepAimPoint();
    friend bool PryorsPings::Aim(APryorsCharacter& Player, const APlayerController& Controller);
    friend bool PryorsPings::Mark(APryorsCharacter& Player, const FVector& WorldPoint);
    friend TArray<PryorsPings::FMarker> PryorsPings::Active(const APryorsCharacter& Player);
    friend struct FLotFourSquadTest;
    UFUNCTION(Server, Reliable)
    void ServerPryorsPing(bool bFromMap, FVector_NetQuantize Request, FVector_NetQuantizeNormal Direction, bool bOpponent);
    UFUNCTION(Client, Reliable)
    void ClientPryorsPing(int32 AuthorId, const FString& Author, FVector_NetQuantize Point, double ExpiresAt, bool bDanger);
    TArray<PryorsPings::FMarker> ReceivedPings;
    FVector LastPingPoint = FVector::ZeroVector;
    double LastPingExpiresAt = 0.0;
    double NextPingAt = 0.0;
    double ThinkAt = 0;
    double BotFireAt = 0;
    UFUNCTION(Server,Unreliable) void ServerRoadInput(APryorsCar* Vehicle,uint32 Command,int8 Pedal,int8 Steer,bool Hand,int8 Pitch);
    UFUNCTION(Client,Unreliable) void ClientRoadAck(APryorsCar* Vehicle,const FPryorsRoadAck& Ack);
    double SendAt = 0;
    FVector Goal = FVector::ZeroVector;
    FVector AimBot = FVector::ZeroVector;
    TWeakObjectPtr<APryorsCharacter> Rival;
    bool bSeated = false;
    FVector Reaction = FVector::ZeroVector;
    UPROPERTY() TObjectPtr<UCameraComponent> Eyes;
    UPROPERTY() TObjectPtr<UInputMappingContext> OnFoot;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> OuterProp;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> RemoteTag;
    UPROPERTY() TObjectPtr<class UPointLightComponent> Flash;

    UPROPERTY() TArray<TObjectPtr<class UAnimSequence>> Motions;
    UPROPERTY() TArray<TObjectPtr<class UStaticMesh>> Models;
    UPROPERTY() TArray<TObjectPtr<class UStaticMesh>> LevelModels; // Preloaded in the lab, otherwise loaded per replicated sample

    UPROPERTY() TArray<TObjectPtr<USoundBase>> ModelSounds;
    UPROPERTY() TArray<TObjectPtr<USoundBase>> WeaponTakes; // PryorsWeaponBank
    UPROPERTY() TArray<TObjectPtr<USoundBase>> PulpImpacts;
    TWeakObjectPtr<UAudioComponent> ReloadAudio, PumpAudio;
    FTimerHandle ReloadAudioStart;
    double ReloadAudioUntil=0;
    double EquipSeen=0, EquipShown=0; // The draw on screen and the end of its body clip.
    double ReloadCycleUntil=0; // The cycle on screen, to notice each new shell.
    UPROPERTY() TObjectPtr<USoundBase> Click;
    FPryorsFootAudio FootAudio;
    void UpdateConsumeAudio();
    void StopConsumeAudio();
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> ConsumeBank;
    TWeakObjectPtr<UAudioComponent> ConsumeVoice;
    double AudioUseStart=-1.;
    int32 AudioUseGroup=INDEX_NONE;
    int32 LastConsumeTake[9]={};
    UPROPERTY() TArray<TObjectPtr<USoundBase>> HurtCues;
    UPROPERTY() TObjectPtr<USoundBase> Ping;
    double NextAttempt = 0;
    // The AWX's own cadence, kept while another weapon is in the hand: the server's and the owner's.
    double BoltReady = 0, BoltAttempt = 0;
    int32 AttemptModel = INDEX_NONE;
    void SwapCadence(int32 From);
    void CancelReload();
    PryorsFps::FVerticalRecoil VerticalRecoil;
    double NextAutoReload = 0;
    double ServerReady = 0;
    bool bFiring = false;
    bool bPressPending = false;
    int32 PressModel = INDEX_NONE;
    int32 HolsteredModel = INDEX_NONE;
    bool bHeldForRedraw = false;
    int32 BurstLeft = 0, ServerBurstLeft = 0;
    double ServerBurstUntil = 0;
    void UpdateSightPreference(const FString& Profile,bool Toggle);
    FString SightProfile;
    bool bPreferIron=false;
    bool bAiming = false;
    // The sight was released right after a shot and leaves once ShotAimLock has passed.
    bool bAimReleasePending = false;
    // The local camera keeps its predicted state. Other clients only need the pose.
    UPROPERTY(Replicated) bool bAimPose = false;
    // The owner's camera is over the left shoulder: other clients mirror the body into a left-handed hold.
    UPROPERTY(Replicated) bool bLeftHold = false;
    UFUNCTION(Server,Reliable) void ServerLeftHold(bool bLeft);
    FPryorsReloadView WorldReload;
    int32 LastPose = -1;
    int32 LastModel = -1, LastPendant = -1, LastLevelShown = -1;
    // Street character worn by this runner (PryorsStreetRunner.cpp).
    TArray<uint8> StreetWorn;
    bool bStreetSent=false;
    double StreetSince=0;
    void UpdateStreet(bool bLocal);
    // Whether this runner is Raven. It follows the replicated look, so the server knows without rendering.
    bool WearsRaven() const;
    float FootWeight=0, CrouchBlend=0;
    int32 LastBodyLook = INDEX_NONE;
    float Gait = 0;
    float Kick = 0;
    float KickSpeed = 0;
    // Supplies in the hand while Consuming (PryorsConsumeRig.cpp).
    UPROPERTY() TObjectPtr<UStaticMeshComponent> BodySupply;
    uint8 DressedSupply = 0;
    bool bSupplyShown = false;
    void UpdateConsume(bool bCarry);
    double LastEcho=-10;
    double AnimStart=-1;
    void UpdateLowPose(float Dt);
    bool SetLowHeight(float HalfHeight);
    float LowEyeHeight() const;
    void LoadRig();
    void UpdateRig(float Dt);
    void PlayReloadAudio(int32 Design,float Phase,float Seconds);
    void PlayReloadPiece(USoundBase* Cue,float Level,int32 Design,bool bEmpty,double Seconds,double Elapsed,int32 Index);
    void StopReloadAudio();
    void PlayPumpAudio(int32 Design); // INDEX_NONE cuts it.
    void EmitPulse();
    uint16 TraceAttempt(FRotator View,float Third,float ShoulderAim,float Side,int32 Sequence,bool Visual,uint16 Seen=0,uint8 IronSight=0);
    // Visible barrel tip of the model in the body's hands.
    FVector MuzzlePoint() const;
    void Reload();
    // Server and owner: the magazine or the next shell goes in, on foot or in a seat.
    void TickReload();
    // In a seat: reloads and supplies run on their clock and sound, with no gesture and nothing in the hands.
    void SeatTick(float Dt);
    int32 SeatModel=INDEX_NONE; // The weapon chosen in the seat, to hear each change.
    void Swap();
    UFUNCTION(Server, Reliable) void ServerReload();
    UFUNCTION(Server, Reliable) void ServerSwap();
    UFUNCTION(Server, Reliable) void ServerDesign(uint8 Choice,bool bToggle=false);
    UFUNCTION(Server, Reliable) void ServerPendant();
    UFUNCTION(Server, Reliable) void ServerAccessorySet(uint64 Selection);
    bool bKitSent=false, bKitLocked=false;
    int32 LastKit=INDEX_NONE;
    UFUNCTION(NetMulticast, Unreliable) void Impact(FVector_NetQuantize10 Point, FVector_NetQuantizeNormal Normal, uint8 Surface, bool bFixed, bool bCarPanel, bool bTyre, bool bLamp);
    UFUNCTION(NetMulticast, Unreliable) void RunnerImpact(APryorsCharacter* Victim,FVector_NetQuantize10 Point,bool bHead,uint8 Take);
    UFUNCTION(Server, Reliable) void ServerPace(uint8 Mode,bool bWantsAimPose);
    void UpdatePace();
    bool bShiftHeld=false, bSlowHeld=false;
    bool bRecoveredRun:1=false;
    // A trigger press with the sprint key held: the run pace stays until the shots are over.
    bool bFireBreaksSprint:1=false;
    // Last pace sent by the owner: 1 is a sprint. Known on the owner and on the server.
    uint8 PaceMode=0;
    // A sprint with movement input: starting it releases the trigger and the body faces its path.
    bool Sprinting() const;
    void UpdateFacing();
    double LastShotAt=-10;
    float MovementSpread() const;
    struct FWeaponBloom
    {
        PryorsFps::FShotBloom State;
        uint32 Prediction=0;
    };
    FWeaponBloom WeaponBloom[UE_ARRAY_COUNT(PryorsFps::SpreadProfiles)]{};
    uint32 NextPrediction=0;
    PryorsFps::FSpreadRange SpreadRange() const;
    void AdvanceSpread();
    void Forward();
    void Backward();
    void Left();
    void Right();
    void Rise();
    void Run();
    void Walk();
    void Duck();
    void Stand();
    void StartFire();
    void ReleaseUtility(uint8 Slot);
    void StopPreparingThrow();
    UPROPERTY(Replicated) uint8 HeldUtility=0;
    UFUNCTION(Server,Reliable) void ServerHoldUtility(uint8 Slot);
    double HoldStarted=-1.;
    // Owner-only visual prediction, in local world time. Never sent to the server.
    double LocalPullStarted=-1., LocalCastDeadline=-1.;
    FVector LocalCastOrigin=FVector::ZeroVector, LocalCastVelocity=FVector::ZeroVector;
    UPROPERTY(Replicated) uint8 PreparedUtility=0;
    UFUNCTION(Server,Reliable) void ServerPrepareThrow(uint8 Slot);
    void ReleaseFire();
    bool UtilityHandReady() const;
    void PrepareThrow();
    void StopFire();
    void StartAim();
    void ReleaseAim();
    void EndAim();
    void ToggleGuide();
    friend struct FPryorsDownTest;
    friend struct FPryorsAlphaNet;
    bool bSurrenderHeld=false,bBeforeSurrenderHolstered=false;
    void SurrenderInput();
    void GiveUpInput(bool bHeld);
    void TryPickup();
    void LeaveCase();
    UFUNCTION(Server, Reliable) void ServerInteract(int32 ExpectedRevision, bool bDrop);
    UFUNCTION(Server, Reliable) void ServerViewAttempt(FRotator Look,uint8 ShoulderAim,int8 Side,uint16 Seen=0,uint32 Prediction=0,uint8 IronSight=0);
    UFUNCTION(Client, Unreliable) void CorrectSpread(uint8 Model,uint32 Prediction,double Anchor,float Extra);
    void ServerAttempt_Implementation();
    // Third>0 shoots from the shoulder lens (players), 0 from the eyes (bots and server-side attempts).
    void ResolveAttempt(FRotator View,float Third,float ShoulderAim,float Side=1.f,uint16 Seen=0,uint8 IronSight=0);
};
