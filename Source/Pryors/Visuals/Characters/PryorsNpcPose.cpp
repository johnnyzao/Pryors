#include "PryorsNpcPose.h"
#include "PryorsSupportGrip.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"

namespace
{
    void TransformBranch(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Root,
        const FQuat& Rotation,const FVector& Target)
    {
        if (!Pose.IsValidIndex(Root)) return;
        const FVector Origin=Pose[Root].GetLocation();
        for (int32 Bone=Root;Bone<Pose.Num();++Bone)
        {
            if (Bone!=Root && !Ref.BoneIsChildOf(Bone,Root)) continue;
            auto& Transform=Pose[Bone];
            Transform.SetLocation(Target+Rotation.RotateVector(Transform.GetLocation()-Origin));
            Transform.SetRotation((Rotation*Transform.GetRotation()).GetNormalized());
        }
    }

    void RotateBone(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,FName Name,double PitchDeg,double RollDeg,double YawDeg)
    {
        const int32 Joint=Ref.FindBoneIndex(Name);
        if (!Pose.IsValidIndex(Joint)) return;
        // Component space: +Y forward, +X left, +Z up.
        // Forward lean (pitch down) rotates around +X; yaw left rotates around +Z; side tilt rotates around +Y.
        const FQuat Delta=FQuat(FVector::UpVector,FMath::DegreesToRadians(YawDeg))*
            FQuat(FVector::RightVector,FMath::DegreesToRadians(RollDeg))*
            FQuat(FVector::ForwardVector,FMath::DegreesToRadians(PitchDeg));
        TransformBranch(Pose,Ref,Joint,Delta,Pose[Joint].GetLocation());
    }

    // Two-bone IK in component space with clamped reach and smooth blend weight.
    void ReachLimb(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Top,int32 Mid,int32 End,
        const FVector& Target,const FVector& BendDir,double Weight)
    {
        if (Weight<=0.001) return;
        if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(End)) return;

        const FVector Origin=Pose[Top].GetLocation();
        const FVector CurrentEnd=Pose[End].GetLocation();
        const FVector GoalPos=FMath::Lerp(CurrentEnd,Target,FMath::Clamp(Weight,0.,1.));

        const FVector Upper=Pose[Mid].GetLocation()-Origin;
        const FVector Lower=CurrentEnd-Pose[Mid].GetLocation();
        const double A=Upper.Size(), B=Lower.Size();
        const FVector Goal=GoalPos-Origin;
        const double RawLen=Goal.Size();
        if (A<1. || B<1. || RawLen<1.) return;

        // Keep elbow comfortably within 15..140 deg (Animation.md limit: 0..145 deg).
        const double MinDist=FMath::Max(FMath::Abs(A-B)+5.,(A+B)*.28);
        const double MaxDist=A+B-1.2;
        const double Dist=FMath::Clamp(RawLen,MinDist,MaxDist);
        const FVector Axis=Goal/RawLen;
        const double Along=(A*A-B*B+Dist*Dist)/(2.*Dist);
        const double Radius=FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
        const FVector Centre=Origin+Axis*Along;

        FVector Pole=FVector::VectorPlaneProject(BendDir,Axis).GetSafeNormal();
        const FVector Animated=FVector::VectorPlaneProject(Upper,Axis).GetSafeNormal();
        if (Pole.IsNearlyZero()) Pole=Animated;
        if (Pole.IsNearlyZero()) return;
        if (!Animated.IsNearlyZero())
        {
            const double Turn=FMath::Atan2(FVector::DotProduct(Axis,FVector::CrossProduct(Animated,Pole)),
                FVector::DotProduct(Animated,Pole));
            Pole=FQuat(Axis,Turn*FMath::SmoothStep(0.,.85,Weight)).RotateVector(Animated);
        }

