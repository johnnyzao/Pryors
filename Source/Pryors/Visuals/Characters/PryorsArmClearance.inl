// Side-view centres of the stock sections in scaled weapon centimetres.
// Solve on the finished arm. The elbow solve alone cannot clear a butt
// that is already alongside the shoulder, especially on the draw.
FQuat PryorsSupportGrip::StockTurn(TConstArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
    const FReferenceSkeleton& Skin,const FTransform& Weapon,int32 Design,bool bRight,bool Planted,
    TConstArrayView<FTransform> Displayed,double Dt)
{
    static const FVector2D Carbine[]={{-23,3},{-23,8},{-23,14},{-18,12},{-15,12},{-12,10},{-16,7}};
    static const FVector2D Rifle[]={{-25,-4},{-25,1},{-25,6},{-19,3},{-14,3},{-10,3}};
    static const FVector2D Precision[]={{-30,-4},{-30,1},{-30,6},{-25,0},{-25,5},{-20,1},{-16,3},{-13,0},{-13,4},{-10,1}};
    static const FVector2D DrumStock[]={{-22,2},{-22,7},{-22,12},{-19,13},{-16,12},{-14,10},{-11,11}};
    // Taper from the shoulder to the elbow, then from elbow to wrist.
    // These are combined skin + stock radii. Broad, flat stocks also
    // need a roll penalty so a corner does not turn into the upper arm.
    struct FStockFit
    {
        TConstArrayView<FVector2D> Sections;
        double ShoulderRadius, UpperTaper, ElbowRadius, LowerTaper;
        double AngularCost, RollCost, PitchCost;
    };
    static const FStockFit Fits[]={
        {MakeArrayView(Carbine),  9.75,3.85, 7.95,1.95,.00050,.00100,.0001},
        {MakeArrayView(Precision),11.2,2.7,  9.35,0.,  .00032,.00004,0.},
        {MakeArrayView(Rifle),    8.5, 1.9, 10.,  .55, .00012,.00120,.00002},
        {MakeArrayView(DrumStock),11.65,2.95,7.55,1.7,.00068,.00055,.00097}
    };
    if (Design!=0 && Design!=3 && Design!=4 && Design!=6) return FQuat::Identity;
    const FStockFit& Fit=Fits[Design==0 ? 0 : Design==3 ? 1 : Design==4 ? 2 : 3];
    const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    const int32 Thumb=Ref.FindBoneIndex(bRight ? TEXT("thumb_01_r") : TEXT("thumb_01_l"));
    const int32 Middle=Ref.FindBoneIndex(bRight ? TEXT("middle_01_r") : TEXT("middle_01_l"));
    if (!Pose.IsValidIndex(Hand) || !Pose.IsValidIndex(Thumb) || !Pose.IsValidIndex(Middle)) return FQuat::Identity;
    const int32 Mid=Ref.GetParentIndex(Hand), Top=Ref.GetParentIndex(Mid);
    const FVector Shoulder=Weapon.InverseTransformPositionNoScale(Pose[Top].GetLocation());
    const FVector Elbow=Weapon.InverseTransformPositionNoScale(Pose[Mid].GetLocation());
    const FVector Wrist=Weapon.InverseTransformPositionNoScale(Pose[Hand].GetLocation());
    const FVector Upper=Elbow-Shoulder, Lower=Wrist-Elbow;
    const double InvA=1./FMath::Max(1.,Upper.SizeSquared()), InvB=1./FMath::Max(1.,Lower.SizeSquared());
    const auto Overlap=[&](const FQuat& Turn)
    {
        double Sum=0., Peak=0.;
        for (const FVector2D& Sample : Fit.Sections)
        {
            const FVector P=Wrist+Turn.RotateVector(FVector(Sample.X,0.,Sample.Y)-Wrist);
            const double A=FMath::Clamp(((P-Shoulder)|Upper)*InvA,0.,1.);
            const double B=FMath::Clamp(((P-Elbow)|Lower)*InvB,0.,1.);
            const double U=FMath::Max(0.,Fit.ShoulderRadius-Fit.UpperTaper*A-(P-Shoulder-A*Upper).Size());
            const double L=FMath::Max(0.,Fit.ElbowRadius-Fit.LowerTaper*B-(P-Elbow-B*Lower).Size());
            Sum+=U*U+L*L;
            Peak=FMath::Max3(Peak,U,L);
        }
        return Peak*Peak+.15*Sum;
    };
    double Best=Overlap(FQuat::Identity);
    const FQuat Palm=Pose[Hand].GetRotation();
    const bool Track=Dt>0. && Dt<.1 && Displayed.IsValidIndex(Hand) && Displayed[Hand].GetRotation().IsNormalized();
    const FQuat Last=Track ? Displayed[Hand].GetRotation() : Palm;
    // Score the uncorrected hand too. Otherwise the stock can snap back
    // through the previous turn as soon as the arm clears the receiver.
    const double Incoming=FMath::RadiansToDegrees(Last.AngularDistance(Palm));
    const auto MotionCost=[&](const FQuat& Candidate)
    {
        if (!Track) return 0.;
        const double Step=FMath::RadiansToDegrees(Last.AngularDistance(Candidate));
        if (Planted) return .055*FMath::Square(FMath::Max(0.,Step-960.*Dt));
        if (Design==6)
            return .018*FMath::Square(FMath::Max(0.,Step-840.*Dt)) + .15*FMath::Square(FMath::Max(0.,Step-1440.*Dt));
        // Preserve the shorter, lighter stocks' route around the elbow.
        // Penalise adding a snap more than following the incoming motion.
        const double Budget=FMath::Clamp(Incoming,960.*Dt,FMath::Max(960.*Dt,32.));
        return .002*FMath::Square(FMath::Max(0.,Step-960.*Dt)) +
            .012*FMath::Square(FMath::Max(0.,Step-Budget));
    };
    Best+=MotionCost(Palm);
    if (Best<.025) return FQuat::Identity;
    const int32 PalmIndex=Skin.FindBoneIndex(Ref.GetBoneName(Hand));
    const int32 FingerIndex=Skin.FindBoneIndex(Ref.GetBoneName(Middle));
    const int32 ThumbIndex=Skin.FindBoneIndex(Ref.GetBoneName(Thumb));
    if (PalmIndex==INDEX_NONE || FingerIndex==INDEX_NONE || ThumbIndex==INDEX_NONE) return FQuat::Identity;
    const auto& Rest=Skin.GetRefBonePose();
    const FTransform& PalmBind=Rest[PalmIndex];
    const int32 Meta=Skin.GetParentIndex(FingerIndex);
    const FVector Finger=(Meta==PalmIndex ? Rest[FingerIndex].GetLocation() :
        Rest[Meta].TransformPosition(Rest[FingerIndex].GetLocation())).GetSafeNormal();
    const FVector Axis=PalmBind.GetLocation().GetSafeNormal();
    const FVector Normal=(Axis^PalmBind.TransformVectorNoScale(Rest[ThumbIndex].GetLocation())).GetSafeNormal();
    const FVector Side=Normal^Axis;
    const FVector Neutral=PalmBind.TransformVectorNoScale(Finger);
    const double RestDev=FMath::Asin(Neutral|Normal);
    const double RestFlex=FMath::Atan2(Neutral|Side,Neutral|Axis);
    const FQuat IntoArm=Pose[Mid].GetRotation().Inverse()*Weapon.GetRotation();
    const FQuat FromGun=Weapon.GetRotation().Inverse()*Palm;
    // A rapid reversal can put the last rendered grip outside a 42 degree
    // search. Extend only toward a reachable previous pose, never past it.
    const double Range=Track && !Planted ? FMath::Clamp(Incoming,42.,115.) : 42.;
    FQuat Choice=FQuat::Identity;
    FVector BestVector=FVector::ZeroVector;
    const auto Try=[&](const FVector& Vector)
    {
        const double Angle=Vector.Size();
        if (Angle<.1 || Angle>Range+.01 || Fit.AngularCost*Angle*Angle>=Best) return;
        const FQuat Turn(Vector/Angle,FMath::DegreesToRadians(Angle));
        const FQuat Local=IntoArm*Turn*FromGun;
        const FVector H=Local.RotateVector(Finger);
        const double Flex=FMath::RadiansToDegrees(FMath::Atan2(H|Side,H|Axis)-RestFlex);
        const double Dev=FMath::RadiansToDegrees(FMath::Asin(H|Normal)-RestDev);
        if (Flex < -69.5 || Flex>74.5 || FMath::Abs(Dev)>24.) return;
        const FQuat Rel=Local*PalmBind.GetRotation().Inverse();
        const double Twist=FMath::UnwindDegrees(2.*FMath::RadiansToDegrees(FMath::Atan2(FVector(Rel.X,Rel.Y,Rel.Z)|Axis,Rel.W)));
        if (FMath::Abs(Twist)>94.) return;
        const double Cost=Overlap(Turn)+Fit.AngularCost*Angle*Angle+
            Fit.RollCost*Vector.X*Vector.X+Fit.PitchCost*Vector.Y*Vector.Y+
            MotionCost(Weapon.GetRotation()*Turn*FromGun);
        if (Cost<Best) { Best=Cost; Choice=Turn; BestVector=Vector; }
    };
    if (Track)
    {
        // Transporting the old local wrist through the bounded forearm
        // gives a legal seed even at the edge of flexion or pronation.
        const auto FollowGrip=[&](const FQuat& Target)
        {
            FQuat Back=Weapon.GetRotation().Inverse()*Target*FromGun.Inverse();
            if (Back.W<0.) Back=Back*(-1.);
            const FVector Delta=Back.ToRotationVector()*(180./UE_DOUBLE_PI);
            Try(Delta.GetClampedToMaxSize(Range));
            Try(Delta.GetClampedToMaxSize(FMath::Clamp(Delta.Size()-(Planted ? 960. : 840.)*Dt,0.,Range)));
        };
        FollowGrip(Last);
        if (!Planted && Displayed.IsValidIndex(Mid) && Displayed[Mid].GetRotation().IsNormalized())
            FollowGrip(Pose[Mid].GetRotation()*Displayed[Mid].GetRotation().Inverse()*Last);
    }
    for (int32 X=-1;X<=1;++X)
        for (int32 Y=-1;Y<=1;++Y)
            for (int32 Z=-1;Z<=1;++Z)
            {
                if (!X && !Y && !Z) continue;
                const FVector Direction=FVector(X,Y,Z).GetSafeNormal();
                for (double Angle=6.;Angle<=42. && Fit.AngularCost*Angle*Angle<Best;Angle+=6.) Try(Direction*Angle);
            }
    for (double Radius : {6.,3.,1.5,.75})
        for (const FVector& Direction : {FVector::XAxisVector,FVector::YAxisVector,FVector::ZAxisVector})
        {
            const FVector Around=BestVector;
            Try(Around+Radius*Direction);
            Try(Around-Radius*Direction);
        }
    return (Weapon.GetRotation()*Choice*Weapon.GetRotation().Inverse()).GetNormalized();
}

