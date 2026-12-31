// Included by PryorsBodyMesh.cpp. A raised weapon beside an obstacle: drawn in across the chest with the muzzle low and both
// arms down. The support hand lets go when its arm would have to twist, and takes hold again further out.
// It is the pose only: the shot, its line and the trigger never read it. Tests/wall_pose.py runs this text over recorded aims.
namespace PryorsWallHold
{
    // Where the firing hand ends from its shoulder, in centimetres: ahead, out to its own side and down. Then the dip of the
    // barrel and its turn across the body in degrees, and where the elbow goes: out and ahead, for one down.
    struct FHold { double Ahead, Out, Down, Dip, Across, ElbowOut, ElbowAhead; };
    constexpr FHold LongGun[]={{30.,1.,31.,44.,78.,1.,-.3},{28.,-12.,22.,22.,82.,1.,-.3}};   // Standing, crouched
    constexpr FHold Pistol[]={{29.,-6.,34.,74.,10.,.6,-1.},{16.,-5.,34.,68.,10.,.6,-1.}};
    // The muzzle stops this far from the obstacle.
    constexpr double Margin=2.;
    // The whole way in takes at least 1/Pace seconds.
    constexpr double Pace=3.2;
    // How far in the support arm still holds without twisting much more than 30 degrees: standing, crouched. The LB-6 is the exception.
    constexpr double Ease[]={.60,.86}, EaseLB6[]={.60,.49};
    // It takes hold again only this much further out, so it never hesitates at the edge.
    constexpr double Gap=.12, Seconds=.4;
    // A pistol lets go with this much room ahead of the chest, where the MK4-A does at level, and takes hold again from the second.
    constexpr double PistolRoom[2][2]={{54.5,62.25},{46.,55.7}};   // Standing, crouched
    // The loose arm, from the shoulder and from the elbow: out, ahead, up.
    constexpr double Hang[2][2][3]={{{.28,-.10,-1.},{.13,.20,-1.}},{{.42,.10,-1.},{.22,.45,-1.}}};
    // How much of the grip stays in the loose fingers.
    constexpr double Curl=.35;

    inline FHold At(bool bPistol,double Low)
    {
        const FHold& A=bPistol ? Pistol[0] : LongGun[0];
        const FHold& B=bPistol ? Pistol[1] : LongGun[1];
        const auto Mix=[&](double X,double Y){ return FMath::Lerp(X,Y,Low); };
        return {Mix(A.Ahead,B.Ahead),Mix(A.Out,B.Out),Mix(A.Down,B.Down),Mix(A.Dip,B.Dip),Mix(A.Across,B.Across),
            Mix(A.ElbowOut,B.ElbowOut),Mix(A.ElbowAhead,B.ElbowAhead)};
    }

    // Pitch in radians. Away from level the support arm runs out sooner, but for aiming up on foot, when it holds for longer.
    inline double EaseAt(int32 Design,double Low,double Pitch)
    {
        const double* Of=Design==PryorsTrialFit::LB6 ? EaseLB6 : Ease;
        const double Tilt=FMath::Clamp(Pitch/FMath::DegreesToRadians(35.),-1.,1.);
        return FMath::Lerp(Of[0],Of[1],Low)+Tilt*(Tilt<0. ? FMath::Lerp(.18,.32,Low) : FMath::Lerp(.20,-.30,Low));
    }
}

