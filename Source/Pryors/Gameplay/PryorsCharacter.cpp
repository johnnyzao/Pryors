#include "PryorsCharacter.h"
#include "PryorsInkBody.h"
#include "PryorsArena.h"
#include "PryorsBout.h"
#include "PryorsLootReveal.h"
#include "PryorsBlockShop.h"
#include "PryorsBlock.h"
#include "PryorsArc.h"
#include "PryorsHomeMode.h"
#include "PryorsNeighbourhood.h"
#include "PryorsMaps.h"
#include "PryorsSwimMovement.h"
#include "Heists/Security/HeistSecurity.h"
#include "Heists/PryorsCaseWatch.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsImpactRules.h"
#include "PryorsDownRules.h"
#include "PryorsSfx.h"
#include "PryorsTradeRules.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsWeaponBank.h"
#include "PryorsWeaponStrike.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"

static bool FootSurfaceIsSand(const FPryorsBlockShop* Shop,const FVector& Position)
{
    const FVector At=Position-FPryorsBlock::Origin;
    // The TestZone and quay are painted over a single shared collider.
    return Shop && (Shop->bLab ? FMath::Abs(At.X)<11900 && FMath::Abs(At.Y)<6700 :
        FMath::Abs(At.X)<3020 && FMath::Abs(At.Y-1370)<510);
}

void APryorsCharacter::Landed(const FHitResult& Hit)
{
    const bool bOnFoot=HasAuthority() && OnFootNow();
    const double Vertical=GetVelocity().Z;
    const int32 Loss=bOnFoot ? PryorsImpact::Landing(Vertical) : 0;
    constexpr double MinRemoteDropCm=15.;
    const double Drop=FallOriginZ.IsSet() ? *FallOriginZ-Hit.ImpactPoint.Z : 0.;
    FallOriginZ.Reset();
    if (bOnFoot && Drop>=MinRemoteDropCm)
        JumpLanding(GetActorLocation(),-Vertical);
#if !UE_BUILD_SHIPPING
    if (bOnFoot && !IsBot() && FParse::Param(FCommandLine::Get(),TEXT("PryorsLandingProbe")))
        UE_LOG(LogTemp,Display,TEXT("PRYORS_LANDING jumps=%d speed=%.1f z=%.1f drop=%.6f"),JumpCurrentCount,-Vertical,GetActorLocation().Z,Drop);
#endif
    Super::Landed(Hit);
    if (IsLocallyControlled() && !IsBot())
    {
        UpdatePace();
        if (const auto* PC=Cast<APlayerController>(Controller); PC && PryorsKeys::Down(PC,EPryorsAction::Crouch))
            Duck();
    }
    ApplyImpactLoss(Loss);
}

void APryorsCharacter::JumpLanding_Implementation(FVector_NetQuantize10 At,float FallSpeed)
{
    if (GetNetMode()==NM_DedicatedServer || (IsLocallyControlled() && !IsBot())) return;
    const auto* Local=GetWorld()->GetFirstPlayerController();
    const APawn* Listener=Local ? Local->GetPawn() : nullptr;
    if (!Listener || Listener==this) return;
    constexpr float Range=FPryorsFootAudio::SprintRange;
    const float Distance=FVector::Dist(At,Listener->GetActorLocation());
    if (Distance>=Range) return;
    FPryorsArc::Emit(*this,EPryorsCue::Steps,At,Range);
    FootAudio.RemoteLanding(*this,FallSpeed,FootSurfaceIsSand(FPryorsBlockShop::For(*this),At),Distance,Range);
}

void APryorsCharacter::ApplyImpactLoss(int32 Loss)
{
    if (!HasAuthority() || Loss <= 0 || !OnFootNow() || HP <= 0 || (APryorsGameState::Peaceful(GetWorld()) || PryorsArena::Protected(*this))) return;
    auto* Mode = GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Mode) return;
    ApplyEffectiveDamage(FMath::Max(0, EffectiveHealth() - Loss),Armor);
    UseStart = 0;
    React(FVector::UpVector);
    if (!HP) Mode->Fall(this);
    ForceNetUpdate();
}

int32 APryorsCharacter::EffectiveHealth()
{
    if (TemporaryHP && Clock()>=TemporaryUntil) TemporaryHP=0;
    return HP+TemporaryHP;
}

void APryorsCharacter::ApplyEffectiveDamage(int32 Remaining,int32 Protection)
{
    if (!HasAuthority()) return;
    // Damage resolution has already spent armour. Spend temporary health before permanent health.
    TemporaryHP=FMath::Clamp(Remaining-HP,0,TemporaryHP);
    SetHealthAfterDamage(FMath::Min(HP,Remaining),Protection);
}

void APryorsCharacter::SetHealthAfterDamage(int32 Health,int32 Protection)
{
    if (!HasAuthority()) return;
    if (Health<HP || Protection<Armor) PainkillerRecoveryStart=RegeneratorStart=-1.;
    HP=Health;
    Armor=Protection;
}

void APryorsCharacter::SetPlateVest(uint8 Vest,bool bResetArmor)
{
    if (bResetArmor || PlateVest!=Vest) PlateRemainder=0;
    PlateVest=Vest;
    if (bResetArmor || !PryorsRules::VestPlates(PlateVest)) Armor=0;
    Armor=FMath::Clamp(Armor,0,PryorsRules::PlateCapacity(PlateVest));
    ForceNetUpdate();
}

bool APryorsCharacter::ApplyArmorPlate()
{
    if (!HasAuthority() || !PryorsRules::VestPlates(PlateVest) || Armor>=PryorsRules::PlateCapacity(PlateVest)) return false;
    Armor=PryorsRules::ApplyPlate(Armor,PlateVest,PlateRemainder);
    ForceNetUpdate();
    return true;
}
#if !UE_BUILD_SHIPPING
#include "PryorsDamageNet.h"
#endif
#include "PryorsAccessories.h"
#include "PryorsCaldera.h"
#include "PryorsCity.h"
#include "PryorsCar.h"
#include "PryorsWeaponAccess.h"
#include "PryorsContact.h"
#include "PryorsBulletSurface.h"
#include "PryorsShoulderCover.h"
#include "EngineUtils.h"
#include "PryorsShot.h"
#include "PryorsRewind.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "PryorsBodyMesh.h"
#include "PryorsIronView.h"
#include "PryorsSettings.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Net/UnrealNetwork.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerInput.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"
#if !UE_BUILD_SHIPPING
#include "PryorsWalkthrough.h"
#include "PryorsReloadStrideTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#endif

APryorsCharacter::APryorsCharacter(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer.SetDefaultSubobjectClass<UPryorsBodyMesh>(ACharacter::MeshComponentName)
        .SetDefaultSubobjectClass<UPryorsSwimMovement>(ACharacter::CharacterMovementComponentName))
{
    PrimaryActorTick.bCanEverTick = true;
    GetCapsuleComponent()->InitCapsuleSize(40,92);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
    bUseControllerRotationYaw = true;
    BaseEyeHeight = 68;
    GetCharacterMovement()->MaxWalkSpeed = PryorsFps::Pace(0);
    GetCharacterMovement()->MaxWalkSpeedCrouched = PryorsLocomotion::CrouchSpeed;
    GetCharacterMovement()->SetCrouchedHalfHeight(PryorsLocomotion::CrouchHalfHeight);
    GetCharacterMovement()->GetNavAgentPropertiesRef().bCanCrouch = true;
    GetCharacterMovement()->GetNavAgentPropertiesRef().bCanSwim = true;
    GetCharacterMovement()->MaxSwimSpeed=PryorsSwim::Speed;
    GetCharacterMovement()->BrakingDecelerationSwimming=360.f;
    GetCharacterMovement()->JumpZVelocity = 455;
    // Turn rate while sprinting towards the path and when easing back to the view.
    GetCharacterMovement()->RotationRate = FRotator(0,900,0);

    Eyes = CreateDefaultSubobject<UCameraComponent>(TEXT("Eyes"));
    Eyes->SetupAttachment(GetCapsuleComponent());
    Eyes->bUsePawnControlRotation = true;
    Eyes->SetRelativeLocation(FVector(0,0,68));
    Eyes->SetFieldOfView(94);
    // Flat painted surfaces on the bay do not need a full screen reflections pass.
    Eyes->PostProcessSettings.bOverride_ScreenSpaceReflectionIntensity=true;
    Eyes->PostProcessSettings.ScreenSpaceReflectionIntensity=0;
    Eyes->PostProcessSettings.bOverride_AmbientOcclusionQuality=true;
    Eyes->PostProcessSettings.AmbientOcclusionQuality=35;

    GetMesh()->SetRelativeLocationAndRotation(FVector(0,0,-92),FRotator(0,-90,0));
    GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    OuterProp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShipyardRemote"));
    OuterProp->SetupAttachment(GetMesh());
    OuterProp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    RemoteTag = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RemoteTag"));
    RemoteTag->SetupAttachment(OuterProp);
    RemoteTag->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("PulseFlash"));
    Flash->SetupAttachment(Eyes);
    Flash->SetRelativeLocation(FVector(67,9,-7));
    Flash->SetLightColor(FLinearColor(1,.52f,.14f));
    Flash->SetCastShadows(false);
    Flash->SetAttenuationRadius(210);
    Flash->SetIntensity(0);
}

void APryorsCharacter::BeginPlay()
{
    Super::BeginPlay();
    // The actor tick picks the clip and its time (UpdateLowPose). Without an order the body sometimes
    // evaluated before it and sometimes after, so a frame of the stride was skipped and the next one held.
    if (GetMesh()) GetMesh()->PrimaryComponentTick.AddPrerequisite(this,PrimaryActorTick);
#if !UE_BUILD_SHIPPING
    // Deferred TestZone bots enter the map before their first StartLife.
    if (IsBot() && GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("PryorsPlateTest")))
    {
        SetPlateVest(PryorsTrade::Harbor,true);
        Armor=PryorsRules::PlateCapacity(PlateVest);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_PLATE_TEST spawn bot=%d armor=%d"),int32(BotNumber),Armor);
    }