// Prefer keeping both palm transforms intact, including the hand driving the magazine.
// Roll about elbow-to-wrist first. Only move the elbow around the shoulder-wrist
// line if rolling alone would exceed the available flexion or pronation.
void PryorsSupportGrip::SettleArm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FReferenceSkeleton& Skin,
        bool bRight,FQuat& Previous,double Dt,bool StockSide,bool SmoothSupport,
        TConstArrayView<FTransform> Displayed,double FrameTime,double Firm,double JumpOut)
{
    const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    const int32 Thumb=Ref.FindBoneIndex(bRight ? TEXT("thumb_01_r") : TEXT("thumb_01_l"));
    const int32 Middle=Ref.FindBoneIndex(bRight ? TEXT("middle_01_r") : TEXT("middle_01_l"));
    if (!Pose.IsValidIndex(Hand) || !Pose.IsValidIndex(Thumb) || !Pose.IsValidIndex(Middle)) return;
    const int32 Mid=Ref.GetParentIndex(Hand), Top=Ref.GetParentIndex(Mid);
    const auto& Bind=Ref.GetRefBonePose();
    // The magazine hand reaches its farthest point just after release.
    // Unwind excess upper-arm twist without moving the elbow or magazine.
    const int32 Collar=Ref.GetParentIndex(Top);
    const FVector UpperAxis=Bind[Mid].GetLocation().GetSafeNormal();
    const FQuat Upper=Pose[Collar].GetRotation().Inverse()*Pose[Top].GetRotation();
    const FQuat UpperOffset=Bind[Top].GetRotation().Inverse()*Upper;
    const double Sign=bRight ? 1. : -1.;
    const double UpperAngle=Sign*FMath::UnwindDegrees(2.*FMath::RadiansToDegrees(
        FMath::Atan2(FVector(UpperOffset.X,UpperOffset.Y,UpperOffset.Z)|UpperAxis,UpperOffset.W)));
    const double UpperReturn=Sign*(FMath::Clamp(UpperAngle,-87.,67.)-UpperAngle);
    if (FMath::Abs(UpperReturn)>.001)
    {
        const FQuat Unwind(UpperAxis,FMath::DegreesToRadians(UpperReturn));
        const FQuat Current=Pose[Top].GetRotation();
        const FQuat Turn=Current*Unwind*Current.Inverse();
        TurnBranch(Pose,Ref,Top,Turn);
        TurnBranch(Pose,Ref,Mid,Turn.Inverse());
    }
    // The street mesh follows the driver in component space but has its own
    // bind pose. Measure the wrist in the same frame as the rendered skin.
    const int32 PalmIndex=Skin.FindBoneIndex(Ref.GetBoneName(Hand));
    const int32 FingerIndex=Skin.FindBoneIndex(Ref.GetBoneName(Middle));
    const int32 ThumbIndex=Skin.FindBoneIndex(Ref.GetBoneName(Thumb));
    if (PalmIndex==INDEX_NONE || FingerIndex==INDEX_NONE || ThumbIndex==INDEX_NONE) return;
    const auto& Rest=Skin.GetRefBonePose();
    const FTransform& PalmBind=Rest[PalmIndex];
    const int32 Meta=Skin.GetParentIndex(FingerIndex);
    const FVector Finger=(Meta==PalmIndex ? Rest[FingerIndex].GetLocation() :
        Rest[Meta].TransformPosition(Rest[FingerIndex].GetLocation())).GetSafeNormal();
    const FVector Axis=PalmBind.GetLocation().GetSafeNormal();
    const FVector Normal=(Axis^PalmBind.TransformVectorNoScale(Rest[ThumbIndex].GetLocation())).GetSafeNormal();
    const FVector Side=Normal^Axis;
    const FVector Neutral=PalmBind.TransformVectorNoScale(Finger);
    const double RestDev=FMath::Asin(Neutral|Normal);
    const double RestFlex=FMath::Atan2(Neutral|Side,Neutral|Axis);
    const FVector Origin=Pose[Top].GetLocation(), Wrist=Pose[Hand].GetLocation();
    const FVector Pole=(Wrist-Origin).GetSafeNormal();
    const FQuat Palm=Pose[Hand].GetRotation(), Lower=Pose[Mid].GetRotation();
    const FVector Along=Palm.RotateVector(Finger);
    // Prefer the branch continuous with the last rendered forearm. The same
    // deviation has two solutions and alternating them can flip the elbow.
    const double Budget=Dt>0. ? 780.*Dt : 360.;
    double Best=1.e12, Bend=0., Roll=0.;
    const auto Fit=[&](double Swing)
    {
        // Preserve the swept space already reserved for the butt, and keep the support elbow out of the ribs during jumps.
        const double InwardLimit=StockSide ? 2. : JumpOut>0. ? FMath::Lerp(30.,2.,FMath::Clamp(JumpOut,0.,1.)) : 31.;
        if ((bRight ? Swing : -Swing)<-InwardLimit) return;
        const FQuat Frame=FQuat(Pole,FMath::DegreesToRadians(Swing))*Lower;
        const FVector H=Frame.UnrotateVector(Along);
        const FQuat Rel=Frame.Inverse()*Palm*PalmBind.GetRotation().Inverse();
        const double Twist=FMath::UnwindDegrees(2.*FMath::RadiansToDegrees(FMath::Atan2(FVector(Rel.X,Rel.Y,Rel.Z)|Axis,Rel.W)));
        const double X=H|Axis,Y=H|Side,Z=H|Normal;
        // Test the authored frame before imposing the per-frame turn limit.
        // Otherwise a prior cross-over can trap the arm on the opposite
        // flexion branch indefinitely, even after the draw has finished.
        if (Swing==0. && FMath::Abs(Twist)<=91.)
        {
            const double Flex=FMath::RadiansToDegrees(FMath::Atan2(Y,X)-RestFlex);
            const double Dev=FMath::RadiansToDegrees(FMath::Asin(Z)-RestDev);
            if (Flex>=-68. && Flex<=73. && FMath::Abs(Dev)<=22.)
            {
                Roll=0.;
                Best=0.;
                return;
            }
        }
        const auto Try=[&](double Angle)
        {
            // Keep forearm roll below Relieve's 40-degree elbow-twist threshold during jumps so the two solvers never fight.
            if (JumpOut>0.) Angle=FMath::Clamp(Angle,-24.,24.);
            double S,C;
            FMath::SinCos(&S,&C,FMath::DegreesToRadians(Angle));
            const double Flex=FMath::RadiansToDegrees(FMath::Atan2(Y*C+Z*S,X)-RestFlex);
            const double Dev=FMath::RadiansToDegrees(FMath::Asin(Z*C-Y*S)-RestDev);
            const FQuat Candidate=Frame*FQuat(Axis,FMath::DegreesToRadians(Angle));
            const double Step=Dt>0. ? FMath::RadiansToDegrees(Candidate.AngularDistance(Previous)) : 0.;
            const double Error=FMath::Square(FMath::Max(0.,FMath::Abs(Dev)-22.))+
                FMath::Square(FMath::Max(0.,FMath::Abs(Twist-Angle)-91.))+
                FMath::Square(Flex-FMath::Clamp(Flex,-68.,73.));
            // Over a stride both solutions cost nearly the same and trade places twice a cycle. Stay on the current one
            // unless it leaves the wrist range by more than two degrees.
            const double Stay=Dt>0. ? 4000.*Firm*FMath::SmoothStep(20.,40.,Step-Budget) : 0.;
            const double Cost=Error*900.+Angle*Angle+6.*Swing*Swing+.18*FMath::Square(FMath::Max(0.,Step-Budget))+Stay;
            if (Cost<Best) { Best=Cost; Bend=Swing; Roll=Angle; }
        };
        Try(Twist-FMath::Clamp(Twist,-91.,91.));
        if (Best<.0001) return;
        // Solve Z cos(a) - Y sin(a) at each edge of the deviation cone.
        const double Radius=FMath::Sqrt(Y*Y+Z*Z);
        if (Radius<.0001) return;
        const double Phase=FMath::Atan2(Z,Y);
        for (double Limit:{-21.95,21.95})
        {
            const double Edge=FMath::Asin(FMath::Sin(RestDev+FMath::DegreesToRadians(Limit))/Radius);
            Try(FMath::UnwindDegrees(FMath::RadiansToDegrees(Phase-Edge)));
            Try(FMath::UnwindDegrees(FMath::RadiansToDegrees(Phase+Edge)-180.));
        }
    };
    // The read buffer is the last pose shown, even at the frame where a
    // weapon first appears. Keep it separate from the solver's roll history.
    const bool Track=FrameTime>0. && FrameTime<.1 && Displayed.IsValidIndex(Mid) &&
        Displayed.GetData()!=Pose.GetData() && Displayed[Mid].GetRotation().IsNormalized() &&
        (Displayed[Mid].GetLocation()-Pose[Mid].GetLocation()).SizeSquared()<FMath::Square(50.);
    const FQuat Shown=Track ? Displayed[Mid].GetRotation() : Lower;
    const double LimitRad=FMath::DegreesToRadians(840.*FrameTime);
    Fit(0.);
    const bool Follow=SmoothSupport && Track && Displayed.IsValidIndex(Hand) &&
        Displayed[Hand].GetRotation().IsNormalized();
    const double HandArc=FMath::DegreesToRadians(1020.*FrameTime);
    if ((!Follow || Displayed[Hand].GetRotation().AngularDistance(Palm)<=HandArc) &&
        Best<.0001 && (!Track || Shown.AngularDistance(Lower)<=LimitRad) && (Dt<=0. || FMath::RadiansToDegrees(Previous.AngularDistance(Lower))<=Budget)) { Previous=Lower; return; }
    for (double Step=3.;Step<=30. && Best>=6.*Step*Step;Step+=3.) { Fit(Step); Fit(-Step); }
    // A coarse pole search alone makes the elbow toggle by three degrees
    // under a small breathing motion. Refine the winning interval in place.
    if (Best>.001)
    {
        for (double Radius=1.5;Radius>.06;Radius*=.5)
        {
            const double Centre=Bend;
            if (Centre-Radius>=-30.) Fit(Centre-Radius);
            if (Centre+Radius<=30.) Fit(Centre+Radius);
        }
    }
    if (Bend!=0.)
    {
        const FVector Elbow=Pose[Mid].GetLocation()-Origin;
        const FVector Target=FQuat(Pole,FMath::DegreesToRadians(Bend)).RotateVector(Elbow);
        const FQuat Swing=FQuat::FindBetweenVectors(Elbow,Target);
        TurnBranch(Pose,Ref,Top,Swing);
        TurnBranch(Pose,Ref,Mid,(FQuat(Pole,FMath::DegreesToRadians(Bend))*Swing.Inverse()).GetNormalized());
        TurnBranch(Pose,Ref,Hand,(Palm*Pose[Hand].GetRotation().Inverse()).GetNormalized());
    }
    const FQuat Solved=Pose[Mid].GetRotation();
    // Bound the trip to the chosen solution, never the candidate itself.
    if (Dt>0.)
    {
        const FQuat From=Solved.Inverse()*Previous;
        const double Last=FMath::UnwindDegrees(2.*FMath::RadiansToDegrees(FMath::Atan2(FVector(From.X,From.Y,From.Z)|Axis,From.W)));
        Roll=Last+FMath::Clamp(FMath::UnwindDegrees(Roll-Last),-Budget,Budget);
    }
    const FQuat Settled=(Solved*FQuat(Axis,FMath::DegreesToRadians(Roll))).GetNormalized();
    Pose[Mid].SetRotation(Settled);

    // At the instant the palm crosses the forearm plane, the two axial
    // solutions can be almost opposite. Keep the metacarpal contact fixed
    // and let the wrist follow a short arc instead of snapping the forearm.
    const FVector Contact=Pose[Middle].GetLocation();
    const auto Correct=[&](bool Refit)
    {
        const FQuat Frame=Pose[Mid].GetRotation();
        const FQuat Current=Pose[Hand].GetRotation();
        const FVector H=Frame.UnrotateVector(Current.RotateVector(Finger));
        const double Flex=FMath::Atan2(H|Side,H|Axis)-RestFlex;
        const double Dev=FMath::Asin(H|Normal)-RestDev;
        const double F=FMath::Clamp(Flex,FMath::DegreesToRadians(-69.),FMath::DegreesToRadians(74.))+RestFlex;
        const double D=FMath::Clamp(Dev,FMath::DegreesToRadians(-23.),FMath::DegreesToRadians(23.))+RestDev;
        const FVector Goal=(Axis*FMath::Cos(F)+Side*FMath::Sin(F))*FMath::Cos(D)+Normal*FMath::Sin(D);
        const FQuat Aim=FQuat::FindBetweenNormals(H,Goal);
        const FQuat Local=Aim*Frame.Inverse()*Current;
        const FQuat Rel=Local*PalmBind.GetRotation().Inverse();
        const double Twist=FMath::UnwindRadians(2.*FMath::Atan2(FVector(Rel.X,Rel.Y,Rel.Z)|Axis,Rel.W));
        const double Excess=Twist-FMath::Clamp(Twist,-FMath::DegreesToRadians(93.),FMath::DegreesToRadians(93.));
        if ((Goal-H).SizeSquared()<1.e-9 && FMath::Abs(Excess)<.0001) return false;
        // Trim pronation about the corrected finger direction. Rolling about
        // the forearm instead would immediately reintroduce lateral bend.
        double Trim=0.;
        if (FMath::Abs(Excess)>.0001)
        {
            double S,C;
            FMath::SinCos(&S,&C,.5*(Twist-Excess));
            const FVector V(Rel.X,Rel.Y,Rel.Z);
            const double A=S*Rel.W-C*(V|Axis);
            const double B=C*(Rel.W*(Goal|Axis)+((Goal^V)|Axis))+S*(Goal|V);
            Trim=FMath::UnwindRadians(2.*FMath::Atan2(A,B));
        }
        // Halfway between the two solutions the trim would swing the weapon with the hand. Over a stride the hand keeps
        // its place and only the forearm goes round.
        const FQuat Target=FQuat::Slerp((Frame*FQuat(Goal,Trim)*Local).GetNormalized(),Current,Firm).GetNormalized();
        if (Refit)
        {
            const FVector Offset=Current.UnrotateVector(Pose[Middle].GetLocation()-Pose[Hand].GetLocation());
            Reach(Pose,Ref,Top,Mid,Hand,Contact-Target.RotateVector(Offset),0.);
        }
        TurnBranch(Pose,Ref,Hand,(Target*Pose[Hand].GetRotation().Inverse()).GetNormalized());
        return true;
    };
    if (Correct(true) && Correct(true)) Correct(false);
    // A roll budget alone cannot bound the pole change from the IK solve.
    // Approach the requested direction on the elbow circle first. This
    // keeps the grip fixed whenever the requested direction is reachable.
    const FQuat Fitted=Pose[Mid].GetRotation();
    const double Travel=Shown.AngularDistance(Fitted);
    if (Track && Travel>LimitRad)
    {
        const FQuat Wanted=FQuat::Slerp(Shown,Fitted,LimitRad/Travel);
        const FVector Now=Pose[Hand].GetLocation();
        const FVector Joint=Pose[Mid].GetLocation();
        const FVector Line=(Now-Origin).GetSafeNormal();
        const FVector Direction=(Now-Joint).GetSafeNormal();
        const FVector LocalAxis=Fitted.UnrotateVector(Direction);
        const FVector GoalAxis=Wanted.RotateVector(LocalAxis);
        const FVector A=FVector::VectorPlaneProject(Direction,Line);
        const FVector B=FVector::VectorPlaneProject(GoalAxis,Line);
        const double Arc=FMath::Atan2((A^B)|Line,A|B);
        const double Blend=FMath::SmoothStep(.04,.18,FMath::Min(A.Size(),B.Size()));
        const FQuat Orbit(Line,FMath::Clamp(Arc,-1.25,1.25)*Blend);
        const FVector Next=Orbit.RotateVector(Direction);
        FQuat AimLower=(FQuat::FindBetweenNormals(GoalAxis,Next)*Wanted).GetNormalized();
        const FQuat Keep=Pose[Hand].GetRotation();
        FVector UpperGoal=Orbit.RotateVector(Joint-Origin);
        // A fast magazine reach can take the requested wrist outside the cone
        // in one frame. Pick the closest reachable elbow for the bounded
        // forearm, then converge on the animated contact on subsequent frames.
        const double SwingTravel=Shown.AngularDistance(AimLower);
        const double MaxReachStep=FMath::DegreesToRadians(1080.*FrameTime);
        if (SwingTravel>MaxReachStep)
        {
            AimLower=FQuat::Slerp(Shown,AimLower,MaxReachStep/SwingTravel).GetNormalized();
            const FVector Offset=AimLower.RotateVector(LocalAxis)*(Now-Joint).Size();
            UpperGoal=Now-Offset-Origin;
            if (Displayed.IsValidIndex(Top))
            {
                const FVector OldUpper=Displayed[Mid].GetLocation()-Displayed[Top].GetLocation();
                const FQuat MoveUpper=FQuat::FindBetweenVectors(OldUpper,UpperGoal);
                const double UpperTravel=FQuat::Identity.AngularDistance(MoveUpper);
                if (UpperTravel>MaxReachStep && !OldUpper.IsNearlyZero())
                    UpperGoal=FQuat::Slerp(FQuat::Identity,MoveUpper,MaxReachStep/UpperTravel).RotateVector(OldUpper);
            }
        }
        const FQuat Raise=FQuat::FindBetweenVectors(Joint-Origin,UpperGoal);
        TurnBranch(Pose,Ref,Top,Raise);
        TurnBranch(Pose,Ref,Mid,(AimLower*Pose[Mid].GetRotation().Inverse()).GetNormalized());
        TurnBranch(Pose,Ref,Hand,(Keep*Pose[Hand].GetRotation().Inverse()).GetNormalized());
        Correct(false);
    }
    // During a magazine handoff, follow the free palm independently.
    // Recheck local wrist limits after shortening the world-space arc.
    if (Follow)
    {
        const FQuat From=Displayed[Hand].GetRotation(), To=Pose[Hand].GetRotation();
        const double Arc=From.AngularDistance(To);
        if (Arc>HandArc)
        {
            TurnBranch(Pose,Ref,Hand,(FQuat::Slerp(From,To,HandArc/Arc)*To.Inverse()).GetNormalized());
            Correct(false);
        }
    }
    // Remember the solution before the wrist trim. Starting the next frame from the trimmed
    // forearm never settles once the trim exceeds one frame's budget, and the weapon shakes.
    Previous=Settled;
}