void UPryorsBodyMesh::DrawIn(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref)
{
    using namespace PryorsWallHold;
    const FLimb& Arm=Arms[1], &Free=Arms[0];
    const int32 Wrist=Ref.FindBoneIndex(Arm.End), Shoulder=Ref.FindBoneIndex(Arm.Upper), Palm=Ref.FindBoneIndex(Free.End);
    if (!Pose.IsValidIndex(Wrist) || !Pose.IsValidIndex(Shoulder)) return;
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    const bool bPistol=Runner && !PryorsSupportGrip::HasHandguard(Runner->DesignIndex());
    const FHold To=At(bPistol,FMath::Clamp(double(CrouchUpper),0.,1.));
    const double Pitch=FMath::DegreesToRadians(double(AimPitch)), Up=FMath::Max(0.,Pitch);
    const FVector From=Pose[Wrist].GetLocation();
    const double Length=FMath::Max(12.,double(SightBarrel));
    const double Room=SightRoom*FMath::Cos(Pitch)-Margin;
    const FVector Hold=Pose[Shoulder].GetLocation()+FVector(Arm.Side*To.Out,To.Ahead+4.*FMath::Sin(Up),-To.Down);
    const double Dip=FMath::Min(Pitch,-FMath::DegreesToRadians(To.Dip)), Across=FMath::DegreesToRadians(To.Across);
    // Aiming up, the barrel turns first and comes down later. Coming level first, it would reach further ahead on the way.
    const auto Aim=[&](double S){ return FMath::Lerp(Pitch,Dip,FMath::Pow(S,1.+3.*Up)); };
    // How far ahead the muzzle is with the weapon S of the way in.
    const auto Tip=[&](double S){ return FMath::Lerp(From.Y,Hold.Y,S)+Length*FMath::Cos(Aim(S))*FMath::Cos(Across*S); };
    const auto Needed=[&](double Limit)
    {
        if (Tip(0.)<=Limit) return 0.;
        double Low=0., High=1.;
        for (int32 I=0;I<12;++I)
        {
            const double Middle=.5*(Low+High);
            if (Tip(Middle)>Limit) Low=Middle; else High=Middle;
        }
        return High;
    };
    // Aiming up, most of the way in is needed at once. It is spread over the last centimetres before the obstacle, and
    // every sample asks for at least as much as the first, so the weapon still fits.
    const double Early=20.*FMath::Clamp(Pitch/FMath::DegreesToRadians(35.),0.,1.);
    double Way=0.;
    for (int32 I=0;I<8;++I) Way+=Needed(Room-Early*I/7.)/8.;
    // From nothing at the edge of the reach.
    Way*=FMath::SmoothStep(0.,12.,double(SightReach-SightRoom));
    DrawRise=DrawRise<0. ? Way : double(FMath::FInterpConstantTo(DrawRise,Way,double(PoseDelta),Pace));
    const double S=DrawRise*FMath::SmoothStep(0.,1.,double(ShootWeight))*AimWeight;
    if (S<1.e-3) return;
    const FVector Goal=FMath::Lerp(From,Hold,S);
    // It dips about the shoulders, then turns across the body.
    const FQuat Held=FQuat(FVector::UpVector,Arm.Side*Across*S)*FQuat(FVector::ForwardVector,Aim(S)-Pitch)*Pose[Wrist].GetRotation();
    // Keep the fitted grip of a pistol underneath the loose arm, for its return.
    const bool bCup=bPistol && Pose.IsValidIndex(Palm);
    const FTransform Cup=bCup ? Pose[Palm].GetRelativeTransform(Pose[Wrist]) : FTransform::Identity;
    FBendMemory Bend;
    Reach(Pose,Ref,Arm,Goal,FVector(Arm.Side*To.ElbowOut,To.ElbowAhead,-1.),float(FMath::Sin(S*UE_DOUBLE_PI/2.)),0.,0.,Bend,0.,true);
    TransformBranch(Pose,Ref,Wrist,(Held*Pose[Wrist].GetRotation().Inverse()).GetNormalized(),Goal);
    if (bCup)
    {
        const FTransform Place=Cup*Pose[Wrist];
        FBendMemory Other;
        Reach(Pose,Ref,Free,Place.GetLocation(),FVector(Free.Side,-.35,-.8),1.f,0.,0.,Other,0.,true);
        TransformBranch(Pose,Ref,Palm,(Place.GetRotation()*Pose[Palm].GetRotation().Inverse()).GetNormalized(),Pose[Palm].GetLocation());
    }
}