#endif
    if (HasAuthority()) GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    LoadRig();
}

void APryorsCharacter::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    auto* PC = Cast<APlayerController>(GetController());
    if (!PC || !PC->GetLocalPlayer()) return;
    Feedback.Prepare();
    auto* Local = PC->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>();
    auto* Enhanced = CastChecked<UEnhancedInputComponent>(Input);
    if (!Local) return;
    LoadMatchSettings();
#if !UE_BUILD_SHIPPING
    if ((FParse::Param(FCommandLine::Get(),TEXT("PryorsMaterialsProbe")) ||
         FParse::Param(FCommandLine::Get(),TEXT("PryorsHitDistanceProbe")) ||
         FParse::Param(FCommandLine::Get(),TEXT("PryorsRimProbe")) ||
         FParse::Param(FCommandLine::Get(),TEXT("PryorsSliceTest"))) &&
        GetNetMode()==NM_Standalone)
        PryorsSfx::ApplyStoredMaster(GetWorld());
    // The development build binds our guide/trial keys to renderer debug modes.
    if (PC->PlayerInput)
        PC->PlayerInput->DebugExecBindings.RemoveAll([](const FKeyBind& B){
            return B.Command.StartsWith(TEXT("viewmode ")) &&
                (B.Key==EKeys::F1 || B.Key==EKeys::F2 || B.Key==EKeys::F3 || B.Key==EKeys::F4 || B.Key==EKeys::F5);
        });
#endif
    if (OnFoot) Local->RemoveMappingContext(OnFoot);
    Enhanced->ClearActionBindings();
    OnFoot = NewObject<UInputMappingContext>(this);
    using Fn = void (APryorsCharacter::*)();
    auto Bind = [&](EPryorsAction Binding, Fn Press, Fn Release=nullptr, bool bContinuous=false, Fn Cancel=nullptr)
    {
        FKey Primary=PryorsKeys::Get(Binding),Secondary=PryorsKeys::Get(Binding,true);
        // PressUse handles a key shared with the car.
        if (Binding==EPryorsAction::Car)
            for (FKey* Key : {&Primary,&Secondary})
                if (PryorsKeys::Is(EPryorsAction::Use,*Key)) *Key=FKey();
        if (!Primary.IsValid() && !Secondary.IsValid()) return;
        auto* Action = NewObject<UInputAction>(OnFoot);
        // UE suppresses held Boolean keys when a pawn installs its mappings.
        // Movement axes must survive possession, while clicks must still wait for release.
        const bool bTravel=Binding==EPryorsAction::Forward || Binding==EPryorsAction::Backward ||
            Binding==EPryorsAction::Left || Binding==EPryorsAction::Right || Binding==EPryorsAction::Run;
        Action->ValueType=bTravel ? EInputActionValueType::Axis1D : EInputActionValueType::Boolean;
        // A shared action keeps a hold active until both keys are up.
        if (Primary.IsValid()) OnFoot->MapKey(Action,Primary);
        if (Secondary.IsValid() && Secondary!=Primary) OnFoot->MapKey(Action,Secondary);
        Enhanced->BindAction(Action,bContinuous ? ETriggerEvent::Triggered : ETriggerEvent::Started,this,Press);
        // Held, the jump key also climbs in noclip.
        if (Binding==EPryorsAction::Jump) Enhanced->BindAction(Action,ETriggerEvent::Triggered,this,&APryorsCharacter::Rise);
        if (Release)
        {
            Enhanced->BindAction(Action,ETriggerEvent::Completed,this,Release);
            Enhanced->BindAction(Action,ETriggerEvent::Canceled,this,Cancel ? Cancel : Release);
        }
    };
    using A=EPryorsAction;
    Bind(A::Forward,&APryorsCharacter::Forward,nullptr,true);
    Bind(A::Backward,&APryorsCharacter::Backward,nullptr,true);
    Bind(A::Left,&APryorsCharacter::Left,nullptr,true);
    Bind(A::Right,&APryorsCharacter::Right,nullptr,true);
    Bind(A::Jump,&APryorsCharacter::Jump,&APryorsCharacter::StopJumping);
    Bind(A::Run,&APryorsCharacter::Run,&APryorsCharacter::Walk);
    // Held, the crouch key also descends in noclip.
    Bind(A::Crouch,&APryorsCharacter::Duck,&APryorsCharacter::Stand,true);
    Bind(A::Fire,&APryorsCharacter::StartFire,&APryorsCharacter::ReleaseFire,false,&APryorsCharacter::StopFire);
    Bind(A::Aim,&APryorsCharacter::StartAim,&APryorsCharacter::ReleaseAim,false,&APryorsCharacter::EndAim);
    Bind(A::Use,&APryorsCharacter::PressUse,&APryorsCharacter::ReleaseUseKey);
    Bind(A::Car,&APryorsCharacter::PressCar,&APryorsCharacter::ReleaseCar);
    Bind(A::Pass,&APryorsCharacter::Pass);
    Bind(A::Drop,&APryorsCharacter::LeaveCase);
    Bind(A::Reload,&APryorsCharacter::Reload);
    Bind(A::Strike,&APryorsCharacter::StartStrike);
    Bind(A::Swap,&APryorsCharacter::Swap);
    Bind(A::Guide,&APryorsCharacter::ToggleGuide);
    KeyRevision=PryorsKeys::Revision();
    Local->AddMappingContext(OnFoot,0);
}

void APryorsCharacter::RebindKeys()
{
    if (InputComponent && IsLocallyControlled() && !IsBot()) SetupPlayerInputComponent(InputComponent);
    KeyRevision=PryorsKeys::Revision();
}

