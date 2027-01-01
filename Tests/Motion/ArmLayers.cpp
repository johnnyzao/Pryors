// The last layers of UPryorsBodyMesh::FinalizeBoneTransform over recorded strides, draws and stows. The layers are the
// game's own text, cut by cut.py. Only what they ask of the engine and of the runner is written here.
// ArmLayers takes.bin -> one line for each frame and shoulder. See Tests/arm_layers.py.
#include <array>
#include <cassert>
#include <memory>
#include "PoseMath.h"

#ifndef PRYORS_WHOLE_MOTION
template<class T> using TUniquePtr=std::unique_ptr<T>;
template<class T> std::unique_ptr<T> MakeUnique() { return std::make_unique<T>(); }
#endif
template<class T> void Swap(T& A,T& B) { std::swap(A,B); }
namespace WeaponDesigns
{
    constexpr int32 Count=13;
    inline bool IsPistol(int32 Model) { return Model==1 || Model==8 || Model==9; }
    inline bool IsTrial(int32 Model) { return Model>=10; }
}
// Nobody reloads in these takes, so the pull after the magazine never starts.
namespace PryorsPull
{
    struct FState { const void* Gesture=nullptr; double Share=0.; bool bCarries=false; FTransform Magazine; };
    template<class... T> void Update(T&&...) {}
    template<class... T> void Apply(T&&...) {}
}
namespace PryorsBolt { constexpr int32 Design=3; constexpr double ShotCut=.15; }
namespace PryorsPump { constexpr int32 Design=2; }
namespace PryorsFps { inline double ReloadSeconds(int32,int32) { return 2.4; } }
namespace PryorsReload { inline bool Running(double Until,double Now,int32) { return Until>Now; } }
constexpr int NM_DedicatedServer=9;
static const FName NAME_None("None");
static uint64 GFrameCounter=0;

struct UPryorsBodyMesh;
struct USceneComponent
{
    bool bOwnerNoSee=false;
    void SetHiddenInGame(bool) {}
    void SetOwnerNoSee(bool) {}
};
struct FBox { FVector Min; FVector GetCenter() const { return Min; } };
struct UStaticMesh { FBox GetBoundingBox() const { return {}; } };
struct UStaticMeshComponent:USceneComponent
{
    UStaticMesh* GetStaticMesh() const { static UStaticMesh Model; return &Model; }
    UPryorsBodyMesh* Parent=nullptr;
    FName Socket;
    FTransform At;
    UPryorsBodyMesh* GetAttachParent() const { return Parent; }
    FName GetAttachSocketName() const { return Socket; }
    FTransform GetRelativeTransform() const { return At; }
    void SetRelativeLocationAndRotation(const FVector& Place,const FQuat& Turn) { At=FTransform(Turn,Place); }
};
struct USplineMeshComponent:UStaticMeshComponent { void SetStartAndEnd(const FVector&,const FVector&,const FVector&,const FVector&,bool) {} };
struct USkeletalMeshComponent:USceneComponent
{
    USkeletalMesh* Skin=nullptr;
    bool ComponentHasTag(const char*) const { return true; }
    USkeletalMesh* GetSkeletalMeshAsset() const { return Skin; }
};
class APryorsCharacter;
#include "Heads.inl"
#include "Turn.inl"
#include "Room.inl"
#include "Stock.inl"
#include "../../Source/Pryors/Visuals/Characters/PryorsReloadRoom.inl"
struct FPryorsCylinder { static bool Loads(int32 Design) { return Design==9; } };
#include "Leap.inl"

struct FCylinder
{
    struct FIn { UStaticMeshComponent* Held; bool bOn, bRaven; float Mirror; double Aim; float Low; double Turned; double Dt; };
    const TArray<FTransform>& Under(const TArray<FTransform>& Pose) const { return Pose; }
    void Apply(TArray<FTransform>&,const FReferenceSkeleton&,APryorsCharacter&,const FIn&) {}
};
struct FWorldReload { FCylinder Barrel; FCylinder& Cylinder() { return Barrel; } };
#ifdef PRYORS_WHOLE_MOTION
// Swap.cpp runs the motion player itself.
#include "PlayerHead.inl"
using FMotion=FPryorsMotionPlayer;
#else
// The hold of the sprint and of the jump, already settled: what FPryorsMotionPlayer answers in the middle of a stride.
struct FMotion
{
    double Stride=0., Held=0.;
    int32 Design=INDEX_NONE, Body=0;
    double Carry() const { return Stride; }
    double LeapShare() const { return Held; }
    bool LeapWay(double (&Move)[7]) const { return PryorsLeapHold::Way(Design,Body,3,false,Held,Move); }
    void ApplySwim(USkeletalMesh&,TArray<FTransform>&,double) {}
};
#endif
struct FLimb { const TCHAR *Upper, *Lower, *End; double Side; };
#include "Limbs.inl"

