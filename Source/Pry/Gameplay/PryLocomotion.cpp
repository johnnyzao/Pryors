#include "PryLocomotion.h"
#include "PryGame.h"
#include "PryBlockShop.h"
#include "PryConnection.h"
#include "PryGlideMotion.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
    const FName ThrustName(TEXT("PryLowThrust"));
    constexpr float SlideSpeed=640.f;
    constexpr float DiveSpeed=590.f;
    constexpr float SlideExitSpeed=175.f;

    void ApplyThrust(UCharacterMovementComponent& Movement,const FVector& Direction,float EntrySpeed,bool bDive)
    {
        auto Thrust=MakeShared<FPryGlideMotion>();
        Thrust->InstanceName=ThrustName;
        Thrust->Direction=Direction;
        Thrust->EntrySpeed=EntrySpeed;
        Thrust->Duration=bDive ? PryLocomotion::DiveSeconds : PryLocomotion::SlideSeconds;
        Thrust->BrakeDelay=bDive ? .13f : .07f;
        Thrust->ExitSpeed=bDive ? PryLocomotion::CrawlSpeed : SlideExitSpeed;
        Thrust->FinishVelocityParams.ClampVelocity=Thrust->ExitSpeed;
        Movement.RemoveRootMotionSource(ThrustName);
        Movement.ApplyRootMotionSource(Thrust);
    }
}

bool APryCharacter::Sliding() const { return PryLocomotion::IsSlide(LowMove.Kind); }

bool APryCharacter::CanUseLowMove() const
{
    return OnFootNow() && !HasCase();
}

float APryCharacter::LowEyeHeight() const
{
    return PryLocomotion::IsFlat(LowMove.Kind) ? 5.f : bIsCrouched ? 29.f : 68.f;
}

bool APryCharacter::SetLowHeight(float HalfHeight)
{
    auto* Move=GetCharacterMovement();
    const float PreviousHeight=Move->GetCrouchedHalfHeight();
    Move->SetCrouchedHalfHeight(HalfHeight);
    Crouch();
    if (!FMath::IsNearlyEqual(GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight(),HalfHeight,.01f))
        Move->Crouch(false);
    if (FMath::IsNearlyEqual(GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight(),HalfHeight,.01f)) return true;
    Move->SetCrouchedHalfHeight(PreviousHeight);
    return false;
}

void APryCharacter::SetLowMove(EPryLowMove Kind, double Now, FVector Direction)
{
    LowMove.Kind=Kind;
    LowMove.Start=Now;
    LowMove.Direction=Direction;
    auto* Move=GetCharacterMovement();
    Move->MaxWalkSpeedCrouched=PryLocomotion::IsFlat(Kind) ? PryLocomotion::CrawlSpeed : PryLocomotion::CrouchSpeed;
    if (HasAuthority()) PublishLowMove();
}

void APryCharacter::PublishLowMove()
{
    NetworkLowMove=LowMove;
    ForceNetUpdate();
}

void APryCharacter::StartDive()
{
    if (const auto* PC=Cast<APryPlayerController>(Controller);
        PC && (PC->SettingsOpen() || PC->MapOpen() || PC->FieldOpen() || PC->Trading())) return;
    if (const auto* Shop=FPryBlockShop::For(*this); Shop && Shop->Open()) return;
    RequestLowMove(Prone() || Diving() ? EPryLowCommand::Recover : EPryLowCommand::Dive);
}

void APryCharacter::RequestLowMove(EPryLowCommand Command)
{
    if (!TryLowMove(Command)) return;
    if (!HasAuthority()) ServerLowMove(Command,++LowMoveRequest);
}