// Movement follows the view heading, not the body: while sprinting the body turns
// towards its path and must not feed that turn back into the next input.
static FVector ViewHeading(const APryorsCharacter& Runner,bool bRight)
{
    const FRotator Yaw(0,Runner.GetControlRotation().Yaw,0);
    return bRight ? FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y) : Yaw.Vector();
}
void APryorsCharacter::Forward(){ AddMovementInput(GetCharacterMovement()->IsFlying() ? GetControlRotation().Vector() : ViewHeading(*this,false)); }
void APryorsCharacter::Backward(){ AddMovementInput(GetCharacterMovement()->IsFlying() ? GetControlRotation().Vector() : ViewHeading(*this,false),-1); }
void APryorsCharacter::Right(){ AddMovementInput(ViewHeading(*this,true)); }
void APryorsCharacter::Left(){ AddMovementInput(ViewHeading(*this,true),-1); }
void APryorsCharacter::Rise(){ if (GetCharacterMovement()->IsFlying()) AddMovementInput(FVector::UpVector); }
void APryorsCharacter::Duck()
{
    if (const auto* PC=Cast<APryorsPlayerController>(Controller); PC && PC->FieldBlocksCrouch()) return;
    if (!OnFootNow()) return;
    if (GetCharacterMovement()->IsFlying()) { AddMovementInput(FVector::UpVector,-1); return; }
    if (GetCharacterMovement()->IsFalling() || Swimming()) return;
    Crouch();
}
void APryorsCharacter::Stand(){ UnCrouch(); }
bool APryorsCharacter::CanJumpInternal_Implementation() const
{
    return !Surrendered() && Super::CanJumpInternal_Implementation();
}
void APryorsCharacter::Run()
{
    bShiftHeld=true;
    if (!GetCharacterMovement()->IsFalling()) bFireBreaksSprint=false;
    UpdatePace();
}
void APryorsCharacter::Walk(){ bShiftHeld=false; UpdatePace(); }
float APryorsCharacter::SprintSpeed() const
{
    const auto* User=Cast<APryorsPlayerController>(Controller);
    const auto* State=GetWorld()->GetGameState();
    if (User && User->HasHeistGold()) return PryorsFps::Pace(0);
    return PryorsFps::Pace(1)*(User && State && User->CocaineUntil>State->GetServerWorldTimeSeconds() ? 1.15f : 1.f);
}
float APryorsCharacter::ApplyPaceLimit(uint8 Mode)
{
    // A reload only takes the hands: the legs keep their full pace.
    const float Scale=Surrendered() ? 0.f : 1.f;
    auto* Move=GetCharacterMovement();
    Move->MaxWalkSpeedCrouched=bKnocked ? PryorsDown::CrawlSpeed : PryorsLocomotion::CrouchSpeed*Scale;
    Move->MaxWalkSpeed=(Mode==1 ? SprintSpeed() : PryorsFps::Pace(Mode))*Scale;
    return Move->MaxWalkSpeed;
}
void APryorsCharacter::UpdatePace()
{
    auto* Move=GetCharacterMovement();
    // Stance and pace keys (Shift/Alt) stay locked while airborne and apply on landing if still held.
    const uint8 Mode=Move->IsFalling() ? PaceMode :
        (bSlowHeld || (bShiftHeld && bAiming) ? 3 : bAiming ? 2 : bShiftHeld && !bFireBreaksSprint && !WeaponStrikeBlockingShot() ? 1 : 0);
    PaceMode=Mode;
    const float PreviousSpeed=Move->MaxWalkSpeed;
    const float TargetSpeed=ApplyPaceLimit(Mode);
    // Slow walk can keep exactly the same pace when entering or leaving aim.
    const bool bPoseChanged=bAimPose!=bAiming;
    if (PreviousSpeed==TargetSpeed && !bPoseChanged) return;
    bAimPose=bAiming;

    if (!HasAuthority()) ServerPace(Mode,bAiming);
    else if (bPoseChanged) ForceNetUpdate();
}
void APryorsCharacter::ServerLeftHold_Implementation(bool bLeft)
{
    if (bLeftHold==bLeft) return;
    bLeftHold=bLeft;
    ForceNetUpdate();
}
void APryorsCharacter::ServerPace_Implementation(uint8 Mode,bool bWantsAimPose)
{
    if (WeaponStrikeBlockingShot())
    {
        bWantsAimPose=false;
        if (Mode==1 || Mode==2) Mode=0;
    }
    const bool bNewPose=bWantsAimPose && OnFootNow() && !Swimming() && !HasCase() && !Utility && (!bHolstered || APryorsBout::Of(*this));
    if (bAimPose!=bNewPose)
    {
        bAimPose=bNewPose;
        ForceNetUpdate();
    }
    PaceMode=Mode;
    ApplyPaceLimit(Mode);
}
bool APryorsCharacter::Sprinting() const
{
    return PaceMode==1 && OnFootNow() && !Swimming() && !bIsCrouched && !IsBot() &&
        !GetCharacterMovement()->IsFalling() &&
        GetCharacterMovement()->GetCurrentAcceleration().SizeSquared2D()>1.;
}
void APryorsCharacter::UpdateFacing()
{
    // Movement turns the body towards the path across walk, run and sprint.
    // Firing or aiming eases the body back to the view heading before control yaw takes over.
    if (IsBot() || (!HasAuthority() && !IsLocallyControlled())) return;
    auto* Move=GetCharacterMovement();
    const double Now=Clock();
    if (Controller && OnFootNow() && (BoxingGuard()>0.f || WeaponStrikeActive() || PreparingThrow() || HoldingThrow() || WindingUp() || (Now>=ThrowAt && Now-ThrowAt<.36)))
    {
        Move->bOrientRotationToMovement=false;
        Move->bUseControllerDesiredRotation=false;
        bUseControllerRotationYaw=true;
        const double Yaw=GetBaseAimRotation().Yaw;
        if (FMath::Abs(FRotator::NormalizeAxis(GetActorRotation().Yaw-Yaw))>.01)
            SetActorRotation(FRotator(0.,Yaw,0.));
        return;
    }
    const bool bFiringNow=IsLocallyControlled() ? (Ammo()>0 && (bFiring || bPressPending || BurstLeft>0)) : (ServerBurstLeft>0);
    const bool bAimingNow=IsLocallyControlled() ? bAiming : bAimPose;
    const bool bLockFacing=!Sprinting() && (bFiringNow || bAimingNow || Now-LastShotAt<PryorsFps::ShotHoldSeconds(DesignIndex(),bIsCrouched));
    if (!bLockFacing)
    {
        bUseControllerRotationYaw=false;
        Move->bUseControllerDesiredRotation=false;
        // Standing at a lock, the body turns to the piece it is opening. Walking away keeps the usual turn.
        const bool bLock=UnlockStart>0. && Now<UnlockEnd && Move->GetCurrentAcceleration().IsNearlyZero() && OnFootNow();
        Move->bOrientRotationToMovement=!bLock;
        if (bLock)
        {
            const FVector Way=UnlockAt-GetActorLocation();
            const double Left=Way.SizeSquared2D()>25. ? FRotator::NormalizeAxis(Way.Rotation().Yaw+(UnlockGlass ? PryorsSmash::Lead(Way,LeftHold(),UnlockGlass) : 0.)-GetActorRotation().Yaw) : 0.;
            const double Step=FMath::Max(FMath::Abs(Left)*(1.-FMath::Exp(-12.*GetWorld()->GetDeltaSeconds())),60.*GetWorld()->GetDeltaSeconds());
            if (FMath::Abs(Left)>.05) SetActorRotation(FRotator(0.,GetActorRotation().Yaw+FMath::Clamp(Left,-Step,Step),0.));
        }
        return;
    }
    Move->bOrientRotationToMovement=false;
    if (bUseControllerRotationYaw) return;
    Move->bUseControllerDesiredRotation=true;
    if (!Controller || FMath::Abs(FRotator::NormalizeAxis(GetActorRotation().Yaw-GetControlRotation().Yaw))<2.f)
    {
        Move->bUseControllerDesiredRotation=false;
        bUseControllerRotationYaw=true;
    }
}
float APryorsCharacter::MovementSpread() const
{
    const auto* Move=GetCharacterMovement();
    return PryorsFps::Movement(GetVelocity().Size2D(),PryorsFps::Pace(0),bIsCrouched || Move->MaxWalkSpeed<=PryorsFps::Pace(2));
}
PryorsFps::FSpreadRange APryorsCharacter::SpreadRange() const
{
    return PryorsFps::EvolvedSpread(DesignIndex(),WeaponLevel()).Range(GetVelocity().Size2D(),
        IsLocallyControlled() ? bAiming : bAimPose,bIsCrouched,GetCharacterMovement()->IsFalling());
}
float APryorsCharacter::CrosshairSpread() const
{
    if (IsBot()) return 0.f;
    const int32 Model=DesignIndex();
    return WeaponBloom[Model].State.Radius(PryorsFps::EvolvedSpread(Model,WeaponLevel()),SpreadRange(),Clock());
}
void APryorsCharacter::AdvanceSpread()
{
    const int32 Model=DesignIndex();
    WeaponBloom[Model].State.Fire(PryorsFps::EvolvedSpread(Model,WeaponLevel()),SpreadRange(),Clock());
}
void APryorsCharacter::CorrectSpread_Implementation(uint8 Model,uint32 Prediction,double Anchor,float Extra)
{
    // A delayed reply must never roll back a newer predicted shot or a new life.
    if (Model<UE_ARRAY_COUNT(WeaponBloom) && WeaponBloom[Model].Prediction==Prediction)
        WeaponBloom[Model].State={Anchor,Extra};
}
void APryorsCharacter::ShowLoot_Implementation(uint8 Kind)
{
    PryorsLootGesture::Play(*this,1,MakeArrayView(&Kind,1));
}
void APryorsCharacter::ShowSweep_Implementation(uint8 Count,bool bCart,const TArray<uint8>& Kinds)
{
    if (!bCart) { PryorsLootGesture::Play(*this,Count,Kinds); return; }
    // Another bar while the hand is still at work goes on with the same gesture.
    if (PryorsLootGesture::GoesOn(*this)) PryorsLootGesture::Play(*this,Count,Kinds);
    else PryorsLootGesture::PlayPile(*this,Count,true);
}
void APryorsCharacter::StopSweep_Implementation()
{
    PryorsLootGesture::Cancel(*this);
}
void APryorsCharacter::StartFire()
{
    if (bInLocker || LockerMoving() || Swimming()) return;
    if (const auto* PC=Cast<APryorsPlayerController>(Controller); PC && PC->FieldOpen()) return;
    if (CanBox())
    {
        PryorsLootGesture::Cancel(*this);
        ServerPunch();
        return;
    }
    if (!Utility && OnFootNow() && !HasCase() &&
        (bHolstered || (HolsteredModel==DesignIndex() && Clock()<EquipUntil)))
    {
        HolsteredModel=DesignIndex();
        bHeldForRedraw=true;
        return;
    }
    // The trigger does nothing in the lobby, with a weapon or a grenade.
    if ((APryorsGameState::Peaceful(GetWorld()) || PryorsArena::Protected(*this)))
    {
        if (auto* Player=Cast<APryorsPlayerController>(Controller); Player && OnFootNow() && GetWorld()->GetTimeSeconds()>=Player->MessageUntil)
            Player->CityNotice(TEXT("No shooting here"),true);
        return;
    }
    // A shot always goes first.
    PryorsLootGesture::Cancel(*this);
    if (auto* Taker=Cast<APryorsPlayerController>(Controller))
    {
        Taker->bCashTaking=false;
        Taker->CashAmount=0;
    }
    if (FPryorsBlockShop::EmptyHands(*this)) return;
    if (Utility)
    {
        if (UtilityHandReady() && !WindingUp() && !HoldingThrow())
        {
            if (!HasAuthority())
            {
                HeldUtility=Utility;
                LocalPullStarted=GetWorld()->GetTimeSeconds();
                LocalCastDeadline=-1.;
            }
            ServerHoldUtility(Utility);
            UpdateFacing();
        }
        return;
    }
    if (!OnFootNow() || HasCase()) return;
    if (bFiring || (ReloadUntil && !CanBreakReload()) || Clock()<EquipUntil) return;
    // A new press wins over a held sprint, on the ground or in a jump. The pace drops this tick.
    // A trigger press during a weapon strike is queued and fires as soon as the hands return.
    bFireBreaksSprint=bShiftHeld;
    bFiring=true;
    PressModel=DesignIndex();
    bPressPending=(Clock()>=NextAttempt || WeaponStrikeBlockingShot()) && !BurstLeft;
}
void APryorsCharacter::ReleaseFire()
{
    bHeldForRedraw=false;
    if (Utility)
    {
        bFiring=false;
        if (HoldingThrow() && !WindingUp())
        {
            const auto* PC=Cast<APryorsPlayerController>(Controller);
            if (!UtilityHandReady() || (PC && PC->FieldOpen())) { StopFire(); return; }
            if (!HasAuthority())
            {
                if (LocalCastDeadline>=0.) return;
                const double Now=GetWorld()->GetTimeSeconds();
                LocalCastDeadline=FMath::Max(Now+ThrowForward,LocalPullStarted+ThrowWindup);
            }
#if !UE_BUILD_SHIPPING
            if (FParse::Param(FCommandLine::Get(),TEXT("CalderaTest")))
                UE_LOG(LogTemp,Display,TEXT("GrenadeInput release"));
#endif
            ServerCast(Utility);
        }
        return;
    }
    StopFire();
}
bool APryorsCharacter::UtilityHandReady() const
{
    return Utility && OnFootNow() && !HasCase() && Clock()>=EquipUntil && Clock()>=ThrowAt+ThrowCooldown;
}
void APryorsCharacter::PrepareThrow()
{
    if (!UtilityHandReady() || (APryorsGameState::Peaceful(GetWorld()) || PryorsArena::Protected(*this))) return;
    PreparedUtility=Utility;
    UpdateFacing();
    if (!HasAuthority()) ServerPrepareThrow(Utility);
}
void APryorsCharacter::StopFire()
{
    bHeldForRedraw=false;
    if (!WindingUp()) LocalCastDeadline=-1.;
    if (HeldUtility && IsLocallyControlled() && !HasAuthority()) ServerHoldUtility(0);
    HeldUtility=0;
    StopPreparingThrow();
    bFiring=false;
}
void APryorsCharacter::StopPreparingThrow()
{
    if (PreparedUtility && IsLocallyControlled() && !HasAuthority()) ServerPrepareThrow(0);
    PreparedUtility=0;
}
bool APryorsCharacter::SupportsIronSight() const
{
    const int32 Model=DesignIndex();
    // Trial models with a solid housing or handle have no usable iron sight line.
    return Model>=0 && Model<WeaponDesigns::StandardCount && !WeaponDesigns::IsPistol(Model) && !PryorsPerspective::IsSniper(Model);
}

