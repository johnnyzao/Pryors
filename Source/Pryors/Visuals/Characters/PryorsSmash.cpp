#include "PryorsSmash.h"
#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "PryorsGlass.h"
#include "PryorsUnlock.h"
#include "PryorsWeaponStrike.h"
#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace PryorsSmash
{
#if !UE_BUILD_SHIPPING
    bool bCombatBefore=false;
#endif
    // Seconds: into the gesture, let go, and taken by a shot or another action.
    constexpr double Arrive=.1,LetGo=.14,Taken=.08;
    // The clip is back in the pose of the game this long before the piece opens.
    constexpr double Free=.06;
    // The recorded blow comes in and leaves by itself, in seconds from the first blow and from the last one.
    constexpr double Rise[2]={-.58,-.387},Fall[2]={.243,.503};
    // Longest step to the distance of the study, back and forward, and its way out in seconds.
    constexpr double Back=28.,Forth=20.,StepOut=.3;
    // A weapon reaches further than the fist, so the body goes further back.
    constexpr double BackArmed=46.;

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

    // One blow with a weapon, at the same second of every take.
    struct FStrike
    {
        uint32 Weapon=0,Body=0,Aim=0,Frames=0;
        FVector3f Blow=FVector3f::ZeroVector;
        // The fingers, which hold one pose, then the frames: the way of the hips, the bones and the weapon.
        TArray<FKeyPose> Keys;
    };
    struct FStrikes
    {
        // The moving bones, then the fingers. The weapon is the last moving track.
        TArray<FName> Bones,Partner;
        TArray<FStrike> Takes;
        int32 Moving=0,Still=0;
        float Hz=0,Before=0;

        bool Load()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Strike.bin")))) return false;
            FMemoryReader R(Bytes);
            ANSICHAR Magic[4]={};
            uint32 Version=0,Count=0,Fingers=0,Total=0;
            R.Serialize(Magic,4);
            R<<Version<<Count<<Fingers<<Total<<Hz<<Before;
            if (R.IsError() || FMemory::Memcmp(Magic,"STRK",4) || Version!=1 || Count<2 || Count>128 || Fingers>128 || !Total || Total>256 || Hz<10.f) return false;
            Moving=int32(Count)-1;
            Still=int32(Fingers);
            for (uint32 I=0;I<Count+Fingers;++I)
            {
                uint16 Length=0;
                ANSICHAR Raw[96]={};
                R<<Length;
                if (!Length || Length>=sizeof(Raw)) return false;
                R.Serialize(Raw,Length);
                if (R.IsError()) return false;
                if (I==uint32(Moving)) continue;
                FString Name=ANSI_TO_TCHAR(Raw);
                Bones.Add(FName(*Name));
                // Both arms are recorded, so the sides change places.
                if (Name.EndsWith(TEXT("_l"))) Name=Name.LeftChop(2)+TEXT("_r");
                else if (Name.EndsWith(TEXT("_r"))) Name=Name.LeftChop(2)+TEXT("_l");
                Partner.Add(FName(*Name));
            }
            for (uint32 I=0;I<Total;++I)
            {
                auto& Take=Takes.AddDefaulted_GetRef();
                R<<Take.Weapon<<Take.Body<<Take.Aim<<Take.Frames<<Take.Blow.X<<Take.Blow.Y<<Take.Blow.Z;
                if (R.IsError() || Take.Frames<2 || Take.Frames>1024) return false;
                const int32 Num=Still+int32(Take.Frames)*(Moving+2);
                if (int64(Num)*int64(sizeof(FKeyPose))>R.TotalSize()-R.Tell()) return false;
                Take.Keys.SetNumUninitialized(Num);
                R.Serialize(Take.Keys.GetData(),int64(Num)*sizeof(FKeyPose));
            }
            return !R.IsError() && R.Tell()==R.TotalSize();
        }
        static const FStrikes* Get()
        {
            static const FStrikes* Clip=[]() -> const FStrikes*
            {
                auto* Loaded=new FStrikes;
                if (Loaded->Load()) return Loaded;
                UE_LOG(LogTemp,Error,TEXT("Smash: invalid or missing Pryors/Motion/Strike.bin"));
                delete Loaded;
                return nullptr;
            }();
            return Clip;
        }
        const FStrike* FindAim(int32 Weapon,bool bHush,uint32 Aim) const
        {
            for (const auto& Take:Takes)
                if (Take.Weapon==uint32(Weapon) && Take.Body==uint32(bHush) && Take.Aim==Aim) return &Take;
            return nullptr;
        }
        // Standing at the jewelry counter the weapon comes down on its top.
        const FStrike* Find(int32 Weapon,bool bHush,int32 Model,bool bLow) const
        {
            const auto* Pane=PryorsGlass::Find(Model);
            const uint32 Aim=bLow ? 1 : Pane && Pane->Over>0. ? 2 : 0;
            return FindAim(Weapon,bHush,Aim);
        }
    };

    // The blow both kinds of clip answer: how long the wait is, and the point they meet.
    struct FPlan
    {
        double Hold=0;
        FVector Blow=FVector::ZeroVector;
        bool bValid=false;
    };
    FPlan Plan(const FPryorsSmash& Smash,bool bHush,bool bLow)
    {
        const double Length=Smash.End-Smash.Seen;
        if (Smash.Weapon!=INDEX_NONE)
        {
            const auto* Clip=FStrikes::Get();
            const auto* Take=Clip ? Clip->Find(Smash.Weapon,bHush,Smash.Model,bLow) : nullptr;
            return Take ? FPlan{Length,FVector(Take->Blow),true} : FPlan();
        }
        const auto* Clip=FClip::Get();
        const auto* Take=Clip ? Clip->Find(bHush,Smash.Model,bLow,Length) : nullptr;
        return Take ? FPlan{double(Take->Hold),FVector(Take->Blow),true} : FPlan();
    }

    // Counted from the end, so the blow lands when the glass breaks, whatever is left of the wait.
    double Time(const APryorsCharacter& Runner,const FPlan& Take)
    {
        const auto& Smash=Runner.Smash;
        return Smash.Cut>=0. ? Smash.Held : FMath::Clamp(double(Take.Hold)-(Smash.End-Runner.Clock()),0.,double(Take.Hold));
    }
    double Ease(double A,double B,double X) { return FMath::SmoothStep(A,B,X); }
    // How much of the recorded blow is in. Before and after it, the body is exactly the one of the game.
    double Mix(const FPlan& Take,double T)
    {
        const auto Soft=[](double A,double B,double X) { X=FMath::Clamp((X-A)/(B-A),0.,1.); return X*X*X*(X*(6.*X-15.)+10.); };
        const double End=Take.Hold-PryorsGlass::Last,First=Take.Hold>=PryorsGlass::Twice ? End-PryorsGlass::Again : End;
        return Soft(First+Rise[0],First+Rise[1],T)*(1.-Soft(End+Fall[0],End+Fall[1],T));
    }
    // One at each blow, for the last centimetres to the glass.
    double Near(const FPlan& Take,double T)
    {
        double Out=0;
        for (double Blow=Take.Hold-PryorsGlass::Last;Blow>.3;Blow-=PryorsGlass::Again)
            Out=FMath::Max(Out,Ease(Blow-.16,Blow-.01,T)*(1.-Ease(Blow+.04,Blow+.2,T)));
        return Out;
    }

    bool Active(const APryorsCharacter& Runner) { return Runner.Smash.Start>=0. && (Runner.Smash.Weight>0.f || Runner.Smash.StepIn>0.f); }
    double Lead(const FVector& Way,bool bMirror,uint8 Glass)
    {
        return Glass&Armed ? 0. : (bMirror ? -1. : 1.)*FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(PryorsGlass::Aside/FMath::Max(1.,Way.Size2D()),0.,.9)));
    }

    // The study strikes from a fixed distance. The body steps to it, without going through what is behind.
    void MakeRoom(APryorsCharacter& Runner,const FPlan& Take)
    {
        auto& Smash=Runner.Smash;
        const bool bArmed=Smash.Weapon!=INDEX_NONE;
        const double Most=bArmed ? BackArmed : Back,Side=bArmed ? 0. : PryorsGlass::Aside;
        const FVector Way=Runner.UnlockAt-Runner.GetActorLocation(),Ahead=Way.GetSafeNormal2D();
        const double Glass=FMath::Sqrt(FMath::Max(0.,Way.SizeSquared2D()-FMath::Square(Side))),Radius=Runner.GetCapsuleComponent()->GetScaledCapsuleRadius();
        double Step=FMath::Clamp(Take.Blow.Y-Glass,-Forth,Most);
        if (Step>0. && !Ahead.IsNearlyZero()) Step=FMath::Min(Step,FMath::Max(0.,PryorsUnlock::Gap(Runner,-Ahead,Radius+Most)-Radius));
        Smash.Step=float(Step);
        // Standing at the distance before the first blow.
        const double First=Smash.End-PryorsGlass::Last-(Take.Hold>=PryorsGlass::Twice ? PryorsGlass::Again : 0.)-Runner.Clock();
        Smash.StepSeconds=float(FMath::Clamp(First-.08,.15,.24));
    }

    // Nothing in the way of the weapon: it is out and the hands are on it.
    bool InHands(const APryorsCharacter& Runner)
    {
        return !Runner.bHolstered && !Runner.Utility && !Runner.HasCase() && !Runner.HandsTaken();
    }
    bool Strikes(const APryorsCharacter& Runner,int32 Model,const FVector& At)
    {
        const auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh());
        const auto* Clip=FStrikes::Get();
        const auto* Take=Body && Clip && InHands(Runner) ? Clip->Find(Runner.DesignIndex(),Body->Throw.bHush,Model,Runner.bIsCrouched) : nullptr;
        if (!Take) return false;
        const FVector Way=At-Runner.GetActorLocation(),Ahead=Way.GetSafeNormal2D();
        const double Step=FMath::Min(double(Take->Blow.Y)-Way.Size2D(),BackArmed),Radius=Runner.GetCapsuleComponent()->GetScaledCapsuleRadius();
        // The solved blow gives way ten centimetres by itself.
        return Step<=8. || Ahead.IsNearlyZero() || PryorsUnlock::Gap(Runner,-Ahead,Radius+BackArmed)-Radius>=Step-8.;
    }

    void Update(APryorsCharacter& Runner,float Dt)
    {
        auto& Smash=Runner.Smash;
        const bool bAsked=Runner.UnlockGlass && Runner.UnlockStart>0.;
        const bool bCombat=Runner.WeaponStrikeActive();
        if (!bAsked && !bCombat && Smash.Start<0.) return;
        auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh());
        const double Now=Runner.Clock();
        const auto Stop=[&Smash]
        {
            Smash.Start=Smash.Cut=-1;
            Smash.Weight=Smash.StepIn=0.f;
            Smash.bOwns=Smash.bCombat=false;
        };
        // The whole body belongs to something else.
        if (!Body || Runner.Out() || Runner.Downed() || Runner.Ride || !Runner.OnFootNow() || Runner.HasCase() || Body->IsSimulatingPhysics())
        {
            Stop();
            return;
        }
        const double ShotAt=Runner.ShownShotAt();
        // The hands belong to something else.
        const bool bBusy=Runner.ReloadUntil>Now || Runner.Utility || Body->Throw.Active() || Runner.Consuming || Runner.Patient;
        const bool bStands=Runner.GetVelocity().Size()<25.;
        if (bCombat && Smash.StepIn<=0.f)
        {
            const double Token=Runner.WeaponStrikeToken();
            if ((!Smash.bCombat || Token!=Smash.Seen) && !bBusy && InHands(Runner))
            {
                const int32 Design=Runner.WeaponStrikeDesign()!=INDEX_NONE ? Runner.WeaponStrikeDesign() : Runner.DesignIndex();
                if (const auto* Clip=FStrikes::Get(); Clip && Clip->FindAim(Design,Body->Throw.bHush,0))
                {
                    Stop();
                    Smash.bCombat=true;
                    Smash.Seen=Token;
                    Smash.Start=Now;
                    Smash.End=Now+PryorsWeaponStrike::HandsBackSeconds;
                    Smash.Model=0;
                    Smash.Weapon=Design;
                    Smash.GripIn=0.f;
                    Smash.bMirror=Body->HandMirror()>.5f && !Body->bMotionFree;
                    Smash.Low=Runner.bIsCrouched ? 1.f : 0.f;
                    Smash.Legs=bStands ? 1.f : 0.f;
                    Smash.Weight=1.f;
                    Smash.bOwns=true;
                }
            }
        }
        if (Smash.bCombat)
        {
            if (Smash.Start<0.) return;
            Smash.Low=FMath::FInterpConstantTo(Smash.Low,Runner.bIsCrouched ? 1.f : 0.f,Dt,1.f/.2f);
            // Hips and knees only join in while the runner stands, without stepping forward.
            Smash.Legs=FMath::FInterpConstantTo(Smash.Legs,bStands ? 1.f : 0.f,Dt,7.f);
            const double Age=Runner.WeaponStrikeAge();
            if (Smash.Cut<0.)
            {
                if (!bCombat && Age>=PryorsWeaponStrike::HandsBackSeconds-1e-4 && Runner.WeaponStrikeToken()==Smash.Seen)
                {
                    Stop();
                    return;
                }
                const bool bGone=Runner.DesignIndex()!=Smash.Weapon || !InHands(Runner);
                if (!bCombat || Runner.WeaponStrikeToken()!=Smash.Seen || bGone || bBusy)
                {
                    Smash.Held=FMath::Clamp(Age>=0. ? Age : Smash.Held,0.,PryorsWeaponStrike::HandsBackSeconds);
                    Smash.Cut=Now;
                }
                else Smash.Held=Age;
            }
            Smash.bOwns=Smash.Cut<0.;
            if (!Smash.bOwns)
                Smash.Weight=FMath::FInterpConstantTo(Smash.Weight,0.f,Dt,float(1./(bBusy ? Taken : LetGo)));
            if (!Smash.bOwns && Smash.Weight<=0.f) Stop();
            return;
        }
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
                Smash.Model=Runner.UnlockGlass&~Armed;
                Smash.Weapon=(Runner.UnlockGlass&Armed) && InHands(Runner) ? Runner.DesignIndex() : INDEX_NONE;
                Smash.GripIn=0.f;
                Smash.bMirror=Body->HandMirror()>.5f && !Body->bMotionFree;
                Smash.Low=Runner.bIsCrouched ? 1.f : 0.f;
                Smash.Legs=bStands ? 1.f : 0.f;
                if (const FPlan Take=Plan(Smash,Body->Throw.bHush,Runner.bIsCrouched);Take.bValid && StepIn<=0.f) MakeRoom(Runner,Take);
            }
        }
        if (Smash.Start<0.) return;
        Smash.Low=FMath::FInterpConstantTo(Smash.Low,Runner.bIsCrouched ? 1.f : 0.f,Dt,1.f/.2f);
        // Hips and knees only join in while the runner stands.
        Smash.Legs=FMath::FInterpConstantTo(Smash.Legs,bStands ? 1.f : 0.f,Dt,7.f);
        const bool bOver=Now>=Smash.End-Free;
        if (Smash.Cut<0. && !bOver)
        {
            // Another weapon, or none, ends the blow of this one.
            const bool bGone=Smash.Weapon!=INDEX_NONE && (Runner.DesignIndex()!=Smash.Weapon || !InHands(Runner));
            const bool bEnded=!bAsked || Runner.UnlockStart!=Smash.Seen || bGone,bShot=ShotAt>Smash.Start && Now-ShotAt<.3;
            if (bEnded || bShot || bBusy)
            {
                if (const FPlan Take=Plan(Smash,Body->Throw.bHush,Smash.Low>.5f);Take.bValid) Smash.Held=Time(Runner,Take);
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
        // Wrists and their bind-pose forearm axes (component space) for decoupled swing-twist blending.
        int32 Hand[2]={INDEX_NONE,INDEX_NONE};
        FVector HandAxis[2]={FVector::ForwardVector,FVector::ForwardVector};
        // Thigh, calf and foot.
        int32 Leg[2][3];
        bool bValid=false;
    };
    template<class T> const FRig& Rig(const USkeletalMesh& Mesh,const T& Clip)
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
        static const TCHAR* const Hands[2]={TEXT("hand_l"),TEXT("hand_r")};
        for (int32 S=0;S<2;++S)
        {
            Rig.Hand[S]=Find(Hands[S]);
            if (Rig.Hand[S]!=INDEX_NONE && Rig.Parent[Rig.Hand[S]]!=INDEX_NONE)
            {
                const int32 Parent=Rig.Parent[Rig.Hand[S]];
                const FVector A=FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones,Parent).GetLocation();
                const FVector B=FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones,Rig.Hand[S]).GetLocation();
                Rig.HandAxis[S]=(B-A).GetSafeNormal();
            }
        }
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

    FTransform Mirrored(const FTransform& In)
    {
        const FVector P=In.GetLocation();
        const FQuat Q=In.GetRotation();
        return FTransform(FQuat(Q.X,-Q.Y,-Q.Z,Q.W),FVector(-P.X,P.Y,P.Z));
    }
    // A take of a weapon, From seconds after its blow, and the rest of the way to To: the first blow of two runs into the next.
    struct FBlow
    {
        const FStrikes& Clip;
        const FStrike& Take;
        double From,To,Share;
        bool bMirror;
        FTransform At(int32 Track,double After) const
        {
            const int32 Width=Clip.Moving+2;
            const double Frame=FMath::Clamp((Clip.Before+After)*Clip.Hz,0.,double(Take.Frames-1));
            const int32 Index=FMath::Min(int32(Frame),int32(Take.Frames)-2),First=Clip.Still+Index*Width+Track;
            FTransform Out;
            Out.Blend(Take.Keys[First].Decode(),Take.Keys[First+Width].Decode(),Frame-Index);
            return Out;
        }
        // Track 0 is the way the hips go, then the bones, the weapon and the fingers.
        FTransform Track(int32 Which) const
        {
            FTransform Out;
            if (Which>Clip.Moving+1) Out=Take.Keys[Which-Clip.Moving-2].Decode();
            else if (Share<=0.) Out=At(Which,From);
            else if (Share>=1.) Out=At(Which,To);
            else Out.Blend(At(Which,From),At(Which,To),Share);
            return bMirror ? Mirrored(Out) : Out;
        }
    };
    FBlow BlowAt(const FStrikes& Clip,const FStrike& Take,const FPlan& Plan,double T,bool bMirror)
    {
        const double Last=T-(Plan.Hold-PryorsGlass::Last);
        if (Plan.Hold<PryorsGlass::Twice) return {Clip,Take,Last,Last,1.,bMirror};
        const double First=Last+PryorsGlass::Again;
        return {Clip,Take,First,Last,Ease(.06,.3,First),bMirror};
    }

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
    void Stand(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FRig& Bones,const FQuat& Twist,FVector Way,const FVector (&Steps)[2],const FVector& Ahead,double KneeWeight=1.)
    {
        if (KneeWeight<=0.) return;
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
            const FVector Axis=Line.GetSafeNormal(),Out=(FVector::VectorPlaneProject(Knee[S]+Ahead*(9.*KneeWeight)-Top,Axis)).GetSafeNormal();
            const double Along=(A*A-B*B+Long*Long)/(2.*Long);
            const FVector Bend=Top+Axis*Along+Out*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
            Turn(Pose,Ref,Leg[0],FQuat::FindBetweenVectors(At(Leg[1])-Top,Bend-Top));
            Turn(Pose,Ref,Leg[1],FQuat::FindBetweenVectors(At(Leg[2])-At(Leg[1]),Top+Axis*Long-At(Leg[1])));
            Turn(Pose,Ref,Leg[2],Sole[S]*Pose[Leg[2]].GetRotation().Inverse());
        }
    }

    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner,double Turned)
    {
        auto& Smash=Runner.Smash;
        const bool bArmed=Smash.Weapon!=INDEX_NONE;
        const auto* Clip=FClip::Get();
        const auto* Strikes=FStrikes::Get();
        Smash.GripIn=0.f;
        if (!Active(Runner) || (bArmed ? !Strikes : !Clip)) return;
        const FRig& Bones=bArmed ? Rig(Mesh,*Strikes) : Rig(Mesh,*Clip);
        const int32 Num=Pose.Num();
        if (!Bones.bValid || Num!=Bones.Parent.Num()) return;
        auto* Body=CastChecked<UPryorsBodyMesh>(Runner.GetMesh());
        const auto& Ref=Mesh.GetRefSkeleton();
        const auto StrikeTake=[&](bool bLow) -> const FStrike*
        {
            return Smash.bCombat ? Strikes->FindAim(Smash.Weapon,Body->Throw.bHush,bLow ? 1 : 0) :
                Strikes->Find(Smash.Weapon,Body->Throw.bHush,Smash.Model,bLow);
        };
        FPlan Plans[2];
        if (Smash.bCombat)
        {
            const auto* StandTake=StrikeTake(false),*LowTake=StrikeTake(true);
            if (!StandTake || !LowTake) return;
            Plans[0]={PryorsWeaponStrike::HandsBackSeconds,FVector(StandTake->Blow),true};
            Plans[1]={PryorsWeaponStrike::HandsBackSeconds,FVector(LowTake->Blow),true};
        }
        else
        {
            Plans[0]=Plan(Smash,Body->Throw.bHush,false);
            Plans[1]=Plan(Smash,Body->Throw.bHush,true);
            if (!Plans[0].bValid || !Plans[1].bValid) return;
        }
        const TArray<int32>& Keys=Bones.Key[Smash.bMirror ? 1 : 0];
        const double Low=Ease(0.,1.,Smash.Low);
        const bool bBefore=
#if !UE_BUILD_SHIPPING
            bCombatBefore;
#else
            false;
#endif
        const bool bCombatLong=Smash.bCombat && !WeaponDesigns::IsPistol(Smash.Weapon) && !bBefore;
        const bool bPistolCurve=!bCombatLong;
        const double CombatAge=Smash.bCombat ? (Smash.Cut>=0. ? Smash.Held : FMath::Clamp(Runner.WeaponStrikeAge(),0.,PryorsWeaponStrike::HandsBackSeconds)) : 0.;
        const double CombatAfter=Smash.bCombat ? (bBefore ? PryorsWeaponStrike::AfterBefore(WeaponDesigns::IsPistol(Smash.Weapon),CombatAge) : PryorsWeaponStrike::After(bPistolCurve,CombatAge)) : 0.;
        // Kinetic chain for long guns: hips and spine lead the arms by ~24 ms through the strike acceleration (zero in deep wind-up & ends).
        const double LeadEnv=bCombatLong ? FMath::SmoothStep(.12,.22,CombatAge)*(1.-FMath::SmoothStep(.34,.56,CombatAge)) : 0.;
        const double TrunkAge=bCombatLong ? FMath::Clamp(CombatAge+.024*LeadEnv,0.,PryorsWeaponStrike::HandsBackSeconds) : CombatAge;
        const double TrunkAfter=bCombatLong ? PryorsWeaponStrike::After(false,TrunkAge) : CombatAfter;
        const double T=Smash.bCombat ? CombatAge : Time(Runner,Plans[0]);
        const auto ReadAt=[&](bool bLow,int32 At,double UseAfter)
        {
            if (Smash.bCombat) return FBlow{*Strikes,*StrikeTake(bLow),UseAfter,UseAfter,1.,Smash.bMirror}.Track(At);
            if (bArmed) return BlowAt(*Strikes,*StrikeTake(bLow),Plans[bLow],T,Smash.bMirror).Track(At);
            return FSample(*Clip->Find(Body->Throw.bHush,Smash.Model,bLow,Smash.End-Smash.Seen),Clip->Bones.Num(),Clip->Hz,T,Smash.bMirror).Track(At);
        };
        const auto TrackAt=[&](int32 At,double UseAfter)
        {
            if (Low<=0.) return ReadAt(false,At,UseAfter);
            if (Low>=1.) return ReadAt(true,At,UseAfter);
            FTransform Out;
            Out.Blend(ReadAt(false,At,UseAfter),ReadAt(true,At,UseAfter),Low);
            return Out;
        };
        const auto Track=[&](int32 At) { return TrackAt(At,CombatAfter); };
        const int32 SpineTop=Ref.FindBoneIndex(TEXT("spine_05"));
        const int32 NeckBase=Ref.FindBoneIndex(TEXT("neck_01"));
        // Rotations are recorded as component-space changes from bind, so no bone roll is baked in.
        TArray<FTransform,TInlineAllocator<128>> Solved;
        Solved.SetNum(Num);
        for (int32 I=0;I<Num;++I)
            if (const int32 Key=Keys[I];Key!=INDEX_NONE)
            {
                const bool bTrunkLead=bCombatLong && (I==Bones.Hips || (SpineTop!=INDEX_NONE && (I==SpineTop || (Ref.BoneIsChildOf(I,Bones.Hips) && Ref.BoneIsChildOf(SpineTop,I)))));
                // The weapon has a track between the bones and the fingers.
                Solved[I]=TrackAt(Key+(bArmed && Key>=Strikes->Moving ? 2 : 1),bTrunkLead ? TrunkAfter : CombatAfter);
                Solved[I].SetRotation((Solved[I].GetRotation()*Bones.Ref[I]).GetNormalized());
            }

        const double Weight=Ease(0.,1.,Smash.Weight)*(Smash.bCombat ? (bBefore ? PryorsWeaponStrike::MixBefore(CombatAge) : PryorsWeaponStrike::Mix(CombatAge,bPistolCurve)) : Mix(Plans[0],T));
        TArray<FTransform,TInlineAllocator<128>> Live;
        Live.Append(Pose);
        const FQuat Facing(FVector::UpVector,FMath::DegreesToRadians(Turned));
        if (Smash.Legs>0.f)
        {
            const FTransform Hips=Track(0);
            if (Smash.bCombat)
            {
                const FTransform HipsUse=bCombatLong ? TrackAt(0,TrunkAfter) : Hips;
                const FVector Steps[2]={FVector::ZeroVector,FVector::ZeroVector};
                const FVector Way=HipsUse.GetLocation()*(Weight*Smash.Legs);
                // Subtle kinetic-chain hip load/drive for standing long guns (0 at press & finish, no step/lunge).
                double HipYawDeg=0.;
                if (bCombatLong && Low<1.)
                {
                    const double Load=FMath::Sin(UE_DOUBLE_PI*FMath::Clamp(CombatAge/.18,0.,1.))*(CombatAge<.18 ? 1. : 0.);
                    const double Drive=FMath::Sin(UE_DOUBLE_PI*FMath::Clamp((CombatAge-.14)/.30,0.,1.))*(CombatAge>.14 && CombatAge<.44 ? 1. : 0.);
                    HipYawDeg=(Smash.bMirror ? 1. : -1.)*(-4.5*Load+6.5*Drive)*Weight*Smash.Legs*(1.-Low);
                }
                const FQuat ExtraHip(FVector::UpVector,FMath::DegreesToRadians(HipYawDeg));
                const FQuat Twist=ExtraHip*FQuat::Slerp(FQuat::Identity,HipsUse.GetRotation(),Weight*Smash.Legs);
                Stand(Pose,Ref,Bones,Facing*Twist*Facing.Inverse(),Facing.RotateVector(Way),Steps,Facing.RotateVector(FVector::RightVector),Weight*Smash.Legs);
            }
            else
            {
                const double Step=Smash.Step*Smash.Legs;
                // What is left between this body and the study: where its hips are, and where the glass is once it has stepped.
                const FVector Blow=FMath::Lerp(Plans[0].Blow,Plans[1].Blow,Low)*FVector(Smash.bMirror ? -1. : 1.,1.,1.);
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
                const FVector Way=(Hips.GetLocation()+Miss*Near(Plans[0],T))*(Weight*Smash.Legs)-FVector(0.,Step*Ease(0.,1.,Smash.StepIn),0.);
                const FQuat Twist=FQuat::Slerp(FQuat::Identity,Hips.GetRotation(),Weight*Smash.Legs);
                Stand(Pose,Ref,Bones,Facing*Twist*Facing.Inverse(),Facing.RotateVector(Way),Steps,Facing.RotateVector(FVector::RightVector));
            }
        }
        if (Weight<=0.) return;

        // Mixed joint by joint from the waist up, so nothing changes length. With the fist, the weapon arm is not in the clip and
        // follows the chest.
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
                FTransform Struck=Solved[I].GetRelativeTransform(Solved[Parent]);
                // Between two blows the recorded places cut the corner of the arc. The joints keep their own distances.
                if (bArmed) Struck.SetTranslation(From.GetTranslation());
                const int32 HandSide=Smash.bCombat ? (I==Bones.Hand[0] ? 0 : I==Bones.Hand[1] ? 1 : INDEX_NONE) : INDEX_NONE;
                if (HandSide!=INDEX_NONE)
                {
                    // Decouple forearm twist from wrist swing so blending across large pronation changes never adds radial/ulnar deviation.
                    const FQuat RefP=Bones.Ref[Parent],RefI=Bones.Ref[I];
                    const FQuat FromDelta=(RefP*From.GetRotation()*RefI.Inverse()).GetNormalized();
                    const FQuat StruckDelta=(RefP*Struck.GetRotation()*RefI.Inverse()).GetNormalized();
                    FQuat FromSwing,FromTwist,StruckSwing,StruckTwist;
                    FromDelta.ToSwingTwist(Bones.HandAxis[HandSide],FromSwing,FromTwist);
                    StruckDelta.ToSwingTwist(Bones.HandAxis[HandSide],StruckSwing,StruckTwist);
                    const FQuat BlendDelta=(FQuat::Slerp(FromSwing,StruckSwing,Weight)*FQuat::Slerp(FromTwist,StruckTwist,Weight)).GetNormalized();
                    To.SetRotation((RefP.Inverse()*BlendDelta*RefI).GetNormalized());
                    To.SetTranslation(FMath::Lerp(From.GetTranslation(),Struck.GetTranslation(),Weight));
                }
                else To.Blend(From,Struck,Weight);
            }
            Pose[I]=To*Plain(Pose[Parent]);
            Pose[I].NormalizeRotation();
            Pose[I].SetScale3D(Scale);
        }
        if (Smash.bCombat)
        {
            static const FName Chain[]={TEXT("spine_01"),TEXT("spine_03"),TEXT("spine_05")};
            constexpr double Share[]={.22,.36,.42};
            static const FName LowerSpine[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03")};
            constexpr double LowerShare[]={.55,.30,.15};
            const FVector SideAxis=Facing.RotateVector(FVector::ForwardVector);
            const FVector AheadDir=Facing.RotateVector(FVector::RightVector);

            // Long guns crouched: Strike.bin aim=1 stands upright (-0.5 deg), losing the live crouch forward lean (~12.6 deg).
            // Restore the lost forward lean from the lower spine (spine_01..03) so pelvis->spine_05 stays crouched,
            // head stays down, and arms/weapon carry forward rigidly without distorting elbows or wrists.
            double AppliedCrouchDeg=0.;
            if (bCombatLong && Low>0. && Pose.IsValidIndex(Bones.Hips) && Pose.IsValidIndex(SpineTop))
            {
                const auto LeanOf=[&](const TArray<FTransform,TInlineAllocator<128>>& P)
                {
                    const FVector D=P[SpineTop].GetLocation()-P[Bones.Hips].GetLocation();
                    return FMath::RadiansToDegrees(FMath::Atan2(D|AheadDir,FMath::Max(D.Z,1.)));
                };
                const double TargetLean=LeanOf(Live);
                for (int32 Pass=0;Pass<2;++Pass)
                {
                    const FVector CurD=Pose[SpineTop].GetLocation()-Pose[Bones.Hips].GetLocation();
                    const double CurLean=FMath::RadiansToDegrees(FMath::Atan2(CurD|AheadDir,FMath::Max(CurD.Z,1.)));
                    const double Need=FMath::Max(0.,TargetLean-CurLean)*Low;
                    if (Need<=.15) break;
                    const double StepDeg=FMath::Min(Need*1.25,22.-AppliedCrouchDeg);
                    if (StepDeg<=.05) break;
                    AppliedCrouchDeg+=StepDeg;
                    for (int32 C=0;C<UE_ARRAY_COUNT(LowerSpine);++C)
                        if (const int32 Joint=Ref.FindBoneIndex(LowerSpine[C]); Pose.IsValidIndex(Joint))
                            Turn(Pose,Ref,Joint,FQuat(SideAxis,FMath::DegreesToRadians(-StepDeg*LowerShare[C])));
                }
                // Keep the crouched trunk lean, but counter-rotate arms and weapon at the shoulders so the blow
                // still travels along the view at the previous height instead of pointing at the ground.
                if (AppliedCrouchDeg>.05)
                {
                    const int32 MainArm=Bones.Arm[Smash.bMirror ? 1 : 0];
                    const int32 SupArm=Bones.Arm[Smash.bMirror ? 0 : 1];
                    const int32 MainHand=Bones.Hand[Smash.bMirror ? 0 : 1];
                    const int32 SupHand=Bones.Hand[Smash.bMirror ? 1 : 0];
                    const int32 SupElbow=SupHand!=INDEX_NONE ? Bones.Parent[SupHand] : INDEX_NONE;
                    if (Pose.IsValidIndex(MainArm) && Pose.IsValidIndex(SupArm) &&
                        Pose.IsValidIndex(MainHand) && Pose.IsValidIndex(SupHand) && Pose.IsValidIndex(SupElbow))
                    {
                        const FTransform SupRel=Pose[SupHand].GetRelativeTransform(Pose[MainHand]);
                        // Small +2 deg lift offsets the 2-3 cm shoulder drop of the forward crouched spine so butt height stays centered on the previous version.
                        const double ArmFixDeg=AppliedCrouchDeg+FMath::Min(2.5,AppliedCrouchDeg*.18);
                        const FQuat CounterArm(SideAxis,FMath::DegreesToRadians(ArmFixDeg));
                        // Rigidly counter-rotate the weapon arm so elbow, wrist and primary grip stay untouched.
                        Turn(Pose,Ref,MainArm,CounterArm);
                        // Counter-rotate the support arm, then close the small shoulder-yaw offset onto the weapon grip
                        // via exact 2-bone IK while preserving the support wrist's local rotation (zero added wrist excess).
                        Turn(Pose,Ref,SupArm,CounterArm);
                        const FVector Goal=(SupRel*Pose[MainHand]).GetLocation();
                        const FVector Top=Pose[SupArm].GetLocation();
                        const FVector Line=Goal-Top;
                        const double A=FVector::Distance(Pose[SupElbow].GetLocation(),Top);
                        const double B=FVector::Distance(Pose[SupHand].GetLocation(),Pose[SupElbow].GetLocation());
                        if (A>1. && B>1. && Line.SizeSquared()>1.)
                        {
                            const double Long=FMath::Clamp(Line.Size(),10.,(A+B)*.998);
                            const FVector Axis=Line.GetSafeNormal();
                            FVector Out=FVector::VectorPlaneProject(Pose[SupElbow].GetLocation()-Top,Axis);
                            if (Out.SizeSquared()>1e-6)
                            {
                                Out=Out.GetSafeNormal();
                                const double Along=(A*A-B*B+Long*Long)/(2.*Long);
                                const FVector Bend=Top+Axis*Along+Out*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
                                Turn(Pose,Ref,SupArm,FQuat::FindBetweenVectors(Pose[SupElbow].GetLocation()-Top,Bend-Top));
                                Turn(Pose,Ref,SupElbow,FQuat::FindBetweenVectors(Pose[SupHand].GetLocation()-Pose[SupElbow].GetLocation(),Top+Axis*Long-Pose[SupElbow].GetLocation()));
                            }
                        }
                    }
                }
            }

            // Steady head on the target for long guns: counter-rotate excess head yaw and part of crouch pitch.
            if (bCombatLong && NeckBase!=INDEX_NONE && Pose.IsValidIndex(NeckBase))
            {
                const int32 HeadBone=Ref.FindBoneIndex(TEXT("head"));
                if (HeadBone!=INDEX_NONE && Pose.IsValidIndex(HeadBone))
                {
                    const FVector LiveFwd=Live[HeadBone].GetRotation().RotateVector(FVector::RightVector);
                    const FVector CurFwd=Pose[HeadBone].GetRotation().RotateVector(FVector::RightVector);
                    const double YawDiff=FMath::FindDeltaAngleRadians(FMath::Atan2(LiveFwd.Y,LiveFwd.X),FMath::Atan2(CurFwd.Y,CurFwd.X));
                    const double CounterYaw=-FMath::Clamp(FMath::RadiansToDegrees(YawDiff),-25.,25.)*.55*Weight;
                    const double CounterPitch=AppliedCrouchDeg*.55;
                    const FQuat NeckFix=FQuat(FVector::UpVector,FMath::DegreesToRadians(CounterYaw*.45))*
                        FQuat(SideAxis,FMath::DegreesToRadians(CounterPitch*.45));
                    const FQuat HeadFix=FQuat(FVector::UpVector,FMath::DegreesToRadians(CounterYaw*.55))*
                        FQuat(SideAxis,FMath::DegreesToRadians(CounterPitch*.55));
                    Turn(Pose,Ref,NeckBase,NeckFix);
                    Turn(Pose,Ref,HeadBone,HeadFix);
                }
            }

            // Lean the strike with the spine within the aiming pitch limits when looking up or down.
            const double RawPitch=FRotator::NormalizeAxis(double(Runner.GetBaseAimRotation().Pitch));
            const double MaxDown=FMath::Lerp(-55.,-30.,Low);
            const double LeanDeg=FMath::Clamp(RawPitch,MaxDown,30.)*Weight;
            if (FMath::Abs(LeanDeg)>.05)
            {
                // Looking down standing with a long gun hinges more at the lower spine so the weapon clears the torso;
                // crouched already leans from the lower spine, so keep the standard pitch distribution there.
                constexpr double DownShare[]={.50,.32,.18};
                const double DownWeight=bCombatLong && LeanDeg<0. ? 1.-Low : 0.;
                for (int32 C=0;C<UE_ARRAY_COUNT(Chain);++C)
                    if (const int32 Joint=Ref.FindBoneIndex(Chain[C]); Pose.IsValidIndex(Joint))
                        Turn(Pose,Ref,Joint,FQuat(SideAxis,FMath::DegreesToRadians(LeanDeg*FMath::Lerp(Share[C],DownShare[C],DownWeight))));
            }
        }
        if (bArmed)
        {
            // The same weapon on the other side: the game turns the model about its side axis instead of reflecting it.
            const int32 Hand=Ref.FindBoneIndex(Smash.bMirror ? TEXT("hand_l") : TEXT("hand_r"));
            if (Hand==INDEX_NONE || Keys[Hand]==INDEX_NONE) return;
            const auto Grip=[&](bool bLow,double After)
            {
                const auto& Take=*StrikeTake(bLow);
                const FBlow Blow{*Strikes,Take,After,After,1.,Smash.bMirror};
                FTransform Weapon=Blow.Track(Strikes->Moving+1),Palm=Blow.Track(Keys[Hand]+1);
                if (Smash.bMirror) Weapon.SetRotation(Weapon.GetRotation()*FQuat(0.,0.,1.,0.));
                Palm.SetRotation((Palm.GetRotation()*Bones.Ref[Hand]).GetNormalized());
                return Weapon.GetRelativeTransform(Palm);
            };
            const auto Held=[&](bool bLow)
            {
                if (Smash.bCombat) return Grip(bLow,CombatAfter);
                const FBlow Now=BlowAt(*Strikes,*StrikeTake(bLow),Plans[bLow],T,Smash.bMirror);
                FTransform Out;
                Out.Blend(Grip(bLow,Now.From),Grip(bLow,Now.To),Now.Share);
                return Out;
            };
            Smash.Grip.Blend(Held(false),Held(true),Low);
            Smash.GripIn=float(Weight);
            return;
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

    FTransform Hold(const APryorsCharacter& Runner,const FTransform& Live)
    {
        const auto& Smash=Runner.Smash;
        if (Smash.Weapon==INDEX_NONE || Smash.GripIn<=0.f) return Live;
        FTransform Out;
        Out.Blend(Live,Smash.Grip,Smash.GripIn);
        return Out;
    }
}
