#include "PryorsHideLocker.h"
#include "PryorsSceneryMesh.h"
#include "PryorsDumpster.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsBlock.h"
#include "PryorsSfx.h"
#include "PryorsKeys.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

FVector APryorsHideLocker::Place()
{
    return FPryorsBlock::Origin+FVector(2360,1120,0);
}

APryorsHideLocker::APryorsHideLocker()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=false;
    Body=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("LockerBody"));
    SetRootComponent(Body);
    Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Door=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("LockerDoor"));
    Door->SetupAttachment(Body);
    Door->SetRelativeLocation(FVector(42.1,-46.7,105));
    Door->SetCollisionProfileName(TEXT("BlockAllDynamic"));
}

void APryorsHideLocker::BeginPlay()
{
    Super::BeginPlay();
    Body->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_LargeLocker_Body.SM_LargeLocker_Body")));
    Door->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_LargeLocker_Door.SM_LargeLocker_Door")));
    ensure(Body->GetStaticMesh() && Door->GetStaticMesh());
}

void APryorsHideLocker::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsHideLocker,OpenAt);
    DOREPLIFETIME(APryorsHideLocker,bPull);
}

void APryorsHideLocker::Swing(double Delay)
{
    bPull=Delay>0.;
    OpenAt=GetWorld()->GetGameState()->GetServerWorldTimeSeconds()+Delay;
    OnRep_Open();
    ForceNetUpdate();
}

void APryorsHideLocker::OnRep_Open()
{
    // A client with a lagging server clock must not wait for a packet it already received.
    if (!HasAuthority())
        if (const auto* GS=GetWorld()->GetGameState())
        {
            const double Now=GS->GetServerWorldTimeSeconds();
            // The server clock can jump after a hitch. Preserve the reach on a live pull,
            // but never resurrect a historical event on initial replication.
            OpenAt=bPull && HasActorBegunPlay() ?
                FMath::Clamp(OpenAt,Now+Approach-.05,Now+Approach) :
                FMath::Min(OpenAt,Now+(bPull ? Approach : 0.));
        }
    bOpeningCue=true;
    bClosingCue=true;
    SetActorTickEnabled(true);
}

void APryorsHideLocker::PlayContact(bool Opening)
{
    if (!PryorsSfx::CanPlay(GetWorld())) return;
    const FVector At=GetActorLocation()+FVector(-42,-40,105);
    const auto* Player=GetWorld()->GetFirstPlayerController();
    if (!Player || !Player->GetPawn()) return;
    const double Distance=FVector::Distance(At,Player->GetPawn()->GetActorLocation());
    const float Gain=.14f*FMath::Clamp((1400.-Distance)/900.,0.,1.);
    if (Gain<=0) return;
    auto* Wave=LoadObject<USoundWave>(nullptr,Opening ?
        TEXT("/Game/Pryors/Audio/Locker/Locker_Open.Locker_Open") :
        TEXT("/Game/Pryors/Audio/Locker/Locker_Close.Locker_Close"));
    if (!ensure(Wave)) return;
    PryorsSfx::Route(Wave);
    UGameplayStatics::PlaySoundAtLocation(this,Wave,At,FRotator::ZeroRotator,Gain,1.f,0.f,PryorsSfx::Direction());
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
        UE_LOG(LogTemp,Display,TEXT("LOCKER_AUDIO opening=%d age=%.3f gain=%.3f"),int32(Opening),
            GetWorld()->GetGameState()->GetServerWorldTimeSeconds()-OpenAt,Gain);
#endif
}

