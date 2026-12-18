#include "PryorsLocomotion.h"
#include "PryorsCharacter.h"
#include "PryorsGlideMotion.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
    const FName ThrustName(TEXT("PryorsLowThrust"));
    constexpr float MinSlideEntrySpeed=640.f;
    constexpr float SlideExitSpeed=175.f;

    void ApplyThrust(UCharacterMovementComponent& Movement,const FVector& Direction,float EntrySpeed)
    {
        auto Thrust=MakeShared<FPryorsGlideMotion>();
        Thrust->InstanceName=ThrustName;
        Thrust->Direction=Direction;
        Thrust->EntrySpeed=EntrySpeed;
        Thrust->Duration=PryorsLocomotion::SlideSeconds;
        Thrust->BrakeDelay=.07f;
        Thrust->ExitSpeed=SlideExitSpeed;
        Thrust->FinishVelocityParams.ClampVelocity=Thrust->ExitSpeed;
        Movement.RemoveRootMotionSource(ThrustName);
        Movement.ApplyRootMotionSource(Thrust);
    }
}

bool APryorsCharacter::Sliding() const { return PryorsLocomotion::IsSlide(LowMove.Kind); }

bool APryorsCharacter::CanUseLowMove() const
{
    return OnFootNow() && !HasCase();
}

float APryorsCharacter::LowEyeHeight() const
{
    return bIsCrouched ? 29.f : 68.f;
}

bool APryorsCharacter::SetLowHeight(float HalfHeight)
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

void APryorsCharacter::SetLowMove(EPryorsLowMove Kind, double Now)
{
    LowMove.Kind=Kind;
    LowMove.Start=Now;
    if (HasAuthority()) PublishLowMove();
}

void APryorsCharacter::PublishLowMove()
{
    NetworkLowMove=LowMove;
    ForceNetUpdate();
}

bool APryorsCharacter::TrySlide()
{
    if (!CanUseLowMove()) return false;
    auto* Move=GetCharacterMovement();
    const double Now=Clock();
    if (LowMove.Kind!=EPryorsLowMove::None || !Move->IsMovingOnGround() || Now<NextLowMove) return false;
    const FVector Velocity=GetVelocity();
    const FVector Direction=Velocity.GetSafeNormal2D();
    const double Speed=Velocity.Size2D();
    if (Move->MaxWalkSpeed<MinSlideEntrySpeed || Speed<MinSlideEntrySpeed || !SetLowHeight(PryorsLocomotion::CrouchHalfHeight)) return false;
    // Sprint rotates the body towards travel. Classify the slide in the same
    // yaw-only frame as movement input, including on the authoritative server.
    const FRotationMatrix Heading(FRotator(0,GetControlRotation().Yaw,0));
    const double Side=FVector::DotProduct(Direction,Heading.GetUnitAxis(EAxis::Y));
    const auto Kind=FMath::Abs(Side)>.65 && FMath::Abs(Side)>FMath::Abs(FVector::DotProduct(Direction,Heading.GetUnitAxis(EAxis::X)))
        ? Side<0 ? EPryorsLowMove::SlideLeft : EPryorsLowMove::SlideRight : EPryorsLowMove::SlideFront;
    SetLowMove(Kind,Now);
    ApplyThrust(*Move,Direction,Speed);
    if (IsLocallyControlled()) FootAudio.Play(this,FPryorsFootAudio::Slide);
    return true;
}

void APryorsCharacter::UpdateLowMove()
{
    if (LowMove.Kind==EPryorsLowMove::None || (!HasAuthority() && !IsLocallyControlled())) return;
    if (!CanUseLowMove())
    {
        ResetLowMove();
        UnCrouch();
        return;
    }

    const double Now=Clock();
    const double Elapsed=Now-LowMove.Start;
    const bool Grounded=GetCharacterMovement()->IsMovingOnGround();
    if (Sliding() && (Elapsed>=PryorsLocomotion::SlideSeconds || !Grounded))
    {
        GetCharacterMovement()->RemoveRootMotionSource(ThrustName);
        NextLowMove=Now+.24;
        SetLowMove(EPryorsLowMove::None,Now);
        if (IsLocallyControlled() && !bDuckHeld) UnCrouch();
    }
}

void APryorsCharacter::ResetLowMove()
{
    bDuckHeld=false;
    NextLowMove=0;
    auto* Move=GetCharacterMovement();
    Move->RemoveRootMotionSource(ThrustName);
    Move->SetCrouchedHalfHeight(PryorsLocomotion::CrouchHalfHeight);
    if (LowMove.Kind!=EPryorsLowMove::None) SetLowMove(EPryorsLowMove::None,0);
}

void APryorsCharacter::ServerLowMove_Implementation(uint16 Request)
{
    LowMove.Request=Request;
    TrySlide();
    PublishLowMove();
}

void APryorsCharacter::OnRep_LowMove()
{
    auto* Move=GetCharacterMovement();
    if (IsLocallyControlled())
    {
        // A confirmation for an older command must not undo newer client prediction.
        if (NetworkLowMove.Request!=LowMoveRequest || !CanUseLowMove() || NetworkLowMove.Kind==LowMove.Kind) return;
        LowMove=NetworkLowMove;
        if (LowMove.Kind==EPryorsLowMove::None) Move->RemoveRootMotionSource(ThrustName);
        if (LowMove.Kind==EPryorsLowMove::None)
        {
            if (!bDuckHeld)
            {
                UnCrouch();
                return;
            }
        }
        SetLowHeight(PryorsLocomotion::CrouchHalfHeight);
        return;
    }
    LowMove=NetworkLowMove;
    Move->SetCrouchedHalfHeight(PryorsLocomotion::CrouchHalfHeight);
    if (bIsCrouched && !FMath::IsNearlyEqual(GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight(),PryorsLocomotion::CrouchHalfHeight,1.f))
        Move->Crouch(true);
}
