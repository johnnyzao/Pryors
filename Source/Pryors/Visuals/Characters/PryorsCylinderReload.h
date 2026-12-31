#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"

class APryorsCharacter;
class UPryorsBodyMesh;
class UStaticMeshComponent;

// The R-38's reload: the cylinder swings out, six empty cases fall and six rounds go in at once. The server only says when
// (ReloadUntil). Every machine draws the arms, the weapon and the parts over the finished pose of the frame.
struct FPryorsCylinder
{
    static bool Loads(int32 Design);

    struct FHold
    {
        UStaticMeshComponent* Weapon=nullptr;
        // The pose has the weapon in the hand, with nothing else to do.
        bool bHeld=false;
        bool bRaven=false;
        // Left shoulder, sights and crouch of the pose, 0..1.
        double Mirror=0., Aim=0., Low=0.;
        // The facing added to the pose, in degrees.
        double Turned=0.;
        float Dt=0.f;
    };
    // The only call of the body, on the finished arms.
    void Apply(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,APryorsCharacter& Runner,const FHold& Hold);
    // The body smooths its arms from the pose it showed last. While the gesture covers it, that is the pose underneath,
    // or the arms would chase the gesture and come back late.
    TConstArrayView<FTransform> Under(TConstArrayView<FTransform> Displayed) const;
    // The view lends the cylinder and the rounds while they are apart from the whole weapon.
    void Show(UStaticMeshComponent& Weapon,UStaticMeshComponent& InDrum,UStaticMeshComponent& InRounds);
    void Hide();
    // The body has the six rounds in its hand, here in the model's space.
    void Carry(const FTransform& Six);
    ~FPryorsCylinder();

private:
    struct FSpent
    {
        TWeakObjectPtr<UStaticMeshComponent> Part;
        // Below 0 it is still in its chamber.
        double Start=-1.;
        FVector At=FVector::ZeroVector, Speed=FVector::ZeroVector, Axis=FVector::ForwardVector;
        FQuat Turn=FQuat::Identity;
        double Floor=0., Spin=0.;
        bool bGone=false, bHeard=false;
        TWeakObjectPtr<const APryorsCharacter> Runner;
    };
    void Cases(APryorsCharacter& Runner,UStaticMeshComponent& Weapon,double U,double Seconds,double Degrees);
    bool Fall(float Dt);
    void Place(FSpent& Case,int32 Index,double Age);

    TWeakObjectPtr<UStaticMeshComponent> Drum, Rounds;
    FSpent Spent[6];
    FTSTicker::FDelegateHandle Ticker;
    double Seen=0., Phase=-1., Pull=0.;
    float Share=0.f;
    bool bShown=false, bLeft=false;
    // The upper body of the last frame of the gesture, to leave it without a jump when it is cut short.
    TArray<FQuat> Last;
    TArray<FTransform> Below;
    uint64 Covered=0;
};
