#pragma once
#include "PryorsCharacter.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"

namespace PryorsReloadStrideTest
{
    // True asks the character to sprint.
    inline bool Tick(APryorsCharacter& Player)
    {
        static double Start=-1.;
        static bool Sampled=false, Kept=true, Stepped=false, Sprinted=false;
        static FQuat First=FQuat::Identity;
        const double Now=Player.Clock();
        if (Start<0.) Start=Now+2.;
        const double Age=Now-Start;
        if (Age<0.) return false;
        auto* Move=Player.GetCharacterMovement();
        auto* Mesh=Player.GetMesh();
        Player.AddMovementInput(Player.GetActorForwardVector());
        if (Age<.5)
        {
            Player.ReloadUntil=Start+3.2;
            return false;
        }
        // Walk through the first half of the reload and sprint through the second.
        const float Speed=Player.GetVelocity().Size2D();
        if (Age>1.1 && Age<1.85)
        {
            const FQuat Leg=Mesh->GetSocketTransform(TEXT("calf_l"),RTS_ParentBoneSpace).GetRotation();
            if (!Sampled) First=Leg;
            Sampled=true;
            Kept&=Player.ReloadUntil>Now && Speed>PryorsFps::Pace(0)*.95f && FMath::IsNearlyEqual(Move->MaxWalkSpeed,PryorsFps::Pace(0));
            Stepped|=First.AngularDistance(Leg)>.15;
        }
        if (Age>2.9)
        {
            Sprinted=Player.ReloadUntil>Now && Speed>PryorsFps::Pace(1)*.95f;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_RELOAD_STRIDE kept=%d step=%d sprint=%d"),Sampled && Kept,Stepped,Sprinted);
            FPlatformMisc::RequestExit(false);
        }
        return Age>1.9;
    }
}