void PryorsSupportGrip::ReleaseArms(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
    TConstArrayView<FTransform> Displayed,double Dt)
{
    const double Budget=FMath::DegreesToRadians(1080.*Dt);
    for (const FName Name : {FName(TEXT("lowerarm_l")),FName(TEXT("lowerarm_r"))})
    {
        const int32 Bone=Ref.FindBoneIndex(Name);
        if (!Pose.IsValidIndex(Bone) || !Displayed.IsValidIndex(Bone)) continue;
        const FQuat From=Displayed[Bone].GetRotation(), To=Pose[Bone].GetRotation();
        const double Angle=From.AngularDistance(To);
        if (Angle>Budget)
            TurnBranch(Pose,Ref,Bone,(FQuat::Slerp(From,To,Budget/Angle)*To.Inverse()).GetNormalized());
    }
}

// Pivot about the grip. A free hand must not be pulled along with the gun.
void PryorsSupportGrip::SweepHands(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
    const FTransform& Weapon,const FVector& Pivot,const FQuat& Turn,bool bRight)
{
    for (bool Right : {true,false})
    {
        const int32 Hand=Ref.FindBoneIndex(Right ? TEXT("hand_r") : TEXT("hand_l"));
        if (!Pose.IsValidIndex(Hand)) continue;
        const FVector Wrist=Pose[Hand].GetLocation();
        const FVector Local=Weapon.InverseTransformPositionNoScale(Wrist);
        const double Contact=Right==bRight ? 1. : FMath::SmoothStep(0.,9.,Local.X)*
            (1.-FMath::SmoothStep(10.,17.,FMath::Sqrt(Local.Y*Local.Y+Local.Z*Local.Z)));
        if (Contact<.001) continue;
        const FQuat Rotation=FQuat::Slerp(FQuat::Identity,Turn,Contact);
        const FQuat Desired=Rotation*Pose[Hand].GetRotation();
        const int32 Mid=Ref.GetParentIndex(Hand);
        if (!Wrist.Equals(Pivot,.001))
            Reach(Pose,Ref,Ref.GetParentIndex(Mid),Mid,Hand,Pivot+Rotation.RotateVector(Wrist-Pivot),0.);
        TurnBranch(Pose,Ref,Hand,(Desired*Pose[Hand].GetRotation().Inverse()).GetNormalized());
    }
}