bool APryCharacter::TryLowMove(EPryLowCommand Command)
{
    if (!CanUseLowMove()) return false;
    if (Command==EPryLowCommand::Recover)
    {
        if (bRecoverLow || (!Prone() && !Diving())) return false;
        bRecoverLow=true;
        return true;
    }

    auto* Move=GetCharacterMovement();
    const double Now=Clock();
    if (LowMove.Kind!=EPryLowMove::None || !Move->IsMovingOnGround() || Now<NextLowMove) return false;
    const FVector Velocity=GetVelocity();
    const FVector Direction=Velocity.GetSafeNormal2D();
    const double Speed=Velocity.Size2D();
    if (Command==EPryLowCommand::Slide)
    {
        if (Speed<SlideSpeed || !SetLowHeight(PryLocomotion::CrouchHalfHeight)) return false;
        const double Side=FVector::DotProduct(Direction,GetActorRightVector());
        const auto Kind=FMath::Abs(Side)>.65 && FMath::Abs(Side)>FMath::Abs(FVector::DotProduct(Direction,GetActorForwardVector()))
            ? Side<0 ? EPryLowMove::SlideLeft : EPryLowMove::SlideRight : EPryLowMove::SlideFront;
        SetLowMove(Kind,Now,Direction);
        ApplyThrust(*Move,Direction,Speed,false);
        if (Skid && IsLocallyControlled()) UGameplayStatics::PlaySound2D(this,Skid,.57f);
        return true;
    }
    if (Command!=EPryLowCommand::Dive || !SetLowHeight(PryLocomotion::ProneHalfHeight)) return false;

    if (Speed<DiveSpeed)
    {
        SetLowMove(EPryLowMove::Prone,Now,GetActorForwardVector());
        return true;
    }
    SetLowMove(EPryLowMove::Dive,Now,Direction);
    StopFire();
    bPressPending=false;
    BurstLeft=ServerBurstLeft=0;
    ApplyThrust(*Move,Direction,Speed,true);
    LaunchCharacter(FVector(0,0,158),false,true);
    return true;
}

void APryCharacter::UpdateLowMove()
{
    if (LowMove.Kind==EPryLowMove::None || (!HasAuthority() && !IsLocallyControlled())) return;
    if (!CanUseLowMove())
    {
        ResetLowMove();
        UnCrouch();
        return;
    }

    const double Now=Clock();
    const double Elapsed=Now-LowMove.Start;
    const bool Grounded=GetCharacterMovement()->IsMovingOnGround();
    if (Sliding() && (Elapsed>=PryLocomotion::SlideSeconds || !Grounded))
    {
        GetCharacterMovement()->RemoveRootMotionSource(ThrustName);
        NextLowMove=Now+.24;
        SetLowMove(EPryLowMove::None,Now);
        if (IsLocallyControlled() && !bDuckHeld) UnCrouch();
    }
    if (Diving() && Grounded && Elapsed>=PryLocomotion::DiveSeconds)
        SetLowMove(EPryLowMove::Prone,Now,LowMove.Direction);
    if (Prone() && Grounded && bRecoverLow && SetLowHeight(PryLocomotion::CrouchHalfHeight))
    {
        bRecoverLow=false;
        NextLowMove=Now+.25;
        SetLowMove(EPryLowMove::None,Now);
    }
}

void APryCharacter::ResetLowMove()
{
    bDuckHeld=bRecoverLow=false;
    NextLowMove=0;
    auto* Move=GetCharacterMovement();
    Move->RemoveRootMotionSource(ThrustName);
    Move->SetCrouchedHalfHeight(PryLocomotion::CrouchHalfHeight);
    if (LowMove.Kind!=EPryLowMove::None) SetLowMove(EPryLowMove::None,0);
}

void APryCharacter::ServerLowMove_Implementation(EPryLowCommand Command,uint16 Request)
{
    LowMove.Request=Request;
    if (TryLowMove(Command) && Command==EPryLowCommand::Recover) UpdateLowMove();
    PublishLowMove();
}

void APryCharacter::OnRep_LowMove()
{
    auto* Move=GetCharacterMovement();
    const bool bFlat=PryLocomotion::IsFlat(NetworkLowMove.Kind);
    const float Height=bFlat ? PryLocomotion::ProneHalfHeight : PryLocomotion::CrouchHalfHeight;
    if (IsLocallyControlled())
    {
        // A confirmation for an older command must not undo newer client prediction.
        if (NetworkLowMove.Request!=LowMoveRequest || !CanUseLowMove() || NetworkLowMove.Kind==LowMove.Kind ||
            (Prone() && NetworkLowMove.Kind==EPryLowMove::Dive)) return;
        LowMove=NetworkLowMove;
        if (LowMove.Kind==EPryLowMove::None || Prone()) Move->RemoveRootMotionSource(ThrustName);
        Move->MaxWalkSpeedCrouched=bFlat ? PryLocomotion::CrawlSpeed : PryLocomotion::CrouchSpeed;
        if (LowMove.Kind==EPryLowMove::None)
        {
            bRecoverLow=false;
            if (!bDuckHeld)
            {
                Move->SetCrouchedHalfHeight(Height);
                UnCrouch();
                return;
            }
        }
        SetLowHeight(Height);
        return;
    }
    LowMove=NetworkLowMove;
    Move->SetCrouchedHalfHeight(Height);
    if (bIsCrouched && !FMath::IsNearlyEqual(GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight(),Height,1.f))
        Move->Crouch(true);
}
