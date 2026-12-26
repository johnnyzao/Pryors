#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class USkeletalMesh;
class UStaticMeshComponent;
class USplineMeshComponent;

// The Terminal plugged into the device on the gate pillar while the player hacks it. Only on the machine of that player:
// nothing here is replicated, and the hack itself never depends on it.
struct FPryorsHackGesture
{
    // Back: the hands left the Terminal and the weapon is on its way to them.
    enum class EStep : uint8 { None, In, Hold, Out, Back };
    EStep Step=EStep::None;
    // What the hands show: a part of the clip and the second in it. A gesture cut short stays on its last one.
    EStep Part=EStep::In;
    double Age=0;
    // Seconds on the keys, since the last press, since the hands left, and waited for the feet.
    double Loop=0,Tapped=1,Since=0,Wait=0,Begun=0;
    bool bLeave=false,bCut=false,bShot=false;
    // The weapon is on its way out of the hand, or the hands belong to the Terminal.
    bool bStow=false,bHands=false;
    // A weapon was in the hand when it began.
    bool bGun=false;
    float Weight=0.f;
    FTransform Device=FTransform::Identity;
    // How far the right hand stayed from its place on the plug in the last pose, in cm.
    float Miss=0.f;
    // Terminal and plug.
    TWeakObjectPtr<UStaticMeshComponent> Tools[2];
    TWeakObjectPtr<USplineMeshComponent> Cable;
};

namespace PryorsHackGesture
{
    // Recorded by Tools/Atelier/BakeHack.mjs in Motion/Hack.bin, from the study approved on 25 December 2026.
    // Seconds of the way in: the weapon away, the Terminal taken and in front, the plug taken, before the socket, in it and let
    // go, and the hand on the keys. The hold lasts as long as the hack.
    constexpr double Stow=.28,Grab=.42,Front=.84,Grip=1.02,Before=1.28,Plug=1.4,Let=1.48,Keys=1.86;
    // Seconds of the way out: the hand on the plug, out, let go, and the Terminal in the pocket as the draw starts.
    constexpr double OutTake=.32,OutPull=.44,OutLet=.52,OutDraw=.7;
    // The device: its front is +X and the viewer's left +Y. Mouth of the socket, its depth, and where the player stands.
    const FVector Socket(12.2,10.,6.5);
    constexpr double Depth=1.3;
    const FVector2D Stand(69.2,18.);

    // Takes the player the last steps to the device and plugs the Terminal in. False when the hands or the body are not free, or
    // it is too far: the hack then goes on without the gesture.
    bool Begin(APryorsCharacter& Runner,const FTransform& Device);
    // One press of the hack: the finger goes down on the key.
    void Tap(APryorsCharacter& Runner);
    // The way out: the plug comes out, the Terminal goes to the pocket and the weapon comes back.
    void Finish(APryorsCharacter& Runner);
    // At once: the Terminal is gone and the weapon comes back. A shot, a hit, death or walking away.
    void Cancel(APryorsCharacter& Runner);
    // Still on the way to the keys, so the dial waits. False without a gesture.
    bool Arriving(const APryorsCharacter& Runner);
    // The hand is on the keys.
    bool Ready(const APryorsCharacter& Runner);
    // From the stow to the end of the draw.
    bool Busy(const APryorsCharacter& Runner);

    void Update(APryorsCharacter& Runner,float Dt);
    // The pose differs from the game's.
    bool Active(const APryorsCharacter& Runner);
    // Over the finished pose of the game. Turned is the facing that was added to it, in degrees.
    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner,double Turned);
}