bool APryorsCharacter::IsIronAiming() const
{
    return bPreferIron && bAiming && OnFootNow() && !Utility && !bHolstered && !HasCase() &&
        SupportsIronSight() && Clock()>=ReloadUntil && Clock()>=EquipUntil;
}

void APryorsCharacter::StartAim()
{
    if (Swimming()) return;
    if (const auto* PC=Cast<APryorsPlayerController>(Controller); PC && PC->FieldOpen()) return;
    // Free hands have nothing to aim, except in a ring, where the same button raises the guard.
    if (FPryorsBlockShop::EmptyHands(*this) && !APryorsBout::Of(*this)) return;
    if (Utility)
    {
        // Right button zooms over the shoulder: held by default, or toggled with Alternar.
        if (PerspectiveOptions.bAimToggle && PreparingThrow()) StopPreparingThrow();
        else PrepareThrow();
        return;
    }
    if (PerspectiveOptions.bAimToggle && bAiming)
    {
        // Toggle: a second press leaves the sight, held after a shot like a released button.
        if (Clock()-LastShotAt<PryorsFps::ShotAimLock) bAimReleasePending=!bAimReleasePending;
        else EndAim();
        return;
    }
    bAimButtonHeld=OnFootNow() && !HasCase();
    if (WeaponStrikeBlockingShot()) return;
    bAimReleasePending=false;
    bAiming=bAimButtonHeld;
    UpdatePace();
}
void APryorsCharacter::ReleaseAim()
{
    bAimButtonHeld=false;
    if (PerspectiveOptions.bAimToggle) return;
    if (Utility) { if (PreparingThrow()) StopPreparingThrow(); return; }
    if (bAiming && Clock()-LastShotAt<PryorsFps::ShotAimLock) bAimReleasePending=true;
    else EndAim();
}
void APryorsCharacter::EndAim()
{
    bAimButtonHeld=false;
    bAimReleasePending=false;
    if (bAiming) { bAiming=false; UpdatePace(); }
}
void APryorsCharacter::ToggleGuide(){ bShowGuide=!bShowGuide; }
void APryorsCharacter::SuspendMatchInput()
{
    StopFire();
    bPressPending=false;
    BurstLeft=0;
    EndAim();
    StopJumping();
    Stand();
    ConsumeMovementInputVector();
    bSlowHeld=false;
    Walk();
    CancelUseTap();
    ReleaseUse();
    if (Ride && Ride->Driver==this) ServerDrive(0,0,false,0);
}
void APryorsCharacter::SuspendFieldPointer()
{
    StopFire();
    bPressPending=false;
    BurstLeft=0;
    EndAim();
}
void APryorsCharacter::SurrenderInput()
{
    const auto* PC=Cast<APryorsPlayerController>(Controller);
    if (!PC) return;
    // A held rear-view key must never turn into a surrender when leaving a vehicle.
    constexpr auto Key=EPryorsAction::LookBack;
    const bool bHeld=PryorsKeys::Down(PC,Key) && !PC->SettingsOpen() && !PC->bRoomOpen &&
        !PC->Trading() && !PC->MapOpen() && !PC->FieldOpen() && !PC->bShowMouseCursor;
    if (bSurrenderHeld && !bHeld)
    {
        bSurrenderHeld=false;
        ServerSurrender(false);
    }
    else if (!bSurrenderHeld && bHeld && PryorsKeys::Pressed(PC,Key) && CanSurrender())
    {
        bSurrenderHeld=true;
        ServerSurrender(true);
    }
}

// Bag revisions are non-negative. Bind a downed interaction to this knock
// so a delayed pickup cannot start a give-up hold (or vice versa).
static int32 KnockRevision(double DownAt,bool bSyringe=false)
{
    // Odd revisions control giving up, even ones control injection.
    return -1-2*FMath::RoundToInt(DownAt*1000.)-int32(bSyringe);
}

void APryorsCharacter::GiveUpInput(bool bHeld)
{
    if (Downed()) ServerInteract(KnockRevision(DownAt),!bHeld);
}

void APryorsCharacter::ReleaseUse()
{
    if (Downed()) return ServerInteract(KnockRevision(DownAt,true),true);
    ServerRelease();
}

void APryorsCharacter::TryPickup()
{
    if (Swimming()) return;
    if (Downed()) return ServerInteract(KnockRevision(DownAt,true),false);
    if (Ride)
    {
        auto* PC=Cast<APryorsPlayerController>(Controller);
        if (!PC || !PC->OpenSeatedTrunk(*this)) ServerHatch();
        return;
    }
    if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>())
    {
        const auto* PC=Cast<APryorsPlayerController>(Controller);
        if ((!PC || !PC->FieldReady()) && !HasCase())
            if (auto* Car=APryorsPlayerController::FieldNearbyBoot(*this); Car && GS->Cargo!=Car)
                return ServerHatch(Car);
        ServerInteract(GS->Revision,false);
    }
}
void APryorsCharacter::LeaveCase()
{
    if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>())
        ServerInteract(GS->Revision,true);
}
void APryorsCharacter::ServerInteract_Implementation(int32 ExpectedRevision,bool bDrop)
{
    if (Swimming() && !bDrop) return;
    if (Downed() || ExpectedRevision<0)
    {
        if (!Downed() || InCustody()) return;
        if (ExpectedRevision==KnockRevision(DownAt,true))
        {
            if (auto* PC=Cast<APryorsPlayerController>(Controller))
            {
                if (bDrop) PC->EndSyringeHold(*this);
                else PC->BeginSyringeHold(*this);
            }
            return;
        }
        if (ExpectedRevision!=KnockRevision(DownAt)) return;
        if (bDrop) UseStart=0;
        else if (!UseStart && !Rescuer && Consuming!=PryorsTrade::Syringe) UseStart=Clock();
        ForceNetUpdate();
        return;
    }
    if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>())
        GM->Interact(this,ExpectedRevision,bDrop);
}
bool APryorsCharacter::HasCase() const
{
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    return GS && GS->Courier==this;
}

bool APryorsCharacter::CanExitNoclip() const
{
    const auto* Capsule=GetCapsuleComponent();
    return !GetWorld()->OverlapBlockingTestByChannel(GetActorLocation(),FQuat::Identity,
        Capsule->GetCollisionObjectType(),Capsule->GetCollisionShape(),
        FCollisionQueryParams(SCENE_QUERY_STAT(NoclipExit),false,this),FCollisionResponseParams(WalkingResponses));
}

void APryorsCharacter::NotifyJumpApex()
{
    if (HasAuthority() && FallOriginZ.IsSet())
        FallOriginZ=FMath::Max(*FallOriginZ,GetCharacterMovement()->GetActorFeetLocation().Z);
    Super::NotifyJumpApex();
}

bool APryorsCharacter::Swimming() const
{
    return GetCharacterMovement() && GetCharacterMovement()->IsSwimming();
}

void APryorsCharacter::ChangeSwimState(bool Entering)
{
    if (Entering)
    {
        if (IsLocallyControlled())
        {
            StopFire();
            EndAim();
            StopJumping();
            HolsteredModel=INDEX_NONE;
            bPressPending=bHeldForRedraw=false;
            BurstLeft=0;
            bWeaponStrikePredicted=bWeaponStrikeConfirmed=false;
            WeaponStrikeVisualStart=-10.;
            WeaponStrikeVisualToken=0.;
        }
        PryorsLootGesture::Cancel(*this);
        if (!HasAuthority()) return;
        WeaponStrikeStamp=0.;
        StrikeTrigger.Reset();
        bWeaponStrikePending=false;
        bBeforeSwimHolstered=bHolstered;
        bHolstered=true;
        bAimPose=false;
        ServerBurstLeft=0;
        UseStart=0.;
        if (Patient) StopRescue(false);
        if (auto* Player=Cast<APryorsPlayerController>(Controller))
        {
            Player->CancelUseOnShot(*this);
            Player->DropUse(*this);
        }
        CancelReload();
        Utility=HeldUtility=PreparedUtility=0;
        ThrowReleaseAt=HoldStarted=-1.;
        TickDrawClock(0.f);
    }
    else
    {
        if (!HasAuthority()) return;
        bHolstered=bBeforeSwimHolstered;
        if (OnFootNow() && !bHolstered && !HasCase() && !FPryorsBlockShop::EmptyHands(*this))
        {
            TickDrawClock(0.f);
            EquipUntil=FMath::Max(EquipUntil,Clock()+DrawClock.Remaining(DesignIndex()));
        }
    }
    ForceNetUpdate();
}

