// The lid and the character use one reversible clock. All contacts are
// evaluated in the dumpster frame, including on the remote player's mesh.
auto& Pose=GetEditableComponentSpaceTransforms();
const auto& Ref=Mesh->GetRefSkeleton();
const bool Enter=Runner->LockerAction==4;
const double T=APryorsDumpster::Phase(Enter,Runner->Clock()-Runner->LockerStart);
const auto Ramp=[T](double Start,double End){ return FMath::SmoothStep(Start,End,T); };
const double Blend=Ramp(.28,.42);
const auto& Bin=Runner->Dumpster->GetActorTransform();
const auto& Frame=GetComponentTransform();
const auto Point=[&](const FVector& Local)
{
    return Frame.InverseTransformPosition(Bin.TransformPosition(Local));
};
const auto Direction=[&](const FVector& Local)
{
    return Frame.InverseTransformVectorNoScale(Bin.TransformVectorNoScale(Local));
};
const int32 Pelvis=Ref.FindBoneIndex(TEXT("pelvis"));
if (Blend>0. && Pose.IsValidIndex(Pelvis))
{
    const double Compression=Ramp(.85,1.14)*(1.-Ramp(1.14,1.51));
    const double Tuck=Ramp(1.17,1.57)*(1.-Ramp(1.84,2.1));
    const double Fold=Ramp(1.95,2.31);
    const double Lean=Blend*(12.*Ramp(.42,.55)*(1.-Ramp(.57,.72))+20.*Compression+26.*Tuck+63.*Fold);
    const FVector Hip=Pose[Pelvis].GetLocation();
    TransformBranch(Pose,Ref,Pelvis,FQuat::Identity,Hip+Direction(FVector(10.*Fold,0,-12.*Fold)));
    const auto Tilt=[&](FName Name,double Degrees)
    {
        const int32 Joint=Ref.FindBoneIndex(Name);
        if (Pose.IsValidIndex(Joint))
            TransformBranch(Pose,Ref,Joint,FQuat(Direction(FVector::RightVector),FMath::DegreesToRadians(-Degrees)),
                Pose[Joint].GetLocation());
    };
    Tilt(TEXT("spine_01"),Lean*.55);
    Tilt(TEXT("spine_03"),Lean*.30);
    Tilt(TEXT("spine_05"),Lean*.15);
    Tilt(TEXT("neck_01"),-Lean*.32+13.*Fold);

    const double Lift=Ramp(1.13,1.56)*(1.-Ramp(1.85,2.05));
    const FVector Centre=Bin.InverseTransformPosition(Runner->GetActorLocation());
    for (int32 I=0;I<2;++I)
    {
        const auto& Leg=Legs[I];
        const double Side=Leg.Side;
        const int32 Foot=Ref.FindBoneIndex(Leg.End);
        const int32 Toe=Ref.FindBoneIndex(I==0 ? TEXT("ball_l") : TEXT("ball_r"));
        if (!Pose.IsValidIndex(Foot) || !Pose.IsValidIndex(Toe)) continue;
        const FTransform Bind=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Foot);
        const FQuat Shoe=FQuat(Direction(FVector::RightVector),FMath::DegreesToRadians(12.*Lift))*
            FQuat(Direction(FVector::UpVector),FMath::DegreesToRadians(-Side*13.*Fold));
        const FQuat Rotation=FQuat::Slerp(Pose[Foot].GetRotation(),Shoe*Bind.GetRotation(),Blend);
        const double Sole=ShoeClearance(*Mesh,Bind,Toe,Rotation*Bind.GetRotation().Inverse());
        // Lead with the left foot. The trailing shoe clears the lip before
        // the ankles settle inside the tapered body.
        const double Lead=I==0 ? 1. : -1.;
        const double Across=Ramp(1.46,1.94);
        const double Advance=Ramp(1.43,1.58);
        const double X=FMath::Lerp(Centre.X+Lead*8.-Advance*(33.+Lead*9.),-13.+Lead*7.,Across);
        const double Z=FMath::Max(9.*Across,Centre.Z-94.+Lift*(40.+Lead*4.));
        FVector Goal=Point({X,Centre.Y+Side*(13.+9.*Fold),Z});
        Goal.Z+=Sole;
        FBendMemory Bend;
        Reach(Pose,Ref,Leg,FMath::Lerp(Pose[Foot].GetLocation(),Goal,Blend),
            Direction({-1.,Side*(.26+1.15*Fold),.12}),float(Blend),0.,0.,Bend,0.);
        TransformBranch(Pose,Ref,Foot,Rotation*Pose[Foot].GetRotation().Inverse(),Pose[Foot].GetLocation());
    }

    const double HandWeight=Ramp(.28,.53);
    const double ToRim=Ramp(.64,.95);
    const double Release=Ramp(1.13,1.48);
    const double Pitch=APryorsDumpster::LidPitch(T);
    const FQuat Hinge(FVector::RightVector,FMath::DegreesToRadians(-Pitch));
    for (int32 I=0;I<2;++I)
    {
        const auto& Arm=Arms[I];
        const double Side=Arm.Side;
        const int32 Wrist=Ref.FindBoneIndex(Arm.End);
        const int32 Middle=Ref.FindBoneIndex(I==0 ? TEXT("middle_01_l") : TEXT("middle_01_r"));
        const int32 Index=Ref.FindBoneIndex(I==0 ? TEXT("index_01_l") : TEXT("index_01_r"));
        const int32 Pinky=Ref.FindBoneIndex(I==0 ? TEXT("pinky_01_l") : TEXT("pinky_01_r"));
        if (!Pose.IsValidIndex(Wrist) || !Pose.IsValidIndex(Middle) ||
            !Pose.IsValidIndex(Index) || !Pose.IsValidIndex(Pinky)) continue;
        const FVector Origin=Pose[Wrist].GetLocation();
        const FVector Fingers=Pose[Middle].GetLocation()-Origin;
        const double BarY=FMath::Clamp(Centre.Y,-9.,9.)+Side*20.;
        const FVector Bar=FVector(-51.25,BarY,121.25)+Hinge.RotateVector({102.95,0,1.75});
        const FVector Rim(47.,Centre.Y+Side*24.,120.);
        const FVector Released=FVector(-51.25,BarY,121.25)+
            FQuat(FVector::RightVector,FMath::DegreesToRadians(-APryorsDumpster::LidPitch(.68))).RotateVector({102.95,0,1.75});
        const FVector Support=FMath::Lerp(FMath::Lerp(Bar,Released,Ramp(.64,.68)),Rim,ToRim)+
            FVector(0,0,5.*FMath::Sin(UE_DOUBLE_PI*ToRim));
        const FVector FingerAxis=Direction({-1.,0.,-.18*ToRim}).GetSafeNormal();
        const FVector Normal=Direction({0,0,1});
        const FVector Target=Point(Support)-FingerAxis*(Fingers.Size()*(1.12-.32*ToRim))+Normal*4.4;
        const FVector Free=Pose[Pelvis].GetLocation()+Direction({-41.+24.*Fold,Side*(26.-6.*Fold),12.+8.*Tuck});
        FVector Goal=FMath::Lerp(Target,Free,Release);
        FBendMemory Bend;
        Reach(Pose,Ref,Arm,FMath::Lerp(Origin,Goal,HandWeight),Direction({.95,Side*.67,-.32}),
            float(HandWeight),0.,0.,Bend,0.,true);
        // Reach also turns the wrist. Measure the palm after both arm segments have moved.
        const FVector Span=Pose[Index].GetLocation()-Pose[Pinky].GetLocation();
        const FQuat Palm=FRotationMatrix::MakeFromXY(Pose[Middle].GetLocation()-Pose[Wrist].GetLocation(),Span).ToQuat();
        const int32 Elbow=Ref.FindBoneIndex(Arm.Lower);
        const int32 Shoulder=Ref.FindBoneIndex(Arm.Upper);
        const FVector Axis=(Pose[Wrist].GetLocation()-Pose[Elbow].GetLocation()).GetSafeNormal();
        const FVector Neutral=FVector::VectorPlaneProject(Pose[Shoulder].GetLocation()-Pose[Elbow].GetLocation(),Axis).GetSafeNormal();
        const FVector Thumb=FVector::VectorPlaneProject(Direction({0.,-Side,0.}),Axis).GetSafeNormal();
        // Keep the thumb on the inside. On release the palm follows the forearm
        // instead of remaining pinned to the lid while the elbow folds.
        const double Roll=FMath::Atan2(Axis|(Neutral^Thumb),Neutral|Thumb);
        const double RollLimit=FMath::DegreesToRadians(88.);
        const FVector Across=FQuat(Axis,FMath::Clamp(Roll,-RollLimit,RollLimit)).RotateVector(Neutral);
        const double BendAngle=FMath::Atan2(Across|(Axis^FingerAxis),Axis|FingerAxis);
        const double BendLimit=FMath::DegreesToRadians(28.);
        const FVector Aim=FQuat(Across,FMath::Clamp(BendAngle,-BendLimit,BendLimit)*(1.-Release)).RotateVector(Axis);
        const FQuat Wanted=FRotationMatrix::MakeFromXY(Aim,Across).ToQuat();
        const FQuat Rotation=FQuat::Slerp(FQuat::Identity,(Wanted*Palm.Inverse()).GetNormalized(),HandWeight);
        TransformBranch(Pose,Ref,Wrist,Rotation,Pose[Wrist].GetLocation());
        // The outgoing weapon pose may still be gripping a trigger or magazine.
        // Rebuild local phalanges from the visible hand, preserving its proportions.
        static const FName Digits[2][15]={
            {TEXT("thumb_01_l"),TEXT("thumb_02_l"),TEXT("thumb_03_l"),TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l"),
             TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l"),TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l"),
             TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l")},
            {TEXT("thumb_01_r"),TEXT("thumb_02_r"),TEXT("thumb_03_r"),TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r"),
             TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r"),TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r"),
             TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")}};
        for (int32 J=0;J<15;++J)
        {
            const int32 Bone=Ref.FindBoneIndex(Digits[I][J]);
            if (!Pose.IsValidIndex(Bone)) continue;
            const int32 Parent=Ref.GetParentIndex(Bone);
            FQuat Rest=Pose[Parent].GetRotation()*Ref.GetRefBonePose()[Bone].GetRotation();
            if (J>=3 && J%3!=2)
            {
                const int32 Next=Ref.FindBoneIndex(Digits[I][J+1]);
                if (!Pose.IsValidIndex(Next)) continue;
                const FVector Current=(Pose[Next].GetLocation()-Pose[Bone].GetLocation()).GetSafeNormal();
                const double Curl=(J%3==0 ? 4. : 22.)*(1.-ToRim+Release);
                const FVector Along=FQuat(Across*Side,FMath::DegreesToRadians(Curl)).RotateVector(Aim);
                Rest=FQuat::FindBetweenNormals(Current,Along)*Pose[Bone].GetRotation();
            }
            const FQuat Delta=(Rest*Pose[Bone].GetRotation().Inverse()).GetNormalized();
            TransformBranch(Pose,Ref,Bone,FQuat::Slerp(FQuat::Identity,Delta,HandWeight),Pose[Bone].GetLocation());
        }
        // Seat the palm on the 44.5–50 cm folded rim. Use the actual knuckles
        // after wrist limits, then solve the arm again without changing the grip.
        const double Seat=ToRim*(1.-Release);
        if (Seat>0.)
        {
            const FVector Base=Bin.InverseTransformPosition(Frame.TransformPosition(Pose[Wrist].GetLocation()));
            double Low=BIG_NUMBER;
            for (const int32 Knuckle : {Index,Middle,Pinky})
            {
                const FVector Tip=Bin.InverseTransformPosition(Frame.TransformPosition(Pose[Knuckle].GetLocation()));
                const double ReachX=Base.X-Tip.X;
                if (ReachX<.1) continue;
                const double At=FMath::Clamp((Base.X-47.)/ReachX,0.,1.);
                Low=FMath::Min(Low,FMath::Lerp(Base.Z,Tip.Z,At));
            }
            if (Low<BIG_NUMBER)
            {
                const FQuat Grip=Pose[Wrist].GetRotation();
                Goal+=Normal*(FMath::Clamp(122.3-Low,-3.,6.)*Seat);
                Reach(Pose,Ref,Arm,Goal,Direction({.95,Side*.67,-.32}),1.f,0.,0.,Bend,0.,true);
                TransformBranch(Pose,Ref,Wrist,Grip*Pose[Wrist].GetRotation().Inverse(),Pose[Wrist].GetLocation());
            }
        }
        PryorsSupportGrip::Forearm(Pose,Ref,HandWeight,I==1);
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
            UE_LOG(LogTemp,Display,TEXT("DUMPSTER_POSE enter=%d local=%d phase=%.3f hand=%d pitch=%.1f miss=%.2f bend=%.1f"),
                int32(Enter),int32(Runner->IsLocallyControlled()),T,I,Pitch,
                FVector::Distance(Pose[Wrist].GetLocation(),Goal),
                FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp((Pose[Wrist].GetLocation()-Pose[Elbow].GetLocation()).GetSafeNormal()|
                    (Pose[Middle].GetLocation()-Pose[Wrist].GetLocation()).GetSafeNormal(),-1.,1.))));
#endif
    }
}
