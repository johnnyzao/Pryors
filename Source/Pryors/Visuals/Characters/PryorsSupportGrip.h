#pragma once

#include "CoreMinimal.h"
#include "PryorsWeaponDesigns.h"

struct FReferenceSkeleton;

namespace PryorsSupportGrip
{
    // Orient the lower link from the elbow hinge during IK, before placing the palm.
    FQuat ElbowFrame(const FReferenceSkeleton& Ref,int32 Hand,const FVector& Upper,const FVector& Lower,
        const FQuat& Animated,double Roll,double Weight);
    void Contacts(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,double Aim,bool bRight,bool bRaven,double Weight,double Supported=0.);
    // The K trials' own holds (PryorsTrialHands.inl): both wrists and every finger, last of all. The weapon stays.
    // Raised 0 carries it upright in the firing hand alone, 1 aims it with both.
    // Where the support hand of a trial is on its weapon while it is carried low, kept through the way to the sights.
    struct FLowHand { int32 Design=INDEX_NONE; bool bLeft=false; FTransform At; };
    void Own(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,double Raised,double Low,bool bLeftShoulder,bool bRaven,double Weight,
        double Borrowed,float& Near,float Dt,float& Held,FLowHand& Kept);
    // The hands of the standard weapons over the strides (PryorsCarryHands.inl), last of all like Own. The weapon stays.
    // Firing and Support are the shares of each hand, Back how far a sliding fore-end has come back in centimetres.
    void Carry(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,double Firing,double Support,double Back,bool bLeftShoulder,bool bRaven);
    // The weapon may still be corrected after Own. Puts the support hand back where it was on it. Held 0 leaves it free.
    void Rejoin(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& OnWeapon,
        const FTransform& Weapon,bool bRight,double Held);
    void LongGun(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,double Weight,bool bRight,bool bRaven);
    // Fit the supporting palm around the firing hand without moving the barrel.
    void Pistol(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,double Weight,bool bRight,bool bRaven);
    // Grips on moving parts of the GR-12, to use as Design. Weapon is then where that part took the model.
    // Shell is the R-880's cartridge between the fingertips; Weapon is then the shell itself, nose along X.
    // Mag is the AWX's magazine from below; Weapon is then the middle of the magazine. Handle is the end of its bolt, for a free right hand.
    // Synthetic part grips follow the complete weapon range. No overlap with K trials.
    inline constexpr int32 Drum=WeaponDesigns::Count, DrumHandle=Drum+1, Shell=Drum+2, Mag=Drum+3, Handle=Drum+4;
    // The same knob between shots, with the weapon on the right shoulder and on the left.
    inline constexpr int32 KnobRight=Drum+5, KnobLeft=Drum+6, LockerBar=Drum+7;
    // The GR-12's straight magazine of twelve. Weapon is then PryorsDrum::Box where the magazine is.
    inline constexpr int32 Box=Drum+8;
    inline constexpr bool HasHandguard(int32 Design) { return Design>=0 && Design<WeaponDesigns::Count && !WeaponDesigns::IsPistol(Design); }
    // Closes the left hand round the handguard of Design held at Weapon (component space) on any body.
    // bRight closes the right hand instead, for a weapon held on the left shoulder. Weight 0..1. False when the design has no handguard grip.
    // Back takes the grip that many centimetres towards the stock, with a sliding fore-end.
    // Away bows the way out of the hand by that many centimetres, clear of the near side.
    // Lift turns the arm that many degrees about its own length, so the forearm twists less.
    // Carried is 1 while a long gun is carried low through the walk and the run, and 0 at the shoulder.
    // Leap is 1 while the jump hold already places the support elbow naturally, suppressing the inward carry swing.
    // Miss receives how far the weapon would have to come back for the arm to reach, in centimetres.
    bool Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,int32 Design,double Weight,bool bRight=false,double Back=0.,double Away=0.,double Lift=0.,double* Miss=nullptr,bool bRaven=false,double Carried=0.,double Leap=0.);
    // Moves the hand that holds the weapon from where the shared pose has it to a stock without a pistol grip, and
    // closes its fingers there. Fist is where that hand would hold the model at Weapon (both in component space).
    void Stock(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,const FTransform& Fist,
        double Weight,bool bRight);
    // Takes the right fist off the grip to a bolt knob at Knob (model space), rolled over by Roll degrees.
    // Weapon is where the model is; Fist is where the right hand would hold that model (both in component space).
    void Bolt(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,const FTransform& Fist,
        const FVector& Knob,double Roll,double Weight);
    // After is negative outside the return from a completed reload. Passing tracks the free hand on the shot bolt.
    void LowAWX(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        bool bRight,bool bRavenHands,double Lean,double Focus,double Phase,double After,double Passing);
    // Shares the turn of a finished hand with its forearm, so the wrist keeps its width.
    void ReleaseArms(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,TConstArrayView<FTransform> Displayed,double Dt);
    void SweepHands(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        const FVector& Pivot,const FQuat& Turn,bool bRight);
    void ClearStock(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
        int32 Design,bool bRight,bool bRaven,double Weight,double Passage);
    FQuat StockTurn(TConstArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FReferenceSkeleton& Skin,
        const FTransform& Weapon,int32 Design,bool bRight,bool Planted,TConstArrayView<FTransform> Displayed,double Dt);
    // Firm is how much this hand carries a long gun over a stride: the forearm stays on its side and the weapon still.
    // JumpOut (0..1) smoothly removes inward elbow swing on the support arm during a jump so the elbow never snaps or enters the ribs.
    void SettleArm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FReferenceSkeleton& Skin,
        bool bRight,FQuat& Previous,double Dt,bool StockSide,bool SmoothSupport,
        TConstArrayView<FTransform> Displayed,double FrameTime,double Firm=0.,double JumpOut=0.);
    void Forearm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Weight,bool bRight);
    // Shares the turn again where the two twist bones went opposite ways round. Turn is what the frame before had, in radians.
    bool ForearmApart(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,double& Turn);
    // Straightens the wrist of the firing hand behind the sights: the elbow swings in under the shoulder and the hand
    // turns on the grip, with the index finger on the trigger. Weapon (component space) and Design say what it holds; the model must not follow the hand.
    void Relax(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,int32 Design,double Weight,bool bRight);
    // Moves a hand by Offset (component space) as it is turned, with the elbow in its own plane.
    void Shift(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FVector& Offset,bool bRight);
}