void APryorsCharacter::OnMovementModeChanged(EMovementMode PreviousMode,uint8 PreviousCustomMode)
{
    Super::OnMovementModeChanged(PreviousMode,PreviousCustomMode);
    if (HasAuthority() && Surrendered() && !GetCharacterMovement()->IsMovingOnGround()) ClearSurrender();
    if (Swimming()!=(PreviousMode==MOVE_Swimming)) ChangeSwimState(Swimming());
    if (HasAuthority())
    {
        auto* Move=GetCharacterMovement();
        FallOriginZ.Reset();
        if (Move->IsFalling())
        {
            const bool FromGround=PreviousMode==MOVE_Walking || PreviousMode==MOVE_NavWalking;
            FallOriginZ=Move->GetActorFeetLocation().Z-(FromGround ? GroundClearance : 0.);
            if (Move->Velocity.Z>0.) Move->bNotifyApex=true;
        }
    }
    auto* Capsule=GetCapsuleComponent();
    if (GetCharacterMovement()->IsFlying() && PreviousMode!=MOVE_Flying)
    {
        LastClearPosition=GetActorLocation();
        WalkingResponses=Capsule->GetCollisionResponseToChannels();
        Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);
        FlightFrom=GetActorLocation();
        FlightArm=1.f;
        APryorsInkBody::Play(*this,true);
    }
    else if (PreviousMode==MOVE_Flying && !GetCharacterMovement()->IsFlying())
    {
        Capsule->SetCollisionResponseToChannels(WalkingResponses);
        // Resets and knocks also end the flight, without going through the admin toggle.
        GetCharacterMovement()->MaxAcceleration=GetDefault<APryorsCharacter>(GetClass())->GetCharacterMovement()->MaxAcceleration;
        APryorsInkBody::Play(*this,false);
    }
}

void APryorsCharacter::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (HasAuthority() && BoxingStamp!=0.) TickBoxing();
    if (HasAuthority() && WeaponStrikeStamp>0.) TickWeaponStrike();
    if (HasAuthority() && !LockerMoving() && (LockerAction || bInLocker)) TickLocker();
    if (LockerMoving())
    {
        LockerStep(DeltaSeconds);
        if (LockerMoving() || bInLocker || Out() || Downed() || Ride) return;
    }
    if (bInLocker && IsLocallyControlled())
    {
        if (auto* Local=Cast<APryorsPlayerController>(Controller); Local && !Local->SettingsOpen() &&
            !Local->MapOpen() && !Local->FieldOpen() && !Local->bShowMouseCursor)
        {
            float X=0,Y=0;
            Local->GetInputMouseDelta(X,Y);
            LockerView.Yaw=FRotator::NormalizeAxis(LockerView.Yaw+X*Sensitivity);
            LockerView.Pitch=FMath::Clamp(LockerView.Pitch+Y*Sensitivity,-55.,38.);
        }
    }
    // Unreal clears CurrentFloor before entering falling mode. Exclude its walking gap from ledge height.
    const auto* FloorMove=GetCharacterMovement();
    if (HasAuthority() && FloorMove->IsMovingOnGround() && FloorMove->CurrentFloor.IsWalkableFloor())
        GroundClearance=FloorMove->GetActorFeetLocation().Z-FloorMove->CurrentFloor.HitResult.ImpactPoint.Z;
    if (GetCharacterMovement()->IsFlying() && (HasAuthority() || IsLocallyControlled()) && CanExitNoclip())
        LastClearPosition=GetActorLocation();
    if (IsLocallyControlled() && GetNetMode()==NM_Standalone)
        if (auto* LocalPC=Cast<APryorsPlayerController>(Controller)) LocalPC->CashTick(*this);
    if (IsLocallyControlled())
        if (auto* LocalPC=Cast<APryorsPlayerController>(Controller)) LocalPC->PileTick(*this);
    UpdateScopeZoom(DeltaSeconds);
    if (HasAuthority() && GetNetMode()!=NM_Standalone) PryorsRewind::Record(this);
#if !UE_BUILD_SHIPPING
    static const bool BoxingNetTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsBoxingNet"));
    if (BoxingNetTest) TickBoxingNet(*this);
    static const bool WeaponStrikeNetTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsWeaponStrikeNet"));
    if (WeaponStrikeNetTest) TickWeaponStrikeNet(*this);
    static const bool WeaponStrikeRuleTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsWeaponStrikeTest"));
    if (WeaponStrikeRuleTest) TickWeaponStrikeRules(*this);
#if UE_BUILD_DEVELOPMENT
    static const bool SwimNetTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsSwimNet"));
    if (SwimNetTest) TickSwimNet(*this);
#endif
    if (FPryorsDamageNet::Enabled()) FPryorsDamageNet::Tick(*this);
#endif
    if (KeyRevision!=PryorsKeys::Revision() && IsLocallyControlled() && !IsBot()) RebindKeys();
    if (HasAuthority() && !Out() && GetActorLocation().Z<PryorsSwim::ResetZ &&
        CastChecked<UPryorsSwimMovement>(GetCharacterMovement())->NeedsRecovery())
        if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>()) GM->ResetRunner(this);
    UpdateState(DeltaSeconds);
    if (IsLocallyControlled() && !IsBot()) SurrenderInput();
    if (Downed() && IsLocallyControlled() && !IsBot())
    {
        if (auto* Local=Cast<APryorsPlayerController>(Controller))
        {
            const bool bMenu=Local->SettingsOpen() || Local->bRoomOpen || Local->Trading() || Local->MapOpen() ||
                Local->FieldOpen() || Local->bShowMouseCursor;
            if (Local->WasInputKeyJustReleased(EKeys::SpaceBar) || (bMenu && UseStart))
                GiveUpInput(false);
            else if (!bMenu && bWasDown && Local->WasInputKeyJustPressed(EKeys::SpaceBar) &&
                Local->IsInputKeyDown(EKeys::SpaceBar))
                GiveUpInput(true);
        }
    }
    DownTick(DeltaSeconds);
    UpdateConsumeAudio();
    if (!bKitSent && IsLocallyControlled() && !IsBot() && GetController())
    {
        bKitSent=true;
        ServerAccessorySet(PryorsAccessories::Load());
    }
    UtilityTick();
    CarHoldTick();
    auto* PC=Cast<APryorsPlayerController>(Controller);
    if (PC && IsLocallyControlled() && PC->Trading() && (!OnFootNow() ||
        (PC->bShop && !PryorsMaps::AtMarket(GetWorld(),GetActorLocation()))))
        PC->TradeMenu(false,false);
#if !UE_BUILD_SHIPPING
    if (IsLocallyControlled() && !IsBot() && FParse::Param(FCommandLine::Get(),TEXT("PryorsWalkthrough")))
        PryorsWalkthrough::Tick(*this);
    if (IsLocallyControlled() && !IsBot() && FParse::Param(FCommandLine::Get(),TEXT("PryorsReloadStrideTest")))
        if (PryorsReloadStrideTest::Tick(*this)) Run();
