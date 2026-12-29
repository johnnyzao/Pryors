#include "PryorsHackGesture.h"
#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "AnimationRuntime.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace PryorsHackGesture
{
    using EStep=FPryorsHackGesture::EStep;
    enum ETool { Terminal, Lead, ToolCount };
    // Seconds: into the hands, back to the weapon, let go, and taken by a shot or another action.
    constexpr double Arrive=.14,Leave=.18,LetGo=.14,Taken=.08;
    // The weapon is round the side until here, counted from the start of the draw.
    constexpr double AsideEnd=.64;
    // The finger goes down, stays and comes up.
    constexpr double Down=.09,Rest=.03,Up=.14;
    // From the hold to the way out, which was recorded with the breath of another moment.
    constexpr double Join=.12;
    // Farthest place it walks from, longest wait for the feet, and how far from its place the body may work, in cm.
    constexpr double Reach=260.,Patience=1.2,Close=3.,Loose=15.;
    // The recorded player is at the origin, X to the left and Y ahead, with the mouth of the socket here.
    const FVector Mouth(-8.,57.,121.5);
    // Where the cable leaves the Terminal and the plug, and an axis it never runs along (checked by the bake).
    const FVector Exit(1.95,.2,9.2),Tail(0.,0.,9.6),CableUp(1.,1.,-1.);

    struct FKeyPose
    {
        int16 X,Y,Z,QX,QY,QZ,QW;
        bool Shown() const { return QX || QY || QZ || QW; }
        FTransform Decode() const { return FTransform(FQuat(QX,QY,QZ,QW).GetNormalized(),FVector(X,Y,Z)*.01); }
    };
    static_assert(sizeof(FKeyPose)==14);
    enum EPart { PartIn, PartUp, PartDown, PartOut, PartCount };
    struct FTake
    {
        int32 Frames=0;
        TArray<FKeyPose> Keys;
    };
    struct FClip
    {
        TArray<FName> Bones;
        // Raven, Hush.
        FTake Takes[2][PartCount];
        float Hz=0;

        bool Load()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Hack.bin")))) return false;
            FMemoryReader R(Bytes);
            ANSICHAR Magic[4]={};
            uint32 Version=0,Count=0,Total=0;
            R.Serialize(Magic,4);
            R<<Version<<Count<<Total<<Hz;
            if (R.IsError() || FMemory::Memcmp(Magic,"HACK",4) || Version!=1 || !Count || Count>256 || Total!=2*PartCount || Hz<10.f) return false;
            for (uint32 I=0;I<Count;++I)
            {
                uint16 Length=0;
                ANSICHAR Raw[96]={};
                R<<Length;
                if (!Length || Length>=sizeof(Raw)) return false;
                R.Serialize(Raw,Length);
                if (R.IsError()) return false;
                Bones.Add(FName(ANSI_TO_TCHAR(Raw)));
            }
            for (uint32 I=0;I<Total;++I)
            {
                uint32 Body=0,Part=0,Frames=0;
                R<<Body<<Part<<Frames;
                const int64 Size=int64(Frames)*(Bones.Num()+ToolCount)*sizeof(FKeyPose);
                if (R.IsError() || Body>1 || Part>=PartCount || Frames<2 || Frames>2048 || Size>R.TotalSize()-R.Tell()) return false;
                auto& Take=Takes[Body][Part];
                Take.Frames=int32(Frames);
                Take.Keys.SetNumUninitialized(Take.Frames*(Bones.Num()+ToolCount));
                R.Serialize(Take.Keys.GetData(),Size);
            }
            for (const auto& Body:Takes) for (const auto& Take:Body) if (!Take.Frames) return false;
            return !R.IsError() && R.Tell()==R.TotalSize();
        }
        static const FClip* Get()
        {
            static const FClip* Clip=[]() -> const FClip*
            {
                auto* Loaded=new FClip;
                if (Loaded->Load()) return Loaded;
                UE_LOG(LogTemp,Error,TEXT("Hack gesture: invalid or missing Pryors/Motion/Hack.bin"));
                delete Loaded;
                return nullptr;
            }();
            return Clip;
        }
        // Track 0 is the Terminal, 1 the plug, and then the bones.
        bool Read(int32 Body,EPart Part,double Time,int32 Track,FTransform& Out) const
        {
            const auto& Take=Takes[Body][Part];
            const int32 Width=Bones.Num()+ToolCount;
            const double Frame=FMath::Clamp(Time*Hz,0.,double(Take.Frames-1));
            const int32 Index=FMath::Min(int32(Frame),Take.Frames-2);
            const double Alpha=Frame-Index;
            const FKeyPose& A=Take.Keys[Index*Width+Track];
            const FKeyPose& B=Take.Keys[(Index+1)*Width+Track];
            if (!(Alpha<.5 ? A : B).Shown()) return false;
            if (!A.Shown()) Out=B.Decode();
            else if (!B.Shown()) Out=A.Decode();
            else Out.Blend(A.Decode(),B.Decode(),Alpha);
            return true;
        }
        double Breath() const { return (Takes[0][PartUp].Frames-1)/double(Hz); }
    };

    double Ease(double A,double B,double X) { return FMath::SmoothStep(A,B,X); }

    bool Arriving(const APryorsCharacter& Runner) { return Runner.HackGesture.Step==EStep::In; }
    bool Ready(const APryorsCharacter& Runner) { return Runner.HackGesture.Step==EStep::Hold; }
    bool Busy(const APryorsCharacter& Runner) { return Runner.HackGesture.Step!=EStep::None; }
    bool Active(const APryorsCharacter& Runner) { return Busy(Runner); }

    // Hidden in game, not made invisible: getting in or out of a car shows every part attached to the body again.
    void HideTools(FPryorsHackGesture& Hack)
    {
        for (const auto& Tool:Hack.Tools) if (auto* Part=Tool.Get()) Part->SetHiddenInGame(true);
        if (auto* Part=Hack.Cable.Get()) Part->SetHiddenInGame(true);
    }
    void Stop(FPryorsHackGesture& Hack)
    {
        HideTools(Hack);
        Hack.Step=EStep::None;
        Hack.Weight=0.f;
        Hack.bStow=Hack.bHands=false;
        Hack.Aside=FPryorsAside();
    }
    void Dress(APryorsCharacter& Runner)
    {
        if (Runner.GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
        const auto Add=[&Runner](UStaticMeshComponent* Part,const TCHAR* Name)
        {
            Part->SetMobility(EComponentMobility::Movable);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetHiddenInGame(true);
            Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Equipment/Terminal/%s.%s"),Name,Name)));
            Part->SetupAttachment(Runner.GetMesh());
            Part->RegisterComponent();
        };
        static const TCHAR* const Names[ToolCount]={TEXT("SM_Terminal"),TEXT("SM_Terminal_Plug")};
        for (int32 I=0;I<ToolCount;++I)
        {
            if (Runner.HackGesture.Tools[I].IsValid()) continue;
            auto* Part=NewObject<UStaticMeshComponent>(&Runner);
            Add(Part,Names[I]);
            Runner.HackGesture.Tools[I]=Part;
        }
        if (!Runner.HackGesture.Cable.IsValid())
        {
            auto* Part=NewObject<USplineMeshComponent>(&Runner);
            Part->SetForwardAxis(ESplineMeshAxis::X,false);
            Part->SetSplineUpDir(CableUp.GetSafeNormal(),false);
            Add(Part,TEXT("SM_Terminal_Cable"));
            Runner.HackGesture.Cable=Part;
        }
    }

    // The whole body belongs to something else.
    bool Lost(const APryorsCharacter& Runner)
    {
        return Runner.Out() || Runner.Downed() || Runner.Ride || !Runner.OnFootNow() || Runner.HasCase() || Runner.GetMesh()->IsSimulatingPhysics();
    }
    // The hands belong to something else.
    bool HandsBusy(const APryorsCharacter& Runner)
    {
        const auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh());
        return !Body || Runner.ReloadUntil>Runner.Clock() || Runner.Utility || Body->Throw.Active() || Runner.Consuming || Runner.Patient ||
            Runner.UnlockStart>0. || Runner.Unlock.Start>=0.;
    }
    // From the feet to their place in front of the device, on the floor.
    FVector Way(const APryorsCharacter& Runner)
    {
        const FVector Place=Runner.HackGesture.Device.TransformPosition(FVector(Stand,0.));
        return FVector(FVector2D(Place-Runner.GetActorLocation()),0.);
    }
    double TurnLeft(const APryorsCharacter& Runner)
    {
        const FVector Ahead=-Runner.HackGesture.Device.GetUnitAxis(EAxis::X);
        return FRotator::NormalizeAxis(Ahead.Rotation().Yaw-Runner.GetActorRotation().Yaw);
    }

    bool Begin(APryorsCharacter& Runner,const FTransform& Device)
    {
        auto& Hack=Runner.HackGesture;
        const auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh());
        if (!Body || !FClip::Get() || Runner.GetNetMode()==NM_DedicatedServer || (Busy(Runner) && Hack.Step!=EStep::Back) || Lost(Runner) || HandsBusy(Runner)) return false;
        const FTransform Kept=Hack.Device;
        Hack.Device=FTransform(Device.GetRotation(),Device.GetLocation());
        if (Way(Runner).Size()>Reach) { Hack.Device=Kept; return false; }
        // Still coming back from the last one: the weapon goes on from where it is.
        const FPryorsAside Swung=Hack.Aside;
        Stop(Hack);
        Hack.Aside=Swung;
        if (!Swung.Gone()) Hack.Aside.Rejoin(Runner.Clock(),LetGo);
        Hack.Step=Hack.Part=EStep::In;
        Hack.Age=Hack.Loop=Hack.Since=Hack.Wait=0;
        Hack.Tapped=1;
        Hack.Begun=Runner.Clock();
        Hack.bLeave=Hack.bCut=Hack.bShot=false;
        Hack.bGun=Body->HandGesture.Model!=INDEX_NONE;
        Hack.bSwing=PryorsUnlock::Swings(Runner);
        Hack.bStow=true;
        Dress(Runner);
        return true;
    }
    void Tap(APryorsCharacter& Runner)
    {
        if (Ready(Runner)) Runner.HackGesture.Tapped=0;
    }
    void Cut(APryorsCharacter& Runner,bool bShot)
    {
        auto& Hack=Runner.HackGesture;
        const bool bTaken=bShot && !Hack.bShot;
        Hack.bShot|=bShot;
        if (Hack.Step==EStep::None) return;
        if (bTaken || Hack.Step!=EStep::Back) Hack.Aside.Rejoin(Runner.Clock(),Hack.bShot ? Taken : LetGo);
        if (Hack.Step==EStep::Back) return;
        HideTools(Hack);
        Hack.Step=EStep::Back;
        Hack.Since=0;
        Hack.bCut=true;
        Hack.bStow=Hack.bHands=false;
    }
    void Cancel(APryorsCharacter& Runner) { Cut(Runner,false); }
    void Finish(APryorsCharacter& Runner)
    {
        auto& Hack=Runner.HackGesture;
        if (Hack.Step==EStep::In)
        {
            // Nothing to unplug yet. With the plug in, the hand first reaches the keys.
            if (Hack.Age<Plug) Cut(Runner,false);
            else Hack.bLeave=true;
        }
        else if (Hack.Step==EStep::Hold)
        {
            Hack.Step=Hack.Part=EStep::Out;
            Hack.Age=0;
        }
    }

    // The last steps to the device, the end of them eased by hand so that the plug meets the socket.
    void Walk(APryorsCharacter& Runner,float Dt)
    {
        const FVector To=Way(Runner);
        const double Far=To.Size(),Left=TurnLeft(Runner);
        if (Far>20.)
        {
            Runner.GetCharacterMovement()->AddInputVector(To/Far*FMath::Clamp(Far/90.,.3,1.),true);
            if (Far>45.) return;
        }
        else if (Far>.05 && Runner.HasAuthority())
            Runner.SetActorLocation(Runner.GetActorLocation()+To/Far*FMath::Min(Far,90.*Dt),true);
        const double Step=FMath::Max(FMath::Abs(Left)*(1.-FMath::Exp(-12.*Dt)),60.*Dt);
        if (FMath::Abs(Left)>.05) Runner.SetActorRotation(FRotator(0.,Runner.GetActorRotation().Yaw+FMath::Clamp(Left,-Step,Step),0.));
    }

    // Degrees of the shoulder that take the weapon round the side instead of through the device.
    double Aside(const FPryorsHackGesture& Hack)
    {
        if (!Hack.bSwing || Hack.bShot || Hack.Step==EStep::None) return 0.;
        if (Hack.Step!=EStep::Back) return Hack.Part==EStep::In ? PryorsUnlock::AsideOut(FMath::Min(Hack.Age,Stow),false) : 0.;
        // Let go before the weapon was away: the arm just comes back.
        if (Hack.bCut && Hack.Part==EStep::In && Hack.Age<Stow) return PryorsUnlock::AsideOut(Hack.Age,false)*(1.-Ease(0.,LetGo,Hack.Since));
        return PryorsUnlock::AsideBack(Hack.Since,false);
    }

    void Update(APryorsCharacter& Runner,float Dt)
    {
        auto& Hack=Runner.HackGesture;
        if (Hack.Step==EStep::None) return;
        if (Lost(Runner)) { Stop(Hack); return; }
        const double Now=Runner.Clock(),ShotAt=Runner.ShownShotAt();
        if ((ShotAt>Hack.Begun && Now-ShotAt<.3) || HandsBusy(Runner)) Cut(Runner,true);
        Hack.Tapped+=Dt;
        const double Was=Hack.Age;
        switch (Hack.Step)
        {
        case EStep::In:
            Walk(Runner,Dt);
            Hack.Age+=Dt;
            // The hand waits on the plug for the feet.
            if (Was<=Grip && Hack.Age>Grip && (Way(Runner).Size()>Close || FMath::Abs(TurnLeft(Runner))>4.))
            {
                Hack.Age=Grip;
                Hack.Wait+=Dt;
                // Something is in the way: the hack goes on without the gesture.
                if (Hack.Wait>Patience) { Cut(Runner,false); break; }
            }
            if (Hack.Age<Keys) break;
            Hack.Loop=Hack.Age-Keys;
            Hack.Step=Hack.Part=EStep::Hold;
            if (Hack.bLeave) Finish(Runner);
            break;
        case EStep::Hold:
            Hack.Loop+=Dt;
            if (Way(Runner).Size()>Loose) Cut(Runner,false);
            break;
        case EStep::Out:
            Hack.Age+=Dt;
            // The player is free again: walking off with the plug in the socket lets it all go.
            if (Hack.Age<OutPull && Way(Runner).Size()>Loose) { Cut(Runner,false); break; }
            if (Hack.Age<OutDraw) break;
            Hack.Step=EStep::Back;
            Hack.Since=Hack.Age-OutDraw;
            break;
        default:
            Hack.Since+=Dt;
            if (!Hack.bCut) Hack.Age+=Dt;
            break;
        }
        const bool bLive=Hack.Step!=EStep::Back;
        Hack.bStow=bLive && Hack.Part==EStep::In && Hack.Age<Stow;
        Hack.bHands=bLive && !Hack.bStow;
        if (!bLive) HideTools(Hack);
        const double Seconds=Hack.bHands ? Arrive : Hack.bShot ? Taken : Hack.bCut ? LetGo : Leave;
        Hack.Weight=FMath::FInterpConstantTo(Hack.Weight,Hack.bHands ? 1.f : 0.f,Dt,float(1./Seconds));
        Hack.Aside.Follow(Aside(Hack),Now);
        if (!bLive && Hack.Weight<=0.f && Hack.Aside.Gone() && (Hack.bShot || !Hack.bGun || Hack.Since>=AsideEnd)) Stop(Hack);
    }

    // The clip as this skeleton reads it.
    struct FRig
    {
        TWeakObjectPtr<const USkeletalMesh> Mesh;
        TArray<int32> Key,Parent;
        TArray<FQuat> Ref;
        // Arm[0] is the left one: collar, upper arm, forearm and hand.
        int32 Waist=INDEX_NONE,Arm[2][4];
        bool bValid=false;
    };
    const FRig& Rig(const USkeletalMesh& Mesh,const FClip& Clip)
    {
        static FRig Rig;
        const auto& Bones=Mesh.GetRefSkeleton();
        if (Rig.Mesh.Get()==&Mesh && Rig.Key.Num()==Bones.GetNum()) return Rig;
        Rig=FRig();
        Rig.Mesh=&Mesh;
        for (int32 I=0;I<Bones.GetNum();++I)
        {
            Rig.Key.Add(Clip.Bones.IndexOfByKey(Bones.GetBoneName(I)));
            Rig.Parent.Add(Bones.GetParentIndex(I));
            Rig.Ref.Add(FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones,I).GetRotation());
        }
        Rig.Waist=Bones.FindBoneIndex(TEXT("spine_01"));
        Rig.bValid=Rig.Waist!=INDEX_NONE && Rig.Key[Rig.Waist]!=INDEX_NONE && Rig.Parent[Rig.Waist]!=INDEX_NONE && Rig.Key[Rig.Parent[Rig.Waist]]!=INDEX_NONE;
        static const TCHAR* const Names[2][4]={{TEXT("clavicle_l"),TEXT("upperarm_l"),TEXT("lowerarm_l"),TEXT("hand_l")},
            {TEXT("clavicle_r"),TEXT("upperarm_r"),TEXT("lowerarm_r"),TEXT("hand_r")}};
        for (int32 S=0;S<2;++S)
            for (int32 I=0;I<4;++I)
            {
                Rig.Arm[S][I]=Bones.FindBoneIndex(Names[S][I]);
                Rig.bValid=Rig.bValid && Rig.Arm[S][I]!=INDEX_NONE && Rig.Key[Rig.Arm[S][I]]!=INDEX_NONE;
            }
        if (!Rig.bValid) UE_LOG(LogTemp,Error,TEXT("Hack gesture: %s misses bones of the gesture"),*Mesh.GetName());
        return Rig;
    }
    using PryorsUnlock::Turn;

    void Apply(TArray<FTransform>& Pose,const USkeletalMesh& Mesh,APryorsCharacter& Runner)
    {
        auto& Hack=Runner.HackGesture;
        const auto* Clip=FClip::Get();
        if (!Clip) return;
        const FRig& Bones=Rig(Mesh,*Clip);
        const int32 Num=Pose.Num();
        if (!Bones.bValid || Num!=Bones.Key.Num()) return;
        auto* Body=CastChecked<UPryorsBodyMesh>(Runner.GetMesh());
        const auto& Ref=Mesh.GetRefSkeleton();
        if (!Hack.Aside.Gone()) PryorsUnlock::TurnAside(Pose,Ref,Bones.Arm,Hack.Aside.Shown,FMath::Clamp(double(Body->HandMirror()),0.,1.));
        if (Hack.Weight<=0.f) return;

        const int32 Who=Body->Throw.bHush ? 1 : 0;
        const double Round=FMath::Fmod(Hack.Loop,Clip->Breath());
        const double Press=Ease(0.,Down,Hack.Tapped)*(1.-Ease(Down+Rest,Down+Rest+Up,Hack.Tapped));
        const auto Held=[&](int32 At,FTransform& Out)
        {
            FTransform A,B;
            const bool bShown=Clip->Read(Who,PartUp,Round,At,A);
            if (Press>0. && Clip->Read(Who,PartDown,Round,At,B)) Out.Blend(A,B,Press);
            else Out=A;
            return bShown;
        };
        const auto Track=[&](int32 At,FTransform& Out)
        {
            if (Hack.Part==EStep::In) return Clip->Read(Who,PartIn,Hack.Age-Stow,At,Out);
            if (Hack.Part==EStep::Hold) return Held(At,Out);
            const bool bShown=Clip->Read(Who,PartOut,Hack.Age,At,Out);
            if (FTransform Old;bShown && Hack.Age<Join && Held(At,Old)) Out.Blend(Old,FTransform(Out),Ease(0.,Join,Hack.Age));
            return bShown;
        };
        // Rotations are recorded as component-space changes from bind, so no bone roll is baked in.
        TArray<FTransform,TInlineAllocator<128>> Solved;
        Solved.SetNum(Num);
        for (int32 I=0;I<Num;++I)
            if (const int32 Key=Bones.Key[I];Key!=INDEX_NONE && Track(ToolCount+Key,Solved[I]))
                Solved[I].SetRotation((Solved[I].GetRotation()*Bones.Ref[I]).GetNormalized());

        // Hips and legs stay with the game. The rest is mixed joint by joint, so nothing changes length.
        const double Weight=Ease(0.,1.,Hack.Weight);
        TArray<FTransform,TInlineAllocator<128>> Live;
        Live.Append(Pose);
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
            if (Bones.Key[I]!=INDEX_NONE && Bones.Key[Parent]!=INDEX_NONE)
            {
                const FTransform From=To;
                To.Blend(From,Solved[I].GetRelativeTransform(Solved[Parent]),Weight);
            }
            Pose[I]=To*Plain(Pose[Parent]);
            Pose[I].NormalizeRotation();
            Pose[I].SetScale3D(Scale);
        }

        // From the recorded socket to the real one, as this body has it now.
        const FTransform Seat=FTransform(-Mouth)*FTransform(FRotator(0.,90.,0.),Socket)*Hack.Device*Plain(Body->GetComponentTransform()).Inverse();
        const int32 HandL=Bones.Arm[0][3],HandR=Bones.Arm[1][3];
        const bool bIn=Hack.Part==EStep::In,bOut=Hack.Part==EStep::Out;
        // The right hand goes to the plug where the device really is: the game's hips are not the recorded ones.
        const double Aim=Weight*(bIn ? Ease(Grip,Before,Hack.Age)*(1.-Ease(Let,Keys,Hack.Age)) : bOut ? Ease(0.,OutTake-.06,Hack.Age)*(1.-Ease(OutTake+.03,OutLet,Hack.Age)) : 0.);
        if (Aim>0.)
        {
            const FTransform Goal=Solved[HandR]*Seat;
            const int32* Arm=Bones.Arm[1];
            const FVector From=Pose[Arm[1]].GetLocation(),Bend=Pose[Arm[2]].GetLocation(),Hand=Pose[HandR].GetLocation();
            const FVector At=FMath::Lerp(Hand,Goal.GetLocation(),Aim);
            const FQuat Facing=FQuat::Slerp(Pose[HandR].GetRotation(),Goal.GetRotation(),Aim);
            const double A=(Bend-From).Size(),B=(Hand-Bend).Size(),Far=FMath::Clamp((At-From).Size(),FMath::Abs(A-B)+.1,A+B-.01);
            const FVector To=(At-From).GetSafeNormal();
            // The elbow keeps the side it bends to.
            FVector Pole=FQuat::FindBetweenNormals((Hand-From).GetSafeNormal(),To).RotateVector(Bend-From);
            Pole=(Pole-To*FVector::DotProduct(Pole,To)).GetSafeNormal();
            const double Along=(A*A-B*B+Far*Far)/(2.*Far);
            const FVector Bent=From+To*Along+Pole*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
            Turn(Pose,Ref,Arm[1],FQuat::FindBetweenVectors(Bend-From,Bent-From));
            Turn(Pose,Ref,Arm[2],FQuat::FindBetweenVectors(Pose[HandR].GetLocation()-Pose[Arm[2]].GetLocation(),From+To*Far-Pose[Arm[2]].GetLocation()));
            Turn(Pose,Ref,HandR,Facing*Pose[HandR].GetRotation().Inverse());
            Hack.Miss=float((Pose[HandR].GetLocation()-At).Size());
        }

        // The Terminal goes with the left hand. The plug sits on its side, in the right hand or in the socket.
        FTransform Tool[ToolCount];
        const bool bShow=Hack.bHands && Track(Terminal,Tool[Terminal]) && Track(Lead,Tool[Lead]);
        if (!bShow) { HideTools(Hack); return; }
        const auto With=[&](const FTransform& In,int32 Joint) { return In.GetRelativeTransform(Solved[Joint])*Plain(Pose[Joint]); };
        const bool bSeated=bIn ? Hack.Age>=Plug : !bOut || Hack.Age<OutTake+.03;
        const bool bHeld=!bSeated && (bIn ? Hack.Age>=Grip : Hack.Age<OutLet);
        Tool[Terminal]=With(Tool[Terminal],HandL);
        Tool[Lead]=bSeated ? Tool[Lead]*Seat : With(Tool[Lead],bHeld ? HandR : HandL);
        // The models look the other way: the screen is at their +Y.
        const FTransform Model(FRotator(0.,180.,0.));
        for (int32 I=0;I<ToolCount;++I)
            if (auto* Part=Hack.Tools[I].Get())
            {
                const FTransform At=Model*Tool[I];
                if (Part->bOwnerNoSee!=Body->bOwnerNoSee) Part->SetOwnerNoSee(Body->bOwnerNoSee);
                Part->SetRelativeLocationAndRotation(At.GetLocation(),At.GetRotation());
                Part->SetHiddenInGame(false);
            }
        if (auto* Part=Hack.Cable.Get())
        {
            // One cubic curve. The slack grows as the plug comes close.
            const FVector A=Tool[Terminal].TransformPosition(Exit),B=Tool[Lead].TransformPosition(Tail);
            const double Slack=FMath::Max(7.,22.-(A-B).Size()*.55);
            const FVector Leaves=Tool[Terminal].GetUnitAxis(EAxis::Z)*Slack,Meets=Tool[Lead].GetUnitAxis(EAxis::Z)*Slack-FVector(0.,0.,Slack*.6);
            if (Part->bOwnerNoSee!=Body->bOwnerNoSee) Part->SetOwnerNoSee(Body->bOwnerNoSee);
            Part->SetStartAndEnd(A,Leaves*3.,B,Meets*-3.,true);
            Part->SetHiddenInGame(false);
        }
    }
}