struct UPryorsBodyMesh:USceneComponent
{
    struct FThrow { bool bHush=false; bool Active() const { return false; } } Throw;
    struct FMagazine { bool bOn=false; } Magazine;
    PryorsPull::FState Pull;
    struct FPart { bool IsValid() const { return false; } void SetRelativeTransform(const FTransform&) {} FPart* operator->() { return this; } } MagPiece, MagStyle;
    FTransform MagBind;
    struct FLoad { double Body=0.; bool bOn=false; } Load;
    float ReloadRoom=0.f, AimPitch=0.f, ViewPitch=0.f, AimWeight=1.f, DrawRise=-1.f, StockElbow=0.f, CallLeft=0.f;
    // Tests/arm_twist.py records the crouched walk, with its real lean.
    static double LowLean(TArrayView<const FTransform>,const FReferenceSkeleton&) { return 0.; }
    struct FBoltShot { double At=-1., Seen=-1., CutAt=-1., Seconds=0.; } BoltShot;
    FPryorsGesture10 HandGesture;
    FMotion Motion;
    APryorsCharacter* Owner=nullptr;
    USkeletalMesh* Mesh=nullptr;
    USkeletalMeshComponent Worn;
    TArray<USceneComponent*> Children;
    TWeakObjectPtr<UStaticMeshComponent> HeldModel;
    TArray<FTransform> Shown, Edited;
    FTransform HeldGrip;
    FQuat GripRight=FQuat::Identity;
    int32 GripBone=INDEX_NONE, LastGripDesign=INDEX_NONE;
    bool bNeedToFlipSpaceBaseBuffers=true, bHolding=false, bPalmsReady=true, bRavenHands=true, bMotionFree=false, bCarryPlaced=false;
    float MirrorWeight=0.f, ShootWeight=0.f, ShootTarget=0.f, CarryWeight=1.f, CrouchUpper=0.f, CarrySprint=0.f, CarryStride=0.f,
        UpLinear=1.f, StrideUp=1.f, TrialShare=0.f, TrialHeld=0.f, SurrenderLift=0.f, BoxingWeight=0.f, PoseDelta=0.f;
    FVector AimSpot; float AimSpotShare=0.f, SightRoom=0.f, SightReach=0.f, SpotYaw=0.f, LoadedAgo=10.f; FQuat SpotTurn; FVector SpotGive;
    double LastTurned=0.;
    FTransform TrialSupport;
#include "Share.inl"

