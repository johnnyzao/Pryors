#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class USkeletalMesh;

// The glass of a display, struck with the weapon in the hands or, without one, with the free fist. The server says when,
// where and with what (UnlockStart, UnlockEnd, UnlockAt and UnlockGlass); every machine keeps its own copy of the gesture.
struct FPryorsSmash
{
    double Start=-1,End=0;
    // The replicated start this copy answers, so an interrupted gesture never starts twice.
    double Seen=0;
    // When it was let go, and the second of the clip the arm stays on while it leaves.
    double Cut=-1,Held=0;
    int32 Model=0;
    // The design that strikes. None for the fist.
    int32 Weapon=INDEX_NONE;
    // The weapon in the hand that holds it, as the blow was recorded, and how much of that is in.
    FTransform Grip;
    float GripIn=0.f;
    // The free arm is the right one.
    bool bMirror=false;
    // The free arm and the torso belong to the glass.
    bool bOwns=false;
    // Combat weapon strike (PryorsWeaponStrike) sharing Strike.bin without the step to a glass display.
    bool bCombat=false;
    float Weight=0.f,Low=0.f,Legs=0.f;
    // Centimetres the body goes back from where the runner stands (forward when negative), the share that is in, and its seconds.
    float Step=0.f,StepIn=0.f,StepSeconds=.3f;
};

namespace PryorsSmash
{
    // Recorded by Tools/Atelier/BakeSmash.mjs in Motion/Smash.bin, from the approved study «A» of the fist.
    // The blows with the weapon are recorded by Tools/Atelier/BakeStrike.mjs in Motion/Strike.bin: seven of them, shared by
    // the thirteen weapons. The weapon never leaves the hand, and the robbery follows at once with its own gesture.
    // Shorter waits have no room for the arm to swing back.
    constexpr double Shortest=.72;
    // UnlockGlass is the furniture model, with this bit when the weapon strikes.
    constexpr uint8 Armed=128;

    // Server: whether the weapon in the hands strikes the glass at At. It needs room behind for the longer blow.
    bool Strikes(const APryorsCharacter& Runner,int32 Model,const FVector& At);
    void Update(APryorsCharacter& Runner,float Dt);
    bool Active(const APryorsCharacter& Runner);
    // Degrees between the way to the blow and the way the body faces, so that the fist meets the glass square.
    // The weapon strikes straight ahead.
    double Lead(const FVector& Way,bool bMirror,uint8 Glass);
    // Over the finished pose of the game. Turned is the facing that was added to it, in degrees.
    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner,double Turned);
    // The weapon in the hand that holds it, on its way between the hold of the game (Live) and the one of the blow.
    FTransform Hold(const APryorsCharacter& Runner,const FTransform& Live);
#if !UE_BUILD_SHIPPING
    // Capture-only switch to reproduce the previous 15:19 long-gun combat pose for before/after comparisons.
    extern bool bCombatBefore;
#endif
}
