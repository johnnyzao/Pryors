#pragma once
#include "CoreMinimal.h"

class UStaticMeshComponent;
struct FPryorsCylinder;

// The AWX's bolt sits on the right of the weapon and the right hand works it at the end of the reload and after each shot.
namespace PryorsBolt
{
    inline constexpr int32 Design=3;
    // The knob at rest, in the model's own space (X along the barrel, Y right, Z up).
    inline const FVector Knob(7.48,6.52,6.52);
    // Turns X along the lever's stem, from the knob to the weapon.
    inline const FQuat Stem(-.12427,-.13875,-.65550,.73187);
    // The bolt's transform in the model's own space: lift, pull, push and close.
    FTransform At(double Phase);
    // How far the right hand has left the grip for the knob, 0..1. Over the left shoulder it is the free hand and comes from the magazine.
    double Hand(double Phase,bool bFree=false);
    // After a shot, in seconds since it. The sound's two contacts are the bolt fully back (.79) and closed (1.03).
    // The sound starts at ShotCue and ShotEnd is over before the server can take the next shot.
    // A reload cuts it short: everything goes home together in ShotCut seconds.
    inline constexpr double ShotCue=.50, ShotEnd=1.15, ShotCut=.20;
    struct FShot
    {
        // The lever's lift and pull, the right hand on the knob and how open its fingers are, 0..1.
        double Lift=0., Pull=0., Hand=0., Open=0.;
        // The weapon gives in the hands: roll about the barrel and muzzle up, in degrees. Lean is the head clearing the hand, 0..1.
        double Roll=0., Pitch=0., Lean=0.;
        FTransform Lever() const;
    };
    // Share shrinks it all together.
    FShot Shot(double Seconds,double Share=1.);
}

// The AWX's magazine never leaves the support hand: it pulls the empty one out and lets it fall, takes a full one at the
// belt, pushes it into the well and goes to the fore-end while the right hand works the bolt.
namespace PryorsMag
{
    inline constexpr int32 Design=PryorsBolt::Design;
    // The beats of the reload, 0..1.
    inline constexpr double Grab=.14, Release=.24, AtPouch=.39, Take=.43, Leave=.45, AtWell=.62, Seated=.70, LetGo=.73, Gone=.82;
    // The middle of the magazine at rest, in the model's own space.
    inline const FVector Centre(16.1,0.,-.6);
    // The magazine's middle at the weapon, in the model's space: pulled straight down out of the well and pushed back up into it.
    FTransform Well(double Phase);
    // How far the hand is from the well (0) to the pouch (1).
    double Pouch(double Phase);
    // How far the support hand is on the magazine, 0..1.
    double Hand(double Phase);
}

namespace PryorsReload
{
    // Whether a reload is on screen. The R-880's clock jumps from one shell to the next, so a frame that lands
    // right on the change does not end the gesture.
    bool Running(double Until,double Now,int32 Design);
}

// The R-880 takes one shell per cycle through the gate under the receiver. The support hand leaves the fore-end,
// fetches the shell at the belt and thumbs it into the tube. The end of a cycle is the start of the next one.
namespace PryorsPump
{
    inline constexpr int32 Design=2;
    // The beats of a cycle, 0..1.
    inline constexpr double AtPouch=.36, Take=.40, Leave=.42, AtGate=.74, Seated=.92;
    // After the last shell, in seconds: back to the fore-end and, if it was empty, one stroke of the pump.
    inline constexpr double Return=.18, Stroke=.386;
    // After a shot, in seconds: past the automatic reload, which starts at .22 and closes with its own stroke, and over before the next shot at .72.
    inline constexpr double ShotWait=.28, ShotStroke=.386;
    // The approved take of the pump knocks twice, .208 s apart: with the fore-end back and closed again. This is when it starts, a frame early for the way to the speakers.
    inline constexpr double Cue(double Wait,double Length) { return Wait+.46*Length-.187; }
    // Where the hand holds the shell at the gate, in the model's space. X runs from the brass to the nose.
    FTransform Gate(double Phase);
    // The shell itself: in the hand up to the gate, then up into the tube.
    FTransform Shell(double Phase);
    // How far the hand is from the gate (0) to the pouch (1).
    double Pouch(double Phase);
    inline bool ShellShown(double Phase) { return Phase>=Take && Phase<.97; }
    // How far back the fore-end is, in centimetres, that many seconds after the last shell or, with its own times, after a shot.
    // Seven would touch the barrel's collar.
    double Back(double Seconds,double Wait=Return,double Length=Stroke);
}

// The GR-12 swaps its drum. From empty it starts a little sooner, to leave room for the charging handle on the left.
// The beats are the contacts of the two approved takes.
namespace PryorsDrum
{
    inline constexpr int32 Design=6;
    struct FBeats { double Pull, Release, Reappear, Lift, Seat; };
    const FBeats& Beats(bool bEmpty);
    // How far back the charging handle is, in centimetres.
    double Handle(double Phase);
    // Where the drum is against its place in the model, on the way out and back in.
    FTransform Pose(double Phase,bool bEmpty);
    // The middle of the hold on the straight magazine of the levels that bring one, X up along it.
    FTransform Box();
    // How far the support hand has closed on the drum and on the handle, 0..1.
    // Without the handle to work, the hand stays on the drum until the clip brings its own past it.
    double Hand(double Phase,bool bEmpty,bool bHandle);
    double HandleHand(double Phase,bool bEmpty);
}

// Cosmetic layers. The authoritative timers never wait for the presentation.
struct FPryorsReloadView
{
    void Update(UStaticMeshComponent& Model,int32 Design,float Phase,bool bEmpty=false);
    bool UpdateZingut(UStaticMeshComponent& Model,float Phase,float Dt,int32 Rounds,double Shot,bool bNear=true);
    int32 ZingutSlices() const;
    bool UpdateGetaway(UStaticMeshComponent& Model,float Phase,float Dt,int32 Rounds,double Shot,bool bNear=true,bool bDisplay=false);
    int32 GetawayFrame() const;
    bool Showing() const { return LastPhase>=0; }
    // The R-38's reload: the body moves the parts with the hands. Made on first use, also where nothing is drawn.
    FPryorsCylinder& Cylinder();
private:
    TSharedPtr<FPryorsCylinder> Wheel;
    TSharedPtr<struct FPryorsZingut> Finish;
    TSharedPtr<struct FPryorsGetaway> Movie;
    void ClearFinish(UStaticMeshComponent& Model);
    void PoseLayers(UStaticMeshComponent& Model,int32 Design,float Phase,bool bEmpty);
    TWeakObjectPtr<UStaticMeshComponent> Fixed,Piece,Loose,Insert,Brass,Spare,Style;
    FTransform StyleBind=FTransform::Identity;
    FTransform DropStart=FTransform::Identity;
    FVector DropVelocity=FVector::ZeroVector, DropSpin=FVector::ZeroVector;
    double DropFloor=0.;
    int32 Current=INDEX_NONE;
    TWeakObjectPtr<const UStaticMesh> LevelMesh; // The level model these parts belong to.
    float LastPhase=-1;
};
