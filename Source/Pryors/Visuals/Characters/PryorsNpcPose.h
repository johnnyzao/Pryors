#pragma once

#include "CoreMinimal.h"

class AActor;
class USkeletalMeshComponent;
class USkeletalMesh;
class UStaticMeshComponent;

// Compositional, deterministic NPC pose state for PRYORS world/lobby NPCs.
// Separates base posture, independent hand/object contacts, gaze and interruptible reaction beats.
enum class EPryorsNpcReaction : uint8
{
    None,
    Dismiss,   // Closed counter / refusal wave
    Receive,   // Acknowledging an item placed on the counter (e.g. Ada's shoes)
    Warn       // Looking towards a disturbance and gesturing to stop (e.g. popcorn overflow)
};

struct FPryorsNpcPose
{
    bool bActive=false;
    TWeakObjectPtr<USkeletalMeshComponent> VanBody;
    // Counter/desk surface geometry in component space (+Y forward, +X left, +Z up, in cm).
    float CounterHeight=102.f;
    float CounterNearY=39.f;
    // Resting position of the interactive counter prop in component space (cm).
    FVector PropRest=FVector(-18.f,47.f,102.f);
    TWeakObjectPtr<UStaticMeshComponent> Prop;

    // Continuous compositional routine clock (seconds).
    double Clock=0.;
    // Smoothed player gaze in component space (degrees: yaw around +Z, pitch up/down) and 0..1 weight.
    float GazeYaw=0.f;
    float GazePitch=0.f;
    float GazeWeight=0.f;

    // Interruptible reaction beat.
    EPryorsNpcReaction Reaction=EPryorsNpcReaction::None;
    float ReactionTime=0.f;
    float ReactionDuration=0.f;
    FVector ReactionTargetLocal=FVector::ZeroVector;
    bool bHasReactionTarget=false;

    // Update routine clock, gaze tracking and reaction timers on the game thread.
    void Update(float Dt,const FVector& PlayerEyeWorld,const FTransform& ComponentToWorld,bool bPlayerValid);
    // Trigger an interruptible reaction beat, optionally focusing on a world point (e.g. shoes or popcorn).
    void Trigger(EPryorsNpcReaction Kind,float Duration,const FVector* FocusWorld=nullptr,const FTransform* ComponentToWorld=nullptr);
};

namespace PryorsNpcPose
{
    void SpawnReceiver(AActor& Owner,const FVector& CounterTop);
    // Applies the compositional NPC layers over the evaluated base idle pose in component space.
    void Apply(TArrayView<FTransform> Pose,const USkeletalMesh& Mesh,FPryorsNpcPose& State);
}
