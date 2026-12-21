#include "PryorsLocomotion.h"
#include "PryorsCharacter.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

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