#endif
    TumbleTick();
    const bool bPrepareWeapon=PryorsWeaponAccess::CanPrepare(*this);
    if (bPrepareWeapon || Surrendered()) TickDrawClock(DeltaSeconds);
    else DrawClock={};
    const double Now=Clock();
    const auto LocalFloor=[this](const FPryorsBlockShop* Shop)
    {
        if (GetWorld()->GetAuthGameMode<APryorsHomeMode>())
            return PryorsNeighbourhood::StepFloor(GetActorLocation()-FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
        return FootSurfaceIsSand(Shop,GetActorLocation()) ? EPryorsFloor::Sand : EPryorsFloor::Hard;
    };
    if (!Downed() && FootAudio.KnockStamp>=0.) FootAudio={};
    if (!StandingOnFoot())
    {
        HolsteredModel=INDEX_NONE;
        bHeldForRedraw=false;
        VerticalRecoil={};
        DrawIn=0;
        if (!Downed()) FootAudio={};
        Shoulder.Restore(PerspectiveOptions.PreferredSide());
        KeptAim=-1;
        bPressPending=false;
        BurstLeft=ServerBurstLeft=0;
        if (Downed())
        {
            // Knocked: the mouse orbits the camera freely around the body. The body turns only
            // towards the crawl (the four Downed crawl clips cover what is left), never with the view.
            if (!IsBot() && (HasAuthority() || IsLocallyControlled()))
            {
                auto* Move=GetCharacterMovement();
                bUseControllerRotationYaw=false;
                Move->bUseControllerDesiredRotation=false;
                Move->bOrientRotationToMovement=true;
            }
            if (PC && IsLocallyControlled() && !IsBot() && !PC->SettingsOpen() && !PC->bRoomOpen && !PC->Trading() &&
                !PC->MapOpen() && !PC->FieldOpen())
            {
                float X=0,Y=0;
                PC->GetInputMouseDelta(X,Y);
                PC->SetControlRotation(FRotator(
                    FMath::ClampAngle(PC->GetControlRotation().Pitch + Y*Sensitivity,-84.f,84.f),
                    PC->GetControlRotation().Yaw + X*Sensitivity,0));
            }
        }
        // Knocked: the rig still runs the fall, the crawl, the low eyes and the syringe.
        if (Downed() || Tumbling()) UpdateRig(DeltaSeconds);
        else if (Ride && !Out()) SeatTick(DeltaSeconds);
        if (Downed() && DownAt>0. && IsLocallyControlled() && !IsBot())
        {
            const auto* Body=CastChecked<UPryorsBodyMesh>(GetMesh());
            FootAudio.UpdateKnock(this,DownAt,Now-DownAt,Body->DownContactCycle(),
                GetCharacterMovement()->IsMovingOnGround() && GetVelocity().Size2D()>5.,
                LocalFloor(FPryorsBlockShop::For(*this)));
        }
        return;
    }
    TickReload();
    SeatModel=INDEX_NONE;
    if (HasAuthority() && !IsLocallyControlled() && !IsBot()) ApplyPaceLimit(PaceMode);
    UpdateFacing();
    if (!IsLocallyControlled() || IsBot())
    {
        // The remote range check gates both playback and HUD cues before either is dispatched.
        if (GetNetMode()!=NM_DedicatedServer && Present())
        {
            const double Pace=GetVelocity().Size2D();
            const auto* Movement=GetCharacterMovement();
            const float Reach=FPryorsFootAudio::Reach(bIsCrouched,Pace);
            const auto* Local=GetWorld()->GetFirstPlayerController();
            const APawn* Listener=Local ? Local->GetPawn() : nullptr;
            const FVector Here=GetActorLocation();
            if (Pace>=45. && Listener && FVector::DistSquared(Here,Listener->GetActorLocation())<FMath::Square(Reach))
            {
                bool Grounded=Movement->IsMovingOnGround();
                if (!Grounded && GetLocalRole()==ROLE_SimulatedProxy)
                {
                    // A remote pawn can move on replicated samples with local simulation disabled.
                    TEnumAsByte<EMovementMode> Mode,GroundMode;
                    uint8 Custom;
                    Movement->UnpackNetworkMovementMode(GetReplicatedMovementMode(),Mode,Custom,GroundMode);
                    Grounded=Mode==MOVE_Walking || Mode==MOVE_NavWalking;
                    if (Mode==MOVE_None && FMath::Abs(GetVelocity().Z)<45.)
                    {
                        const FVector Below=Here-FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+10.);
                        Grounded=GetWorld()->LineTraceTestByChannel(Here,Below,ECC_WorldStatic,
                            FCollisionQueryParams(SCENE_QUERY_STAT(ArcFooting),false,this));
                    }
                }
                if (Grounded)
                {
                    if (!bIsCrouched)
                        FPryorsArc::Emit(*this,EPryorsCue::Steps,Here,Reach);
                    // Only My Base has grounds of its own. The street is local, so its mode is there.
                    const EPryorsFloor Ground=GetWorld()->GetAuthGameMode<APryorsHomeMode>() ?
                        PryorsNeighbourhood::StepFloor(Here-FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight())) :
                        EPryorsFloor::Hard;
                    FootAudio.UpdateRemote(*this,DeltaSeconds,Pace,bIsCrouched,GetMesh(),
                        FVector::Dist(Here,Listener->GetActorLocation()),Reach,Ground);
                }
            }
        }
        UpdateRig(DeltaSeconds);
        return;
    }
    const auto* Shop=FPryorsBlockShop::For(*this);
    const FVector FootVelocity=GetVelocity();
    const EPryorsFloor Ground=LocalFloor(Shop);
    FootAudio.Update(this,DeltaSeconds,FootVelocity.Size2D(),FootVelocity.Z,
        GetCharacterMovement()->IsMovingOnGround(),bIsCrouched,Ground,GetMesh());
    // Restore the purchased selection after a utility or a respawn.
    if (Shop && !Shop->bLab && !Utility && !HasCase() && Shop->Selected!=INDEX_NONE &&
        Shop->Selected!=DesignIndex())
        ServerDesign(uint8(Shop->Selected));
    const bool bCanLook=PC && !PC->SettingsOpen() && !PC->bRoomOpen && !PC->Trading() && !PC->MapOpen() && !PC->FieldOpen() && !(Shop && Shop->Open());
    if (!bCanLook || Utility || bHolstered || HasCase()) VerticalRecoil={};
    if (bCanLook)
    {
        float X=0,Y=0;
        UtilityInput();
        if (!Shop && !PC->FieldReady())
        {
            // Slots: 1 rifle (last primary chosen), 2 pistol. 3â€“7 pick a rifle model directly.
            if (!Utility)
            {
                if (PryorsKeys::Pressed(PC,EPryorsAction::Slot1)) ServerDesign(PrimaryDesign,true);
                else if (PryorsKeys::Pressed(PC,EPryorsAction::Slot2)) ServerDesign(SidearmDesign,true);
                for(int32 I=2;I<WeaponDesigns::StandardCount;++I)
                    if (PryorsKeys::Pressed(PC,PryorsKeys::Slot(I))) ServerDesign(uint8(I),true);
            }
        }
        if (PryorsKeys::Pressed(PC,EPryorsAction::Pendant)) ServerPendant();
        PC->GetInputMouseDelta(X,Y);
        const float Turn=Sensitivity*LookScale();
        const bool Continuous=PryorsFps::Patterns[DesignIndex()].Trigger==PryorsFps::ETrigger::Repeat &&
            bFiring && !bPressPending && Ammo()>0 && !ReloadUntil && Now>=EquipUntil;
        const double Drop=VerticalRecoil.Update(Now,DesignIndex(),Y*Turn,Continuous,WeaponLevel());
        PC->SetControlRotation(FRotator(
            FMath::ClampAngle(PC->GetControlRotation().Pitch + Y*Turn-Drop,-84.,84.),
            PC->GetControlRotation().Yaw + X*Turn,0));
    }
    const auto* Identity=GetPlayerState<APryorsPlayerState>();
    // Keep a held trigger only across a redraw of the same weapon. A release
    // cancels it without queuing a tap or starting a burst.
    if (!bCanLook || Swimming() || Utility || HasCase() || PC->HasHeistGold() || ReloadUntil ||
        (Identity && Identity->Profile==PryorsCity::Civil))
    {
        HolsteredModel=INDEX_NONE;
        bHeldForRedraw=false;
    }
    else if (bHolstered)
    {
        HolsteredModel=DesignIndex();
        bHeldForRedraw|=bFiring && PressModel==HolsteredModel;
    }
    else if (HolsteredModel!=INDEX_NONE && (HolsteredModel!=DesignIndex() || Now>=EquipUntil))
    {
        const bool Resume=bHeldForRedraw && HolsteredModel==DesignIndex() && !bFiring;
        HolsteredModel=INDEX_NONE;
        bHeldForRedraw=false;
        if (Resume) StartFire();
    }
    if (Utility || HasCase() || (Identity && Identity->Profile==PryorsCity::Civil))
    {
        if (Utility) bFiring=false;
        else StopFire();
        EndAim();
    }
    // In a ring the same button keeps the guard up with free hands.
    if (bHolstered && !Utility && !APryorsBout::Of(*this)) EndAim();
    // Firing keeps the released sight up; it leaves once the shots stop for ShotAimLock.
    if (bAimReleasePending && Now-LastShotAt>=PryorsFps::ShotAimLock) EndAim();
    if (bCanLook)
    {
        for (bool Alt : {false,true})
        {
            const FKey Key=PryorsKeys::Get(EPryorsAction::Shoulder,Alt);
            if (!Key.IsValid() || (PC->AdminMode() && PryorsKeys::Is(EPryorsAction::Flight,Key))) continue;
            if (PC->WasInputKeyJustPressed(Key))
            {
                PerspectiveOptions.bShoulderFlipped=!PerspectiveOptions.bShoulderFlipped;
                break;
            }
        }
    }
    if (PC)
    {
        const bool Toggle=bCanLook && bAiming && !bAimReleasePending && OnFootNow() && !Utility &&
            !bHolstered && !HasCase() && SupportsIronSight() && Now>=ReloadUntil && Now>=EquipUntil &&
            PryorsKeys::Pressed(PC,EPryorsAction::Sight);
        static const FString LocalProfile(TEXT("Local"));
        UpdateSightPreference(Identity && !Identity->SocialPlayerId.IsEmpty() ? Identity->SocialPlayerId : LocalProfile,Toggle);
    }
    UpdateShoulder(DeltaSeconds);
    if (const bool bLeft=Shoulder.Side()<0.f; bLeft!=bLeftHold)
    {
        bLeftHold=bLeft;
        if (!HasAuthority()) ServerLeftHold(bLeft);
        else ForceNetUpdate();
    }
    KeepAimPoint();
    // A held sprint may predate possession or a mapping rebuild. Track both bindings
    // through release even when Enhanced Input never sent Started for this pawn.
    const bool bRunDown=(bCanLook || (PC && PC->FieldOpen() && !PC->SettingsOpen() && !PC->MapOpen() && !PC->Trading())) &&
        PryorsKeys::Down(PC,EPryorsAction::Run);
    if (bRunDown && !bShiftHeld) bRecoveredRun=bShiftHeld=true;
    if (!bRunDown && bRecoveredRun) bRecoveredRun=bShiftHeld=false;
    bSlowHeld=PC && !PC->SettingsOpen() && PryorsKeys::Down(PC,EPryorsAction::Slow);
    if (bWeaponStrikePredicted && !WeaponStrikeActive()) FinishWeaponStrike();
    const bool bTriggerBlocked=Swimming() || (APryorsGameState::Peaceful(GetWorld()) || PryorsArena::Protected(*this)) || (PC && PC->HasHeistGold()) || bHolstered || PressModel!=DesignIndex() || Utility || HasCase() || (ReloadUntil && !CanBreakReload()) || Now<EquipUntil ||
        PryorsTrade::Wear(Consuming) || (Identity && Identity->Profile==PryorsCity::Civil) || (PC && PC->SettingsOpen());
    // A sprint key still held takes over again once the shots and their held pose are over.
    if (bTriggerBlocked || (!bFiring && !bPressPending && !BurstLeft && !WeaponStrikeBlockingShot() && Now-LastShotAt>=PryorsFps::ShotHold))
        bFireBreaksSprint=false;
    UpdatePace();
    MarkerSeconds=FMath::Max(0.f,MarkerSeconds-DeltaSeconds);
    Pulse=FMath::Max(0.f,Pulse-DeltaSeconds*8.f);
    const auto& Pattern=PryorsFps::Patterns[DesignIndex()];
    if (AttemptModel!=DesignIndex())
    {
        // As in SwapCadence, for the owner's own clock.
        if (AttemptModel==PryorsBolt::Design) { BoltAttempt=NextAttempt; NextAttempt=0; }
        else if (DesignIndex()==PryorsBolt::Design) NextAttempt=FMath::Max(NextAttempt,BoltAttempt);
        AttemptModel=DesignIndex();
    }
    // Walking keeps the trigger. Starting a sprint releases it; a new press breaks the sprint.
    if (bTriggerBlocked || Sprinting())
    {
        bFiring=false;
        bPressPending=false;
        BurstLeft=0;
    }
    const bool Repeating=Pattern.Trigger==PryorsFps::ETrigger::Repeat && bFiring;
    if (!WeaponStrikeBlockingShot() && (bPressPending || BurstLeft || Repeating) && Now>=NextAttempt)
    {
        const bool Continuing=Repeating && !bPressPending && Ammo()>0;
        const bool FreshPress=bPressPending;
#if !UE_BUILD_SHIPPING
        if (FreshPress && FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
            UE_LOG(LogTemp,Display,TEXT("LOCKER_TRIGGER age=%.3f frame=%llu"),Clock()-LockerStart,GFrameCounter);
#endif
        if (bPressPending && Pattern.Trigger==PryorsFps::ETrigger::Burst) BurstLeft=FMath::Min(3,Ammo());
        bPressPending=false;
        if (Ammo()>0)
        {
            // The server confirms it. Until then the owner already drops the shell gesture.
            if (CanBreakReload()) ReloadUntil=0;
            if (BurstLeft) --BurstLeft;
            const auto Look=GetBaseAimRotation();
            const uint8 Zoom=FMath::RoundToInt(255*Aim);
            const uint8 IronSight=FMath::RoundToInt(255*IronAlpha);
            const int8 ShoulderSide=FMath::RoundToInt(127*Shoulder.Side());
            EmitPulse();
            uint16 Seen=0;
            if (FApp::CanEverRender())
            {
                if (PryorsRewind::Testing()) UE_LOG(LogTemp,Display,TEXT("PRYORS_TRAIL_TEST event=click frame=%llu"),GFrameCounter);
                Seen=TraceAttempt(Look,1.f,Zoom/255.f,ShoulderSide/127.f,FMath::Max(0,Capacity()-Ammo()),true,0,IronSight);
            }
            const int32 LoadedBefore=Ammo();
            uint32 Prediction=0;
            if (!HasAuthority())
            {
                Prediction=++NextPrediction;
                WeaponBloom[DesignIndex()].Prediction=Prediction;
                AdvanceSpread();
            }
            ServerViewAttempt(Look,Zoom,ShoulderSide,Seen,Prediction,IronSight);
            // Both traces use the pre-kick view. Predict locally on remote clients.
            if (bCanLook && (!HasAuthority() || Ammo()<LoadedBefore))
            {
                FRotator View=PC->GetControlRotation().GetNormalized();
                const double Rise=VerticalRecoil.Fire(Now,DesignIndex(),bAiming,bIsCrouched,View.Pitch,Pattern.Interval,WeaponLevel());
                if (Rise>0.)
                {
                    View.Pitch+=Rise;
                    PC->SetControlRotation(View);
                }
            }
        }
        else
        {
            BurstLeft=0;
            // Local feedback only: one click per press, so a held trigger does not rattle.
            if (FreshPress && PryorsSfx::CanPlay(GetWorld()))
                if (auto* Cue=PryorsWeaponBank::Take(WeaponTakes,DesignIndex(),PryorsWeaponBank::ECue::Dry))
                    UGameplayStatics::PlaySound2D(this,Cue,PryorsWeaponBank::Gain(DesignIndex(),PryorsWeaponBank::ECue::Dry));
            if (bAutoReload && (FreshPress || Reserve()>0))
            {
                Reload();
                NextAutoReload=Now+.25;
            }
        }
        NextAttempt=Continuing ? PryorsFps::NextRepeat(Now,NextAttempt,Pattern.Interval) :
            Now+(BurstLeft ? PryorsFps::BurstInterval : Pattern.Interval);
    }
    if (bAutoReload && Ammo()==0 && Reserve()>0 && !ReloadUntil && Now>=EquipUntil && Now>=NextAutoReload &&
        !WeaponStrikeBlockingShot() && bCanLook && !bHolstered && !Utility && !HasCase() && !FPryorsBlockShop::EmptyHands(*this) &&
        !(Identity && Identity->Profile==PryorsCity::Civil) && (!Consuming || Ride) &&
        Now-LastShotAt>=FMath::Min(Pattern.Interval,.22))
    {
        Reload();
        NextAutoReload=Now+.25;
    }
    UpdateRig(DeltaSeconds);
    KeepAimPoint();
}

