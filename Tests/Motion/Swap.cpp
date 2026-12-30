// A weapon drawn, put away and swapped for another, over the strides: the inventory's gesture, FPryorsMotionPlayer, the layers
// of UPryorsBodyMesh that join them and the last layers of the arms. All of it is the game's own text, cut by cut.py. Only
// what it asks of the engine and of the runner is here and in ArmLayers.cpp.
// Swap skeleton.bin body shoulder <sequences -> one line for each frame. See Tests/weapon_swap.py.
#define UE_BUILD_SHIPPING 1
#define UE_INV_SQRT_2 .70710678118654752
#define PRYORS_WHOLE_MOTION
#include <array>
#include <atomic>
#include <cstdlib>
#include <iostream>
#include <memory>
#include "PoseMath.h"
#include "Engine.inl"
#include "ArmLayers.cpp"
namespace PryorsConsume { inline bool RepairGASP() { return false; } }
#include "Player.inl"
void FPryorsMotionPlayer::ApplySwim(const USkeletalMesh&,TArrayView<FTransform>,double) {}
#include "Cadence.inl"
#include "Draw.inl"
#include "Hold.inl"
// Only standing and before the strides were sampled do these have a share.
namespace PryorsReady
{
    template<class... T> void ApplyUp(T&&...) {}
    template<class... T> void ClearStock(T&&...) {}
}
namespace PryorsCarryLayers { template<class T> double WeightFor(T&&) { return 0.; } }

struct FSwapBody:UPryorsBodyMesh
{
    struct FSocket { FName BoneName="hand_r"; FTransform GetSocketLocalTransform() const { return FTransform::Identity; } } Socket;
    struct FSkin
    {
        const USkeletalMesh* Of; const FSocket* At;
        const FReferenceSkeleton& GetRefSkeleton() const { return Of->R; }
        const FSocket* FindSocket(const FName&) const { return At; }
    };
    float RunWeight=0.f, RunPhase=0.f, StrideSupport=0.f, LastSpeed=0.f, AimWeight=0.f, ShootRecoil=0.f, CarryHands=0.f;
    double Tick=1./60.;
    FPryorsArmChange SwapArm;
    bool bShown=true;
    FQuat AimGrip;
    struct FClip { bool Get() const { return true; } } ShootClip;
    static constexpr struct { const TCHAR *Upper,*Lower,*End; } Arms[]={{"upperarm_l","lowerarm_l","hand_l"},{"upperarm_r","lowerarm_r","hand_r"}};
    bool ShowsWeapon() const { return bShown; }
    double SprintShare() const { return FMath::SmoothStep(0.,1.,double(CarrySprint)); }
    double FacingOffset() const { return 0.; }
    bool IsStrafing() const { return false; }
    double GetPosition() const { return 0.; }
    const FSwapBody* GetWorld() const { return this; }
    double GetDeltaSeconds() const { return Tick; }

    void Stride(float Speed,float Dt)
    {
        PoseDelta=Dt;
        RoomStride(Dt);
        const float RunTarget=FMath::SmoothStep(188.f,268.f,Speed);
        RunWeight=FMath::Lerp(RunWeight,RunTarget,1.f-float(FMath::Exp(-22.f*Dt)));
        RunPhase=float(FMath::Frac(RunPhase+PryorsLocomotion::Cadence(Speed)*Dt));
    }
    void RoomStride(float Dt)
    {
#include "Pace.inl"
    }
    void SetUpCarry(bool bWant,float Dt)
    {
#include "Raise.inl"
    }
    // The pose of the body up to the mirror.
    void Compose()
    {
        const auto* Runner=Owner;
        const FSkin Skin{UPryorsBodyMesh::Mesh,&Socket};
        const FSkin* Mesh=&Skin;
        const bool bOutside=true, bLoot=false, LowCarry=true;
        const double LowTorso=0.;
        const TArray<FTransform> LowRestPose;
        const auto LowLean=[](const auto&,const auto&) { return 0.; };
        Edited.SetNum(Mesh->Of->R.GetNum());
        for (int32 I=0;I<Edited.Num();++I) Edited[I]=FAnimationRuntime::GetComponentSpaceTransformRefPose(Mesh->Of->R,I);
        const bool bSampled=Motion.Apply(*UPryorsBodyMesh::Mesh,Edited,bMotionFree,0.);
        const double Upper=bMotionFree ? 0. : 1.;
        if (Upper>0.)
        {
#include "Upper.inl"
        }
        const float UpHold=float(FMath::SmoothStep(0.,1.,double(UpLinear)));
        float HoldWeight=0.f;
#define USkeletalMeshSocket FSocket
#include "Compose.inl"
#undef USkeletalMeshSocket
    }
};

// Where APryorsCharacter::UpdateLowPose decides what the legs, the torso and the arms carry.
struct FSwapRunner:APryorsCharacter
{
    FSwapBody Whole;
    void Choose(float Dt)
    {
        auto* Body=&Whole;
        const double Facing=0.;
#include "Stance.inl"
        Body->Stride(float(Velocity.Size2D()),Dt);
    }
};