        const FVector Elbow=Centre+Pole*Radius;
        TransformBranch(Pose,Ref,Top,FQuat::FindBetweenVectors(Upper,Elbow-Origin),Origin);
        const FVector Forearm=Pose[End].GetLocation()-Pose[Mid].GetLocation();
        TransformBranch(Pose,Ref,Mid,FQuat::FindBetweenVectors(Forearm,Origin+Axis*Dist-Elbow),Pose[Mid].GetLocation());
    }

    void ReachArm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,
        const FVector& Target,const FVector& BendDir,double Weight)
    {
        ReachLimb(Pose,Ref,Ref.FindBoneIndex(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l")),
            Ref.FindBoneIndex(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l")),
            Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l")),Target,BendDir,Weight);
    }

    // Smoothly orient the palm towards desired forward (fingers) and palm-normal (down/inward) directions.
    void OrientPalm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,
        const FVector& DesiredFingers,const FVector& DesiredBackOfHand,double Weight)
    {
        if (Weight<=0.001) return;
        const int32 Wrist=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
        const int32 Middle=Ref.FindBoneIndex(bRight ? TEXT("middle_01_r") : TEXT("middle_01_l"));
        const int32 Index=Ref.FindBoneIndex(bRight ? TEXT("index_01_r") : TEXT("index_01_l"));
        const int32 Pinky=Ref.FindBoneIndex(bRight ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
        if (!Pose.IsValidIndex(Wrist) || !Pose.IsValidIndex(Middle) || !Pose.IsValidIndex(Index) || !Pose.IsValidIndex(Pinky)) return;

        const FVector Origin=Pose[Wrist].GetLocation();
        const FVector CurFingers=(Pose[Middle].GetLocation()-Origin).GetSafeNormal();
        const FVector Span=(Pose[Index].GetLocation()-Pose[Pinky].GetLocation()).GetSafeNormal();
        if (CurFingers.IsNearlyZero() || Span.IsNearlyZero()) return;
        const FVector CurBack=((bRight ? FVector::CrossProduct(CurFingers,Span) : FVector::CrossProduct(Span,CurFingers))).GetSafeNormal();
        if (CurBack.IsNearlyZero()) return;

        const FQuat CurFrame=FRotationMatrix::MakeFromXZ(CurFingers,CurBack).ToQuat();
        const FVector AimX=DesiredFingers.GetSafeNormal();
        const FVector AimZ=DesiredBackOfHand.GetSafeNormal();
        if (AimX.IsNearlyZero() || AimZ.IsNearlyZero()) return;
        const FQuat GoalFrame=FRotationMatrix::MakeFromXZ(AimX,AimZ).ToQuat();
        const FQuat Delta=FQuat::Slerp(FQuat::Identity,(GoalFrame*CurFrame.Inverse()).GetNormalized(),FMath::Clamp(Weight,0.,1.));
        TransformBranch(Pose,Ref,Wrist,Delta,Origin);
    }

    // Gentle finger curl for resting on counter or holding a small cup/flask.
    void CurlFingers(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,double Amount)
    {
        if (Amount<=0.001) return;
        static const FName LeftDigits[4][3]={
            {TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l")},
            {TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l")},
            {TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l")},
            {TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l")}};
        static const FName RightDigits[4][3]={
            {TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r")},
            {TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r")},
            {TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r")},
            {TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")}};
        const auto& Digits=bRight ? RightDigits : LeftDigits;
        const int32 Wrist=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
        const int32 Index=Ref.FindBoneIndex(bRight ? TEXT("index_01_r") : TEXT("index_01_l"));
        const int32 Pinky=Ref.FindBoneIndex(bRight ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
        if (!Pose.IsValidIndex(Wrist) || !Pose.IsValidIndex(Index) || !Pose.IsValidIndex(Pinky)) return;
        const FVector CurlAxis=(Pose[Index].GetLocation()-Pose[Pinky].GetLocation()).GetSafeNormal()*(bRight ? 1. : -1.);
        if (CurlAxis.IsNearlyZero()) return;

        constexpr double Degs[3]={28.,38.,24.};
        for (int32 D=0;D<4;++D)
        {
            for (int32 J=0;J<3;++J)
            {
                const int32 Bone=Ref.FindBoneIndex(Digits[D][J]);
                if (!Pose.IsValidIndex(Bone)) continue;
                TransformBranch(Pose,Ref,Bone,FQuat(CurlAxis,FMath::DegreesToRadians(Degs[J]*Amount)),Pose[Bone].GetLocation());
            }
        }
    }

    double SmoothWindow(double T,double InStart,double InEnd,double OutStart,double OutEnd)
    {
        return FMath::SmoothStep(InStart,InEnd,T)*(1.-FMath::SmoothStep(OutStart,OutEnd,T));
    }
}

void FPryorsNpcPose::Update(float Dt,const FVector& PlayerEyeWorld,const FTransform& ComponentToWorld,bool bPlayerValid)
{
    if (!bActive) return;
    const float SafeDt=FMath::Clamp(Dt,0.f,0.1f);
    Clock+=SafeDt;

    if (Reaction!=EPryorsNpcReaction::None)
    {
        ReactionTime+=SafeDt;
        if (ReactionTime>=ReactionDuration)
        {
            Reaction=EPryorsNpcReaction::None;
            ReactionTime=0.f;
            ReactionDuration=0.f;
            bHasReactionTarget=false;
        }
    }

    float TargetYaw=0.f, TargetPitch=0.f, TargetWeight=0.f;
    if (Reaction!=EPryorsNpcReaction::None && bHasReactionTarget)
    {
        const FVector Eye(0.f,4.f,152.f);
        const FVector Delta=ReactionTargetLocal-Eye;
        const float Horiz=FMath::Max(1.f,float(Delta.Size2D()));
        // +Y is forward, +X is left -> positive yaw turns towards +X (left).
        TargetYaw=FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(-Delta.X,Delta.Y)),-52.f,52.f);
        TargetPitch=FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Delta.Z,Horiz)),-24.f,20.f);
        TargetWeight=1.f;
    }
    else if (bPlayerValid)
    {
        const FVector LocalEye=ComponentToWorld.InverseTransformPosition(PlayerEyeWorld);
        const float Dist=float(LocalEye.Size2D());
        // Track players within 7.5 m in front of the counter (Y > -20 cm).
        if (Dist<750.f && LocalEye.Y>-20.f)
        {
            const FVector Eye(0.f,4.f,152.f);
            const FVector Delta=LocalEye-Eye;
            const float Horiz=FMath::Max(1.f,float(Delta.Size2D()));
            TargetYaw=FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(-Delta.X,Delta.Y)),-50.f,50.f);
            TargetPitch=FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Delta.Z,Horiz)),-20.f,18.f);
            TargetWeight=float(FMath::SmoothStep(750.,260.,double(Dist)));
        }
    }

    GazeWeight=FMath::FInterpTo(GazeWeight,TargetWeight,SafeDt,4.5f);
    GazeYaw=FMath::FInterpTo(GazeYaw,TargetYaw,SafeDt,5.5f);
    GazePitch=FMath::FInterpTo(GazePitch,TargetPitch,SafeDt,5.5f);
}

void FPryorsNpcPose::Trigger(EPryorsNpcReaction Kind,float Duration,const FVector* FocusWorld,const FTransform* ComponentToWorld)
{
    Reaction=Kind;
    ReactionTime=0.f;
    ReactionDuration=FMath::Max(.4f,Duration);
    bHasReactionTarget=(FocusWorld!=nullptr && ComponentToWorld!=nullptr);
    if (bHasReactionTarget)
        ReactionTargetLocal=ComponentToWorld->InverseTransformPosition(*FocusWorld);
}

void PryorsNpcPose::Apply(TArrayView<FTransform> Pose,const USkeletalMesh& Mesh,FPryorsNpcPose& State)
{
    if (!State.bActive) return;
    const auto& Ref=Mesh.GetRefSkeleton();
    const int32 Pelvis=Ref.FindBoneIndex(TEXT("pelvis"));
    const int32 Head=Ref.FindBoneIndex(TEXT("head"));
    if (!Pose.IsValidIndex(Pelvis) || !Pose.IsValidIndex(Head)) return;

    if (auto* Body=State.VanBody.Get())
    {
        // The van deck is 84 cm below the sill. The seller sits on a 49 cm stool.
        const double Surface=State.CounterHeight;
        TransformBranch(Pose,Ref,Pelvis,FQuat::Identity,FVector(0,0,Surface-24.));
        RotateBone(Pose,Ref,TEXT("spine_01"),-10.,0.,0.);
        RotateBone(Pose,Ref,TEXT("spine_02"),-9.,0.,0.);
        RotateBone(Pose,Ref,TEXT("spine_03"),-6.,0.,0.);

        // Gaze follows the customer, independently of the two planted arms.
        if (UWorld* World=Body->GetWorld())
        {
            const auto* PC=World->GetFirstPlayerController();
            const auto* Player=PC ? PC->GetPawn().Get() : nullptr;
            const FVector Eye=Player ? Player->GetPawnViewLocation() : FVector::ZeroVector;
            const auto Frame=Body->GetComponentTransform();
            const FVector Local=Frame.InverseTransformPosition(Eye);
            const FVector Offset=Local-Pose[Head].GetLocation();
            const bool Near=Player && Local.Y>State.CounterNearY && Offset.SizeSquared()<FMath::Square(700.);
            const float Dt=FMath::Min(World->GetDeltaSeconds(),.08f);
            const float Yaw=Near ? FMath::Clamp(float(FMath::RadiansToDegrees(FMath::Atan2(-Offset.X,Offset.Y))),-46.f,46.f) : -14.f;
            const float Pitch=Near ? FMath::Clamp(float(FMath::RadiansToDegrees(FMath::Atan2(Offset.Z,Offset.Size2D()))),-24.f,14.f) : -6.f;
            State.GazeYaw=FMath::FInterpTo(State.GazeYaw,Yaw,Dt,4.f);
            State.GazePitch=FMath::FInterpTo(State.GazePitch,Pitch,Dt,4.f);
        }
        RotateBone(Pose,Ref,TEXT("neck_01"),14.+State.GazePitch*.45,0.,State.GazeYaw*.45);
        RotateBone(Pose,Ref,TEXT("head"),11.+State.GazePitch*.55,0.,State.GazeYaw*.55);

        for (bool bRight : {false,true})
        {
            const double Side=bRight ? -1. : 1.;
            const int32 Hip=Ref.FindBoneIndex(bRight ? TEXT("thigh_r") : TEXT("thigh_l"));
            const int32 Knee=Ref.FindBoneIndex(bRight ? TEXT("calf_r") : TEXT("calf_l"));
            const int32 Boot=Ref.FindBoneIndex(bRight ? TEXT("foot_r") : TEXT("foot_l"));
            if (Pose.IsValidIndex(Hip) && Pose.IsValidIndex(Knee) && Pose.IsValidIndex(Boot))
            {
                const FQuat Shoe=Pose[Boot].GetRotation();
                ReachLimb(Pose,Ref,Hip,Knee,Boot,FVector(Side*18.,bRight ? 30. : 24.,8.9),FVector(Side*.17,1.,1.),1.);
                TransformBranch(Pose,Ref,Boot,Shoe*Pose[Boot].GetRotation().Inverse(),Pose[Boot].GetLocation());
            }
            RotateBone(Pose,Ref,bRight ? TEXT("clavicle_r") : TEXT("clavicle_l"),0.,0.,Side*9.);
            const int32 Shoulder=Ref.FindBoneIndex(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l"));
            const int32 Elbow=Ref.FindBoneIndex(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
            const int32 Wrist=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
            if (!Pose.IsValidIndex(Shoulder) || !Pose.IsValidIndex(Elbow) || !Pose.IsValidIndex(Wrist)) continue;
            const FVector ShoulderPos=Pose[Shoulder].GetLocation();
            const double UpperLength=FVector::Distance(ShoulderPos,Pose[Elbow].GetLocation());
            const double LowerLength=FVector::Distance(Pose[Wrist].GetLocation(),Pose[Elbow].GetLocation());
            // Intersect the two bone spheres with the horizontal plane through the forearm.
            // Keep the outside elbow solution as the shoulders move with the breathing cycle.
            const double Plane=Surface+5.;
            const FVector Goal(Side*(bRight ? 11. : 16.),State.CounterNearY+(bRight ? 20. : 27.),Plane);
            const FVector Flat(ShoulderPos.X,ShoulderPos.Y,Plane);
            const FVector Axis=(Goal-Flat).GetSafeNormal();
            const double D=FMath::Max(1.,FVector::Distance(Goal,Flat));
            const double Radius2=FMath::Max(0.,UpperLength*UpperLength-FMath::Square(ShoulderPos.Z-Plane));
            const double Along=(Radius2-LowerLength*LowerLength+D*D)/(2.*D);
            const FVector Bend=Flat+Along*Axis+Side*FVector(Axis.Y,-Axis.X,0.)*FMath::Sqrt(FMath::Max(0.,Radius2-Along*Along));
            ReachArm(Pose,Ref,bRight,Goal,Bend-ShoulderPos,1.);
            // Remove the closed idle fist before resting the relaxed fingers on the counter.
            const auto& Rest=Ref.GetRefBonePose();
            for (int32 Bone=Wrist+1;Bone<Pose.Num();++Bone)
                if (Ref.BoneIsChildOf(Bone,Wrist)) Pose[Bone]=Rest[Bone]*Pose[Ref.GetParentIndex(Bone)];
            const FVector AlongArm=(Goal-Bend).GetSafeNormal();
            OrientPalm(Pose,Ref,bRight,AlongArm+FVector(0.,0.,.20),-FVector::UpVector,1.);
            PryorsSupportGrip::Forearm(Pose,Ref,1.,bRight);
        }
        return;
    }

    const double T=State.Clock;
    // 18-second compositional routine cycle:
    //  0..6 s   : relaxed counter rest (both hands anchored on counter)
    //  6..12 s  : wiping the counter with right hand (left hand stays anchored)
    //  12..18 s : lifting and sipping from the counter prop with right hand (left hand stays anchored)
    const double Cycle=FMath::Fmod(T,18.);
    const double WipeWeight=SmoothWindow(Cycle,5.8,6.7,11.2,12.1);
    const double SipWeight=SmoothWindow(Cycle,12.2,13.1,16.8,17.7);

    // Suppress background right-hand routine cleanly during an active reaction beat.
    double ReactAlpha=0.;
    if (State.Reaction!=EPryorsNpcReaction::None && State.ReactionDuration>0.f)
    {
        const double R=double(State.ReactionTime)/double(State.ReactionDuration);
        ReactAlpha=SmoothWindow(R,0.,.16,.78,1.);
    }
    const double RoutineScale=1.-ReactAlpha;
    const double ActiveWipe=WipeWeight*RoutineScale;
    const double ActiveSip=SipWeight*RoutineScale;

    // --- Layer 1: Grounded counter stance & subtle breathing (keeps feet planted) ---
    const double Breath=FMath::Sin(T*1.65);
    const double Sway=FMath::Sin(T*.42);
    const double CounterLean=5.5+2.0*ActiveWipe+(State.Reaction==EPryorsNpcReaction::Receive ? 4.5*ReactAlpha : 0.);

    // Subtle upper-body lean and weight shift (well within Spine limits: tilt -35..70, rot +-40, lat +-35).
    RotateBone(Pose,Ref,TEXT("spine_01"),CounterLean*.45,Sway*1.1,0.);
    RotateBone(Pose,Ref,TEXT("spine_02"),CounterLean*.35+Breath*.7,Sway*.6,0.);
    RotateBone(Pose,Ref,TEXT("spine_03"),CounterLean*.20+Breath*.8,0.,State.GazeYaw*State.GazeWeight*.22);

    // --- Layer 3a: Continuous head/neck gaze + reaction head beats (clamped inside Neck limits) ---
    double ExtraHeadYaw=0., ExtraHeadPitch=0.;
    if (State.Reaction==EPryorsNpcReaction::Dismiss)
        ExtraHeadYaw=14.*FMath::Sin(State.ReactionTime*9.5)*ReactAlpha;
    else if (State.Reaction==EPryorsNpcReaction::Receive)
        ExtraHeadPitch=8.*FMath::Sin(State.ReactionTime*5.2)*ReactAlpha;

    const double TotalYaw=FMath::Clamp(double(State.GazeYaw)*double(State.GazeWeight)+ExtraHeadYaw,-54.,54.);
    const double TotalPitch=FMath::Clamp(double(State.GazePitch)*double(State.GazeWeight)+ExtraHeadPitch,-24.,22.);
    // Neutralize counter lean in neck so she looks naturally forward.
    const double NeckCounterPitch=-CounterLean*.55;
    RotateBone(Pose,Ref,TEXT("neck_01"),NeckCounterPitch*.5+TotalPitch*.45,0.,TotalYaw*.38);
    RotateBone(Pose,Ref,TEXT("head"),NeckCounterPitch*.5+TotalPitch*.55,0.,TotalYaw*.40);

    // --- Layer 2: Compositional hand/object contacts ---
    const double TopZ=double(State.CounterHeight);
    const double EdgeY=double(State.CounterNearY);
    // Wrist centre height so palm sits on the counter top with >1.2 cm clearance and zero clipping.
    const double PalmZ=TopZ+4.8;

    // Left hand: always anchored naturally on the counter edge (+X is Ada's left).
    const FVector LeftTarget(18.5+Sway*.8,EdgeY+6.5,PalmZ);
    const FVector LeftPole(0.75,-0.55,-0.38);
    ReachArm(Pose,Ref,false,LeftTarget,LeftPole,1.);
    OrientPalm(Pose,Ref,false,FVector(-.15,.98,-.10),FVector(0.,0.,1.),.85);
    CurlFingers(Pose,Ref,false,.22);

    // Right hand: compositional blend of counter rest, counter wipe, prop sip and reaction beats.
    FVector RightTarget(-17.5+Sway*.6,EdgeY+6.5,PalmZ);
    FVector RightFingers(.12,.98,-.10);
    FVector RightBack(0.,0.,1.);
    double RightCurl=.22;
    double PropCarry=0.;

    if (ActiveWipe>0.01)
    {
        const double Sweep=T*2.7;
        const FVector WipePos(-14.+11.*FMath::Sin(Sweep),EdgeY+10.5+4.5*FMath::Cos(Sweep*2.),PalmZ+.4);
        RightTarget=FMath::Lerp(RightTarget,WipePos,ActiveWipe);
        RightCurl=FMath::Lerp(RightCurl,.12,ActiveWipe);
    }

    if (ActiveSip>0.01)
    {
        // Multi-phase sip: reach prop on counter -> lift to mouth -> hold -> return to counter.
        const double SipPhase=FMath::Clamp((Cycle-12.2)/5.5,0.,1.);
        const double Lift=SmoothWindow(SipPhase,.15,.36,.64,.86);
        const FVector PropGrab=State.PropRest+FVector(0.,-3.5,6.5);
        const FVector MouthTarget(-7.5,18.5,137.5);
        const FVector SipPos=FMath::Lerp(PropGrab,MouthTarget,Lift);
        RightTarget=FMath::Lerp(RightTarget,SipPos,ActiveSip);
        RightFingers=FMath::Lerp(RightFingers,FVector(.65,.72,.20),ActiveSip).GetSafeNormal();
        RightBack=FMath::Lerp(RightBack,FVector(-.75,.55,.25),ActiveSip).GetSafeNormal();
        RightCurl=FMath::Lerp(RightCurl,.88,ActiveSip);
        PropCarry=ActiveSip*SmoothWindow(SipPhase,.10,.22,.78,.92);
    }

    // Layer 3b: Interruptible reaction overrides for right hand.
    if (ReactAlpha>0.01)
    {
        FVector ReactPos=RightTarget;
        FVector ReactFingers=RightFingers;
        FVector ReactBack=RightBack;
        double ReactCurl=.18;

        if (State.Reaction==EPryorsNpcReaction::Dismiss)
        {
            const double Wave=FMath::Sin(State.ReactionTime*8.5);
            ReactPos=FVector(-22.+7.*Wave,EdgeY-4.,TopZ+24.);
            ReactFingers=FVector(0.,.25,.96);
            ReactBack=FVector(0.,-.96,.25);
            ReactCurl=.12;
        }
        else if (State.Reaction==EPryorsNpcReaction::Receive)
        {
            // Reach out towards the shoes placed on the counter to Ada's right.
            ReactPos=FVector(-34.,EdgeY+16.,PalmZ+4.5);
            ReactFingers=FVector(-.55,.82,-.15);
            ReactBack=FVector(.15,.20,.96);
            ReactCurl=.28;
        }
        else if (State.Reaction==EPryorsNpcReaction::Warn)
        {
            // Raise right hand towards the popcorn machine ("Enough!").
            const double Pulse=FMath::Sin(State.ReactionTime*7.0);
            ReactPos=FVector(-32.,EdgeY+2.,TopZ+31.+3.5*Pulse);
            ReactFingers=FVector(-.45,.25,.85);
            ReactBack=FVector(.40,-.85,.32);
            ReactCurl=.10;
        }

        RightTarget=FMath::Lerp(RightTarget,ReactPos,ReactAlpha);
        RightFingers=FMath::Lerp(RightFingers,ReactFingers,ReactAlpha).GetSafeNormal();
        RightBack=FMath::Lerp(RightBack,ReactBack,ReactAlpha).GetSafeNormal();
        RightCurl=FMath::Lerp(RightCurl,ReactCurl,ReactAlpha);
    }

    const FVector RightPole(-0.75,-0.55,-0.38);
    ReachArm(Pose,Ref,true,RightTarget,RightPole,1.);
    OrientPalm(Pose,Ref,true,RightFingers,RightBack,.85);
    CurlFingers(Pose,Ref,true,RightCurl);

    // Share forearm twist once after all hand layers (Animation.md requirement).
    PryorsSupportGrip::Forearm(Pose,Ref,1.,false);
    PryorsSupportGrip::Forearm(Pose,Ref,1.,true);

    // Keep the counter prop anchored either cleanly on the counter or in Ada's right hand.
    if (auto* PropComp=State.Prop.Get())
    {
        const int32 RightHand=Ref.FindBoneIndex(TEXT("hand_r"));
        FVector LocalPos=State.PropRest;
        FQuat LocalRot=FQuat::Identity;
        if (PropCarry>0.01 && Pose.IsValidIndex(RightHand))
        {
            const FVector HandPos=Pose[RightHand].GetLocation()+FVector(2.5,5.5,-3.5);
            LocalPos=FMath::Lerp(State.PropRest,HandPos,PropCarry);
            const FQuat SipTilt=FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-28.*PropCarry));
            LocalRot=FQuat::Slerp(FQuat::Identity,SipTilt,PropCarry);
        }
        PropComp->SetRelativeLocationAndRotation(LocalPos,LocalRot);
    }
}
