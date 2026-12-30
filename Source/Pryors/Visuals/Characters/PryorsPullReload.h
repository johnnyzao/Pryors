#pragma once

#include "CoreMinimal.h"

struct FReferenceSkeleton;

// The end of a magazine reload: the support hand carries the new magazine into the well, pulls the charging handle and
// lets it go, and returns to the weapon. It goes over the finished arms of the frame. The server only says when
// (ReloadUntil). Times are seconds of the reload at its base length; a faster level runs the same gesture quicker.
namespace PryorsPull
{
    inline constexpr int32 Fingers=19;

    // The hand in the model's space and its fingers in the order of FingerNames, each turned against its parent.
    struct FHand { double At[7]; double Turn[Fingers][4]; };

    struct FGesture
    {
        int32 Design;
        double Length;
        // The hand takes the magazine, is under the well, leaves it, holds the handle, starts and ends the pull, lets go, is home.
        double Take, Under, Off, On, Back, Stop, Let, Home;
        // When the magazine shows, starts to rise and is seated, as shares of the reload.
        double Shown, Rise, Seat;
        // How far the handle or the slide comes back, how far under the well the magazine is first held, how many degrees the
        // fingers open to come back around the weapon, and the moment a pistol stops rising and waits low for its slide (0: never).
        double Pull, Below, Open, Wait;
        // The thumb keeps its place until the hand is home.
        bool bCalmThumb;
        // The middle of the magazine.
        FVector Centre;
        // Where the hand passes, in the model's space: leaving the magazine, half way, before the handle, letting go, going back.
        FVector Leave, Half, Before, Loose, Return;
        // On the magazine, open beside it and on the handle: Raven, then Hush.
        const FHand* Hands[2];
    };

    // Null when this weapon has no pull of its own.
    const FGesture* Of(int32 Design);

    // The share of the body's reload to show at this share of the clock: a pistol stays low until its slide is let go.
    double Body(const FGesture& Gesture,double Phase);

    // How far back the handle is, in centimetres.
    double Handle(const FGesture& Gesture,double Seconds);

    struct FState
    {
        const FGesture* Gesture=nullptr;
        double Until=0., Seconds=0., Share=0.;
        bool bRight=false, bStarted=false;
        // The hand carries the magazine, that is here in the held model's space.
        bool bCarries=false;
        FTransform Magazine=FTransform::Identity;
        // The hand as it let go of a slide, in the space of the pose.
        FTransform Released=FTransform::Identity;
        bool bReleased=false;
        // Where the hand was when the gesture took it, and in the last frame, for the left hand and in the model's space.
        FTransform From=FTransform::Identity, Last=FTransform::Identity;
        FQuat FromFingers[Fingers], LastFingers[Fingers];
        double LastCalm=0.;
        // Eases the hand in when the gesture is met half way.
        double Enter=1.;
    };

    // Reads the clock of the reload. Without bFree the gesture ends and the hand eases to the pose; without bArms it stops at once.
    void Update(FState& State,int32 Design,double Until,double Now,double Span,bool bRight,bool bFree,bool bArms,double Dt);

    // Weapon is the held model in the space of the pose. True when it moved the arm.
    bool Apply(FState& State,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,bool bRaven);
}
