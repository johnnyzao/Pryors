#pragma once
#include "CoreMinimal.h"
#include "PryorsLocomotion.h"

class APryorsCharacter;
class USkeletalMesh;
struct FReferenceSkeleton;

// Sampled in the order of the approved Gesture 11 gallery.
namespace Gesture11
{
    enum EClip : int32
    {
        Idle, Walk, Run, Sprint, Back, Left, Right, Crouch, LowWalk, LowLeft, LowRight,
        Jump=14, Fall, Glide, StartStop, TurnLeft, TurnRight,
        DiagonalLeft, DiagonalRight, Climb, RunBack=24, Land, FullJump, RunningJump, SlotCount
    };
    // IDs 11–13 and 23 were retired. Keep existing gallery IDs and replay commands stable.
    inline constexpr int32 Count=SlotCount-4;
    inline constexpr bool IsClip(int32 Id) { return Id>=0 && Id<SlotCount && Id!=23 && (Id<11 || Id>13); }
}

struct FPryorsMotionPlayer
{
    // Facing is the visible yaw. Strafing keeps the body on the view; otherwise it runs along its path.
    // A mirrored (left-handed) body plays the opposite side, because the whole pose is reflected later.
    // Body is the one drawn: 0 Raven, 1 Hush. Hands is what the right hand carries: 0 nothing, 1 a long gun, 2 a pistol.
    // Arms is the weapon the arms carry over the stride, which a draw brings in and a holster takes out before or after
    // the legs change. Shown is false while none of it can be seen. Design is the weapon the arms carry.
    struct FStance { double Facing=0.; bool Strafing=true, Mirrored=false, FreeHands=false; int32 Body=0, Hands=0, Arms=0; bool Shown=true, BeltClear=false; int32 Design=INDEX_NONE; };
    static bool GroundedForPose(const APryorsCharacter& Actor);
    void Update(const APryorsCharacter& Actor, float Dt, const FStance& Stance);
    // Torso, neck and arms of the sampled gait, blended over an equipped pose. Joints is how far the joints also
    // leave the equipped clip's offsets for the body's own, which empty hands use. Open is the share of that for
    // the fingers of the weapon hand, 0 while they hold it.
    void ApplyUpper(const FReferenceSkeleton& Ref, TArrayView<FTransform> Pose, double Weight, double Joints=0., double Open=0.) const;
    // Both arms of the armed walk, run and sprint over the pose, from the collars to the hands.
    void ApplyCarry(const FReferenceSkeleton& Ref, TArrayView<FTransform> Pose, double Left, double Right) const;
    // How far the arms carry the weapon as the stride and the stand do, over any other pose, and how far the support hand belongs on
    // the handguard. The sprint and the pistol leave that hand to the arm swing.
    double Carry() const { return FMath::SmoothStep(0.,1.,CarryShare); }
    double Support() const { return FMath::SmoothStep(0.,1.,SupportShare); }
    // Seconds the arms take between two holds, for every layer that changes with them, and how far both arms turn up
    // about the shoulders, in degrees.
    double HoldSpan() const { return CarrySpan; }
    double Rise() const { return CarryRise; }
    // How far a long gun is on the still hold of the sprint and the jump (PryorsLeapHold), which has no use for the places of
    // the other strides,
    // and the move that takes the weapon round the forearm between the two. False without one.
    double LeapShare() const { return FMath::SmoothStep(0.,1.,LeapHeld); }
    bool LeapWay(double (&Move)[7]) const;
    // Normalized stride, shared with the free arm. Negative outside the gaits.
    bool CrouchStudy() const;
    double Stride() const;
#if !UE_BUILD_SHIPPING
    void LayerCarry(const FReferenceSkeleton& Ref,TArrayView<FTransform> Pose,double Weight) const;
#endif
    bool Sample(const USkeletalMesh& Mesh);
    bool Apply(const USkeletalMesh& Mesh, TArrayView<FTransform> Pose, bool FreeHands, double Floor);
    void ApplySwim(const USkeletalMesh& Mesh,TArrayView<FTransform> Pose,double Facing);
    bool bStudy=false;
    double BackwardLow=0.;
    int32 Clip() const { return Current; }
    // Pace of the weapon's hold: 2 the run, 3 the sprint, less for the rest. A jump keeps the one it left the ground at.
    int32 ArmPace() const;
    double ClipTime() const { return Time; }
    double BlendAge() const { return Blend; }
    double Seconds() const { return Time; }
private:
    double SwimWeight=0., SwimForward=0., SwimClock=0., SwimYaw=0.;
    int32 SwimBody=0;
    TArray<FTransform> FloatPose, StrokePose;
    TWeakObjectPtr<const USkeletalMesh> SwimHandMesh;
    TArray<int32> SwimFingers;
    TWeakObjectPtr<const USkeletalMesh> Skeleton;
    TArray<int32> Indices;
    TArray<FTransform> Previous, Local;
    int32 Current=INDEX_NONE, Pelvis=INDEX_NONE, Spine=INDEX_NONE;
    // The gait being left keeps running under the cross-fade, so the feet never stop for a frame.
    int32 Leaving=INDEX_NONE;
    double LeavingTime=0.;
    // Which body and hands the walk, run and sprint are sampled for (Gesture11::FStrideBank), or the set of the
    // aimed steps (FStepBank) or of the jump (FLeapBank).
    int32 Variant=INDEX_NONE, LeavingVariant=INDEX_NONE;
    // The armed arms keep playing while their share fades, so stopping never freezes them.
    TArray<FTransform> CarryPose, CarryFrom;
    int32 CarryClip=INDEX_NONE, CarryVariant=INDEX_NONE;
    bool bAside=false;
    double CarryTime=0., CarryBlend=.16, CarrySpan=.16, CarryShare=0., SupportShare=0.;
    // CarryFrom holds poses until the first sample of a blend turns it into the difference to the new hold.
    bool bCarryLive=false, bCarryOffset=false;
    // This blend goes into the sprint or out of it.
    bool bCarryDash=false;
    double CarryRise=0.;
    double LeapHeld=0.;
    int32 LeapDesign=INDEX_NONE, LeapBody=0, LeapPace=0;
    // It reached that hold and is on its way back to the stride's.
    bool bLeapBack=false;
    // The pace the jump left the ground at, and whether the steps are the fast ones.
    int32 Leap=INDEX_NONE;
    bool bFastSteps=false;
    // The run and the fast steps are at the pace of the longer ones (Gesture11::FWideBank and FStepBank::Wide).
    bool bWideRun=false;
    int32 Wanted=INDEX_NONE;
    double Held=0.;
    // Seconds since it left the ground.
    double AirTime=0.;
    double Time=0., Blend=0., LastYaw=0.;
    bool bGroundClip=false, bLeavingGround=false;
    bool bFalling=false, bRunningJump=false, bReady=false, bRaw=false;
    // Salto A/B: the alternative air clips are on, and this fall passed jump speed.
    bool bAlt=false, bDropped=false;
};
