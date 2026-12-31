// The pose of a raised weapon beside an obstacle (PryorsWallHold.inl), over recorded aims and frame by frame.
// The game's own text, cut by Tests/wall_pose.py. WallPose in.bin out.bin -> floats for each frame.
#include "PoseMath.h"
namespace WeaponDesigns { constexpr int32 Count=13; inline bool IsPistol(int32 Model) { return Model==1 || Model==8 || Model==9; } }
namespace PryorsTrialFit { constexpr int32 LB6=11; }
namespace PryorsSupportGrip
{
    inline bool HasHandguard(int32 Design) { return Design>=0 && Design<WeaponDesigns::Count && !WeaponDesigns::IsPistol(Design); }
    // Off in this pose: Reach only asks for it with a frame weight.
    inline FQuat ElbowFrame(const FReferenceSkeleton&,int32,const FVector&,const FVector&,const FQuat& Now,double,double) { return Now; }
}
struct FLimb { const TCHAR *Upper, *Lower, *End; double Side; };
const FLimb Arms[]={{"upperarm_l","lowerarm_l","hand_l",1.},{"upperarm_r","lowerarm_r","hand_r",-1.}};
struct FBendMemory { FVector Point; bool bValid=false; };
#include "Turn.inl"
#include "Reach.inl"
struct APryorsCharacter { int32 Design=0; int32 DesignIndex() const { return Design; } };
struct UPryorsBodyMesh
{
    APryorsCharacter Owner;
    float AimPitch=0, SightRoom=0, SightReach=0, SightBarrel=0, PoseDelta=0, ShootWeight=1, ShootTarget=1, AimWeight=1, CrouchUpper=0, WallFree=0;
    double DrawRise=-1.;
    bool bWallLoose=false;
    APryorsCharacter* GetOwner() { return &Owner; }
    void DrawIn(TArrayView<FTransform>,const FReferenceSkeleton&);
    double WallLoose(int32,bool);
    void HangArm(TArrayView<FTransform>,const FReferenceSkeleton&,bool,double,double) const;
};
#include "Wall.inl"

int main(int,char** Args)
{
    std::ifstream In(Args[1],std::ios::binary);
    std::ofstream Out(Args[2],std::ios::binary);
    const auto Whole=[&]{ int32 V=0; In.read((char*)&V,4); return V; };
    const auto Real=[&]{ float V=0; In.read((char*)&V,4); return double(V); };
    const auto Place=[&]
    {
        double V[7];
        for (double& X:V) X=Real();
        return FTransform(FQuat(V[3],V[4],V[5],V[6]).GetNormalized(),FVector(V[0],V[1],V[2]));
    };
    const auto Put=[&](double V){ const float F=float(V); Out.write((const char*)&F,4); };
    const auto Tell=[&](const FTransform& T){ for (const double V:{T.T.X,T.T.Y,T.T.Z,T.Q.X,T.Q.Y,T.Q.Z,T.Q.W}) Put(V); };
    FReferenceSkeleton Ref;
    const int32 Bones=Whole();
    for (int32 I=0;I<Bones;++I)
    {
        std::string Name(Whole(),' ');
        In.read(Name.data(),Name.size());
        Ref.Names.Add(FName(Name));
        Ref.Map[Name]=I;
        Ref.Par.Add(Whole());
    }
    for (int32 I=0;I<Bones;++I) Ref.Bind.Add(Place());
    const int32 Fist=Ref.FindBoneIndex("hand_r"), Palm=Ref.FindBoneIndex("hand_l"), Elbow=Ref.FindBoneIndex("lowerarm_l"), Top=Ref.FindBoneIndex("upperarm_l");
    for (int32 Case=Whole();Case>0;--Case)
    {
        UPryorsBodyMesh Body;
        Body.Owner.Design=Whole();
        const int32 Frames=Whole();
        Body.CrouchUpper=Real(); Body.AimPitch=Real(); Body.SightBarrel=Real(); Body.SightReach=Real(); Body.PoseDelta=Real();
        const FTransform Gun=Place();
        TArray<FTransform> Aim;
        for (int32 I=0;I<Bones;++I) Aim.Add(Place());
        const FTransform Grip=Gun*Aim[Fist].Inverse(), Support=Aim[Palm]*Gun.Inverse();
        for (int32 Frame=0;Frame<Frames;++Frame)
        {
            Body.SightRoom=Real(); Body.ShootWeight=Real();
            const bool bMay=Real()>.5;
            TArray<FTransform> Pose=Aim;
            // As FinalizeBoneTransform calls it.
            if (Body.SightRoom<Body.SightReach || Body.DrawRise>0.) Body.DrawIn(Pose,Ref); else Body.DrawRise=-1.;
            const FTransform Weapon=Grip*Pose[Fist];
            const bool bLong=PryorsSupportGrip::HasHandguard(Body.Owner.Design);
            if (bLong && Body.DrawRise>0.)
            {
                // The handguard grip of the later layers: the same place on the weapon, or as near as the arm reaches.
                FTransform To=Support*Weapon;
                const FVector Root=Pose[Top].T;
                const double Full=(Pose[Elbow].T-Root).Size()+(Pose[Palm].T-Pose[Elbow].T).Size()-1.;
                for (int32 K=0;K<24 && (To.T-Root).Size()>Full;++K) To.T=To.T-Weapon.Q.GetAxisX()*.5;
                FBendMemory Bend;
                Reach(Pose,Ref,Arms[0],To.T,FVector(1.,-.35,-.8),1.f,0.,0.,Bend,0.,true);
                TransformBranch(Pose,Ref,Palm,(To.Q*Pose[Palm].Q.Inverse()).GetNormalized(),Pose[Palm].T);
            }
            // The other side, with the whole pose turned a quarter: the weapon on the left shoulder.
            TArray<FTransform> Other=Pose;
            const FQuat Quarter(FVector::UpVector,UE_DOUBLE_PI/2.);
            for (FTransform& Bone:Other) Bone=FTransform((Quarter*Bone.Q).GetNormalized(),Quarter.RotateVector(Bone.T));
            Body.HangArm(Other,Ref,true,1.,90.);
            TArray<FTransform> Held=Pose;
            const double Loose=Body.WallLoose(Body.Owner.Design,bLong && bMay);
            Body.HangArm(Pose,Ref,false,Loose,0.);
            Put(FMath::Max(0.,Body.DrawRise)); Put(Loose); Put(Body.bWallLoose);
            for (const char* Name:{"upperarm_r","lowerarm_r","hand_r"})
            {
                const FVector At=Quarter.UnrotateVector(Other[Ref.FindBoneIndex(Name)].T);
                Put(At.X); Put(At.Y); Put(At.Z);
            }
            Tell(Weapon);
            for (const FTransform& Bone:Pose) Tell(Bone);
            // The support arm as it would be if it had not let go.
            for (const int32 Bone:{Top,Elbow,Palm,Ref.FindBoneIndex("middle_01_l"),Ref.FindBoneIndex("index_01_l"),Ref.FindBoneIndex("pinky_01_l")}) Tell(Held[Bone]);
        }
    }
}
