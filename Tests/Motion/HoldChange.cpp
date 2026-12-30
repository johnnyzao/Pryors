// FPryorsMotionPlayer over a made-up run: which hold the arms take, and when the free hand goes to the handguard. The
// player and its tables are the game's own text, cut by cut.py. Only what they ask of the engine and of the runner is here.
// HoldChange skeleton.bin design body <sequences -> sequence, second, share of the hand on the handguard, how far up the
// barrel points, height of the hand over the base of the head. See Tests/hand_before_weapon.py.
#include <array>
#include <atomic>
#include <cstdlib>
#include <iostream>
#include <memory>
#include "PoseMath.h"
#define UE_BUILD_SHIPPING 1
#define UE_INV_SQRT_2 .70710678118654752

struct FVector4
{
    double X,Y,Z,W;
    FVector4(double A,double B,double C,double D):X(A),Y(B),Z(C),W(D) {}
    FVector4 operator*(double S) const { return {X*S,Y*S,Z*S,W*S}; }
    FVector4& operator+=(const FVector4& B) { X+=B.X; Y+=B.Y; Z+=B.Z; W+=B.W; return *this; }
};
struct FDateTime { bool operator!=(const FDateTime&) const { return false; } };
struct IFileManager
{
    static IFileManager& Get() { static IFileManager Files; return Files; }
    FDateTime GetTimeStamp(const char*) { return {}; }
};
template<class T> struct TUniquePtr:std::shared_ptr<T>
{
    using std::shared_ptr<T>::shared_ptr;
    T* Get() const { return this->get(); }
};
template<class T> TUniquePtr<T> MakeUnique() { return TUniquePtr<T>(new T()); }
template<class T> T&& MoveTemp(T& X) { return std::move(X); }
template<class K,class V> struct TPair { K Key; V Value; };

// The jump of APryorsCharacter.
constexpr double JumpSpeed=455., Gravity=980.;
struct UMovement
{
    double JumpZVelocity=JumpSpeed;
    bool bAir=false;
    bool IsFalling() const { return bAir; }
    bool IsFlying() const { return false; }
    bool IsMovingOnGround() const { return !bAir; }
};
class APryorsCharacter
{
public:
    UMovement Movement;
    FVector Velocity;
    bool bIsCrouched=false;
    int Utility=0;
    double Now=0.;
    bool OnFootNow() const { return true; }
    bool Swimming() const { return false; }
    bool Downed() const { return false; }
    double Clock() const { return Now; }
    double ThrowPoseAge() const { return -1.; }
    FVector GetVelocity() const { return Velocity; }
    FRotator GetActorRotation() const { return {0,0,0}; }
    const UMovement* GetCharacterMovement() const { return &Movement; }
};
namespace PryorsConsume { inline bool RepairGASP() { return false; } }
#include "PlayerHead.inl"
#include "Leap.inl"
#include "Player.inl"
#include "CarryHands.inl"

int main(int,char** Args)
{
    std::ifstream File(Args[1],std::ios::binary);
    const auto Int=[&]{ int32 V=0; File.read((char*)&V,4); return V; };
    const auto Place=[&]
    {
        float V[7];
        File.read((char*)V,sizeof(V));
        return FTransform(FQuat(V[3],V[4],V[5],V[6]).GetNormalized(),FVector(V[0],V[1],V[2]));
    };
    const int32 Design=std::atoi(Args[2]), Body=std::atoi(Args[3]), Bones=Int();
    USkeletalMesh Mesh[3];
    for (int32 I=0;I<Bones;++I)
    {
        std::string Name(Int(),' ');
        File.read(Name.data(),Name.size());
        const int32 Parent=Int();
        for (auto& M:Mesh) { M.R.Names.Add(FName(Name)); M.R.Par.Add(Parent); M.R.Map[Name]=I; }
    }
    for (auto& M:Mesh) for (int32 I=0;I<Bones;++I) M.R.Bind.Add(Place());
    FTransform Grip;
    for (int32 I=0;I<=Design;++I) Grip=Place();
    const auto& Ref=Mesh[Body].R;
    const int32 Firing=Ref.FindBoneIndex("hand_r"), Free=Ref.FindBoneIndex("hand_l"), Head=Ref.FindBoneIndex("head");
    // The new long guns have their own table. The place of the hand on the MK4-A is near enough for its height.
    const PryorsCarryHands::FHold* Hold=nullptr;
    for (const auto& Row:PryorsCarryHands::Holds)
        if (Row.Support && Row.Raven==(Body==0) && (Row.Design==Design || (!Hold && Row.Design==0))) Hold=&Row;

    std::string Line;
    for (int32 Sequence=0;std::getline(std::cin,Line);++Sequence)
    {
        struct FStep { double At=0., Speed=0., Jump=0., Low=0., Drop=0.; };
        std::vector<FStep> Steps;
        for (size_t At=Line.find(';');At!=std::string::npos;At=Line.find(';',At+1))
        {
            FStep S;
            std::sscanf(Line.c_str()+At+1,"%lf,%lf,%lf,%lf,%lf",&S.At,&S.Speed,&S.Jump,&S.Low,&S.Drop);
            Steps.push_back(S);
        }
        FPryorsMotionPlayer Player;
        APryorsCharacter Runner;
        auto& Air=Runner.Movement.bAir;
        constexpr double Dt=1./60.;
        double Height=0., Speed=Steps[0].Speed;
        size_t Step=0;
        // It is already at its pace when the sequence starts.
        for (double Now=-.8;Now<Steps.back().At;Now+=Dt)
        {
            while (Step+1<Steps.size() && Now>=Steps[Step+1].At)
                if (Steps[++Step].Jump>0. && !Air) { Air=true; Runner.Velocity.Z=JumpSpeed; Height=.01+Steps[Step].Drop; }
            const double Change=(Air ? 300. : 2600.)*Dt;
            Speed+=FMath::Clamp(Steps[Step].Speed-Speed,-Change,Change);
            if (Air)
            {
                Runner.Velocity.Z-=Gravity*Dt;
                Height+=Runner.Velocity.Z*Dt;
                if (Height<=0.) { Runner.Velocity.Z=0.; Air=false; }
            }
            Runner.bIsCrouched=Steps[Step].Low>0. && !Air;
            Runner.Velocity.X=Speed;
            Runner.Now=Now;
            FPryorsMotionPlayer::FStance Stance;
            Stance.Strafing=false;
            Stance.Body=Body;
            Stance.Hands=Stance.Arms=1;
            Stance.Design=Design;
            Player.Update(Runner,float(Dt),Stance);
            TArray<FTransform> Pose=Ref.Bind;
            Player.Apply(Mesh[Body],Pose,true,0.);
            Player.ApplyCarry(Ref,Pose,Player.Carry(),FMath::SmoothStep(0.,.35,Player.Carry()));
            if (Now<0.) continue;
            const FTransform Weapon=Grip*Pose[Firing];
            const FVector Guard=Weapon.TransformPosition(FVector(Hold->V[0],Hold->V[1],Hold->V[2]));
            const FVector Hand=FMath::Lerp(Pose[Free].GetLocation(),Guard,Player.Support());
            std::printf("%d %.4f %.3f %.3f %.2f\n",Sequence,Now,Player.Support(),Weapon.GetRotation().RotateVector(FVector(1,0,0)).Z,
                Hand.Z-Pose[Head].GetLocation().Z);
        }
    }
}