    bool HandlingShells() const { return false; }
    void ShowExchange(bool,bool,bool) {}
    bool WorkingBolt() const { return BoltShot.At>=0. || BoltShot.CutAt>=0.; }
    double BoltTime=0.;
    double BoltSeconds() const { return BoltTime; }
    float HandMirror() const { return MirrorWeight; }
    bool IsSimulatingPhysics() const { return false; }
    FTransform GetComponentTransform() const { return FTransform(); }
    APryorsCharacter* GetOwner() const { return Owner; }
    const TArray<USceneComponent*>& GetAttachChildren() const { return Children; }
    TArray<FTransform>& GetEditableComponentSpaceTransforms() { return Edited; }
    const TArray<FTransform>& GetComponentSpaceTransforms() const { return Shown; }
    void Finish(const FTransform& Weapon,double Firm);
};
struct FCapsule { double GetScaledCapsuleRadius() const { return 34; } };
struct FWalk
{
    double JumpZVelocity=455.;
    bool bAir=false;
    void AddInputVector(const FVector&,bool) {}
    bool IsMovingOnGround() const { return !bAir; }
    bool IsFalling() const { return bAir; }
    bool IsFlying() const { return false; }
};
class APryorsCharacter
{
public:
    FPryorsUnlock Unlock;
    FPryorsHackGesture HackGesture;
    FPryorsSmash Smash;
    struct { bool bMirror=false; } Drink, Loot;
    mutable FWorldReload WorldReload;
    mutable UPryorsBodyMesh Body;
    FCapsule Capsule;
    mutable FWalk Walk;
    double UnlockStart=0, UnlockEnd=0, ReloadUntil=0, Now=0, Shot=-9;
    double WeaponStrikeStart=-10., WeaponStrikeTokenVal=0.;
    int32 UnlockGlass=0, Utility=0, Consuming=0, Design=0;
    void *Patient=nullptr, *Ride=nullptr, *Dumpster=nullptr;
    bool bIsCrouched=false, bHolstered=false;
    FVector UnlockAt, Velocity;
    FRotator AimRot=FRotator::ZeroRotator;
    double Clock() const { return Now; }
    double ShownShotAt() const { return Shot; }
    double WeaponStrikeAge() const { return WeaponStrikeStart>=0. ? Now-WeaponStrikeStart : -1.; }
    double WeaponStrikeToken() const { return WeaponStrikeTokenVal; }
    bool WeaponStrikeActive() const { const double A=WeaponStrikeAge(); return A>=0. && A<PryorsWeaponStrike::HandsBackSeconds; }
    int32 WeaponStrikeDesign() const { return Design; }
    FRotator GetBaseAimRotation() const { return AimRot; }
    int32 DesignIndex() const { return Design; }
    int32 WeaponLevel() const { return 0; }
    bool Out() const { return false; }
    bool Swimming() const { return false; }
    double ThrowPoseAge() const { return -1.; }
    bool Downed() const { return false; }
    bool OnFootNow() const { return true; }
    bool StandingOnFoot() const { return true; }
    bool LockerMoving() const { return false; }
    bool HasCase() const { return false; }
    bool HasAuthority() const { return false; }
    bool HandsTaken() const { return Unlock.bHands || HackGesture.bHands; }
    int GetNetMode() const { return 0; }
    UPryorsBodyMesh* GetMesh() const { return &Body; }
    const FCapsule* GetCapsuleComponent() const { return &Capsule; }
    FWalk* GetCharacterMovement() const { return &Walk; }
    FVector GetVelocity() const { return Velocity; }
    FVector GetActorLocation() const { return {0,0,90}; }
    FRotator GetActorRotation() const { return {0,90,0}; }
    void SetActorLocation(const FVector&,bool) {}
    void SetActorRotation(const FRotator&) {}
};
inline bool IsInGameThread() { return true; }
inline bool CarFloored(const APryorsCharacter&) { return false; }
namespace PryorsLootGesture { inline double Phase(const APryorsCharacter&) { return -1; } }
namespace PryorsDrink { inline bool Active(const APryorsCharacter&) { return false; } }
namespace PryorsBoxingPose { inline void Apply(TArray<FTransform>&,const FReferenceSkeleton&,const APryorsCharacter&,float) {} }
#include "Gestures.inl"
#include "Arms.inl"

void UPryorsBodyMesh::Finish(const FTransform& Weapon,double Firm)
{
    const auto* Runner=Owner;
    const bool bLoot=false;
#include "Before.inl"
    // PlaceHeldModel puts a mirrored weapon on the mesh before the last layers. On the right it stays on the hand.
    if (auto* Model=HeldModel.Get())
    {
        Model->Parent=this;
        // Striking a glass it is there on both sides (PryorsRig.cpp).
        const bool bPlaced=MirrorWeight>.5f || Owner->Smash.Weapon!=INDEX_NONE;
        Model->Socket=bPlaced ? NAME_None : FName("hand_r");
        Model->At=bPlaced ? Weapon : HeldGrip;
    }
    CarryFirm=Firm;
#include "Settle.inl"
#include "Over.inl"
    Shown=Edited;
    ++GFrameCounter;
}

struct FIn
{
    std::ifstream File;
    int32 Whole() { int32 X=0; File.read((char*)&X,4); return X; }
    float Real() { float X=0; File.read((char*)&X,4); return X; }
    std::string Text() { std::string X(Whole(),0); File.read(X.data(),X.size()); return X; }
    FTransform Place() { float V[7]; File.read((char*)V,28); return {FQuat(V[3],V[4],V[5],V[6]).GetNormalized(),FVector(V[0],V[1],V[2])}; }
};
inline FQuat Reflect(const FQuat& Q) { return {Q.X,-Q.Y,-Q.Z,Q.W}; }

