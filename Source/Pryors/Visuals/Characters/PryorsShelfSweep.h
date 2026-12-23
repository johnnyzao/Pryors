#pragma once

#include "CoreMinimal.h"
#include "UObject/WeakObjectPtr.h"

class APryorsCharacter;
class APryorsFieldCache;
class UStaticMesh;
class UStaticMeshComponent;

// One shelf on its way into the open sack. Every client works out its own.
struct FPryorsShelfSweep;

// One object of a pile: its mesh and where its centre lies in the world. A piece that shows it already lends its own part.
struct FPryorsPileItem
{
    TWeakObjectPtr<UStaticMesh> Mesh;
    TWeakObjectPtr<UStaticMeshComponent> Part;
    FTransform Home;
};

// The middle of the loot gesture when a whole shelf goes at once: the clip stretches the arm out, the hand takes an open
// sack along the boards, and the clip throws it over the shoulder. The objects that fly are the ones on the boards.
// A pile goes without the sack: one slow drag of the open hand over it, and the loot flies over the free shoulder into the
// backpack. The mathematics are in PryorsSweepSolver.inl and PryorsDragSolver.inl.
namespace PryorsShelfSweep
{
    // Seconds before the sack appears in the hand.
    constexpr double Appears=.1;

    // Places in the order they are emptied. The shelf leaves these objects to the gesture for at least Seconds.
    TSharedPtr<FPryorsShelfSweep> Make(APryorsCharacter& Runner,APryorsFieldCache& Shelf,const TArray<uint8>& Places,double Wait);
    // A pile in the order it leaves. Shelf is the piece of furniture that shows it, if any.
    TSharedPtr<FPryorsShelfSweep> MakePile(TArray<FPryorsPileItem> Items,APryorsFieldCache* Shelf,const TArray<uint8>& Places);
    bool IsPile(const FPryorsShelfSweep& Sweep);
    // The relaxed hand of the clip, for the drag: fifteen finger turns relative to their parents, left hand.
    void Open(FPryorsShelfSweep& Sweep,TFunctionRef<FQuat(FName Bone)> Turn);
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
    // The loot in the air over the finished pose. Carried is where the clip has its object, Mouth the open backpack.
    void PlacePile(TArrayView<const FTransform> Pose,FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,
        double T,double Turned,const FVector& Carried,const FVector& Mouth);
    // The sack and the objects in the air, on the finished pose. Flight is where the clip has the sack once thrown.
    void Place(TArrayView<const FTransform> Pose,const FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,
        double T,double Turned,const FVector& Flight,UStaticMeshComponent& Sack);
}