void APryorsHideLocker::Tick(float Dt)
{
    Super::Tick(Dt);
    const auto* State=GetWorld()->GetGameState();
    if (!State) return;
    const double Age=State->GetServerWorldTimeSeconds()-OpenAt;
    // A late join receives the door pose but never replays old contacts.
    if (bOpeningCue && Age>=0)
    {
        bOpeningCue=false;
        if (Age<.20) PlayContact(true);
    }
    const double Duration=DoorDuration();
    if (bClosingCue && Age>=Duration-.0075)
    {
        bClosingCue=false;
        if (Age<Duration+.2) PlayContact(false);
    }
    const double Alpha=Angle(Age,bPull)/-98.;
    Door->SetRelativeRotation(FRotator(0,-98*Alpha,0));
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
        UE_LOG(LogTemp,Display,TEXT("LOCKER_DOOR time=%.3f angle=%.1f"),Age,-98*Alpha);
#endif
    Door->SetCollisionEnabled(Alpha>0 ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
    if (Age>=Duration) SetActorTickEnabled(false);
}

static APryorsHideLocker* HouseLocker(UWorld* World)
{
    TActorIterator<APryorsHideLocker> It(World);
    return It && It->Body->GetStaticMesh() && It->Door->GetStaticMesh() ? *It : nullptr;
}

bool APryorsCharacter::NearLocker() const
{
    const FVector Offset=GetActorLocation()-APryorsHideLocker::Place();
    return !LockerMoving() && Offset.X<=-70 && Offset.X>=-195 && FMath::Abs(Offset.Y)<86 && Offset.Z>25 && Offset.Z<165 &&
        OnFootNow() && !UseStart && !Patient && !Consuming && !UnlockStart && !ReloadUntil && !Utility &&
        !HasCase() && HouseLocker(GetWorld());
}

void APryorsCharacter::OnRep_InLocker()
{
    if (!HasAuthority() && LockerMoving() && (!Dumpster || LockerAction==5))
    {
        const double Now=Clock();
        LockerStart=LockerAction==4 ? FMath::Clamp(LockerStart,Now-.05,Now) : FMath::Min(LockerStart,Now);
    }
    const bool Locked=bInLocker || LockerMoving();
    if (!Locked && !bLockerLocked) return;
    if (HasAuthority()) bAlwaysRelevant=Locked || GetDefault<APryorsCharacter>()->bAlwaysRelevant;
    const bool InBin=Locked && Dumpster;
    if (InBin && bInLocker)
    {
        SetActorLocation(Dumpster->GetActorLocation()+FVector(0,0,94),false,nullptr,ETeleportType::TeleportPhysics);
        LockerView=FRotator(-12,Dumpster->GetActorRotation().Yaw,0);
    }
    if (bDumpsterLocked && !Locked && !Out() && !Ride)
        SetActorLocation(LockerOutside,false,nullptr,ETeleportType::TeleportPhysics);
    bDumpsterLocked=InBin;
    SetActorHiddenInGame(bInLocker);
    SetActorEnableCollision(!Locked);
    // Replicated movement smoothing otherwise adds the old walking offset to
    // the scripted capsule path, putting the proxy arm beyond the handle.
    if (!HasAuthority() && Locked!=bLockerLocked)
    {
        auto* Move=GetCharacterMovement();
        Move->NetworkSmoothingMode=Locked ? ENetworkSmoothingMode::Disabled : ENetworkSmoothingMode::Exponential;
        Move->bNetworkSmoothingComplete=true;
        if (Move->HasPredictionData_Client())
        {
            auto* Prediction=Move->GetPredictionData_Client_Character();
            Prediction->OriginalMeshTranslationOffset=Prediction->MeshTranslationOffset=FVector::ZeroVector;
            Prediction->OriginalMeshRotationOffset=Prediction->MeshRotationOffset=FQuat::Identity;
        }
        GetMesh()->SetRelativeLocationAndRotation(GetBaseTranslationOffset(),GetBaseRotationOffset());
    }
    if (Locked && !bLockerLocked)
    {
        GetCharacterMovement()->StopMovementImmediately();
        GetCharacterMovement()->DisableMovement();
        StopFire();
        bPressPending=false;
        BurstLeft=0;
        bUseControllerRotationYaw=false;
        if (IsLocallyControlled()) SuspendFieldPointer();
        LockerView=FRotator(-12,InBin ? Dumpster->GetActorRotation().Yaw : 180,0);
    }
    else if (!Locked && !Out() && !Ride)
    {
        GetCharacterMovement()->StopMovementImmediately();
        GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        if (IsLocallyControlled() && !Downed())
        {
            auto* PC=Cast<APryorsPlayerController>(Controller);
            if (PC)
            {
                PC->SetControlRotation(LockerView);
                // Reuse the normal redraw path. Never queue a tap released inside.
                if (!Utility && !bHolstered && !PC->bShowMouseCursor && PryorsKeys::Down(PC,EPryorsAction::Fire))
                {
                    HolsteredModel=DesignIndex();
                    bHeldForRedraw=true;
                }
#if !UE_BUILD_SHIPPING
                if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
                    UE_LOG(LogTemp,Display,TEXT("LOCKER_UNLOCK held=%d age=%.3f frame=%llu"),int32(bHeldForRedraw),Clock()-LockerStart,GFrameCounter);
#endif
            }
        }
    }
    bLockerLocked=Locked;
}

void APryorsCharacter::StartLockerStep(bool Enter,const FVector& Outside)
{
    LockerOutside=Outside;
    LockerFacing=GetActorRotation().Yaw;
    // Only entry buffers the separate lid and character channels.
    LockerStart=Clock()+(Enter && Dumpster ? .15 : 0.);
    LockerAction=Enter ? 4 : 5;
    bInLocker=false;
    if (Enter)
    {
        bLockerStowed=!bHolstered;
        bHolstered=true;
        bAimPose=false;
    }
    OnRep_InLocker();
    ForceNetUpdate();
}

void APryorsCharacter::LockerStep(float Dt)
{
    const bool Enter=LockerAction==4;
    const double Age=Clock()-LockerStart;
    if (Out() || Downed() || Ride || (HasAuthority() && !Controller))
    {
        if (HasAuthority())
        {
            LockerAction=0;
            Dumpster=nullptr;
            if (bLockerStowed) bHolstered=false;
            OnRep_InLocker();
            ForceNetUpdate();
        }
        return;
    }
    if (Dumpster)
    {
        const double T=APryorsDumpster::Phase(Enter,Age);
        const FVector Here=Dumpster->Passage(LockerOutside,T);
        const double Yaw=Dumpster->GetActorRotation().Yaw+180.;
        const double Start=Enter ? LockerFacing : Dumpster->GetActorRotation().Yaw;
        const double Face=Start+FRotator::NormalizeAxis(Yaw-Start)*FMath::SmoothStep(0.,.49,T);
        SetActorLocationAndRotation(Here,FRotator(0,Face,0),false,nullptr,ETeleportType::TeleportPhysics);
        if (!HasAuthority()) GetMesh()->SetRelativeLocationAndRotation(GetBaseTranslationOffset(),GetBaseRotationOffset());
        GetCharacterMovement()->Velocity=T<.50 ?
            (Dumpster->Passage(LockerOutside,T+.01)-Dumpster->Passage(LockerOutside,T-.01))*(Enter ? 50. : -50.*APryorsDumpster::ExitRate) :
            FVector::ZeroVector;
        if (HasAuthority() && !Enter && Age>=APryorsDumpster::ExitTime-APryorsHideLocker::DrawTime && bLockerStowed && bHolstered)
        {
            bHolstered=false;
            ForceNetUpdate();
        }
        TickDrawClock(Dt);
        UpdateRig(Dt);
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
        {
            const FVector Local=Dumpster->GetActorTransform().InverseTransformPosition(Here);
            UE_LOG(LogTemp,Display,TEXT("DUMPSTER_STEP enter=%d local=%d age=%.3f x=%.1f y=%.1f z=%.1f pitch=%.1f"),
                int32(Enter),int32(IsLocallyControlled()),Age,Local.X,Local.Y,Local.Z,APryorsDumpster::LidPitch(T));
        }
#endif
        if (!HasAuthority() || Age<APryorsDumpster::TravelTime(Enter)) return;
        GetCharacterMovement()->StopMovementImmediately();
        LockerAction=0;
        bInLocker=Enter;
        if (!Enter) Dumpster=nullptr;
        OnRep_InLocker();
        ForceNetUpdate();
        return;
    }
    const FVector Inside=APryorsHideLocker::Place()+FVector(0,0,98);
    const FVector Threshold=Inside+FVector(-85,0,0);
    // Clear the jamb before moving sideways to an alternate exit. The door closes independently.
    constexpr double ExitTime=APryorsHideLocker::ExitTime;
    const double Phase=Age;
    const FVector Stance=Inside+FVector(-69,-59,0);
    const FVector Back=Inside+FVector(-106,-58,0);
    const auto Path=[&](double T)
    {
        if (!Enter)
        {
            const double Progress=FMath::SmoothStep(0.,ExitTime,T);
            const double Split=85./(85.+FVector::Dist2D(Threshold,LockerOutside));
            return Progress<Split ? FMath::Lerp(Inside,Threshold,Progress/Split) :
                FMath::Lerp(Threshold,LockerOutside,(Progress-Split)/(1.-Split));
        }
        if (T<.12) return FMath::Lerp(LockerOutside,Stance,FMath::SmoothStep(0.,.12,T));
        const double Pull=T-APryorsHideLocker::Approach;
        if (Pull<.12) return FMath::Lerp(Stance,Back,FMath::SmoothStep(-.005,.13,Pull));
        // One continuous step through the jamb, without stopping on the threshold.
        const double U=FMath::SmoothStep(.12,APryorsHideLocker::PullTravel,Pull);
        return FMath::Lerp(Back,Inside,U)+FVector(0,58.*U*(1.-U),0);
    };
    const FVector Here=Path(Phase);
    const FVector Stride=(Path(Phase+.015)-Path(Phase-.015))/.03;
    const double Start=LockerFacing;
    const double Pull=8.+45.*FMath::SmoothStep(.135,.265,Phase);
    const double Turn=FMath::SmoothStep(0.,.12,Phase);
    const double Facing=!Enter ? 180. : Phase<.265 ? Start+FRotator::NormalizeAxis(Pull-Start)*Turn :
        FMath::Lerp(53.,0.,FMath::SmoothStep(.265,.36,Phase));
    SetActorLocationAndRotation(Here,FRotator(0,Facing,0),false,nullptr,ETeleportType::TeleportPhysics);
    if (!HasAuthority())
        GetMesh()->SetRelativeLocationAndRotation(GetBaseTranslationOffset(),GetBaseRotationOffset());
    GetCharacterMovement()->Velocity=Stride;
    if (HasAuthority() && !Enter && Age>=ExitTime-APryorsHideLocker::DrawTime && bLockerStowed && bHolstered)
    {
        bHolstered=false;
        ForceNetUpdate();
    }
    TickDrawClock(Dt);
    UpdateRig(Dt);
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
        UE_LOG(LogTemp,Display,TEXT("LOCKER_STEP enter=%d local=%d age=%.3f x=%.1f y=%.1f speed=%.1f hidden=%d"),
            int32(Enter),int32(IsLocallyControlled()),Age,Here.X,Here.Y-FPryorsBlock::Origin.Y,Stride.Size2D(),int32(IsHidden()));
#endif
    if (!HasAuthority() || Age<(Enter ? APryorsHideLocker::Passage : ExitTime)) return;
    if (!Enter && bLockerStowed) bHolstered=false;
    GetCharacterMovement()->StopMovementImmediately();
    LockerAction=0;
    bInLocker=Enter && Controller && !Out() && !Downed();
#if !UE_BUILD_SHIPPING
    if (bInLocker && FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
        UE_LOG(LogTemp,Display,TEXT("LOCKER_HIDDEN local=%d age=%.3f"),int32(IsLocallyControlled()),Age);
#endif
    OnRep_InLocker();
    ForceNetUpdate();
}

bool APryorsCharacter::LeaveLocker()
{
    const FVector At=APryorsHideLocker::Place();
    const auto* Capsule=GetCapsuleComponent();
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(LockerExit),false,this);
    for (const FVector& Delta : {FVector(-145,0,0),FVector(-145,-95,0),FVector(-235,0,0),FVector(-235,95,0)})
    {
        const FVector Exit=At+Delta+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+3);
        if (GetWorld()->OverlapBlockingTestByChannel(Exit,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Query)) continue;
        // Practice pawns can ignore the pawn channel. Still leave space for the person checking.
        bool bOccupied=false;
        for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
        {
            if (*It==this || !It->Present()) continue;
            const auto* Other=It->GetCapsuleComponent();
            if (FMath::Abs(It->GetActorLocation().Z-Exit.Z)<Other->GetScaledCapsuleHalfHeight()+Capsule->GetScaledCapsuleHalfHeight() &&
                FVector::Dist2D(It->GetActorLocation(),Exit)<Other->GetScaledCapsuleRadius()+Capsule->GetScaledCapsuleRadius()+2.)
            {
                bOccupied=true;
                break;
            }
        }
        if (bOccupied) continue;
        StartLockerStep(false,Exit);
        return true;
    }
    return false;
}

