#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class USkeletalMesh;
struct FReferenceSkeleton;
class UStaticMeshComponent;

// The weapon's way round the side as it is shown, in degrees of the shoulder. A gesture that is let go, started again or
// taken by a shot changes curve, and the arm goes on from the angle on screen instead of jumping.
struct FPryorsAside
{
    double Shown=0,Left=0,From=0,Span=1;
    bool bRejoin=false;
    void Rejoin(double At,double Seconds) { bRejoin=true; From=At; Span=Seconds; }
    void Follow(double Curve,double Now)
    {
        if (bRejoin) Left=Shown-Curve;
        bRejoin=false;
        Shown=Curve+Left*(1.-FMath::SmoothStep(0.,Span,Now-From));
    }
    bool Gone() const { return FMath::Abs(Shown)<.01; }
};

// The pick and the tension wrench on a locked piece of loot. The server says when and where (UnlockStart, UnlockEnd,
// UnlockAt); every machine keeps its own copy of the gesture.
struct FPryorsUnlock
{
    // The stow starts at Start, after the short step back that a body against the piece needs first. The wait began at Begin.
    double Start=-1,End=0,Begin=0;
    // The replicated start this copy answers, so an interrupted gesture never starts twice.
    double Seen=0;
    // When it was let go, and the second of the clip the hands stay on while they leave.
    double Cut=-1,Held=0;
    bool bShot=false;
    // The weapon is on its way out of the hand, or the hands belong to the lock.
    bool bStow=false,bHands=false;
    // A weapon was in the hand when it began.
    bool bGun=false;
    // A long gun, which goes round the side. A pistol already hangs by the thigh, clear of the piece.
    bool bSwing=false;
    float Weight=0.f,Low=0.f;
    FPryorsAside Aside;
    // Centimetres the body steps back and the hips lean on top of it, and how much of each is in.
    float Step=0.f,Lean=0.f,StepIn=0.f,LeanIn=0.f;
    double Heard=-1,PinAt=-1;
    uint8 LastTake[3]={};
    TWeakObjectPtr<UStaticMeshComponent> Tools[3];
};

namespace PryorsUnlock
{
    // Recorded by Tools/Atelier/BakeUnlock.mjs in Motion/Unlock.bin, from the approved study «Duas mãos».
    // The weapon leaves in Stow, the hands work, and the draw starts Return seconds before the piece opens.
    constexpr double Stow=.28,Return=.2;
    // Shorter waits have no room for the hands to arrive and leave.
    constexpr double Shortest=.95;

    void Update(APryorsCharacter& Runner,float Dt);
    // The pose differs from the game's: the hands on the lock, or the weapon going round the side.
    bool Active(const APryorsCharacter& Runner);
    // From the centre of the body to the nearest thing along Way, up to Reach.
    double Gap(const APryorsCharacter& Runner,const FVector& Way,double Reach);
    // Over the finished pose of the game.
    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner);

    // The weapon round the side, shared with the Terminal (PryorsHackGesture.cpp): degrees of the shoulder after S seconds
    // of the stow or D of the draw, and that angle on the arms. Left is how much of the hold is mirrored.
    bool Swings(const APryorsCharacter& Runner);
    double AsideOut(double S,bool bLow);
    double AsideBack(double D,bool bLow);
    void Turn(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,int32 Joint,const FQuat& By);
    void TurnAside(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const int32 (&Arms)[2][4],double Way,double Left);
}