void APryorsCharacter::ServerAttempt_Implementation()
{
    ResolveAttempt(IsBot() ? AimBot.Rotation() : GetBaseAimRotation(),0,0);
}

void APryorsCharacter::ServerViewAttempt_Implementation(FRotator Look,uint8 ShoulderAim,int8 Side,uint16 Seen,uint32 Prediction,uint8 IronSight)
{
    if (Look.ContainsNaN()) return;
    Look.Normalize();
    if (FMath::Abs(Look.Pitch)>84.1) return;
    Look.Roll=0;
    const int32 Model=DesignIndex();
    if (WeaponStrikeStamp>0. && Clock()-WeaponStrikeStamp<PryorsWeaponStrike::HandsBackSeconds)
    {
        // Keep one press. Delay spread reconciliation until the actual shot.
        if (!StrikeTrigger && Model==WeaponStrikeWeapon)
            StrikeTrigger=FStrikeTrigger{Look,ShoulderAim,Side,Seen,Prediction,IronSight,Model,bool(bCompact)};
        return;
    }
    ResolveAttempt(Look,1.f,ShoulderAim/255.f,FMath::Clamp(Side/127.f,-1.f,1.f),Seen,IronSight);
    if (Prediction && !IsLocallyControlled())
    {
        const auto& State=WeaponBloom[Model].State;
        CorrectSpread(uint8(Model),Prediction,State.Anchor,State.Extra);
    }
}

void APryorsCharacter::ResolveAttempt(FRotator View,float Third,float ShoulderAim,float Side,uint16 Seen,uint8 IronSight)
{
    if (Swimming() || LockerMoving() || (APryorsGameState::Peaceful(GetWorld()) || PryorsArena::Protected(*this))) return;
    if (const auto* Carrier=Cast<APryorsPlayerController>(Controller); Carrier && Carrier->HasHeistGold()) return;
    if (Utility || FPryorsBlockShop::EmptyHands(*this)) return;
    const double Now=GetWorld()->GetTimeSeconds();
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    if (!OnFootNow() || Patient || !GS || GS->Elapsed()<0 || HasCase() || Now<ServerReady ||
        (!IsBot() && !GetController()) || Ammo()<=0 || (ReloadUntil && !CanBreakReload()) || Now<EquipUntil ||
        WeaponStrikeBlockingShot()) return;
    // Firing between shells keeps the ones already in the tube.
    if (ReloadUntil)
    {
        ReloadUntil=0;
        bReloadChain=false;
        ForceNetUpdate();
    }
    ShieldUntil=0;
    if (auto* Shooter=Cast<APryorsPlayerController>(Controller)) Shooter->CancelUseOnShot(*this);
    const auto& Pattern=PryorsFps::Patterns[DesignIndex()];
    if (Pattern.Trigger==PryorsFps::ETrigger::Burst)
    {
        if (!ServerBurstLeft || Now>ServerBurstUntil)
        {
            ServerBurstLeft=FMath::Min(3,Ammo());
            ServerBurstUntil=Now+.42;
        }
        --ServerBurstLeft;
    }
    else ServerBurstLeft=0;
    // Leave room for packet jitter while keeping the server in charge of cadence.
    ServerReady=Now+PryorsFps::ServerIntervalFactor*(ServerBurstLeft ? PryorsFps::BurstInterval : Pattern.Interval);
    if (DesignIndex()==PryorsBolt::Design) BoltReady=ServerReady;
    if (!IsLocallyControlled()) LastShotAt=Clock();
    const int32 Sequence=Capacity()-Ammo();
    --(bCompact ? SpareCharge : Charge);
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")) && !IsBot())
        UE_LOG(LogTemp,Display,TEXT("LOCKER_SHOT local=%d age=%.3f ammo=%d"),int32(IsLocallyControlled()),Clock()-LockerStart,Ammo());
#endif
    TraceAttempt(View,Third,ShoulderAim,Side,Sequence,false,Seen,IronSight);
    if (auto* Dossier=UPryorsCaseWatch::Of(*this)) Dossier->Night.Shot();
}

double PryorsRewind::Seconds(const APryorsCharacter& Shooter)
{
    if (!Shooter.HasAuthority() || Shooter.IsBot() || Shooter.IsLocallyControlled() ||
        Shooter.GetNetMode()==NM_Standalone) return 0.;
    const auto* Player=Shooter.GetPlayerState();
    return Player ? FromPing(Player->GetPingInMilliseconds()) : 0.;
}

