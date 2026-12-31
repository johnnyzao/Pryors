#include "PryorsMonstro.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace PryorsMonstro
{
namespace
{
    // One wrist-relative can, tab angle and local upper-body rotations per frame.
    constexpr int32 Bones=62, Frames=193, Width=8+4*Bones;
    struct FClip
    {
        FName Names[Bones];
        TArray<float> Keys;
        FClip()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Monstro.bin"))) ||
                Bytes.Num()!=12+32*Bones+2*Frames*Width*int32(sizeof(float))) return;
            FMemoryReader File(Bytes);
            uint32 Magic,Count,Length;
            File << Magic << Count << Length;
            if (Magic!=0x314E4F4D || Count!=Bones || Length!=Frames) return;
            for (FName& Name:Names)
            {
                ANSICHAR Text[33]={};
                File.Serialize(Text,32);
                Name=FName(ANSI_TO_TCHAR(Text));
            }
            Keys.SetNumUninitialized(2*Frames*Width);
            File.Serialize(Keys.GetData(),Keys.Num()*sizeof(float));
            UE_LOG(LogTemp,Display,TEXT("MONSTRO loaded both 193-frame clips"));
        }
    };
    const FClip& Clip()
    {
        static const FClip Data;
        return Data;
    }
    struct FSample
    {
        const float* A;
        double Mix;
        FSample(bool Raven,float Phase)
        {
            const double Frame=FMath::Clamp(double(Phase),0.,1.)*(Frames-1);
            const int32 Index=FMath::Min(Frames-2,FMath::FloorToInt(Frame));
            A=Clip().Keys.GetData()+Width*(Index+(Raven ? 0 : Frames));
            Mix=Frame-Index;
        }
        float Value(int32 K) const { return FMath::Lerp(A[K],A[K+Width],float(Mix)); }
        FQuat Turn(int32 K) const
        {
            const float* P=A+K;
            const float* Q=P+Width;
            return FQuat::Slerp(FQuat(P[0],P[1],P[2],P[3]),FQuat(Q[0],Q[1],Q[2],Q[3]),Mix).GetNormalized();
        }
    };
}

bool Apply(const USkeletalMesh& Mesh,TArrayView<FTransform> Pose,bool Raven,float Phase)
{
    if (Clip().Keys.IsEmpty() || Pose.IsEmpty()) return false;
    const auto& Ref=Mesh.GetRefSkeleton();
    const FSample Key(Raven,Phase);
    TArray<FTransform,TInlineAllocator<160>> Local;
    Local.SetNum(Pose.Num());
    for (int32 I=1;I<Pose.Num();++I)
        Local[I]=Pose[I].GetRelativeTransform(Pose[Ref.GetParentIndex(I)]);
    // Keep the live pelvis, legs and all non-animated attachments.
    for (int32 K=0;K<Bones;++K)
    {
        const int32 I=Ref.FindBoneIndex(Clip().Names[K]);
        if (Local.IsValidIndex(I)) Local[I].SetRotation(Key.Turn(8+4*K));
    }
    for (int32 I=1;I<Pose.Num();++I) Pose[I]=Local[I]*Pose[Ref.GetParentIndex(I)];
    return true;
}

bool Grip(bool Raven,float Phase,FTransform& InHand,float& Tab)
{
    if (Clip().Keys.IsEmpty() || Phase*3.2f<.3f || Phase*3.2f>2.96f) return false;
    const FSample Key(Raven,Phase);
    InHand=FTransform(Key.Turn(3),FVector(Key.Value(0),Key.Value(1),Key.Value(2)));
    Tab=Key.Value(7);
    return true;
}
}

