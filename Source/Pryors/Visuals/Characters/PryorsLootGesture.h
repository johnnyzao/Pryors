#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class UAudioComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FReferenceSkeleton;

// What the free hand of a runner is collecting. Every client draws its own.
struct FPryorsLootReach
{
    double Start=-1,Cancelled=-1,Heard=0;
    int32 Strokes=1;
    float Table=0.f;         // Crouched at a table: the hand goes over its top.
    float Legs=1.f,Crouch=0.f;
    bool bMirror=false;      // The weapon is in the left hand, so the right one collects.
    bool bFree=false;        // No weapon in the hands.
    bool bPile=false,bGold=false;
    TWeakObjectPtr<UAudioComponent> Rustle;
    // Sound of what each stroke takes (ESound in PryorsLootGesture.cpp). The last one still rings out after the gesture.
    TArray<uint8,TInlineAllocator<8>> Takes;
    TWeakObjectPtr<UAudioComponent> Taken;
    // The gesture still on screen when this one began. It goes on underneath until the hand has reached again.
    TSharedPtr<FPryorsLootReach> Before;
};

namespace PryorsLootGesture
{
    // One gesture for all loot. The empty hand reaches, sweeps back past the hip and shuts under the end of the bag, once for
    // every few objects. Nothing flies: an object leaves its place as the hand gets there (PryorsLootReveal::LeaveAt).
    // Tools/Atelier/BakeCollect.mjs records it.

    // Model of an inventory item. Items without one stand as a tied sack.
    // Bottles come in five shapes, chosen by the place they stand in.
    UStaticMesh* Model(uint8 Kind,int32 Count,const FVector& At=FVector::ZeroVector);
    // Bottles, tins and boxes with a label on the front.
    constexpr bool IsGoods(uint8 Kind) { return Kind==112 || Kind==113 || Kind==114 || Kind==119; }
    // Puts the portrait and the name of its owner on the cover of a police file. Without them it keeps the silhouette.
    void Print(UStaticMeshComponent& Paper,int32 Folder);
    // Turn that lays the long side of the object along X.
    FQuat Turn(const UStaticMesh& Mesh);

    // More loot during the gesture adds strokes to it. Kinds holds the first object of each stroke, for its sound:
    // zero for decoration. Without them the gesture is silent.
    void Play(APryorsCharacter& Runner,int32 Items=1,TConstArrayView<uint8> Kinds={});
    // The hand is still at work, so more loot is one more stroke. Later it reaches again from where it is.
    bool GoesOn(const APryorsCharacter& Runner);
    // Loot in plain sight, taken only while the runner stands still, with its own sound.
    void PlayPile(APryorsCharacter& Runner,int32 Items,bool bGold);
    // Slow enough to take a pile.
    bool Stands(const APryorsCharacter& Runner);
    void Cancel(APryorsCharacter& Runner);
    void Update(APryorsCharacter& Runner,float Dt);
    // From 0 to 1, negative outside a gesture.
    double Phase(const APryorsCharacter& Runner);
    // How far the bag swings away from the elbow, from 0 to 1, and a small give with every stroke.
    struct FBag { double Swing=0,Give=0; };
    FBag Bag(const APryorsCharacter& Runner);
    // Over the finished pose. The other arm keeps its own pose over the moving chest, with a weapon or empty.
    void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const APryorsCharacter& Runner);
}