// The butt passes inside the elbow as the muzzle comes down. Swing the elbow
// around the shoulder-wrist line, preserving the grip and both link lengths.
void PryorsSupportGrip::ClearStock(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
    const FTransform& Weapon,int32 Design,bool bRight,bool bRaven,double Weight,double Passage)
{
    const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    if (!Pose.IsValidIndex(Hand) || Weight<=0.) return;
    const int32 Mid=Ref.GetParentIndex(Hand), Top=Ref.GetParentIndex(Mid);
    const FVector Origin=Pose[Top].GetLocation(), Wrist=Pose[Hand].GetLocation();
    const FVector Elbow=Pose[Mid].GetLocation();
    const FVector Root=Weapon.InverseTransformPositionNoScale(Origin);
    const FVector Hinge=Weapon.InverseTransformPositionNoScale(Elbow);
    const FVector Grip=Weapon.InverseTransformPositionNoScale(Wrist);
    const double Sign=bRight ? 1. : -1.;
    // When the AWX is shouldered its butt is next to the upper-arm root.
    // The elbow alone has no leverage here. Reposition the collar and reach
    // back to the same palm, keeping the support hand and sights undisturbed.
    if (Design==3)
    {
        const double Seat=Weight*FMath::SmoothStep(24.,33.,-Root.X)*(1.-FMath::SmoothStep(36.,41.,-Root.X))*
            (1.-FMath::SmoothStep(6.,15.,FMath::Abs(Root.Z)))*
            (1.-FMath::SmoothStep(4.,12.,FMath::Abs(Root.Y)));
        if (Seat>.001)
        {
            const int32 Collar=Ref.GetParentIndex(Top);
            const FVector Pivot=Pose[Collar].GetLocation();
            const FVector Delta=Weapon.TransformVectorNoScale(bRaven ? FVector(-18.,0.,29.) : FVector(-13.,0.,-9.));
            const FQuat Steer(Delta.GetSafeNormal(),FMath::DegreesToRadians(Sign*Seat*Delta.Size()));
            const FVector CollarBone=Origin-Pivot;
            const int32 Chest=Ref.GetParentIndex(Collar);
            const FVector Rest=Pose[Chest].TransformVectorNoScale(
                Ref.GetRefBonePose()[Collar].TransformVectorNoScale(Ref.GetRefBonePose()[Top].GetLocation()));
            const FQuat Arc=FQuat::FindBetweenVectors(Rest,Steer.RotateVector(CollarBone));
            const double Limit=FMath::DegreesToRadians(29.);
            const FVector Allowed=FQuat::Slerp(FQuat::Identity,Arc,
                FMath::Min(1.,Limit/FMath::Max(.001,Arc.GetAngle()))).RotateVector(Rest);
            const FQuat Turn=FQuat::FindBetweenVectors(CollarBone,Allowed);
            const FVector Shoulder=Pivot+Turn.RotateVector(CollarBone);
            if (FVector::Distance(Shoulder,Wrist)<(Elbow-Origin).Size()+(Wrist-Elbow).Size()-.1)
            {
                const FQuat Palm=Pose[Hand].GetRotation();
                Pose[Collar].SetRotation((Turn*Pose[Collar].GetRotation()).GetNormalized());
                const FVector Shift=Shoulder-Origin;
                for (int32 I=Top;I<Pose.Num();++I)
                    if (I==Top || Ref.BoneIsChildOf(I,Top)) Pose[I].AddToTranslation(Shift);
                Reach(Pose,Ref,Top,Mid,Hand,Wrist,0.);
                TurnBranch(Pose,Ref,Hand,(Palm*Pose[Hand].GetRotation().Inverse()).GetNormalized());
                return;
            }
        }
    }
    const double Height=Design==2 ? -6. : Design==3 || Design==4 ? 1. : 8.;
    const double Reach=Design==3 ? 33. : Design==5 ? 18. : PryorsTrialFit::LongStock(Design) ? 35. : 26.;
    const double Overlap=FMath::SmoothStep(0.,15.,Root.Z-Height)*
        FMath::SmoothStep(5.,16.,-Hinge.X)*(1.-FMath::SmoothStep(Reach+12.,Reach+24.,-Hinge.X))*
        (1.-FMath::SmoothStep(17.,27.,Grip.Size()));
    if (Overlap<=0.) return;
    // Let the elbow return as the stock clears it in the upright carry.
    const double Passing=FMath::SmoothStep(9.5,14.,-Root.X);
    const double Space=Design==3 ? FMath::Lerp(10.,16.,Passing) :
        Design==4 ? 15.*Passing : Design==5 || Design==7 ? 8. : Design==2 ? 10.*FMath::SmoothStep(13.,24.,-Root.X) : FMath::Lerp(9.5,12.,Passing);
    const FVector Axis=(Wrist-Origin).GetSafeNormal();
    const FVector Across=Weapon.TransformVectorNoScale(FVector::YAxisVector)*Sign;
    const double Rate=((Axis^(Elbow-Origin))|Across)*Sign;
    const double MovingSpace=Design==3 ? 17. : Design==4 ? 15. : Design==0 || Design==6 || PryorsTrialFit::LongStock(Design) ? 14. : Space;
    // When the butt swings underneath the shoulder the upright carry gate
    // releases too early. Keep the elbow out until the stock has passed.
    const double Crossing=(Design==3 || Design==4) ?
        FMath::SmoothStep(10.,19.,Root.Z)*(1.-FMath::SmoothStep(10.,22.,-Root.X))*
        FMath::SmoothStep(0.,8.,Hinge.Z) : 0.;
    const double Room=FMath::Lerp(Space,MovingSpace,Passage);
    const double Missing=FMath::Lerp(Room,Design==3 ? 17. : 15.,Crossing)-Hinge.Y*Sign;
    if (Missing<=0. || Rate<=0.) return;
    const double Turn=FMath::Min(FMath::DegreesToRadians(32.),Missing/FMath::Max(8.,Rate))*
        FMath::SmoothStep(0.,8.,Rate)*Overlap*Weight*Sign;
    const FQuat Orbit(Axis,Turn);
    const FVector Arm=Elbow-Origin;
    const FQuat Swing=FQuat::FindBetweenVectors(Arm,Orbit.RotateVector(Arm));
    const FQuat Palm=Pose[Hand].GetRotation();
    TurnBranch(Pose,Ref,Top,Swing);
    TurnBranch(Pose,Ref,Mid,(Orbit*Swing.Inverse()).GetNormalized());
    TurnBranch(Pose,Ref,Hand,(Palm*Pose[Hand].GetRotation().Inverse()).GetNormalized());
}
