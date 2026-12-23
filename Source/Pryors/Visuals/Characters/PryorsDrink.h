#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class USkeletalMesh;
class UStaticMeshComponent;

// ADREX or ORVEX on its way to the mouth. Read from the replicated use, so every client draws its own.
struct FPryorsDrink
{
    double Start=-1,End=0;
    uint8 Item=0;
    // The weapon was in the left hand when it began, so the right one drinks.
    bool bMirror=false;
    // The free hand belongs to the vial. A shot, a reload or a grenade takes it back for a while.
    bool bOwns=false;
    float Weight=0.f;
    bool bVial=false,bCap=false;
    TWeakObjectPtr<UStaticMeshComponent> Vial,Liquid,Cap;
    // The spat cap, in the world.
    double Spat=-1;
    FTransform CapFrom;
    FVector CapSpeed=FVector::ZeroVector,CapAxis=FVector::UpVector;
    double CapFloor=0;
};

namespace PryorsDrink
{
    void Update(APryorsCharacter& Runner,float Dt);
    // The pose changes from the first frame of the use until the last, and while the hand goes back after a cancelled one.
    bool Active(const APryorsCharacter& Runner);
    // Over the finished pose of the game, which Turned degrees of facing were added to.
    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner,double Turned);
}
