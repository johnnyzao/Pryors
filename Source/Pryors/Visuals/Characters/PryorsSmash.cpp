#include "PryorsSmash.h"
#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "PryorsGlass.h"
#include "PryorsUnlock.h"
#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace PryorsSmash
{
    // Seconds: into the gesture, let go, and taken by a shot or another action.
    constexpr double Arrive=.1,LetGo=.14,Taken=.08;
    // The clip is back in the pose of the game this long before the piece opens.
    constexpr double Free=.06;
    // The recorded blow comes in and leaves by itself, in seconds from the first blow and from the last one.
    constexpr double Rise[2]={-.58,-.387},Fall[2]={.243,.503};
    // Longest step to the distance of the study, back and forward, and its way out in seconds.
    constexpr double Back=28.,Forth=20.,StepOut=.3;

    struct FKeyPose
    {
        int16 X,Y,Z,QX,QY,QZ,QW;
        FTransform Decode() const { return FTransform(FQuat(QX,QY,QZ,QW).GetNormalized(),FVector(X,Y,Z)*.01); }
    };
    static_assert(sizeof(FKeyPose)==14);

    struct FTake
    {
        uint32 Body=0,Model=0,Low=0,Frames=0;
        float Hold=0;
        // The point of the glass the skin of the fist meets, in component space.
        FVector3f Blow=FVector3f::ZeroVector;
        // Track 0 is the way the hips go, the bones follow.
        TArray<FKeyPose> Keys;
    };
    struct FClip
    {
        TArray<FName> Bones;
        // The bone of the other side. None for the weapon arm, which is not recorded.
        TArray<FName> Partner;
        TArray<FTake> Takes;
        float Hz=0;

        bool Load()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Smash.bin")))) return false;
            FMemoryReader R(Bytes);
            ANSICHAR Magic[4]={};
            uint32 Version=0,Count=0,Total=0;
            R.Serialize(Magic,4);
            R<<Version<<Count<<Total<<Hz;
            if (R.IsError() || FMemory::Memcmp(Magic,"SMSH",4) || Version!=2 || !Count || Count>256 || !Total || Total>64 || Hz<10.f) return false;
            for (uint32 I=0;I<Count;++I)
            {
                uint16 Length=0;
                ANSICHAR Raw[96]={};
                R<<Length;
                if (!Length || Length>=sizeof(Raw)) return false;
                R.Serialize(Raw,Length);
                if (R.IsError()) return false;
                FString Name=ANSI_TO_TCHAR(Raw);
                Bones.Add(FName(*Name));
                if (Name.EndsWith(TEXT("_l"))) Name=Name.LeftChop(2)+TEXT("_r");
                Partner.Add(FName(*Name));
            }
            for (uint32 I=0;I<Total;++I)
            {
                auto& Take=Takes.AddDefaulted_GetRef();
                R<<Take.Body<<Take.Model<<Take.Low<<Take.Frames<<Take.Hold<<Take.Blow.X<<Take.Blow.Y<<Take.Blow.Z;
                const int64 Size=int64(Take.Frames)*(Bones.Num()+1)*sizeof(FKeyPose);
                if (R.IsError() || Take.Frames<2 || Take.Frames>2048 || Size>R.TotalSize()-R.Tell()) return false;
                Take.Keys.SetNumUninitialized(int32(Take.Frames)*(Bones.Num()+1));
                R.Serialize(Take.Keys.GetData(),Size);
            }
            return !R.IsError() && R.Tell()==R.TotalSize();
        }
        static const FClip* Get()
        {
            static const FClip* Clip=[]() -> const FClip*
            {
                auto* Loaded=new FClip;
                if (Loaded->Load()) return Loaded;
                UE_LOG(LogTemp,Error,TEXT("Smash: invalid or missing Pryors/Motion/Smash.bin"));
                delete Loaded;
                return nullptr;
            }();
            return Clip;
        }
        // One blow or two, by the same rule as the glass.
        const FTake* Find(bool bHush,int32 Model,bool bLow,double Length) const
        {
            const FTake* Best=nullptr;
            for (const auto& Take:Takes)
                if (Take.Body==uint32(bHush) && Take.Model==uint32(Model) && Take.Low==uint32(bLow) &&
                    (!Best || (Length>=PryorsGlass::Twice ? Take.Hold>Best->Hold : Take.Hold<Best->Hold))) Best=&Take;
            return Best;
        }
    };

    // Counted from the end, so the blow lands when the glass breaks, whatever is left of the wait.
    double Time(const APryorsCharacter& Runner,const FTake& Take)
    {
        const auto& Smash=Runner.Smash;
        return Smash.Cut>=0. ? Smash.Held : FMath::Clamp(double(Take.Hold)-(Smash.End-Runner.Clock()),0.,double(Take.Hold));
    }
    double Ease(double A,double B,double X) { return FMath::SmoothStep(A,B,X); }
    // How much of the recorded blow is in. Before and after it, the body is exactly the one of the game.
    double Mix(const FTake& Take,double T)
    {
        const auto Soft=[](double A,double B,double X) { X=FMath::Clamp((X-A)/(B-A),0.,1.); return X*X*X*(X*(6.*X-15.)+10.); };
        const double End=Take.Hold-PryorsGlass::Last,First=Take.Hold>=PryorsGlass::Twice ? End-PryorsGlass::Again : End;
        return Soft(First+Rise[0],First+Rise[1],T)*(1.-Soft(End+Fall[0],End+Fall[1],T));
    }
    // One at each blow, for the last centimetres to the glass.
    double Near(const FTake& Take,double T)
    {
        double Out=0;
        for (double Blow=Take.Hold-PryorsGlass::Last;Blow>.3;Blow-=PryorsGlass::Again)
            Out=FMath::Max(Out,Ease(Blow-.16,Blow-.01,T)*(1.-Ease(Blow+.04,Blow+.2,T)));
        return Out;
    }

    bool Active(const APryorsCharacter& Runner) { return Runner.Smash.Start>=0. && (Runner.Smash.Weight>0.f || Runner.Smash.StepIn>0.f); }
    double Lead(const FVector& Way,bool bMirror)
    {
        return (bMirror ? -1. : 1.)*FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(PryorsGlass::Aside/FMath::Max(1.,Way.Size2D()),0.,.9)));
    }

    // The study strikes from a fixed distance. The body steps to it, without going through what is behind.
    void MakeRoom(APryorsCharacter& Runner,const FTake& Take)
    {
        auto& Smash=Runner.Smash;
        const FVector Way=Runner.UnlockAt-Runner.GetActorLocation(),Ahead=Way.GetSafeNormal2D();
        const double Glass=FMath::Sqrt(FMath::Max(0.,Way.SizeSquared2D()-FMath::Square(PryorsGlass::Aside))),Radius=Runner.GetCapsuleComponent()->GetScaledCapsuleRadius();
        double Step=FMath::Clamp(double(Take.Blow.Y)-Glass,-Forth,Back);
        if (Step>0. && !Ahead.IsNearlyZero()) Step=FMath::Min(Step,FMath::Max(0.,PryorsUnlock::Gap(Runner,-Ahead,Radius+Back)-Radius));
        Smash.Step=float(Step);
        // Standing at the distance before the first blow.
        const double First=Smash.End-PryorsGlass::Last-(Take.Hold>=PryorsGlass::Twice ? PryorsGlass::Again : 0.)-Runner.Clock();
        Smash.StepSeconds=float(FMath::Clamp(First-.08,.15,.24));
    }

    void Update(APryorsCharacter& Runner,float Dt)
    {
        auto& Smash=Runner.Smash;
        const bool bAsked=Runner.UnlockGlass && Runner.UnlockStart>0.;
        if (!bAsked && Smash.Start<0.) return;
        auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh());
        const auto* Clip=FClip::Get();
        const double Now=Runner.Clock();
        const auto Stop=[&Smash]
        {
            Smash.Start=Smash.Cut=-1;
            Smash.Weight=Smash.StepIn=0.f;
            Smash.bOwns=false;
        };
        // The whole body belongs to something else.
        if (!Body || !Clip || Runner.Out() || Runner.Downed() || Runner.Ride || !Runner.OnFootNow() || Runner.HasCase() || Body->IsSimulatingPhysics())
        {
            Stop();
            return;
        }
        const double ShotAt=Runner.ShownShotAt();
        // The hands belong to something else.
        const bool bBusy=Runner.ReloadUntil>Now || Runner.Utility || Body->Throw.Active() || Runner.Consuming || Runner.Patient;
        const bool bStands=Runner.GetVelocity().Size()<25.;
        if (bAsked && Runner.UnlockStart!=Smash.Seen && Smash.Weight<=0.f && !bBusy && Now-ShotAt>.3)
        {
            Smash.Seen=Runner.UnlockStart;
            // Joined too late for a blow, it only sees the glass break.
            if (Runner.UnlockEnd-Now>=Shortest-.12)
            {
                // Still coming back from the last one: the body goes on from where it is.
                const float StepIn=Smash.StepIn;
                Stop();
                Smash.StepIn=StepIn;
                Smash.Start=Now;
                Smash.End=Runner.UnlockEnd;
                Smash.Model=Runner.UnlockGlass;
                Smash.bMirror=Body->HandMirror()>.5f && !Body->bMotionFree;
                Smash.Low=Runner.bIsCrouched ? 1.f : 0.f;
                Smash.Legs=bStands ? 1.f : 0.f;
                if (const auto* Take=Clip->Find(Body->Throw.bHush,Smash.Model,Runner.bIsCrouched,Smash.End-Smash.Seen);Take && StepIn<=0.f) MakeRoom(Runner,*Take);
            }
        }
        if (Smash.Start<0.) return;
        Smash.Low=FMath::FInterpConstantTo(Smash.Low,Runner.bIsCrouched ? 1.f : 0.f,Dt,1.f/.2f);
        // Hips and knees only join in while the runner stands.
        Smash.Legs=FMath::FInterpConstantTo(Smash.Legs,bStands ? 1.f : 0.f,Dt,7.f);
        const bool bOver=Now>=Smash.End-Free;
        if (Smash.Cut<0. && !bOver)
        {
            const bool bEnded=!bAsked || Runner.UnlockStart!=Smash.Seen,bShot=ShotAt>Smash.Start && Now-ShotAt<.3;
            if (bEnded || bShot || bBusy)
            {
                if (const auto* Take=Clip->Find(Body->Throw.bHush,Smash.Model,Smash.Low>.5f,Smash.End-Smash.Seen)) Smash.Held=Time(Runner,*Take);
                Smash.Cut=Now;
            }
        }
        Smash.bOwns=Smash.Cut<0. && !bOver;
        Smash.Weight=FMath::FInterpConstantTo(Smash.Weight,Smash.bOwns ? 1.f : 0.f,Dt,float(1./(Smash.bOwns ? Arrive : bBusy || Now-ShotAt<.3 ? Taken : LetGo)));
        Smash.StepIn=FMath::FInterpConstantTo(Smash.StepIn,Smash.bOwns && bStands ? 1.f : 0.f,Dt,float(1./(Smash.bOwns && bStands ? double(Smash.StepSeconds) : StepOut)));
        if (!Smash.bOwns && Smash.Weight<=0.f && Smash.StepIn<=0.f) Stop();
    }

    // The clip as this skeleton reads it, for each free arm.
    struct FRig
    {
        TWeakObjectPtr<const USkeletalMesh> Mesh;
        TArray<int32> Key[2],Parent;
        TArray<FQuat> Ref;
        int32 Hips=INDEX_NONE,Waist=INDEX_NONE;
        // Upper arms. The weapon is in the right one, and in the left one when mirrored.
        int32 Arm[2];
        // Thigh, calf and foot.
        int32 Leg[2][3];
        bool bValid=false;
    };
    const FRig& Rig(const USkeletalMesh& Mesh,const FClip& Clip)
    {
        static FRig Rig;
        const auto& Bones=Mesh.GetRefSkeleton();
        if (Rig.Mesh.Get()==&Mesh && Rig.Parent.Num()==Bones.GetNum()) return Rig;
        Rig=FRig();
        Rig.Mesh=&Mesh;
        for (int32 I=0;I<Bones.GetNum();++I)
        {
            Rig.Key[0].Add(Clip.Bones.IndexOfByKey(Bones.GetBoneName(I)));
            Rig.Key[1].Add(Clip.Partner.IndexOfByKey(Bones.GetBoneName(I)));
            Rig.Parent.Add(Bones.GetParentIndex(I));
            Rig.Ref.Add(FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones,I).GetRotation());
        }
        const auto Find=[&Bones](const TCHAR* Name) { return Bones.FindBoneIndex(Name); };
        Rig.Hips=Find(TEXT("pelvis"));
        Rig.Waist=Find(TEXT("spine_01"));
        Rig.Arm[0]=Find(TEXT("upperarm_r"));
        Rig.Arm[1]=Find(TEXT("upperarm_l"));
        static const TCHAR* const Legs[2][3]={{TEXT("thigh_l"),TEXT("calf_l"),TEXT("foot_l")},{TEXT("thigh_r"),TEXT("calf_r"),TEXT("foot_r")}};
        Rig.bValid=Rig.Hips!=INDEX_NONE && Rig.Waist!=INDEX_NONE && Rig.Arm[0]!=INDEX_NONE && Rig.Arm[1]!=INDEX_NONE;
        for (int32 S=0;S<2;++S)
            for (int32 I=0;I<3;++I)
            {
                Rig.Leg[S][I]=Find(Legs[S][I]);
                Rig.bValid=Rig.bValid && Rig.Leg[S][I]!=INDEX_NONE;
            }
        for (const auto& Keys:Rig.Key)
            for (const int32 Bone:{Rig.Hips,Rig.Waist}) Rig.bValid=Rig.bValid && Keys[Bone]!=INDEX_NONE;
        if (!Rig.bValid) UE_LOG(LogTemp,Error,TEXT("Smash: %s misses bones of the gesture"),*Mesh.GetName());
        return Rig;
    }

    struct FSample
    {
        const FTake& Take;
        int32 Width,Index;
        double Alpha;
        bool bMirror;
        FSample(const FTake& InTake,int32 Bones,double Hz,double T,bool bInMirror) : Take(InTake),Width(Bones+1),bMirror(bInMirror)
        {
            const double Frame=FMath::Clamp(T*Hz,0.,double(Take.Frames-1));
            Index=FMath::Min(int32(Frame),int32(Take.Frames)-2);
            Alpha=Frame-Index;
        }
        FTransform Track(int32 At) const
        {
            FTransform Out;
            Out.Blend(Take.Keys[Index*Width+At].Decode(),Take.Keys[(Index+1)*Width+At].Decode(),Alpha);
            if (!bMirror) return Out;
            const FVector P=Out.GetLocation();
            const FQuat Q=Out.GetRotation();
            return FTransform(FQuat(Q.X,-Q.Y,-Q.Z,Q.W),FVector(-P.X,P.Y,P.Z));
        }
    };

    void Turn(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,int32 Joint,const FQuat& By)
    {
        const FVector Pivot=Pose[Joint].GetLocation();
        for (int32 I=Joint;I<Pose.Num();++I)
            if (I==Joint || Ref.BoneIsChildOf(I,Joint))
            {
                Pose[I].SetLocation(Pivot+By.RotateVector(Pose[I].GetLocation()-Pivot));
                Pose[I].SetRotation((By*Pose[I].GetRotation()).GetNormalized());
            }
    }
    // The hips turn and go, and the feet stay or step. The knees keep the side they bend to.
    void Stand(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FRig& Bones,const FQuat& Twist,FVector Way,const FVector (&Steps)[2],const FVector& Ahead)
    {
        FVector Foot[2];
        FQuat Sole[2];
        for (int32 S=0;S<2;++S)
        {
            Foot[S]=Pose[Bones.Leg[S][2]].GetLocation()+Steps[S];
            Sole[S]=Pose[Bones.Leg[S][2]].GetRotation();
        }
        Turn(Pose,Ref,Bones.Hips,Twist);
        const auto At=[&Pose](int32 Bone) { return Pose[Bone].GetLocation(); };
        // Down just enough for both legs to reach.
        double Sink=0.;
        for (int32 S=0;S<2;++S)
        {
            const int32* Leg=Bones.Leg[S];
            const FVector Top=At(Leg[0])+Way;
            const double Long=(FVector::Distance(At(Leg[1]),At(Leg[0]))+FVector::Distance(At(Leg[2]),At(Leg[1])))*.998;
            Sink=FMath::Max(Sink,Top.Z-Foot[S].Z-FMath::Sqrt(FMath::Max(0.,Long*Long-(Foot[S]-Top).SizeSquared2D())));
        }
        Way.Z-=FMath::Min(Sink,6.);
        FVector Knee[2];
        for (int32 S=0;S<2;++S) Knee[S]=At(Bones.Leg[S][1])+FVector(Way.X,Way.Y,0.)*.5;
        for (int32 I=Bones.Hips;I<Pose.Num();++I)
            if (I==Bones.Hips || Ref.BoneIsChildOf(I,Bones.Hips)) Pose[I].AddToTranslation(Way);
        for (int32 S=0;S<2;++S)
        {
            const int32* Leg=Bones.Leg[S];
            const FVector Top=At(Leg[0]),Line=Foot[S]-Top;
            const double A=FVector::Distance(At(Leg[1]),Top),B=FVector::Distance(At(Leg[2]),At(Leg[1]));
            const double Long=FMath::Clamp(Line.Size(),10.,(A+B)*.998);
            const FVector Axis=Line.GetSafeNormal(),Out=(FVector::VectorPlaneProject(Knee[S]+Ahead*9.-Top,Axis)).GetSafeNormal();
            const double Along=(A*A-B*B+Long*Long)/(2.*Long);
            const FVector Bend=Top+Axis*Along+Out*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
            Turn(Pose,Ref,Leg[0],FQuat::FindBetweenVectors(At(Leg[1])-Top,Bend-Top));
            Turn(Pose,Ref,Leg[1],FQuat::FindBetweenVectors(At(Leg[2])-At(Leg[1]),Top+Axis*Long-At(Leg[1])));
            Turn(Pose,Ref,Leg[2],Sole[S]*Pose[Leg[2]].GetRotation().Inverse());
        }
    }

    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner,double Turned)
    {
        const auto& Smash=Runner.Smash;
        const auto* Clip=FClip::Get();
        if (!Clip || !Active(Runner)) return;
        const FRig& Bones=Rig(Mesh,*Clip);
        const int32 Num=Pose.Num();
        if (!Bones.bValid || Num!=Bones.Parent.Num()) return;
        auto* Body=CastChecked<UPryorsBodyMesh>(Runner.GetMesh());
        const auto& Ref=Mesh.GetRefSkeleton();
        const double Length=Smash.End-Smash.Seen;
        const FTake* Takes[2]={Clip->Find(Body->Throw.bHush,Smash.Model,false,Length),Clip->Find(Body->Throw.bHush,Smash.Model,true,Length)};
        if (!Takes[0] || !Takes[1]) return;
        const TArray<int32>& Keys=Bones.Key[Smash.bMirror ? 1 : 0];
        const double Low=Ease(0.,1.,Smash.Low),T=Time(Runner,*Takes[0]);
        const FSample High(*Takes[0],Clip->Bones.Num(),Clip->Hz,T,Smash.bMirror),Down(*Takes[1],Clip->Bones.Num(),Clip->Hz,T,Smash.bMirror);
        const auto Track=[&](int32 At)
        {
            if (Low<=0.) return High.Track(At);
            if (Low>=1.) return Down.Track(At);
            FTransform Out;
            Out.Blend(High.Track(At),Down.Track(At),Low);
            return Out;
        };
        // Rotations are recorded as component-space changes from bind, so no bone roll is baked in.
        TArray<FTransform,TInlineAllocator<128>> Solved;
        Solved.SetNum(Num);
        for (int32 I=0;I<Num;++I)
            if (const int32 Key=Keys[I];Key!=INDEX_NONE)
            {
                Solved[I]=Track(Key+1);
                Solved[I].SetRotation((Solved[I].GetRotation()*Bones.Ref[I]).GetNormalized());
            }

        const double Weight=Ease(0.,1.,Smash.Weight)*Mix(*Takes[0],T);
        TArray<FTransform,TInlineAllocator<128>> Live;
        Live.Append(Pose);
        const FQuat Facing(FVector::UpVector,FMath::DegreesToRadians(Turned));
        if (Smash.Legs>0.f)
        {
            const FTransform Hips=Track(0);
            const double Step=Smash.Step*Smash.Legs;
            // What is left between this body and the study: where its hips are, and where the glass is once it has stepped.
            const FVector Blow=FMath::Lerp(FVector(Takes[0]->Blow),FVector(Takes[1]->Blow),Low)*FVector(Smash.bMirror ? -1. : 1.,1.,1.);
            const FVector Glass=Facing.UnrotateVector(Body->GetComponentTransform().InverseTransformPosition(Runner.UnlockAt));
            const FVector Off=Facing.UnrotateVector(Live[Bones.Hips].GetLocation())-(Solved[Bones.Hips].GetLocation()-Hips.GetLocation());
            const FVector Left=Glass+FVector(0.,Step,0.)-Blow-Off;
            const FVector Miss(FMath::Clamp(Left.X,-5.,5.),FMath::Clamp(Left.Y,-6.,10.),FMath::Clamp(Left.Z,-7.,3.));
            FVector Steps[2];
            for (int32 S=0;S<2;++S)
            {
                const double Part=S ? Ease(0.,.6,Smash.StepIn) : Ease(.4,1.,Smash.StepIn);
                Steps[S]=Facing.RotateVector(FVector(0.,-Step*Part,FMath::Min(1.,FMath::Abs(Step)/8.)*3.*FMath::Sin(UE_DOUBLE_PI*Part)));
            }
            const FVector Way=(Hips.GetLocation()+Miss*Near(*Takes[0],T))*(Weight*Smash.Legs)-FVector(0.,Step*Ease(0.,1.,Smash.StepIn),0.);
            const FQuat Twist=FQuat::Slerp(FQuat::Identity,Hips.GetRotation(),Weight*Smash.Legs);
            Stand(Pose,Ref,Bones,Facing*Twist*Facing.Inverse(),Facing.RotateVector(Way),Steps,Facing.RotateVector(FVector::RightVector));
        }
        if (Weight<=0.) return;

        // Mixed joint by joint from the waist up, so nothing changes length. The weapon arm is not in the clip and follows the chest.
        TArray<bool,TInlineAllocator<128>> Upper;
        Upper.Init(false,Num);
        const auto Plain=[](FTransform In) { In.SetScale3D(FVector::OneVector); return In; };
        for (int32 I=Bones.Waist;I<Num;++I)
        {
            const int32 Parent=Bones.Parent[I];
            Upper[I]=I==Bones.Waist || (Parent>=0 && Upper[Parent]);
            if (!Upper[I]) continue;
            const FVector Scale=Pose[I].GetScale3D();
            FTransform To=Plain(Live[I]).GetRelativeTransform(Plain(Live[Parent]));
            if (Keys[I]!=INDEX_NONE && Keys[Parent]!=INDEX_NONE)
            {
                const FTransform From=To;
                To.Blend(From,Solved[I].GetRelativeTransform(Solved[Parent]),Weight);
            }
            Pose[I]=To*Plain(Pose[Parent]);
            Pose[I].NormalizeRotation();
            Pose[I].SetScale3D(Scale);
        }
        // The weapon turns with the line of the shoulders but never leans with them, so the raised barrel stays out of the furniture.
        const auto Across=[&Bones](const auto& In)
        {
            const FVector Line=In[Bones.Arm[1]].GetLocation()-In[Bones.Arm[0]].GetLocation();
            return FMath::Atan2(Line.Y,Line.X);
        };
        const FQuat Yaw(FVector::UpVector,FMath::FindDeltaAngleRadians(Across(Live),Across(Pose)));
        const int32 Arm=Bones.Arm[Smash.bMirror ? 1 : 0];
        Turn(Pose,Ref,Arm,(Yaw*Live[Arm].GetRotation()*Pose[Arm].GetRotation().Inverse()).GetNormalized());
    }
}