#ifndef PRYORS_WHOLE_MOTION
int main(int Count,char** Args)
{
    if (Count<2) return 1;
    FIn In{std::ifstream(Args[1],std::ios::binary)};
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
    const FTransform Grip=In.Place();
    TArray<int32> Partner;
    for (int32 I=0;I<Bones;++I) Partner.Add(In.Whole());
    TArray<FTransform> Still;
    for (int32 I=0;I<Bones;++I) Still.Add(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,I));
    const int32 Right=Ref.FindBoneIndex("hand_r"), Left=Ref.FindBoneIndex("hand_l");
    const FTransform Side=Grip*Still[Right];
    const FTransform Other=FTransform(Reflect(Side.GetRotation())*FQuat(0,0,1,0),FVector(-Side.T.X,Side.T.Y,Side.T.Z))*Still[Left].Inverse();
    struct FEvent { char Kind; double Time, Wait; };
    for (int32 Take=0,Takes=In.Whole();Take<Takes;++Take)
    {
        const std::string Name=In.Text(), Kind=In.Text(), Pace=In.Text();
        const int32 Rate=In.Whole(), Who=In.Whole(), Design=In.Whole();
        std::vector<FEvent> Events;
        for (int32 I=In.Whole();I>0;--I) { const char Key=In.Text()[0]; const double Time=In.Real(), Wait=In.Real(); Events.push_back({Key,Time,Wait}); }
        const int32 Frames=In.Whole();
        std::vector<std::array<float,5>> Track(Frames);
        std::vector<std::vector<FTransform>> Poses(Frames);
        for (int32 F=0;F<Frames;++F)
        {
            for (float& X:Track[F]) X=In.Real();
            for (int32 I=0;I<Bones;++I) Poses[F].push_back(In.Place());
        }
        // Standing and crouched, the carried weapon goes through both shoulders again with the sights raised and lowered,
        // and the bolt of the AWX in between: 2 and 3 in the second column. Sprinting, a long gun does it with the wrist
        // twisted to its limit and back, where the arm has two solutions and used to change between them.
        const bool bLimit=Pace=="3" && !WeaponDesigns::IsPistol(Design);
        for (int32 Pass=0;Pass<(Name=="none" && (Pace=="0" || Pace=="c" || bLimit) ? 4 : 2);++Pass)
        {
            const bool Mirrored=Pass&1, bWrist=Pass>1 && bLimit, bSights=Pass>1 && !bLimit;
            auto Owned=std::make_unique<APryorsCharacter>();
            auto& Runner=*Owned;
            auto& Body=Runner.Body;
            UStaticMeshComponent Gun;
            Body.Owner=&Runner;
            Body.Mesh=&Driver;
            Body.Worn.Skin=&Skins[Who];
            Body.Children.Add(&Body.Worn);
            Body.bRavenHands=!Who;
            Body.Throw.bHush=Who;
            Body.MirrorWeight=Mirrored ? 1.f : 0.f;
            Body.HeldGrip=Grip;
            Body.GripBone=Right;
            const bool Low=Pace[0]=='c';
            Runner.bIsCrouched=Low;
            Runner.Design=Design;
            Runner.Velocity=FVector(0,Pace=="2" ? 400 : Pace=="3" ? 570 : 0,0);
            Runner.UnlockAt=FVector(Mirrored ? -18 : 18,62,Low ? 85 : 108);
            // Struck with the weapon: a front (W) or, standing, the top of the counter (T), straight ahead.
            if (Kind=="W" || Kind=="T") Runner.UnlockAt=FVector(0,62,Low ? 82 : Kind=="T" ? 94 : 111);
            Body.CrouchUpper=Low ? 1.f : 0.f;
            Body.CarryStride=Pace=="2" || Pace=="3" ? 1.f : 0.f;
            Body.CarrySprint=Pace=="3" ? 1.f : 0.f;
            Body.RoomWalk=Body.CarryStride;
            Body.Motion.Stride=1.;
            Body.Motion.Held=Pace=="3" && !WeaponDesigns::IsPistol(Design) ? 1. : 0.;
            Body.Motion.Design=Design;
            Body.Motion.Body=Who;
            const FTransform Device(FRotator(0,-90,0),FVector(-18,69.2,115)), InHand=Mirrored ? Other : Grip;
            const int32 Hold=Mirrored ? Left : Right;
            const double Step=1./Rate;
            size_t Next=0;
            double Was=0.;
            for (int32 F=0;F<Frames;++F)
            {
                const auto [Time,Showing,Moving,Phase,Rise]=Track[F];
                Runner.Now=100+Time;
                for (;Next<Events.size() && Events[Next].Time<=Time+1e-6;++Next)
                {
                    const auto& Event=Events[Next];
                    if (Kind=="C")
                    {
                        if (Event.Kind=='s') { Runner.WeaponStrikeStart=Runner.Now; Runner.WeaponStrikeTokenVal=Runner.Now; Runner.AimRot=FRotator(Event.Wait,0,0); }
                        if (Event.Kind=='c') { Runner.WeaponStrikeStart=-10.; Runner.WeaponStrikeTokenVal=0.; }
                    }
                    else if (Kind=="H")
                    {
                        if (Event.Kind=='s') PryorsHackGesture::Begin(Runner,Device);
                        if (Event.Kind=='c') PryorsHackGesture::Finish(Runner);
                        if (Event.Kind=='k') PryorsHackGesture::Cancel(Runner);
                    }
                    else if (Event.Kind=='s')
                    {
                        Runner.UnlockStart=Runner.Now;
                        Runner.UnlockEnd=Runner.Now+Event.Wait;
                        Runner.UnlockGlass=Kind=="S" ? 11 : Kind=="W" ? 11|PryorsSmash::Armed : Kind=="T" ? 12|PryorsSmash::Armed : 0;
                    }
                    else if (Event.Kind=='c') Runner.UnlockStart=0;
                }
                if (Runner.UnlockStart>0 && Runner.Now>=Runner.UnlockEnd) Runner.UnlockStart=0;
                auto& Draw=Body.HandGesture;
                Draw.Initialized=true;
                Draw.Model=Phase>0 ? Design : INDEX_NONE;
                Draw.Kept=Design;
                Draw.Time=Phase*Draw.Gesture();
                Draw.Moving=Moving>0;
                Draw.Rise=Draw.Hip=Rise;
                Draw.bAway=Phase<Was-1e-6 || Phase<=0 || (Draw.bAway && Phase<=Was);
                Was=Phase;
                PryorsUnlock::Update(Runner,float(Step));
                PryorsHackGesture::Update(Runner,float(Step));
                PryorsSmash::Update(Runner,float(Step));
                Body.bHolding=Showing>0 && !Runner.HandsTaken();
                Runner.bHolstered=!Body.bHolding;
                Body.HeldModel=Body.bHolding ? &Gun : nullptr;
                Body.PoseDelta=float(Step);
                if (bSights)
                {
                    const double End=Track[Frames-1][0];
                    Body.ShootTarget=Time>.1 && Time<End-.3 ? 1.f : 0.f;
                    Body.ShootWeight=float(FMath::Clamp(FMath::Min((Time-.1)/.15,(End-.1-Time)/.2),0.,1.));
                    const bool bBolt=Design==PryorsBolt::Design && Time>.3 && Time<End-.35;
                    Body.BoltShot.At=bBolt ? 0. : -1.;
                    Body.BoltTime=bBolt ? Time-.3 : 0.;
                }
                Body.Edited.SetNum(Bones);
                for (int32 I=0;I<Bones;++I)
                {
                    const auto& From=Poses[F][Mirrored ? Partner[I] : I];
                    Body.Edited[I]=!Mirrored ? From : FTransform((Reflect((From.Q*Still[Partner[I]].Q.Inverse()).GetNormalized())*Still[I].Q).GetNormalized(),
                        FVector(-From.T.X,From.T.Y,From.T.Z));
                }
                if (bWrist)
                {
                    const FVector Wrist=Body.Edited[Hold].T;
                    const FVector Along=(Wrist-Body.Edited[Ref.GetParentIndex(Hold)].T).GetSafeNormal();
                    TransformBranch(Body.Edited,Ref,Hold,FQuat(Along,FMath::DegreesToRadians((Mirrored ? -110. : 110.)*FMath::Sin(3.*Time))),Wrist);
                }
                Body.Finish(InHand*Body.Edited[Hold],FMath::SmoothStep(0.,1.,double(Rise))*!WeaponDesigns::IsPistol(Design));
                const FTransform Weapon=!Body.bHolding ? FTransform() : Mirrored || Runner.Smash.Weapon!=INDEX_NONE ? Gun.At : Grip*Body.Shown[Right];
                printf("%d %d %d %d",Take,Pass,F,int(Body.bHolding));
                for (const FTransform& At:{Weapon,Body.Shown[Right],Body.Shown[Left]})
                    printf(" %.3f %.3f %.3f %.5f %.5f %.5f %.5f",At.T.X,At.T.Y,At.T.Z,At.Q.X,At.Q.Y,At.Q.Z,At.Q.W);
                for (const char* Elbow:{"lowerarm_r","lowerarm_l"})
                {
                    const FVector At=Body.Shown[Ref.FindBoneIndex(Elbow)].T;
                    printf(" %.3f %.3f %.3f",At.X,At.Y,At.Z);
                }
                puts("");
            }
        }
    }
}
#endif
