#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class USkeletalMesh;

// The free fist through the glass of a display. The server says when and where (UnlockStart, UnlockEnd, UnlockAt and
// UnlockGlass, the furniture model); every machine keeps its own copy of the gesture.
struct FPryorsSmash
{
    double Start=-1,End=0;
    // The replicated start this copy answers, so an interrupted gesture never starts twice.
    double Seen=0;
    // When it was let go, and the second of the clip the arm stays on while it leaves.
    double Cut=-1,Held=0;
    int32 Model=0;
    // The free arm is the right one.
    bool bMirror=false;
    // The free arm and the torso belong to the glass.
    bool bOwns=false;
    float Weight=0.f,Low=0.f,Legs=0.f;
    // Centimetres the body goes back from where the runner stands (forward when negative), the share that is in, and its seconds.
    float Step=0.f,StepIn=0.f,StepSeconds=.3f;
};

namespace PryorsSmash
{
    // Recorded by Tools/Atelier/BakeSmash.mjs in Motion/Smash.bin, from the approved study «A» of the fist.
    // The weapon never leaves the hand, and the robbery follows at once with its own gesture.
    // Shorter waits have no room for the arm to swing back.
    constexpr double Shortest=.72;

    void Update(APryorsCharacter& Runner,float Dt);
    bool Active(const APryorsCharacter& Runner);
    // Degrees between the way to the blow and the way the body faces, so that the fist meets the glass square.
    double Lead(const FVector& Way,bool bMirror);
    // Over the finished pose of the game. Turned is the facing that was added to it, in degrees.
    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner,double Turned);
}
