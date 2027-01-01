#pragma once

#include "CoreMinimal.h"

struct FReferenceSkeleton;

// The whole exchange of a reload, drawn over the finished arms of the frame: the support arm, the elbow of the firing arm and
// the magazine or the shells in the hand. The clips are baked by Tools/Atelier/BakeReload.py. The weapon, the trunk and the
// firing hand are never moved, and the server only says when (ReloadUntil).
namespace PryorsReloadClip
{
    inline constexpr int32 Fingers=19;

    // Which take of the weapon.
    enum EVariant { Usual=0, Paired=1, PairedLeft=2, Straight=2, Empty=1, EmptyLeft=4 };
    // bOwn: this level has a magazine of its own shape.
    int32 Variant(int32 Design,bool bOwn,bool bEmpty,bool bLeftShoulder);
    bool Has(int32 Design);

    // Shares of the reload at which the old magazine leaves the hand and the new one is seen. False without a clip.
    bool Window(int32 Design,int32 Variant,double& Out,double& In);

    struct FInput
    {
        int32 Design=INDEX_NONE, Variant=0;
        double Until=0., Now=0., Span=1., Dt=0.;
        // The hand that works is the right one, over the left shoulder. Cross fades it all while the body changes shoulder.
        bool bRight=false;
        double Cross=1.;
        // The share of the reload at which something else needs the hand (the handle, the bolt). 0: the clip's own way home.
        // The R-880 has it in seconds after the last shell.
        double Leave=0.;
        // Nothing else has the hands. Without arms it stops at once.
        bool bFree=false, bArms=false;
        // A shot sends the hand home sooner.
        bool bShot=false;
        // The R-880: how many shells went in before this one, how far this one is, whether another follows, seconds since the last.
        int32 Shell=0;
        double Cycle=0., Since=-1.;
        bool bAnother=false;
    };

    // One moment of a clip, told for the left hand.
    struct FSample
    {
        FTransform Hand=FTransform::Identity;
        FQuat Finger[Fingers];
        FQuat Collar=FQuat::Identity;
        // Where the elbow points, the turn of the wrist and the turn the shoulder cannot take: support arm, firing arm.
        FVector Pole[2]={FVector::ZeroVector,FVector::ZeroVector};
        double Turn[2]={0.,0.}, Extra[2]={0.,0.};
        // How much the hand answers to the weapon, and not to the body.
        double Held=0.;
    };

    struct FState
    {
        int32 Design=INDEX_NONE, Variant=0;
        double Until=0., Phase=0., Span=1.;
        bool bRight=false, bAnother=false, bPair=false;
        // How much of the gesture is on: it comes in from the pose, is cut from where it was, or jumps to another part.
        double Enter=0., Elbow=0., Share=0., Join=1.;
        // The pump: seconds since the start, where the hand was then from the pelvis, and how much of Travel it needs.
        double Age=0., Afar=0.;
        FVector Start=FVector::ZeroVector;
        // How much of it the hand and the elbows showed last.
        double Weight=0., Turn=0., Cross=1., Leave=0.;
        bool bCut=false, bShown=false, bRolled=false;
        // How far each bone of the arms is from the turn it had in the pose, about itself.
        double Rolls[2][8]={}, Sway[2]={0.,0.};
        FQuat Way=FQuat::Identity;
        FSample Last, From;
        // The magazine, or the two shells, in the held model's space.
        FTransform Part[2]={FTransform::Identity,FTransform::Identity};
        bool bPart[2]={false,false};
        // The old magazine as it leaves the hand, in the space of the pose: cm/s, and radians per second about each axis.
        FVector Speed=FVector::ZeroVector, Spin=FVector::ZeroVector;
        bool Active() const { return Design!=INDEX_NONE && Share>0.; }
        bool Running() const { return Active() && !bCut; }
    };

    void Update(FState& State,const FInput& In);

    // Weapon is the held model in the space of the pose and Low the crouch of the body. True when it moved the arms.
    bool Apply(FState& State,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,double Low,bool bRaven);

    // How far the elbow of each arm has been brought round, in radians, and how much of it is on.
    struct FRelief
    {
        double Around[2]={0.,0.}, Share[2]={0.,0.}, Rolls[2][8]={}, Sway[2]={0.,0.};
    };
    // The same rule for a pose without a reload: an elbow only bends. Where the finished arm twists there, or bends the wrong
    // way, the elbow goes round the line from the shoulder to the hand until the shoulder and the forearm can take the turn.
    // Shoulders, hands and weapon stay. An arm within its limits is left as it was. True when it moved an arm.
    // Under: centimetres each elbow, left and right, has to stay lower than that.
    bool Relieve(FRelief& State,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,bool bRaven,bool bHolding,double Dt,FVector2D Under=FVector2D::ZeroVector);

    struct FSteady
    {
        FVector Way[2]={FVector::ZeroVector,FVector::ZeroVector}, Side[2]={FVector::ZeroVector,FVector::ZeroVector};
        double Left[2]={0.,0.}, Held[2]={0.,0.};
        bool Busy() const { return Left[0]!=0. || Left[1]!=0.; }
    };
    // While a reload lasts, no elbow goes round its arm faster than an elbow can: what is left to go is made up in the next
    // frames. Shoulders and hands stay. True when it moved an arm.
    bool Steady(FSteady& State,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,bool bRaven,bool bReloading,double Dt);

    // What an arm shows of its pose while the weapon goes down: the side of the elbow, the roll of its bones beside that side,
    // what the wrist turns against the forearm, and the turns still to be unwound.
    struct FCalm
    {
        FVector Way[2]={FVector::ZeroVector,FVector::ZeroVector}, Side[2]={FVector::ZeroVector,FVector::ZeroVector};
        double Left[2]={0.,0.}, Roll[2][6]={}, Held[2]={0.,0.}, Slip[2]={0.,0.};
        bool bOn[2]={false,false};
        bool Busy() const { return bOn[0] || bOn[1]; }
    };
    // Lowering the weapon pulls the support arm almost straight. Its elbow then says little about the side it bends to, could go
    // right round the arm between two frames, and folded all at once when the hand came back. Share of 1: near its full reach the
    // arm gives up to 3 % in length and stays bent. bLimited: no bone goes round its arm faster than an arm can, and the less it
    // is bent the less it follows. Shoulders and hands stay. True when it moved an arm.
    bool Calm(FCalm& State,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,bool bRaven,double Share,bool bLimited,double Dt);
}