void APryorsCharacter::ServerLocker_Implementation(uint8 Action)
{
    if (LockerMoving()) return;
    if (!Action) { LockerAction=0; ForceNetUpdate(); return; }
    if (Dumpster)
    {
        if (Action==3 && bInLocker) Dumpster->Use(*this);
        return;
    }
    if (Action==1)
        if (auto* Bin=APryorsDumpster::Nearby(*this)) { Bin->Use(*this); return; }
    if (Action==3 && bInLocker)
    {
        if (LeaveLocker())
        {
            if (auto* Locker=HouseLocker(GetWorld())) Locker->Swing();
        }
        else if (auto* PC=Cast<APryorsPlayerController>(Controller)) PC->CityNotice(TEXT("Exit blocked"),true);
        return;
    }
    if (Action>2 || LockerAction || !NearLocker() || !GetCharacterMovement()->IsMovingOnGround()) return;
    LockerStart=Clock();
    LockerAction=Action;
    ForceNetUpdate();
}

void APryorsCharacter::TickLocker()
{
    if (bInLocker)
    {
        const FVector Centre=Dumpster ? Dumpster->GetActorLocation() : APryorsHideLocker::Place();
        if (!Controller || Out() || Downed() || Ride || FVector::Dist2D(GetActorLocation(),Centre)>55)
        {
            if (Dumpster) LockerOutside=GetActorLocation();
            Dumpster=nullptr;
            bInLocker=false;
            if (bLockerStowed) bHolstered=false;
            OnRep_InLocker();
            ForceNetUpdate();
        }
        return;
    }
    if (!NearLocker() || !GetCharacterMovement()->IsMovingOnGround())
    {
        LockerAction=0;
        ForceNetUpdate();
        return;
    }
    if (Clock()-LockerStart<LockerHold()) return;
    const uint8 Action=LockerAction;
    LockerAction=0;
    ForceNetUpdate();
    auto* PC=Cast<APryorsPlayerController>(Controller);
    auto* Locker=HouseLocker(GetWorld());
    if (!PC || !Locker) return;
    APryorsCharacter* Occupant=nullptr;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
    {
        if (It->LockerMoving() && !It->Dumpster) { PC->CityNotice(TEXT("Locker occupied"),true); return; }
        if (It->bInLocker && !It->Dumpster && It->GetController()) { Occupant=*It; break; }
    }
    if (Clock()-Locker->OpenAt<Locker->DoorDuration()) return;
    if (Action==2)
    {
        Locker->Swing();
        if (!Occupant) PC->CityNotice(TEXT("Locker empty"));
        else if (!Occupant->LeaveLocker()) PC->CityNotice(TEXT("Exit blocked"),true);
    }
    else if (Occupant) PC->CityNotice(TEXT("Locker occupied"),true);
    else
    {
        Locker->Swing(APryorsHideLocker::Approach);
        StartLockerStep(true,GetActorLocation());
    }
}