int main(int,char** Args)
{
    FIn In{std::ifstream(Args[1],std::ios::binary)};
    const int32 Who=std::atoi(Args[2]);
    const bool Mirrored=std::atoi(Args[3])>0;
    const int32 Bones=In.Whole();
    USkeletalMesh Driver, Skins[2];
    auto& Ref=Driver.R;
    for (int32 I=0;I<Bones;++I) { Ref.Names.Add(In.Text()); Ref.Par.Add(In.Whole()); Ref.Map[Ref.Names[I].S]=I; }
    for (int32 I=0;I<Bones;++I) Ref.Bind.Add(In.Place());
    for (auto& Skin:Skins)
    {
        Skin.R=Ref;
        for (int32 I=0;I<Bones;++I) Skin.R.Bind[I]=In.Place();
    }
    FTransform Grips[WeaponDesigns::Count];
    for (auto& Grip:Grips) Grip=In.Place();
    TArray<int32> Partner;
    for (int32 I=0;I<Bones;++I) Partner.Add(In.Whole());
    TArray<FTransform> Still;
    for (int32 I=0;I<Bones;++I) Still.Add(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,I));
    const int32 Right=Ref.FindBoneIndex("hand_r"), Left=Ref.FindBoneIndex("hand_l"), Hold=Mirrored ? Left : Right;

    std::string Line;
    for (int32 Sequence=0;std::getline(std::cin,Line);++Sequence)
    {
        struct FStep { double At=0., Speed=0.; int Design=0; };
        std::vector<FStep> Steps;
        for (size_t At=Line.find(';');At!=std::string::npos;At=Line.find(';',At+1))
        {
            FStep S;
            std::sscanf(Line.c_str()+At+1,"%lf,%lf,%d",&S.At,&S.Speed,&S.Design);
            Steps.push_back(S);
        }
        auto Owned=std::make_unique<FSwapRunner>();
        auto& Runner=*Owned;
        auto& Body=Runner.Whole;
        UStaticMeshComponent Gun;
        Body.Owner=&Runner;
        Body.Mesh=&Driver;
        Body.Worn.Skin=&Skins[Who];
        Body.Children.Add(&Body.Worn);
        Body.bRavenHands=!Who;
        Body.Throw.bHush=Who;
        Body.MirrorWeight=Mirrored ? 1.f : 0.f;
        Body.GripBone=Right;
        constexpr double Dt=1./60.;
        size_t Step=0;
        double Speed=Steps[0].Speed;
        // Out of sight the stride settles first.
        for (double Now=-1.2;Now<Steps.back().At;Now+=Dt)
        {
            while (Step+1<Steps.size() && Now>=Steps[Step+1].At) ++Step;
            Speed+=FMath::Clamp(Steps[Step].Speed-Speed,-2600.*Dt,2600.*Dt);
            Runner.Now=100.+Now;
            Runner.Velocity=FVector(0,Speed,0);
            const int32 Wanted=Steps[Step].Design;
            if (Wanted>=0) Runner.Design=Wanted;
            Runner.bHolstered=Wanted<0;
            auto& Draw=Body.HandGesture;
            Draw.Tick(Wanted,Dt);
            Body.bMotionFree=Wanted<0 && !Draw.Active();
            Runner.Choose(float(Dt));
            Body.SetUpCarry(Wanted>=0,float(Dt));
            const int32 World=Draw.Model==INDEX_NONE ? Runner.Design : Draw.Model;
            const FTransform& Grip=Grips[World];
            Body.bHolding=Draw.Visible();
            Body.HeldModel=Body.bHolding ? &Gun : nullptr;
            Body.HeldGrip=Grip;
            Body.AimGrip=Grip.Q;
            Body.bPalmsReady=Wanted>=0 && !Draw.Moving;
            Body.CarryHands=FMath::Clamp(Body.CarryHands+(Body.bHolding && Body.bPalmsReady ? 1.f : -1.f)*float(Dt)/.15f,0.f,1.f);
            Body.Compose();
            if (Mirrored)
            {
                const TArray<FTransform> Whole=Body.Edited;
                for (int32 I=0;I<Bones;++I)
                {
                    const auto& From=Whole[Partner[I]];
                    Body.Edited[I]=FTransform((Reflect((From.Q*Still[Partner[I]].Q.Inverse()).GetNormalized())*Still[I].Q).GetNormalized(),FVector(-From.T.X,From.T.Y,From.T.Z));
                }
            }
            const FTransform Side=Grip*Still[Right];
            const FTransform InHand=!Mirrored ? Grip :
                FTransform(Reflect(Side.GetRotation())*FQuat(0,0,1,0),FVector(-Side.T.X,Side.T.Y,Side.T.Z))*Still[Left].Inverse();
            Body.Finish(InHand*Body.Edited[Hold],FMath::SmoothStep(0.,1.,double(Body.CarryHands))*Body.Motion.Carry());
            if (Now<-.0001) continue;
            const FTransform Weapon=!Body.bHolding ? FTransform() : Mirrored ? Gun.At : Grip*Body.Shown[Right];
            printf("%d %.4f %d %.4f %.4f %.4f",Sequence,Now,Body.bHolding ? World : -1,Draw.Time/Draw.Gesture(),Draw.Rise,Body.Motion.Stride());
            printf(" %.3f %.3f %.3f %.5f %.5f %.5f %.5f",Weapon.T.X,Weapon.T.Y,Weapon.T.Z,Weapon.Q.X,Weapon.Q.Y,Weapon.Q.Z,Weapon.Q.W);
            // The arm of the weapon first, then the free one.
            for (const bool bRight:{!Mirrored,Mirrored})
                for (const char* Bone:{"upperarm_","lowerarm_","hand_"})
                {
                    const auto& At=Body.Shown[Ref.FindBoneIndex(std::string(Bone)+(bRight ? "r" : "l"))];
                    printf(" %.3f %.3f %.3f %.5f %.5f %.5f %.5f",At.T.X,At.T.Y,At.T.Z,At.Q.X,At.Q.Y,At.Q.Z,At.Q.W);
                }
            puts("");
        }
    }
}