uint16 APryorsCharacter::TraceAttempt(FRotator View,float Third,float ShoulderAim,float Side,int32 Sequence,bool Visual,uint16 Seen,uint8 IronSight)
{
    const auto& Pattern=PryorsFps::Patterns[DesignIndex()];
    const double Age=Visual ? 0. : PryorsRewind::ValidatedAge(PryorsRewind::Seconds(*this),GetWorld()->GetTimeSeconds(),Seen);
    auto* TrailState=Visual ? GetWorld()->GetGameState<APryorsGameState>() : nullptr;
    int32 Panes=0;
    bool LiveMiss=false;
    const FVector Start=ShotOrigin();
    const double Reach=PryorsFps::IsShotgun(DesignIndex()) ? 2000. : (IsBot() ? 4500. : 20000.);
    FVector Camera=Start;
    if (Third>0)
    {
        const float Height=GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+LowEyeHeight();
        const float Offset=CastChecked<UPryorsBodyMesh>(GetMesh())->ShoulderHeight()-Height;
        FRotator Rotation;
        Camera=PryorsPerspective::Place(*GetWorld(),this,Start,View,ShoulderAim,Rotation,Offset,Side,
            PryorsPerspective::Scoped(DesignIndex(),ShoulderAim));
        if (IronSight && SupportsIronSight() && !Utility && !bHolstered)
            Camera=PryorsIron::Lens(*GetWorld(),this,Start,View,Camera,Offset,Side,IronSight/255.f);
    }
    FCollisionQueryParams Params(SCENE_QUERY_STAT(Practice),false,this);
    static_assert(UE_ARRAY_COUNT(PryorsRules::Designs)==WeaponDesigns::Count);
    static_assert(UE_ARRAY_COUNT(PryorsFps::Patterns)==WeaponDesigns::Count);
    static_assert(UE_ARRAY_COUNT(PryorsFps::Climb)==WeaponDesigns::Count,
        "Add a vertical recoil profile for each new Estaleiro firearm.");
    static_assert([]() constexpr
    {
        for (int32 I=0; I<UE_ARRAY_COUNT(PryorsFps::Climb); ++I)
        {
            if (!(PryorsFps::Climb[I]>0.)) return false;
        }
        return true;
    }(), "New firearms require positive vertical recoil.");
    static_assert(UE_ARRAY_COUNT(PryorsFps::Magazines)==WeaponDesigns::Count);
    struct FContacts
    {
        APryorsCharacter* Runner;
        TArray<FVector,TInlineAllocator<PryorsFps::Pellets>> Points;
        uint16 HeadMask=0,LegMask=0;
    };
    TArray<FContacts,TInlineAllocator<7>> Contacts;
    TArray<AActor*,TInlineAllocator<7>> Counted;
    TArray<const UPrimitiveComponent*,TInlineAllocator<7>> Struck;
    TArray<const APryorsCar*,TInlineAllocator<2>> BrokenCars;
    TArray<FVector_NetQuantize> Ends;
    Ends.Reserve(Pattern.Samples);
    const float Radius=CrosshairSpread();
    if (!Visual && !IsBot()) AdvanceSpread();
    const auto Path=PryorsShoulderCover::Route(*GetWorld(),*this,Start,Camera,View,Reach,Params,Age);
    const FRotator Line=Path.Aim(View);
    // The aimed shotgun ring needs the aim pose the server knows, not only the zoom of the shot.
    const float Aimed=(IsLocallyControlled() ? bAiming : bAimPose) ? ShoulderAim : 0.f;
    const uint32 Seed=PryorsFps::SpreadSeed(View,Sequence);
    for (int32 N=0;N<Pattern.Samples;++N)
    {
        const FVector Direction=PryorsFps::SampleDirection(Line,DesignIndex(),N,Radius,Aimed,Seed,WeaponLevel());
        const FVector End=Path.Origin+Direction*(Reach+Path.Skip);
        FHitResult Hit;
        uint8 Kind=PryorsContact::Stone;
        uint64 Address=0;
        for (;;)
        {
            Hit=FHitResult();
            Address=0;
            PryorsShot::Resolve(GetWorld(),Path.Origin,End,Params,Hit,Kind,Address,Age,Path.Skip);
            if (Visual || !Hit.bBlockingHit || Kind!=PryorsContact::Glass) break;
            auto* Car=Cast<APryorsCar>(Hit.GetActor());
            if (!Car || !Car->BreakPane(Address)) break;
            ++Panes;
            // Keep every visible break, but one shot through a car has a single audible origin.
            uint8 Detail=PryorsContact::GlassDebris;
            if (!BrokenCars.Contains(Car))
            {
                BrokenCars.Add(Car);
                Detail=Car->IsSidePane(Address) ? PryorsContact::SmallGlass : Kind;
            }
            Impact(FVector_NetQuantize10(Hit.ImpactPoint),Hit.ImpactNormal,Detail,false,true,false,false);
        }
        const FVector Contact=Hit.bBlockingHit ? FVector(Hit.ImpactPoint) : End;
        if (Visual)
        {
            if (TrailState)
            {
                CastChecked<UPryorsBodyMesh>(GetMesh())->ShowTrail(Contact,Path.Origin);
            }
            if (N==0)
            {
                const auto* Passenger=Cast<APryorsCharacter>(Hit.GetActor());
                const auto* Vehicle=Passenger ? Passenger->Ride.Get() : Cast<APryorsCar>(Hit.GetActor());
                if (Vehicle) Seen=Vehicle->RenderedStamp();
            }
            continue;
        }
        Ends.Emplace(Contact);
        // Smoke opens from the shooter on, not from the camera behind them.
        Caldera::Cut(GetWorld(),FMath::ClosestPointOnSegment(Start,Path.Origin,Contact),Contact);
        if (auto* Home=GetWorld()->GetAuthGameMode<APryorsHomeMode>();
            Home && Home->Raid.Shot(*this,FMath::ClosestPointOnSegment(Start,Path.Origin,Contact),Contact))
        {
            Impact(FVector_NetQuantize10(Contact),Hit.bBlockingHit ? FVector(Hit.ImpactNormal) : -Direction,PryorsContact::SmallGlass,false,true,false,false);
        }
        if (!Hit.bBlockingHit) continue;
        AActor* Surface=Hit.GetActor();
        if (auto* SiteSecurity=Cast<AHeistSecurity>(Surface)) SiteSecurity->Shot(*this,Hit);
        if (auto* Enemy=Cast<APryorsCharacter>(Surface))
        {
            if (PryorsRewind::Testing())
            {
                FHitResult Current;
                uint8 Material=0;
                uint64 Part=0;
                PryorsShot::Resolve(GetWorld(),Path.Origin,End,Params,Current,Material,Part,0.,Path.Skip);
                LiveMiss=Current.GetActor()!=Enemy;
            }
            auto* Group=Contacts.FindByPredicate([Enemy](const FContacts& Item){ return Item.Runner==Enemy; });
            if (!Group) Group=&Contacts.Add_GetRef(FContacts{Enemy,{}});
            if (PryorsShot::IsHead(Hit)) Group->HeadMask|=uint16(1u<<Group->Points.Num());
            if (PryorsShot::IsLegs(Hit)) Group->LegMask|=uint16(1u<<Group->Points.Num());
            Group->Points.Add(Contact);
            continue;
        }
        const bool Repeat=Surface && Counted.Contains(Surface);
        auto* Vehicle=Cast<APryorsCar>(Surface);
        // Asked before the hit, since the shot that bursts a tyre still lands on rubber.
        const bool Rubber=Vehicle && Vehicle->IsAudioTyre(Hit.GetComponent());
        if (Vehicle)
        {
            Vehicle->RegisterPulse(Address,!Repeat);
            // One shot wears each tyre once, however many pellets land. Wheels never cost chassis health.
            const auto* Part=Hit.GetComponent();
            if (Rubber && !Struck.Contains(Part))
            {
                Struck.Add(Part);
                Vehicle->HitTyre(Part);
            }
        }
        if (Repeat) continue;
        if (Surface) Counted.Add(Surface);
        if (Kind==PryorsContact::Glass && !Vehicle) Kind=PryorsContact::GlassSize(Hit);
        Impact(FVector_NetQuantize10(Hit.ImpactPoint),Hit.ImpactNormal,
            PryorsBulletSurface::Encode(Kind,Hit.GetComponent()),PryorsContact::Keeps(Surface),
            Vehicle && Vehicle->IsAudioPanel(Hit.GetComponent()), Rubber,
            Vehicle && Vehicle->IsAudioLamp(Address));
    }
    if (Visual) return Seen;
    if (PryorsRewind::Testing())
        UE_LOG(LogTemp,Display,TEXT("PRYORS_REWIND_TEST seconds=%.6f ping=%.2f contacts=%d seated=%d glass=%d liveMiss=%d"),
            Age,GetPlayerState() ? GetPlayerState()->GetPingInMilliseconds() : 0.f,Contacts.Num(),
            int32(!Contacts.IsEmpty() && Contacts[0].Runner->Ride!=nullptr),Panes,int32(LiveMiss));
    for (const auto& Group:Contacts)
    {
        const int32 Before=Group.Runner->HP;
        HitRunner(Group.Runner,Group.Points,Group.HeadMask,Age,Group.LegMask);
        if (PryorsRewind::Testing()) UE_LOG(LogTemp,Display,TEXT("PRYORS_REWIND_TEST loss=%d"),Before-Group.Runner->HP);
    }
    if (auto* CityMode=GetWorld()->GetAuthGameMode<APryorsGameMode>())
        for (const auto& End:Ends) CityMode->NoteBayConflict(GetActorLocation(),End);
    RemotePulse(Ends);
    return 0;
}