// bMay is false while the support hand has work on the weapon: a reload, the pump, or the side bolt in the other hand.
double UPryorsBodyMesh::WallLoose(int32 Design,bool bMay)
{
    using namespace PryorsWallHold;
    const double In=FMath::Max(0.,DrawRise)*FMath::SmoothStep(0.,1.,double(ShootWeight))*AimWeight;
    const double Limit=EaseAt(Design,FMath::Clamp(double(CrouchUpper),0.,1.),FMath::DegreesToRadians(double(AimPitch)));
    if (WeaponDesigns::IsPistol(Design))
    {
        const double Room=FMath::Lerp(PistolRoom[0][bWallLoose],PistolRoom[1][bWallLoose],FMath::Clamp(double(CrouchUpper),0.,1.));
        bWallLoose=bMay && ShootTarget>0.f && ShootWeight*AimWeight>.5f && SightRoom<SightReach && SightRoom<Room;
    }
    else bWallLoose=bMay && In>(bWallLoose ? Limit-Gap : Limit);
    // The weapon goes down at once when the aim is let go, and the hand has to be on it.
    WallFree=FMath::FInterpConstantTo(WallFree,bWallLoose ? 1.f : 0.f,PoseDelta,float(!bWallLoose && ShootTarget<=0.f ? 2./Seconds : 1./Seconds));
    return FMath::SmoothStep(0.,1.,double(WallFree));
}

// The support arm hangs loose over the finished pose. Turned is how far the whole pose has been turned, in degrees.
void UPryorsBodyMesh::HangArm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,double Share,double Turned) const
{
    using namespace PryorsWallHold;
    const FLimb& Arm=Arms[bRight ? 1 : 0];
    const int32 Top=Ref.FindBoneIndex(Arm.Upper), Fore=Ref.FindBoneIndex(Arm.Lower), Hand=Ref.FindBoneIndex(Arm.End);
    if (Share<=0. || !Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Fore) || !Pose.IsValidIndex(Hand)) return;
    const double Low=FMath::Clamp(double(CrouchUpper),0.,1.);
    const FTransform RestTop=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Top), RestFore=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Fore),
        RestHand=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Hand);
    const auto Along=[&](int32 Part,const FTransform& From,const FTransform& To)
    {
        const double (&A)[3]=Hang[0][Part], (&B)[3]=Hang[1][Part];
        const FVector Way(Arm.Side*FMath::Lerp(A[0],B[0],Low),FMath::Lerp(A[1],B[1],Low),-1.);
        return (FQuat::FindBetweenNormals((To.GetLocation()-From.GetLocation()).GetSafeNormal(),Way.GetSafeNormal())*From.GetRotation()).GetNormalized();
    };
    const FQuat Upper=Along(0,RestTop,RestFore), Lower=Along(1,RestFore,RestHand);
    TArray<int32,TInlineAllocator<48>> Branch;
    for (int32 Bone=Top;Bone<Pose.Num();++Bone) if (Bone==Top || Ref.BoneIsChildOf(Bone,Top)) Branch.Add(Bone);
    TArray<FTransform,TInlineAllocator<48>> Local;
    for (const int32 Bone:Branch) Local.Add(Bone==Top ? Pose[Bone] : Pose[Bone].GetRelativeTransform(Pose[Ref.GetParentIndex(Bone)]));
    for (int32 I=0;I<Branch.Num();++I)
    {
        const int32 Bone=Branch[I];
        if (Bone==Top)
        {
            const FQuat Loose=FQuat(FVector::UpVector,FMath::DegreesToRadians(Turned))*Upper;
            Pose[Bone].SetRotation(FQuat::Slerp(Local[I].GetRotation(),Loose,Share).GetNormalized());
            continue;
        }
        const FTransform& Parent=Pose[Ref.GetParentIndex(Bone)];
        FQuat Loose=Bone==Fore ? (Upper.Inverse()*Lower).GetNormalized() : Ref.GetRefBonePose()[Bone].GetRotation();
        if (Bone>Hand && Ref.BoneIsChildOf(Bone,Hand)) Loose=FQuat::Slerp(Loose,Local[I].GetRotation(),Curl).GetNormalized();
        // Only the rotations change. The lengths are the body's own.
        Pose[Bone].SetLocation(Parent.TransformPosition(Local[I].GetLocation()));
        Pose[Bone].SetRotation((Parent.GetRotation()*FQuat::Slerp(Local[I].GetRotation(),Loose,Share)).GetNormalized());
    }
}
