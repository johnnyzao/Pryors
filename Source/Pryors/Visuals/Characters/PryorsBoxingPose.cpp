#include "PryorsBoxingPose.h"
#include "PryorsCharacter.h"
#include "PryorsSupportGrip.h"
#include "AnimationRuntime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace PryorsBoxingPose
{
    struct FClip
    {
        TArray<FName> Names;
        TArray<int16> Keys;
        TArray<double> Delay;
        uint16 Frames=0;

        bool Load()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Boxing.bin")))) return false;
            FMemoryReader Reader(Bytes);
            ANSICHAR Magic[4]={};
            uint16 Count=0;
            Reader.Serialize(Magic,4);
            Reader<<Frames<<Count;
            if (Reader.IsError() || FMemory::Memcmp(Magic,"BOX1",4) || Frames<2 || Frames>256 || Count<1 || Count>128) return false;
            for (int32 I=0;I<Count;++I)
            {
                uint16 Length=0;
                ANSICHAR Name[64]={};
                Reader<<Length;
                if (!Length || Length>=sizeof(Name)) return false;
                Reader.Serialize(Name,Length);
                if (Reader.IsError()) return false;
                const FString Bone=ANSI_TO_TCHAR(Name);
                Names.Add(FName(*Bone));
                Delay.Add(Bone.StartsWith(TEXT("ring_")) ? .04 : Bone.StartsWith(TEXT("middle_")) ? .08 :
                    Bone.StartsWith(TEXT("index_")) ? .12 : Bone.StartsWith(TEXT("thumb_")) ? .16 : 0.);
            }
            Keys.SetNumUninitialized(2*Frames*Count*4);
            if (Reader.TotalSize()-Reader.Tell()!=int64(Keys.Num())*sizeof(int16)) return false;
            Reader.Serialize(Keys.GetData(),Keys.Num()*sizeof(int16));
            return !Reader.IsError();
        }

        FQuat Key(int32 Frame,int32 Index) const
        {
            const int16* Q=&Keys[(Frame*Names.Num()+Index)*4];
            return FQuat(Q[0],Q[1],Q[2],Q[3]).GetNormalized();
        }
    };

    // The closed guard is frame zero of both takes. Only the server clock advances the strike.
    void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const APryorsCharacter& Runner,double Weight)
    {
        static FClip Clip;
        static const bool Loaded=[]()
        {
            if (Clip.Load()) return true;
            UE_LOG(LogTemp,Error,TEXT("Missing or invalid Boxing.bin"));
            return false;
        }();
        if (!Loaded) return;
        const int32 Waist=Ref.FindBoneIndex(TEXT("spine_01")),Hips=Ref.FindBoneIndex(TEXT("pelvis"));
        if (!Pose.IsValidIndex(Waist) || !Pose.IsValidIndex(Hips) || Pose.Num()>Ref.GetNum() || Ref.GetParentIndex(Waist)!=Hips) return;

        const bool Cross=Runner.BoxingCross();
        const double Phase=FMath::Max(0.,double(Runner.BoxingPhase()));
        const double At=Phase*(Clip.Frames-1);
        const int32 Frame=FMath::Min(int32(At),Clip.Frames-2),Base=Frame+(Cross ? Clip.Frames : 0);
        const int32 Strike=Ref.FindBoneIndex(Cross ? TEXT("upperarm_r") : TEXT("upperarm_l"));
        const double Lift=FMath::SmoothStep(.13,.45,Phase)*(1.-FMath::SmoothStep(.45,.87,Phase));
        const double Pitch=FMath::Clamp(FRotator::NormalizeAxis(double(Runner.GetBaseAimRotation().Pitch)),-28.,28.);
        const FQuat Tilt(FVector::XAxisVector,FMath::DegreesToRadians(Pitch*Lift));

        // Preserve the stride and distribute the live hip heading over the five spine joints.
        const auto Rest=[&](int32 Bone){return FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Bone).GetRotation();};
        const FVector Ahead=(Pose[Hips].GetRotation()*Rest(Hips).Inverse()).RotateVector(FVector::YAxisVector);
        const double Heading=FMath::Atan2(-Ahead.X,Ahead.Y);
        const double Correction=FMath::Clamp(Heading,-.19,.19);
        TArray<int32,TInlineAllocator<160>> Index;
        TArray<FTransform,TInlineAllocator<160>> Local;
        TArray<FQuat,TInlineAllocator<160>> Goal;
        Index.Init(INDEX_NONE,Pose.Num());
        Local.SetNum(Pose.Num());
        Goal.SetNum(Pose.Num());
        Goal[Hips]=Pose[Hips].GetRotation();
        for (int32 I=0;I<Clip.Names.Num();++I)
            if (const int32 Bone=Ref.FindBoneIndex(Clip.Names[I]); Index.IsValidIndex(Bone)) Index[Bone]=I;
        for (int32 I=Waist;I<Pose.Num();++I)
            if (I==Waist || Ref.BoneIsChildOf(I,Waist)) Local[I]=Pose[I].GetRelativeTransform(Pose[Ref.GetParentIndex(I)]);

        const FName Spine[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04")};
        for (int32 I=Waist;I<Pose.Num();++I)
        {
            if (I!=Waist && !Ref.BoneIsChildOf(I,Waist)) continue;
            const int32 Parent=Ref.GetParentIndex(I),K=Index[I];
            FTransform Next=Local[I];
            Goal[I]=Goal[Parent]*Next.GetRotation();
            if (K!=INDEX_NONE)
            {
                const FQuat Recorded=FQuat::Slerp(Clip.Key(Base,K),Clip.Key(Base+1,K),At-Frame)*Rest(I);
                double Yaw=Heading-Correction;
                for (int32 J=0;J<4;++J) if (Clip.Names[K]==Spine[J]) Yaw+=Correction*(.8-.2*J);
                const bool Punch=Strike!=INDEX_NONE && (I==Strike || Ref.BoneIsChildOf(I,Strike));
                Goal[I]=FQuat(FVector::UpVector,Yaw)*(Punch ? Tilt*Recorded : Recorded);
                // Close little finger first and release it last.
                const double Blend=I==Waist ? FMath::Sqrt(Weight) : FMath::Clamp((Weight-Clip.Delay[K])/(1.-Clip.Delay[K]),0.,1.);
                Next.SetRotation(FQuat::Slerp(Next.GetRotation(),Goal[Parent].Inverse()*Goal[I],Blend).GetNormalized());
            }
            Pose[I]=Next*Pose[Parent];
        }
        PryorsSupportGrip::Forearm(Pose,Ref,Weight,false);
        PryorsSupportGrip::Forearm(Pose,Ref,Weight,true);
    }
}
