#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class APryorsFieldCache;
class UStaticMeshComponent;

// One shelf on its way into the open sack. Every client works out its own.
struct FPryorsShelfSweep;

// The middle of the loot gesture when a whole shelf goes at once: the clip stretches the arm out, the hand takes an open
// sack along the boards, and the clip throws it over the shoulder. The objects that fly are the ones on the boards.
// The mathematics are in PryorsSweepSolver.inl.
namespace PryorsShelfSweep
{
    // Seconds before the sack appears in the hand.
    constexpr double Appears=.1;

    // Places in the order they are emptied. The shelf leaves these objects to the gesture for at least Seconds.
    TSharedPtr<FPryorsShelfSweep> Make(APryorsCharacter& Runner,APryorsFieldCache& Shelf,const TArray<uint8>& Places,double Wait);
    // The gesture begins now, with this free hand.
    void Begin(FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,bool bMirror);
    double Seconds(const FPryorsShelfSweep& Sweep);
    // Time of the clip after T seconds of gesture. It waits while the hand is at the boards.
    double ClipTime(const FPryorsShelfSweep& Sweep,double T);
    // Every frame, also when nobody sees the runner.
    void Tend(FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,double T,float Dt);
    // The shelf shows again what it still holds.
    void GiveBack(FPryorsShelfSweep& Sweep);
    // Torso and free arm over the clip. Turned is the heading of the body in degrees.
    void Apply(TArrayView<FTransform> Pose,const FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,double T,double Turned,double Weight);
    // The sack and the objects in the air, on the finished pose. Flight is where the clip has the sack once thrown.
    void Place(TArrayView<const FTransform> Pose,const FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,
        double T,double Turned,const FVector& Flight,UStaticMeshComponent& Sack);
}
