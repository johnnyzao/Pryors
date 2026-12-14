#include "PryLocomotion.h"
#include "PryGame.h"
#include "PryGlideMotion.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
    const FName ThrustName(TEXT("PryLowThrust"));
    constexpr float MinSlideEntrySpeed=640.f;
    constexpr float SlideExitSpeed=175.f;

    void ApplyThrust(UCharacterMovementComponent& Movement,const FVector& Direction,float EntrySpeed)
    {
        auto Thrust=MakeShared<FPryGlideMotion>();
        Thrust->InstanceName=ThrustName;
        Thrust->Direction=Direction;
        Thrust->EntrySpeed=EntrySpeed;
        Thrust->Duration=PryLocomotion::SlideSeconds;
        Thrust->BrakeDelay=.07f;
        Thrust->ExitSpeed=SlideExitSpeed;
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
    return bIsCrouched ? 29.f : 68.f;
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

void APryCharacter::SetLowMove(EPryLowMove Kind, double Now)
{
    LowMove.Kind=Kind;
    LowMove.Start=Now;
    if (HasAuthority()) PublishLowMove();
}

void APryCharacter::PublishLowMove()
{
    NetworkLowMove=LowMove;
    ForceNetUpdate();
}

bool APryCharacter::TrySlide()
{
    if (!CanUseLowMove()) return false;
    auto* Move=GetCharacterMovement();
    const double Now=Clock();
    if (LowMove.Kind!=EPryLowMove::None || !Move->IsMovingOnGround() || Now<NextLowMove) return false;
    const FVector Velocity=GetVelocity();
    const FVector Direction=Velocity.GetSafeNormal2D();
    const double Speed=Velocity.Size2D();
    if (Move->MaxWalkSpeed<MinSlideEntrySpeed || Speed<MinSlideEntrySpeed || !SetLowHeight(PryLocomotion::CrouchHalfHeight)) return false;
    // Sprint rotates the body towards travel. Classify the slide in the same
    // yaw-only frame as movement input, including on the authoritative server.
    const FRotationMatrix Heading(FRotator(0,GetControlRotation().Yaw,0));
    const double Side=FVector::DotProduct(Direction,Heading.GetUnitAxis(EAxis::Y));
    const auto Kind=FMath::Abs(Side)>.65 && FMath::Abs(Side)>FMath::Abs(FVector::DotProduct(Direction,Heading.GetUnitAxis(EAxis::X)))
        ? Side<0 ? EPryLowMove::SlideLeft : EPryLowMove::SlideRight : EPryLowMove::SlideFront;
    SetLowMove(Kind,Now);
    ApplyThrust(*Move,Direction,Speed);
    if (IsLocallyControlled()) FootAudio.Play(this,FPryFootAudio::Slide);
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
}

void APryCharacter::ResetLowMove()
{
    bDuckHeld=false;
    NextLowMove=0;
    auto* Move=GetCharacterMovement();
    Move->RemoveRootMotionSource(ThrustName);
    Move->SetCrouchedHalfHeight(PryLocomotion::CrouchHalfHeight);
    if (LowMove.Kind!=EPryLowMove::None) SetLowMove(EPryLowMove::None,0);
}

void APryCharacter::ServerLowMove_Implementation(uint16 Request)
{
    LowMove.Request=Request;
    TrySlide();
    PublishLowMove();
}

void APryCharacter::OnRep_LowMove()
{
    auto* Move=GetCharacterMovement();
    if (IsLocallyControlled())
    {
        // A confirmation for an older command must not undo newer client prediction.
        if (NetworkLowMove.Request!=LowMoveRequest || !CanUseLowMove() || NetworkLowMove.Kind==LowMove.Kind) return;
        LowMove=NetworkLowMove;
        if (LowMove.Kind==EPryLowMove::None) Move->RemoveRootMotionSource(ThrustName);
        if (LowMove.Kind==EPryLowMove::None)
        {
            if (!bDuckHeld)
            {
                UnCrouch();
                return;
            }
        }
        SetLowHeight(PryLocomotion::CrouchHalfHeight);
        return;
    }
    LowMove=NetworkLowMove;
    Move->SetCrouchedHalfHeight(PryLocomotion::CrouchHalfHeight);
    if (bIsCrouched && !FMath::IsNearlyEqual(GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight(),PryLocomotion::CrouchHalfHeight,1.f))
        Move->Crouch(true);
}
