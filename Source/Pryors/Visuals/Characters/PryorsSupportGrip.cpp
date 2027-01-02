#include "PryorsSupportGrip.h"
#include "PryorsTrialFit.h"
#include "AnimationRuntime.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"

FQuat PryorsSupportGrip::ElbowFrame(const FReferenceSkeleton& Ref,int32 Hand,const FVector& Upper,
    const FVector& Lower,const FQuat& Animated,double Roll,double Weight)
{
    const FVector Axis=Lower.GetSafeNormal();
    const FVector Hinge=FVector::CrossProduct(Upper.GetSafeNormal(),Axis);
    const double Share=Weight*FMath::SmoothStep(.08,.30,Hinge.Size());
    if (Share<=0.) return Animated;
    static const FName RightHand(TEXT("hand_r")), RightThumb(TEXT("thumb_01_r")), LeftThumb(TEXT("thumb_01_l"));
    const int32 Thumb=Ref.FindBoneIndex(Ref.GetBoneName(Hand)==RightHand ? RightThumb : LeftThumb);
    if (Thumb==INDEX_NONE || Ref.GetParentIndex(Thumb)!=Hand) return Animated;
    const auto& Bind=Ref.GetRefBonePose();
    const FVector Along=Bind[Hand].GetTranslation().GetSafeNormal();
    const FVector Normal=FVector::CrossProduct(Along,Bind[Hand].TransformVectorNoScale(Bind[Thumb].GetTranslation()));
    if (Normal.IsNearlyZero()) return Animated;
    const FQuat Local=FRotationMatrix::MakeFromXZ(Along,Normal).ToQuat();
    const FQuat World=FRotationMatrix::MakeFromXZ(Axis,Hinge).ToQuat();
    const FQuat Goal=FQuat(Axis,FMath::DegreesToRadians(Roll))*World*Local.Inverse();
    return FQuat::Slerp(Animated,Goal,Share).GetNormalized();
}

// The support grip first written for the camera arms (removed with the first person view on 18 Dec 2026),
// kept for the body seen from outside: the palm under the handguard, the fingers round its far side and
// the thumb along the near side.
namespace
{
    // Where the support hand holds each model, in the model's own space (X along the barrel, Z up).
    // X is the palm's place along the handguard; Yaw turns the fingers from the barrel towards the far
    // side; Roll tilts the palm from straight below towards the near side. The handguard section at X is
    // a rounded box with centre (Y, Z) and half sizes A, B. Gap keeps the palm that far from it.
    // Fixed counts Yaw from the part itself and not from the forearm, for a part that travels in the hand.
    struct FSupportGrip { double X, Yaw, Roll, Y, Z, A, B, Swing, Power=4., Gap=.1; FVector Thumb=FVector::ZeroVector; bool bFixed=false; };
    bool Grip(int32 Design,FSupportGrip& Out)
    {
        // MK4-A (final M4: quad rail X 26..40, Y +-3.7, Z 9.8..17.3), AWX (stock X 29..40, Y +-3.1,
        // Z 3.3..9.9, behind the bipod), KA-47 and VX-9 (handguard Y +-3, Z 8.8..14.5, ahead of the hand stop)
        // GR-12 (handguard X 25..47, Y +-3.4, Z 6.5..16.5, held from the side: the drum is
        // 20 cm wide and the forearm only clears it on the outside)
        // R-880 (fore-end X 32.4..50.4, Y +-3.53, Z -3.4..3)
        // and MX7 (handguard X 12..21, Y +-3.14, Z 3.75..10) hold the handguard;
        // an empty entry (A=0) leaves the support hand free.
        static const FSupportGrip Grips[]={{33.3,2.,10.,.05,11.492,2.664,3.196,30.},{},{36.,52.,28.,-.16,-.31859,2.57025,2.384,0.,2.,0.},
            {33.,6.,10.,.55,5.42,2.232,2.805,30.},
            {31.,3.,10.,0.,4.96,2.17,2.6,30.},{17.,-10.,10.,0.,5.8225,2.3236,2.915,30.},{36.,20.,60.,0.,9.7325,2.448,4.25,0.},
            {35,3,10,-0.0196,9.9025,2.1384,2.4395,30},
            {},{}, // Desert Hawk and R-38 use the two-hand pistol hold.
            // T-45 in the upright grip frame (X up). The hand wraps around the walnut.
            {0,90,90,0,0,1.3776,2.24,0,3.,.1,FVector(3.5,1.,3.3),true},
            // The LB-6's fore-end (Y +-3.3, from Z 3.9 up) and the G-200's box (Y +-5.6, from Z -9.9 up, X 15..33) rest on
            // the palm. Only the height the fingers reach counts.
            {24,5,10,0,6.327,2.736,2.9925,30},
            {24.,5.,10.,0.,-5.015,4.256,3.4,30.,6.},
            // Not weapons: the GR-12's drum (a cylinder, hence Power 2) and its charging handle, for the reload.
            {19.,0.,80.,0.,-2.75,10.1,9.9,20.,2.},{32.,0.,90.,-4.,14.,2.2,1.2,40.},
            // The R-880's shell lies along the fingers with the thumb behind the brass, ready to push.
            {-8.,2.,20.,0.,0.,1.1,1.1,20.,2.,2.5,FVector(-3.6,-.8,.7)},
            // The AWX's magazine, 3.8 cm wide and 6.6 tall: low enough for the fingertips to stay under the stock.
            {-3.,32.,0.,0.,0.,1.9,3.3,0.,4.,2.3,FVector(4.,-3.,-2.),true},
            // Its bolt's knob, from the outside.
            {0.,10.,90.,0.,0.,1.,1.,0.,2.,1.,FVector(.5,-1.5,1.5)},
            // Between shots the fist closes round the lever's stem, X along it (PryorsBolt::Stem): right shoulder and left.
            {-1.2,22.,197.,0.,0.,.8,.8,0.,2.,1.51,FVector(-.85,-3.82,.22)},
            {-1.51,-60.8,63.3,0.,0.,.8,.8,0.,2.,2.,FVector(.28,.44,1.78),true},
            // Vertical locker pull, half section 14 x 5.5 mm. X points up.
            {0.,90.,90.,0.,0.,1.4,.55,0.,4.,.05,FVector(3.,-1.6,-.6),true},
            // The GR-12's straight magazine, X up along it: the palm on its near front corner, the fingers round the front
            // and the thumb up the near side, below the front of the well.
            {0.,42.,59.,0.,0.,2.8,3.7,46.,3.,.05,FVector(7.,-4.4,1.2),true}};
        static_assert(UE_ARRAY_COUNT(Grips)==PryorsSupportGrip::Box+1);
        if (Design<0 || Design>=UE_ARRAY_COUNT(Grips) || Grips[Design].A<=0) return false;
        Out=Grips[Design];
#if !UE_BUILD_SHIPPING
        // -SupportGrip="X Yaw Roll Y Z A B Swing Power Gap ThumbX ThumbY ThumbZ" overrides the table while tuning.
        FString Text;
        if (FParse::Value(FCommandLine::Get(),Design==PryorsSupportGrip::Drum ? TEXT("DrumGrip=") :
            Design==PryorsSupportGrip::DrumHandle ? TEXT("HandleGrip=") :
            Design==PryorsSupportGrip::Shell ? TEXT("ShellGrip=") : Design==PryorsSupportGrip::Mag ? TEXT("MagGrip=") : Design==PryorsSupportGrip::Handle ? TEXT("KnobGrip=") :
            Design==PryorsSupportGrip::KnobRight ? TEXT("ShotGrip=") : Design==PryorsSupportGrip::KnobLeft ? TEXT("ShotGripLeft=") : TEXT("SupportGrip="),Text,false))
        {
            TArray<FString> Parts;
            Text.TrimQuotes().ParseIntoArrayWS(Parts);
            double* Fields[]={&Out.X,&Out.Yaw,&Out.Roll,&Out.Y,&Out.Z,&Out.A,&Out.B,&Out.Swing,&Out.Power,&Out.Gap,&Out.Thumb.X,&Out.Thumb.Y,&Out.Thumb.Z};
            for (int32 I=0;I<Parts.Num() && I<UE_ARRAY_COUNT(Fields);++I) *Fields[I]=FCString::Atod(*Parts[I]);
        }
#endif
        return true;
    }

    // Skin radius of each finger and of the palm, measured from the bones (cm).
    constexpr double FingerSkin=.95, ThumbSkin=1.05, PalmSkin=1.7;

    // Distance outside the handguard's rounded box (negative inside), in model space.
    double Outside(const FSupportGrip& G,const FVector& P,double Skin)
    {
        const double A=G.A+Skin, B=G.B+Skin;
        const double U=FMath::Abs(P.Y-G.Y)/A, V=FMath::Abs(P.Z-G.Z)/B;
        const double R=FMath::Pow(FMath::Pow(U,G.Power)+FMath::Pow(V,G.Power),1./G.Power);
        return (R-1.)*FMath::Min(A,B);
    }

    void TurnBranch(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Root,const FQuat& Rotation)
    {
        const FVector Origin=Pose[Root].GetLocation();
        for (int32 Bone=Root;Bone<Pose.Num();++Bone)
        {
            if (Bone!=Root && !Ref.BoneIsChildOf(Bone,Root)) continue;
            auto& T=Pose[Bone];
            T.SetLocation(Origin+Rotation.RotateVector(T.GetLocation()-Origin));
            T.SetRotation((Rotation*T.GetRotation()).GetNormalized());
        }
    }

    // The elbow for a wrist at Target, kept on the side the clip bent it.
    FVector Knee(TConstArrayView<FTransform> Pose,int32 Top,int32 Mid,int32 End,const FVector& Target,double Swing,FVector& Reached)
    {
        const FVector Origin=Pose[Top].GetLocation();
        const FVector Elbow=Pose[Mid].GetLocation(), Wrist=Pose[End].GetLocation();
        const double A=(Elbow-Origin).Size(), B=(Wrist-Elbow).Size();
        const FVector Goal=Target-Origin;
        const double Length=FMath::Clamp(Goal.Size(),FMath::Abs(A-B)+.1,A+B-.05);
        const FVector Axis=Goal.GetSafeNormal();
        FVector Pole=FVector::VectorPlaneProject(Elbow-Origin,Axis).GetSafeNormal();
        if (Pole.IsNearlyZero()) Pole=FVector::VectorPlaneProject(-FVector::UpVector,Axis).GetSafeNormal();
        Pole=FQuat(Axis,FMath::DegreesToRadians(Swing)).RotateVector(Pole);
        const double Along=(A*A-B*B+Length*Length)/(2.*Length);
        Reached=Origin+Axis*Length;
        return Origin+Axis*Along+Pole*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
    }
    // Two bones from the shoulder to Target.
    void Reach(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Top,int32 Mid,int32 End,const FVector& Target,double Swing,
        double Roll=0.,double Share=0.)
    {
        FVector Reached;
        const FVector Origin=Pose[Top].GetLocation(), Elbow=Pose[Mid].GetLocation();
        const FVector Bend=Knee(Pose,Top,Mid,End,Target,Swing,Reached);
        TurnBranch(Pose,Ref,Top,FQuat::FindBetweenNormals((Elbow-Origin).GetSafeNormal(),(Bend-Origin).GetSafeNormal()));
        const FVector NowWrist=Pose[End].GetLocation();
        FQuat Turn=FQuat::FindBetweenNormals((NowWrist-Bend).GetSafeNormal(),(Reached-Bend).GetSafeNormal());
        if (Share>0.)
        {
            const FQuat Current=Pose[Mid].GetRotation();
            Turn=PryorsSupportGrip::ElbowFrame(Ref,End,Bend-Origin,Reached-Bend,Turn*Current,Roll,Share)*Current.Inverse();
        }
        TurnBranch(Pose,Ref,Mid,Turn.GetNormalized());
    }

    // Share the wrist's turn about the forearm with the twist bones, so the wrist keeps its width.
    void ShareTwist(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Mid,int32 Hand,double Weight=1.)
    {
        const FVector Axis=(Pose[Hand].GetLocation()-Pose[Mid].GetLocation()).GetSafeNormal();
        const auto& Bind=Ref.GetRefBonePose();
        const FQuat Rest=Pose[Mid].GetRotation()*FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Mid).GetRotation().Inverse()*
            FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Hand).GetRotation();
        FQuat Swing,Twist;
        (Pose[Hand].GetRotation()*Rest.Inverse()).GetNormalized().ToSwingTwist(Axis,Swing,Twist);
        static const FName Twists[]={TEXT("lowerarm_twist_01_l"),TEXT("lowerarm_twist_02_l"),TEXT("lowerarm_twist_01_r"),TEXT("lowerarm_twist_02_r")};
        for (const FName& Name:Twists)
        {
            const int32 I=Ref.FindBoneIndex(Name);
            if (!Pose.IsValidIndex(I) || Ref.GetParentIndex(I)!=Mid) continue;
            const double Share=FMath::Clamp((Pose[I].GetLocation()-Pose[Mid].GetLocation()).Size()/
                FMath::Max(1.,(Pose[Hand].GetLocation()-Pose[Mid].GetLocation()).Size()),0.,1.);
            const FQuat Plain=Pose[Mid].GetRotation()*Bind[I].GetRotation();
            const FQuat Shared=(FQuat::Slerp(FQuat::Identity,Twist,Share)*Plain).GetNormalized();
            Pose[I].SetRotation(Weight<1. ? FQuat::Slerp(Pose[I].GetRotation(),Shared,Weight).GetNormalized() : Shared);
        }
    }

    struct FChain { int32 Bones[3]; };

    void Close(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Top,int32 Mid,int32 Hand,
        const FChain (&Fingers)[5],const FTransform& Weapon,const FSupportGrip& G,double W,bool bRight,double Away,double Lift,double Shrug,double* Miss,
        int32 Design,bool bRaven)
    {
        // The right hand mirrors the left one across the model's XZ plane; the model itself is not reflected.
        const double Side=bRight ? -1. : 1.;
        // The hand's own axes, read from its bones: towards the knuckles and out of the palm.
        const FVector Wrist=Pose[Hand].GetLocation();
        const FVector Knuckles=Pose[Fingers[2].Bones[0]].GetLocation();
        const FVector Along=(Knuckles-Wrist).GetSafeNormal();
        const FVector Across=(Pose[Fingers[1].Bones[0]].GetLocation()-Pose[Fingers[4].Bones[0]].GetLocation()).GetSafeNormal();
        const FVector Palm=FVector::CrossProduct(Along,Across).GetSafeNormal()*-Side;
        const FQuat HandRot=Pose[Hand].GetRotation();
        const FQuat LocalBasis=FRotationMatrix::MakeFromXZ(HandRot.UnrotateVector(Along),HandRot.UnrotateVector(Palm)).ToQuat();
        // The wanted frame: fingers across the guard towards the far side, palm up against its underside.
        const double Roll=FMath::DegreesToRadians(G.Roll), Yaw=FMath::DegreesToRadians(G.Yaw*Side);
        const FVector Into(0.,Side*FMath::Sin(Roll),FMath::Cos(Roll));
        // The palm's centre touches the guard where a line from the guard's centre against the palm leaves it.
        const FVector PalmLocal=HandRot.UnrotateVector(Wrist+(Knuckles-Wrist)*.55+Palm*PalmSkin-Wrist);
        const FVector Centre(G.X,G.Y,G.Z);
        double In=0., Out=G.A+G.B+2.;
        for (int32 Step=0;Step<24;++Step)
        {
            const double M=.5*(In+Out);
            (Outside(G,Centre-Into*M,0.)<0. ? In : Out)=M;
        }
        const FVector Contact=Centre-Into*(Out+G.Gap);
        // The fingers point where the forearm leads, turned by Yaw towards the far side: the wrist bends up or
        // down but hardly sideways. The forearm depends on where the hand goes, so settle both together.
        FVector Fore=FVector::VectorPlaneProject(FVector(1.,0.,0.),Into).GetSafeNormal();
        if (G.bFixed) Fore=FQuat(Into,Yaw).RotateVector(Fore);
        FQuat NewHand=HandRot;
        FVector Target=Wrist;
        for (int32 Pass=0;Pass<5;++Pass)
        {
            const FQuat Wanted=FRotationMatrix::MakeFromXZ(Weapon.TransformVectorNoScale(Fore),Weapon.TransformVectorNoScale(Into)).ToQuat();
            NewHand=(Wanted*LocalBasis.Inverse()).GetNormalized();
            Target=Weapon.TransformPosition(Contact)-NewHand.RotateVector(PalmLocal);
            FVector Reached;
            const FVector Bend=Knee(Pose,Top,Mid,Hand,Target,G.Swing*Side,Reached);
            const FVector Arm=Weapon.InverseTransformVectorNoScale(Reached-Bend).GetSafeNormal();
            const FVector Lead=FVector::VectorPlaneProject(Arm,Into).GetSafeNormal();
            if (!Lead.IsNearlyZero() && !G.bFixed) Fore=FQuat(Into,Yaw).RotateVector(Lead);
        }
        const FVector Way=FMath::Lerp(Wrist,Target,W)+Weapon.TransformVectorNoScale(FVector(0.,-Side,0.))*(4.*Away*W*(1.-W));
        // Out of reach: the collarbone brings the shoulder forward, up to Shrug degrees.
        const int32 Collar=Ref.GetParentIndex(Top);
        if (Shrug>0. && Pose.IsValidIndex(Collar))
        {
            const FVector Root=Pose[Collar].GetLocation(), Lever=Pose[Top].GetLocation()-Root;
            const double Arm=.985*((Pose[Mid].GetLocation()-Pose[Top].GetLocation()).Size()+(Pose[Hand].GetLocation()-Pose[Mid].GetLocation()).Size());
            const FVector Turn=FVector::CrossProduct(Lever,Way-Root).GetSafeNormal();
            double Angle=0.;
            while (Angle<Shrug && (Root+FQuat(Turn,FMath::DegreesToRadians(Angle)).RotateVector(Lever)-Way).Size()>Arm) Angle+=.25;
            if (Angle>0.) TurnBranch(Pose,Ref,Collar,FQuat(Turn,FMath::DegreesToRadians(Angle)));
            if (Miss)
            {
                const FVector Barrel=Weapon.TransformVectorNoScale(FVector(W,0.,0.)), Gap=Way-Pose[Top].GetLocation();
                for (*Miss=0.;*Miss<8. && (Gap-Barrel**Miss).Size()>Arm;) *Miss+=.05;
            }
        }
        // Only the fore-end uses this frame. Drum, bolt and reload targets retain their own IK.
        const double HingeRoll=Design==2 ? (bRaven ? 12. : -72.) : Design==5 ? -6. : -12.;
        Reach(Pose,Ref,Top,Mid,Hand,Way,G.Swing*Side*W,HingeRoll*Side,
            PryorsSupportGrip::HasHandguard(Design) && PryorsTrialFit::HandProfile(Design)!=6 ? FMath::SmoothStep(.5,1.,W) : 0.);
#if !UE_BUILD_SHIPPING
        if (Miss && G.bFixed && W>.999 && FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
            UE_LOG(LogTemp,Display,TEXT("LOCKER_PALM error=%.3f"),FVector::Distance(Pose[Hand].GetLocation(),Target));
#endif
        // The whole arm turns about the line from shoulder to wrist: the wrist stays and the forearm twists less.
        if (Lift!=0.) TurnBranch(Pose,Ref,Top,FQuat((Pose[Hand].GetLocation()-Pose[Top].GetLocation()).GetSafeNormal(),FMath::DegreesToRadians(Lift*Side*W)));
        TurnBranch(Pose,Ref,Hand,FQuat::Slerp(FQuat::Identity,NewHand*Pose[Hand].GetRotation().Inverse(),W).GetNormalized());
        ShareTwist(Pose,Ref,Mid,Hand);
        // Fingers: laid straight along the hand, then each joint bends towards the palm until its segment
        // rests on the guard. The thumb runs forward along the near side.
        const FTransform ToModel=Weapon.Inverse();
        const FVector PalmNow=NewHand.RotateVector(HandRot.UnrotateVector(Palm));
        const FVector AlongNow=NewHand.RotateVector(HandRot.UnrotateVector(Along));
        const FVector Bend=FVector::CrossProduct(AlongNow,PalmNow).GetSafeNormal();
        const auto Tip=[&](const auto& C){ return Pose[C[2]].GetLocation()+(Pose[C[2]].GetLocation()-Pose[C[1]].GetLocation())*.8; };
        for (int32 F=1;F<5;++F)
        {
            const auto& C=Fingers[F].Bones;
            for (int32 J=0;J<3;++J)
            {
                const FVector Joint=Pose[C[J]].GetLocation();
                const FVector Next=J<2 ? Pose[C[J+1]].GetLocation() : Tip(C);
                TurnBranch(Pose,Ref,C[J],FQuat::Slerp(FQuat::Identity,FQuat::FindBetweenNormals((Next-Joint).GetSafeNormal(),AlongNow),W));
            }
            for (int32 J=0;J<3;++J)
            {
                const FVector Joint=Pose[C[J]].GetLocation();
                // On a small part the knuckle stops when any of the straight finger touches it: the joints above only close.
                const bool bWhole=J==0 && !G.Thumb.IsZero();
                const FVector Next=J<2 && !bWhole ? Pose[C[J+1]].GetLocation() : Tip(C);
                const FVector Dir=(Next-Joint).GetSafeNormal();
                const double Length=(Next-Joint).Size();
                const auto Gap=[&](double Angle)
                {
                    const FVector D=FQuat(Bend,FMath::DegreesToRadians(Angle)).RotateVector(Dir);
                    double Near=FMath::Min(Outside(G,ToModel.TransformPosition(Joint+D*Length),FingerSkin),
                        Outside(G,ToModel.TransformPosition(Joint+D*Length*.5),FingerSkin));
                    if (bWhole) for (double Part:{.35,.65,.8}) Near=FMath::Min(Near,Outside(G,ToModel.TransformPosition(Joint+D*Length*Part),FingerSkin));
                    return Near;
                };
                // Joint limits: knuckle 90, middle 110, last 80 degrees.
                const double Limit=J==0 ? 90. : J==1 ? 110. : 80.;
                double Lo=-10., Hi=Limit, Angle;
                double Step=Lo;
                while (Step+2.<=Hi && Gap(Step+2.)>.05) Step+=2.;
                if (Gap(Lo)<0.) Angle=Lo;
                else if (Step+2.>Hi)
                {
                    // No contact within the joint's range: close to where the segment comes nearest the guard.
                    Angle=Lo;
                    for (double Try=Lo;Try<=Hi;Try+=2.) if (Gap(Try)<Gap(Angle)) Angle=Try;
                }
                else
                {
                    // The first contact while closing.
                    Lo=Step; Hi=Step+2.;
                    for (int32 I=0;I<12;++I)
                    {
                        const double M=.5*(Lo+Hi);
                        (Gap(M)>.05 ? Lo : Hi)=M;
                    }
                    Angle=Lo;
                }
                TurnBranch(Pose,Ref,C[J],FQuat(Bend,FMath::DegreesToRadians(Angle*W)));
            }
        }
        {
            const auto& C=Fingers[0].Bones;
            const FVector Base=ToModel.TransformPosition(Pose[C[0]].GetLocation());
            // Forward along the side at the guard's mid height, a little outside its surface, well past the thumb's
            // length so every joint lines up behind the base.
            const FVector Ahead(Base.X+12.,G.Y-Side*(G.A+ThumbSkin+.15),G.Z-.1*G.B);
            // Or the pad on a given point of a small part.
            const FVector Goal=Weapon.TransformPosition(G.Thumb.IsZero() ? Ahead : FVector(G.Thumb.X,Side*G.Thumb.Y,G.Thumb.Z));
            for (int32 J=0;J<3;++J)
            {
                const FVector Joint=Pose[C[J]].GetLocation();
                const FQuat Aim=FQuat::FindBetweenNormals((Tip(C)-Joint).GetSafeNormal(),(Goal-Joint).GetSafeNormal());
                // The base aims the thumb and the two joints above it straighten behind it.
                TurnBranch(Pose,Ref,C[J],FQuat::Slerp(FQuat::Identity,Aim,W));
            }
        }
    }
}

void PryorsSupportGrip::LongGun(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
    int32 Design,double Weight,bool bRight,bool bRaven)
{
    // Degrees in the model frame, measured against the visible fingers after
    // the stock and drum poses. Mirror the turn, never the weapon mesh.
    const double Side=bRight ? -1. : 1.;
    const FVector Up=Weapon.TransformVectorNoScale(FVector(0,0,Side));
    const FVector Across=Weapon.TransformVectorNoScale(FVector(0,1,0));
    const auto Fit=[&](const TCHAR* Name,double Yaw,double Pitch=0.,bool bSupport=false)
    {
        if (Yaw==0. && Pitch==0.) return;
        const int32 Bone=Ref.FindBoneIndex(*(FString(Name)+(bRight!=bSupport ? TEXT("_l") : TEXT("_r"))));
        if (!Pose.IsValidIndex(Bone)) return;
        const FQuat Delta=FQuat(Up,FMath::DegreesToRadians(Yaw*Weight))*FQuat(Across,FMath::DegreesToRadians(Pitch*Weight));
        TurnBranch(Pose,Ref,Bone,Delta);
    };
    switch (PryorsTrialFit::HandProfile(Design))
    {
    case 0: // MK4-A
        if (!bRaven) Fit(TEXT("index_01"),0.,6.);
        Fit(TEXT("thumb_01"),-8.);
        Fit(TEXT("middle_01"),bRaven ? 16. : 28.);
        Fit(TEXT("ring_01"),bRaven ? 12. : 20.);
        break;
    case 2: // R-880
        Fit(TEXT("middle_01"),bRaven ? 0. : 12.);
        break;
    case 3: // AWX
        // The stock flares behind the grip and the bipod projects below the
        // fore-end. Keep both wrists clear without displacing the barrel.
        for (const bool Support:{false,true})
        {
            const auto Find=[&](const TCHAR* Name)
            {
                return Ref.FindBoneIndex(*(FString(Name)+(bRight!=Support ? TEXT("_l") : TEXT("_r"))));
            };
            const int32 Top=Find(TEXT("upperarm")), Mid=Find(TEXT("lowerarm")), Hand=Find(TEXT("hand"));
            if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(Hand)) continue;
            const FVector Offset=Support ? FVector(0.,-.5*Side,bRaven ? -.5 : -1.1) : FVector(0.,Side*(bRaven ? 1. : 1.6),0.);
            const FQuat Rotation=Pose[Hand].GetRotation();
            Reach(Pose,Ref,Top,Mid,Hand,Pose[Hand].GetLocation()+Weapon.TransformVectorNoScale(Offset)*Weight,0.);
            TurnBranch(Pose,Ref,Hand,(Rotation*Pose[Hand].GetRotation().Inverse()).GetNormalized());
            ShareTwist(Pose,Ref,Mid,Hand);
        }
        Fit(TEXT("thumb_01"),28.,bRaven ? 0. : -8.);
        Fit(TEXT("middle_01"),bRaven ? 16. : 28.);
        Fit(TEXT("ring_metacarpal"),bRaven ? 0. : 6.);
        Fit(TEXT("ring_01"),16.,bRaven ? 0. : 8.);
        if (!bRaven)
        {
            Fit(TEXT("pinky_metacarpal"),12.);
            Fit(TEXT("pinky_01"),-4.,8.);
            Fit(TEXT("thumb_01"),-24.,8.,true);
        }
        break;
    case 4: // KA-47
        Fit(TEXT("thumb_01"),-8.);
        Fit(TEXT("middle_01"),bRaven ? 8. : 20.);
        Fit(TEXT("ring_01"),bRaven ? 0. : 12.);
        break;
    case 5: // MX7
        if (bRaven) Fit(TEXT("middle_01"),20.);
        if (!bRaven)
        {
            Fit(TEXT("thumb_01"),-4.);
            Fit(TEXT("middle_metacarpal"),12.);
            Fit(TEXT("middle_01"),28.);
            Fit(TEXT("ring_metacarpal"),6.);
            Fit(TEXT("pinky_metacarpal"),6.);
        }
        Fit(TEXT("ring_01"),28.);
        Fit(TEXT("pinky_01"),28.);
        break;
    case 6: // GR-12
        Fit(TEXT("thumb_01"),bRaven ? 0. : -8.);
        Fit(TEXT("index_01"),bRaven ? 8. : 16.);
        break;
    case 7: // VX-9
        if (!bRaven) Fit(TEXT("index_01"),0.,6.);
        Fit(TEXT("thumb_01"),-8.);
        if (!bRaven)
        {
            Fit(TEXT("middle_01"),20.);
            Fit(TEXT("ring_01"),8.);
        }
        break;
    }
}

void PryorsSupportGrip::Pistol(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
    int32 Design,double Weight,bool bRight,bool bRaven)
{
    const int32 Top=Ref.FindBoneIndex(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l"));
    const int32 Mid=Ref.FindBoneIndex(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
    const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(Hand)) return;

    // Fitted on the drawn skin in weapon space, in cm and axis-angle degrees.
    // Roll the thumb in while leaving room for the little finger below the grip.
    const double Side=bRight ? -1. : 1.;
    struct FFit { FVector Wrist, Twist; };
    const FFit Compact=bRaven ? FFit{{-.37,4.31,.73},{-5.,-.17,-6.63}} : FFit{{.61,3.58,1.54},{-12.,-.7,-3.2}};
    const FFit Heavy=bRaven ? FFit{{.94,4.45,.67},{-6.84,-1.13,-5.49}} : FFit{{-.34,5.37,2.26},{-10.37,7.06,-14.}};
    const FFit& Fit=Design==1 ? Compact : Heavy;
    // Leave room between the supporting index and the firing middle finger.
    const FVector Offset=Fit.Wrist*FVector(1.,Side,1.);
    const FVector Turn=Fit.Twist*FVector(Side,1.,Side);
    const FVector Wrist=Pose[Hand].GetLocation();
    const FQuat Rotation=FQuat(Weapon.TransformVectorNoScale(Turn.GetSafeNormal()),FMath::DegreesToRadians(Turn.Size()*Weight))
        *Pose[Hand].GetRotation();
    Reach(Pose,Ref,Top,Mid,Hand,Wrist+Weapon.TransformVectorNoScale(Offset)*Weight,0.);
    TurnBranch(Pose,Ref,Hand,(Rotation*Pose[Hand].GetRotation().Inverse()).GetNormalized());
    ShareTwist(Pose,Ref,Mid,Hand);

    // Additional MCP, PIP and DIP flexion over the raised clip. The support
    // index wraps below the guard, leaving the firing index independent.
    static constexpr double Curl[2][2][4][3]={
        {{{14,34,12},{19,16,9},{12,14,8},{12,19,10}},
         {{26,34,13},{28,15,7},{21,24,6},{18,22,12}}},
        {{{19,46,18},{22,17,8},{15,17,8},{12,19,11}},
         {{28,52,21},{31,25,15},{22,26,13},{27,25,16}}}
    };
    static const TCHAR* Digits[]={TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};
    const FVector Axis=Weapon.TransformVectorNoScale(FVector(0,0,Side));
    // Clear the wider base of the magazine on the firing side. Keep the
    // trigger finger and wrist fixed so neither the socket nor aim moves.
    const auto Open=[&](const TCHAR* Name,double Degrees)
    {
        const int32 Bone=Ref.FindBoneIndex(*(FString(Name)+(bRight ? TEXT("_l") : TEXT("_r"))));
        if (Pose.IsValidIndex(Bone)) TurnBranch(Pose,Ref,Bone,FQuat(Axis,FMath::DegreesToRadians(Degrees*Weight)));
    };
    if (Design==1)
    {
        Open(TEXT("pinky_metacarpal"),22.);
        Open(TEXT("pinky_01"),9.);
        Open(TEXT("thumb_01"),-5.);
    }
    if (!bRaven) Open(TEXT("ring_metacarpal"),Design==1 ? 6. : 9.);
    for (int32 Digit=0;Digit<4;++Digit)
        for (int32 Joint=0;Joint<3;++Joint)
        {
            const int32 Bone=Ref.FindBoneIndex(*FString::Printf(TEXT("%s_0%d_%s"),Digits[Digit],Joint+1,bRight ? TEXT("r") : TEXT("l")));
            const double Degrees=Curl[Design==1 ? 0 : 1][bRaven ? 1 : 0][Digit][Joint];
            if (Pose.IsValidIndex(Bone)) TurnBranch(Pose,Ref,Bone,FQuat(Axis,FMath::DegreesToRadians(Degrees*Weight)));
        }
}

bool PryorsSupportGrip::Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,int32 Design,double Weight,bool bRight,double Back,double Away,double Lift,double* Miss,bool bRaven,double Carried,double Leap)
{
    FSupportGrip G;
    if (Weight<=0. || !Grip(Design,G)) return false;
    if (Design==2 && bRaven) { G.X=35.96; G.Y=0.; G.Z=-.18859; }
    if (Design==3 && bRaven) { G.Y=.46; G.Z=5.65; }
    if (bRight && (Design==0 || Design==2 || Design==3)) G.Y=-G.Y;
    if (Design==5 && bRaven) G.B=2.635;
    // Raven's thinner palm needs less clearance below the KA-47 handguard.
    if (Design==4 && bRaven) G.B=1.9;
    // The thin handguard leaves Hush's fingertips no room: the box opens on their side only.
    if (Design==4 && !bRaven) { G.Y+=bRight ? -.3 : .3; G.A+=.3; }
    if (Design==7 && bRight) G.Y=-G.Y;
    // Carried low across the body, the hand sits further out and turns with the forearm, on the elbow's own side
    // (approved 2026-12-28 on the KA-47). The GR-12 is held from the side and the T-45 by its upright grip already.
    if (Carried>0. && HasHandguard(Design) && Design!=6 && Design!=PryorsTrialFit::T45)
    {
        // The MX7's handguard is short: the palm has no room further out.
        G.X+=Carried*(Design==5 ? 1. : Design==4 && !bRaven ? 5. : 3.);
        G.Yaw=FMath::Lerp(G.Yaw,bRaven ? -20. : 25.,Carried);
        G.Roll=FMath::Lerp(G.Roll,bRaven ? 35. : 45.,Carried);
        G.Swing=FMath::Lerp(G.Swing,bRaven ? 20. : 45.,Carried);
    }
    // During a jump the still hold already places the support elbow outside the ribs; match its exact blend curve so takeoff and landing stay continuous.
    if (Leap>0.) G.Swing*=1.-FMath::Clamp(Leap,0.,1.);
    // Rotate the solver frame, never the displayed weapon. The T-45 grip
    // stays at the same station when crouching or changing shoulders.
    const bool bVertical=Design==PryorsTrialFit::T45;
    if (!bVertical) G.X-=Back;
    const auto Find=[&](const TCHAR* Name){ return Ref.FindBoneIndex(*(FString(Name)+(bRight ? TEXT("_r") : TEXT("_l")))); };
    const int32 Top=Find(TEXT("upperarm")), Mid=Find(TEXT("lowerarm")), Hand=Find(TEXT("hand"));
    static const TCHAR* Names[5][3]={
        {TEXT("thumb_01"),TEXT("thumb_02"),TEXT("thumb_03")},
        {TEXT("index_01"),TEXT("index_02"),TEXT("index_03")},
        {TEXT("middle_01"),TEXT("middle_02"),TEXT("middle_03")},
        {TEXT("ring_01"),TEXT("ring_02"),TEXT("ring_03")},
        {TEXT("pinky_01"),TEXT("pinky_02"),TEXT("pinky_03")}};
    FChain Fingers[5];
    bool bFound=Pose.IsValidIndex(Top) && Pose.IsValidIndex(Mid) && Pose.IsValidIndex(Hand);
    for (int32 F=0;F<5;++F)
        for (int32 J=0;J<3;++J)
        {
            Fingers[F].Bones[J]=Find(Names[F][J]);
            bFound&=Pose.IsValidIndex(Fingers[F].Bones[J]);
        }
    if (!bFound) return false;
    const FTransform GripSpace=bVertical ? FTransform(FRotator(90.,0.,0.),FVector(35.06,0.,0.))*Weapon : Weapon;
    Close(Pose,Ref,Top,Mid,Hand,Fingers,GripSpace,G,FMath::SmoothStep(0.,1.,FMath::Clamp(Weight,0.,1.)),bRight,Away,Lift,Design==LockerBar ? 20. : Design==2 ? 9. : 0.,Miss,Design,bRaven);
    return true;
}

void PryorsSupportGrip::Stock(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,const FTransform& Fist,
    double Weight,bool bRight)
{
    const double W=FMath::Clamp(Weight,0.,1.);
    const auto Find=[&](const TCHAR* Name){ return Ref.FindBoneIndex(*(FString(Name)+(bRight ? TEXT("_r") : TEXT("_l")))); };
    const int32 Top=Find(TEXT("upperarm")), Mid=Find(TEXT("lowerarm")), Hand=Find(TEXT("hand"));
    if (W<=0. || !Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(Hand)) return;
    static const TCHAR* Names[]={TEXT("thumb"),TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};
    int32 Fingers[5][3];
    for (int32 F=0;F<5;++F)
        for (int32 J=0;J<3;++J)
        {
            Fingers[F][J]=Find(*FString::Printf(TEXT("%s_0%d"),Names[F],J+1));
            if (!Pose.IsValidIndex(Fingers[F][J])) return;
        }
    const FTransform Now=Pose[Hand], Goal=Now.GetRelativeTransform(Fist)*Weapon;
    Reach(Pose,Ref,Top,Mid,Hand,FMath::Lerp(Now.GetLocation(),Goal.GetLocation(),W),0.);
    const FQuat Wanted=FQuat::Slerp(Now.GetRotation(),Goal.GetRotation(),W).GetNormalized();
    TurnBranch(Pose,Ref,Hand,(Wanted*Pose[Hand].GetRotation().Inverse()).GetNormalized());
    ShareTwist(Pose,Ref,Mid,Hand);
    // The fingers, fitted to the mesh: straight along the hand, then bent towards the palm at each joint (degrees).
    const FVector Along=(Pose[Fingers[2][0]].GetLocation()-Pose[Hand].GetLocation()).GetSafeNormal();
    const FVector Across=(Pose[Fingers[1][0]].GetLocation()-Pose[Fingers[4][0]].GetLocation()).GetSafeNormal();
    const FVector Palm=FVector::CrossProduct(Along,Across).GetSafeNormal()*(bRight ? 1. : -1.);
    const FVector Bend=FVector::CrossProduct(Along,Palm).GetSafeNormal();
    static constexpr double Curl[4][3]={{22.,24.,12.},{84.,8.,10.},{90.,95.,60.},{90.,100.,65.}};
    const auto Tip=[&](const int32* C,int32 J){ return J<2 ? Pose[C[J+1]].GetLocation() : Pose[C[2]].GetLocation()+(Pose[C[2]].GetLocation()-Pose[C[1]].GetLocation())*.8; };
    const auto Aim=[&](int32 Bone,const FVector& From,const FVector& To)
    {
        TurnBranch(Pose,Ref,Bone,FQuat::Slerp(FQuat::Identity,FQuat::FindBetweenNormals(From.GetSafeNormal(),To),W));
    };
    for (int32 F=1;F<5;++F)
    {
        for (int32 J=0;J<3;++J) Aim(Fingers[F][J],Tip(Fingers[F],J)-Pose[Fingers[F][J]].GetLocation(),Along);
        for (int32 J=0;J<3;++J) TurnBranch(Pose,Ref,Fingers[F][J],FQuat(Bend,FMath::DegreesToRadians(Curl[F-1][J]*W)));
    }
    // The thumb runs forward over the near side of the stock. Bend changes sides with the hand.
    const FVector Ahead=(Along*.959+Palm*.236+Bend*(bRight ? -.156 : .156)).GetSafeNormal();
    for (int32 J=0;J<3;++J) Aim(Fingers[0][J],Tip(Fingers[0],J)-Pose[Fingers[0][J]].GetLocation(),Ahead);
}

namespace
{
    // Per design, in the model's space in cm, right hand: how far the hand moves up into the grip, the
    // degrees its knuckles rise so the wrist stays straight there, the face of the trigger (forward, up), and the turn
    // in degrees (closing is negative) of middle, ring and little finger at their first two joints.
    // Fitted to each model by output/raven-pulso/fit2.py. The support hand wraps round the pistols, so theirs stays.
    struct FFiringFit { double Move[3], Rise, Trigger[2], Bend[3][2]; };
    constexpr FFiringFit FiringFits[]={
        {{2.,-.15,2.6},18.,{8.4,5.5},{{-5.,1.},{-6.,-2.},{-12.,-9.}}}, // MK4-A
        {{0.,0.,0.},8.,{7.9,1.6},{}}, // PX9-S
        {{3.5,-1.832,-.5224},33.,{5.,-3.8},{{2.,1.},{12.,11.},{19.,25.}}}, // R-880
        {{3.124561893,.566944471,.75},9.,{4.9,.8},{{-18.,2.},{-25.,-3.},{-21.,-12.}}}, // AWX, the middle finger under the guard
        {{.6,-.65,2.75},19.,{5.1,.7},{{-3.,-1.},{2.,1.},{-18.,-12.}}}, // KA-47
        {{.5,-.69813992,1.42112275},18.,{4.6,3.2},{{-2.,1.},{-23.,5.},{-10.,-5.}}}, // MX7
        {{1.31,-.745,2.52},16.,{7.4,2.6},{{-1.,0.},{-2.,3.},{-16.,-6.}}}, // GR-12
        {{.9,.2,2.1},15.,{7.3,3.2},{{-5.,3.},{-22.,13.},{-13.,-11.}}}, // VX-9
        {{0.,0.,-.209},8.,{4.5,1.9},{}}}; // DesertHawk
    static_assert(UE_ARRAY_COUNT(FiringFits)==WeaponDesigns::StandardCount);
    // Trigger faces on the frozen trial meshes, X and Z in game cm.
    constexpr double TrialTriggers[][2]={{6.38,1.},{6.54,2.},{6.77,5.5},{8.16,3.8}};
    static_assert(UE_ARRAY_COUNT(TrialTriggers)+WeaponDesigns::StandardCount==WeaponDesigns::Count);
}

void PryorsSupportGrip::Relax(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,int32 Design,double Weight,bool bRight)
{
    const auto Find=[&](const TCHAR* Name){ return Ref.FindBoneIndex(*(FString(Name)+(bRight ? TEXT("_r") : TEXT("_l")))); };
    const int32 Top=Find(TEXT("upperarm")), Mid=Find(TEXT("lowerarm")), Hand=Find(TEXT("hand"));
    const int32 Index=Find(TEXT("index_01")), Middle=Find(TEXT("middle_01")), Knuckle=Find(TEXT("middle_02"));
    const double W=FMath::Clamp(Weight,0.,1.);
    for (const int32 Bone:{Top,Mid,Hand,Index,Middle,Knuckle}) if (!Pose.IsValidIndex(Bone)) return;
    if (W<=0.) return;
    // The shared aiming clip bends the wrist 42 degrees towards the little finger and 33 back, more than a wrist gives.
    // Degrees: the elbow about the line from shoulder to wrist, the knuckles up, the hand outwards. Signs of the right arm.
    const int32 Profile=PryorsTrialFit::HandProfile(Design);
    const FFiringFit* Fit=Profile>=0 && Profile<UE_ARRAY_COUNT(FiringFits) ? &FiringFits[Profile] : nullptr;
    double Swing=-11., Rise=Fit ? Fit->Rise : 10., Out=-3.;
    if (WeaponDesigns::IsPistol(Design)) { Swing=-20.; Out=0.; }  // Two hands share a pistol's grip.
    if (Design==2) { Swing=-16.; Out=0.; }              // The R-880's stock has no pistol grip.
#if !UE_BUILD_SHIPPING
    // -FiringArm="Swing Rise Out" while tuning.
    FString Text;
    if (FParse::Value(FCommandLine::Get(),TEXT("FiringArm="),Text,false))
    {
        TArray<FString> Parts;
        Text.TrimQuotes().ParseIntoArrayWS(Parts);
        if (Parts.Num()==3) { Swing=FCString::Atod(*Parts[0]); Rise=FCString::Atod(*Parts[1]); Out=FCString::Atod(*Parts[2]); }
    }
#endif
    const double Side=bRight ? 1. : -1.;
    const FVector Ahead=Weapon.GetUnitAxis(EAxis::X);
    const FVector Up=FVector::VectorPlaneProject(FVector::UpVector,Ahead).GetSafeNormal();
    if (Up.IsNearlyZero()) return;
    // About the middle of the fist, so the fingers stay round the grip.
    const FVector Fist=(Pose[Index].GetLocation()+Pose[Middle].GetLocation()+Pose[Knuckle].GetLocation())/3.;
    const FQuat Turn=FQuat(Up,FMath::DegreesToRadians(Out*Side*W))*FQuat(FVector::CrossProduct(Ahead,Up),FMath::DegreesToRadians(Rise*W));
    const FQuat Wanted=Turn*Pose[Hand].GetRotation();
    // The box gun was fitted independently of the drum grip.
    const FVector Move=Design==1
        ? Weapon.TransformVectorNoScale(FVector(Fit->Move[0]+(0.032291363193197115),(Fit->Move[1]+(0.0456522550259253))*Side,Fit->Move[2]+(-0.1755182573197558)))*W
        : Design==7
        ? Weapon.TransformVectorNoScale(FVector(Fit->Move[0]+(-0.12632568),(Fit->Move[1]+(-0.19130416))*Side,Fit->Move[2]+(-0.39100802)))*W
        : Design==10
        ? Weapon.TransformVectorNoScale(FVector(Fit->Move[0]+(0.20733394),(Fit->Move[1]+(0.09409417))*Side,Fit->Move[2]+(-0.33096415)))*W
        : Design==11
        ? Weapon.TransformVectorNoScale(FVector(Fit->Move[0]+(-0.03872386),(Fit->Move[1]+(0.06164609))*Side,Fit->Move[2]+(-0.247494)))*W
        : Design==PryorsTrialFit::G200
        ? Weapon.TransformVectorNoScale(FVector(1.65535,-.62145*Side,1.85605))*W
        : Fit ? Weapon.TransformVectorNoScale(FVector(Fit->Move[0],Fit->Move[1]*Side,Fit->Move[2]))*W : FVector::ZeroVector;
    Reach(Pose,Ref,Top,Mid,Hand,Fist+Move+Turn.RotateVector(Pose[Hand].GetLocation()-Fist),Swing*Side*W);
    TurnBranch(Pose,Ref,Hand,(Wanted*Pose[Hand].GetRotation().Inverse()).GetNormalized());
    ShareTwist(Pose,Ref,Mid,Hand);
    if (!Fit) return;

    // The other fingers close on the front of the grip.
    const int32 Pinky=Find(TEXT("pinky_01")), Second=Find(TEXT("index_02")), Third=Find(TEXT("index_03"));
    for (const int32 Bone:{Pinky,Second,Third}) if (!Pose.IsValidIndex(Bone)) return;
    const FVector Across=(Pose[Index].GetLocation()-Pose[Pinky].GetLocation()).GetSafeNormal();
    static const TCHAR* const Names[3][2]={{TEXT("middle_01"),TEXT("middle_02")},{TEXT("ring_01"),TEXT("ring_02")},{TEXT("pinky_01"),TEXT("pinky_02")}};
    for (int32 F=0;F<3;++F)
        for (int32 J=0;J<2;++J)
            if (const int32 Bone=Find(Names[F][J]); Pose.IsValidIndex(Bone))
                TurnBranch(Pose,Ref,Bone,FQuat(Across,FMath::DegreesToRadians(Fit->Bend[F][J]*Side*W)));

    // The index finger runs along the near side and lays its pad on the trigger, or points at it when it is too far.
    constexpr double Pad=1.3, Thick=.75;
    const auto Aim=[&](int32 Bone,const FVector& From,const FVector& To)
    {
        TurnBranch(Pose,Ref,Bone,FQuat::Slerp(FQuat::Identity,FQuat::FindBetweenNormals(From.GetSafeNormal(),To.GetSafeNormal()),W));
    };
    const auto Tip=[&]{ const FVector End=Pose[Third].GetLocation(); return End+(End-Pose[Second].GetLocation()).GetSafeNormal()*Pad; };
    const double* Trigger=WeaponDesigns::IsTrial(Design) ? TrialTriggers[Design-WeaponDesigns::StandardCount] : Fit->Trigger;
    const FVector Root=Pose[Index].GetLocation(), Goal=Weapon.TransformPosition(FVector(Trigger[0]+Thick,-.1*Side,Trigger[1]));
    const double A=FVector::Dist(Root,Pose[Second].GetLocation()), B=FVector::Dist(Pose[Second].GetLocation(),Tip());
    const FVector Line=(Goal-Root).GetSafeNormal();
    const double Far=FMath::Clamp(FVector::Dist(Goal,Root),FMath::Abs(A-B)+.1,.985*(A+B)), Along=(A*A-B*B+Far*Far)/(2.*Far);
    const FVector Outward=FVector::VectorPlaneProject(Weapon.TransformVectorNoScale(FVector(0.,Side,.25)),Line).GetSafeNormal();
    const FVector Bent=Root+Line*Along+Outward*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
    Aim(Index,Pose[Second].GetLocation()-Root,Bent-Root);
    Aim(Second,Tip()-Pose[Second].GetLocation(),Root+Line*Far-Pose[Second].GetLocation());
}

void PryorsSupportGrip::Shift(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FVector& Offset,bool bRight)
{
    const auto Find=[&](const TCHAR* Name){ return Ref.FindBoneIndex(*(FString(Name)+(bRight ? TEXT("_r") : TEXT("_l")))); };
    const int32 Top=Find(TEXT("upperarm")), Mid=Find(TEXT("lowerarm")), Hand=Find(TEXT("hand"));
    if (Offset.IsNearlyZero(.001) || !Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(Hand)) return;
    const FQuat Rotation=Pose[Hand].GetRotation();
    Reach(Pose,Ref,Top,Mid,Hand,Pose[Hand].GetLocation()+Offset,0.);
    TurnBranch(Pose,Ref,Hand,(Rotation*Pose[Hand].GetRotation().Inverse()).GetNormalized());
    ShareTwist(Pose,Ref,Mid,Hand);
}

void PryorsSupportGrip::Bolt(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,const FTransform& Fist,
    const FVector& Knob,double Roll,double Weight)
{
    const int32 Top=Ref.FindBoneIndex(TEXT("upperarm_r")), Mid=Ref.FindBoneIndex(TEXT("lowerarm_r")), Hand=Ref.FindBoneIndex(TEXT("hand_r"));
    const double W=FMath::Clamp(Weight,0.,1.);
    if (W<=0. || !Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(Hand)) return;
    // The hollow of the closed fist, below the index finger, in the held model's own space.
    static const FVector Hollow(-4.,-1.,-1.);
    const FQuat Turn(FVector::ForwardVector,FMath::DegreesToRadians(Roll));
    const FTransform Held(Weapon.GetRotation()*Turn,Weapon.TransformPosition(Knob-Turn.RotateVector(Hollow)));
    const FTransform Now=Pose[Hand];
    const FTransform Goal=Now.GetRelativeTransform(Fist)*Held;
    // Swing out to the right on the way, clear of the stock.
    const FVector Out=Weapon.TransformVectorNoScale(FVector::RightVector)*(10.*W*(1.-W));
    Reach(Pose,Ref,Top,Mid,Hand,FMath::Lerp(Now.GetLocation(),Goal.GetLocation(),W)+Out,0.);
    const FQuat Wanted=FQuat::Slerp(Now.GetRotation(),Goal.GetRotation(),W).GetNormalized();
    TurnBranch(Pose,Ref,Hand,(Wanted*Pose[Hand].GetRotation().Inverse()).GetNormalized());
    ShareTwist(Pose,Ref,Mid,Hand);
}

// Only the moving crouch needs this fit. Keep the approved carry, firing grip and bolt contacts
// at the ends of the blends. Distances are centimetres in the weapon frame, angles in degrees.
void PryorsSupportGrip::LowAWX(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
    bool bRight,bool bRavenHands,double Lean,double Focus,double Phase,double After,double Passing)
{
    const double Side=bRight ? 1. : -1.;
    const bool Reloading=Phase<1.;
    const double LoadShare=Reloading ? FMath::SmoothStep(0.,.016,Phase) :
        (After>=0. ? 1.-FMath::SmoothStep(.22,.27,After) : 0.);
    const double Between=FMath::SmoothStep(0.,.17,Focus)*(1.-FMath::SmoothStep(.75,.97,Focus));
    const double LeverHand=Reloading && bRight ? FMath::SmoothStep(.67,.698,Phase)-FMath::SmoothStep(.955,1.,Phase) : 0.;
    const double GripShare=Lean*FMath::Lerp(Between,1.,LoadShare)*(1.-LeverHand);
    const int32 Top=Ref.FindBoneIndex(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l"));
    const int32 Mid=Ref.FindBoneIndex(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
    const int32 End=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    if (GripShare>0. && Pose.IsValidIndex(Top) && Pose.IsValidIndex(Mid) && Pose.IsValidIndex(End))
    {
        // Seat the palm around the handle before solving the elbow. Do not turn the
        // forearm under a fixed wrist. Its twist is shared once, after both arms.
        const double Raise=FMath::SmoothStep(.28,.62,Focus);
        FVector Offset=FMath::Lerp(FVector(3.1,1.5,.1),FVector(3.3,.8,.1),Raise);
        FVector Degrees=FMath::Lerp(FVector(-3.,30.,-28.),FVector(7.,28.,-13.),Raise);
        double Elbow=FMath::Lerp(3.,13.,Raise);
        if (LoadShare>0.)
        {
            const double AtMagazine=FMath::SmoothStep(.041,.055,Phase);
            const double Return=bRight ? FMath::SmoothStep(.85,.96,Phase) : FMath::SmoothStep(.134,.165,After);
            const double Exit=FMath::SmoothStep(.11,.18,After);
            // Close the fingers around the grip for the exchange, then clear the stock before the bolt.
            const double Exchange=AtMagazine*(1.-FMath::SmoothStep(.55,.665,Phase));
            Offset=FMath::Lerp(FVector(3.3,1.65,-1.45),FVector(-1.8,2.8,.2),Exchange);
            Degrees=FMath::Lerp(FVector(10.,15.,-16.),FVector(-4.,-16.+Exchange,-17.),AtMagazine);
            Elbow=FMath::Lerp(36.,-14.,AtMagazine);
            Degrees=FMath::Lerp(Degrees,FMath::Lerp(FVector(7.,18.,-24.),FVector(7.,13.,-16.),Exit),Return);
            Elbow=FMath::Lerp(Elbow,(bRight ? 7. : 15.)*Exit,Return);
            if (!bRight)
                Elbow-=21.*FMath::SmoothStep(.075,.12,After)*(1.-Return);
        }
        Offset.Y*=Side;
        const FQuat Local=FQuat(FVector::UpVector,FMath::DegreesToRadians(Side*Degrees.Z))*
            FQuat(FVector::RightVector,FMath::DegreesToRadians(Degrees.Y))*
            FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Side*Degrees.X));
        const FQuat Frame=Weapon.GetRotation();
        const FQuat Turn=Frame*FQuat::Slerp(FQuat::Identity,Local,GripShare)*Frame.Inverse();
        const FTransform Wrist=Pose[End];
        const FVector Pivot=Weapon.GetLocation();
        const FVector Goal=Pivot+Turn.RotateVector(Wrist.GetLocation()-Pivot)+Weapon.TransformVectorNoScale(Offset)*GripShare;
        Reach(Pose,Ref,Top,Mid,End,Goal,Elbow*GripShare*Side);
        TurnBranch(Pose,Ref,End,(Turn*Wrist.GetRotation()*Pose[End].GetRotation().Inverse()).GetNormalized());
    }

    // Clear the stock as the rifle rises on the left. The collar draws back first so
    // the elbow can pass behind the butt while the palm slides along the underside.
    if (!bRight && After>0. && After<14./60. && Pose.IsValidIndex(Top) && Pose.IsValidIndex(Mid) && Pose.IsValidIndex(End))
    {
        // Additive keys in rifle space, sampled at 60 Hz. Keep the original motion at both ends.
        struct FReturnKey { FVector Shoulder, Elbow, Wrist, Rotation; };
        static const FReturnKey Keys[]={
            {{0.00, 0.00, 0.00}, {0.00, 0.00, 0.00}, {0.00, 0.00, 0.00}, {0.00, 0.00, 0.00}},
            {{0.01, 0.00, -0.19}, {-1.37, 0.31, -0.57}, {-1.22, 0.20, -0.73}, {2.46, 1.00, -4.84}},
            {{-0.25, 0.14, -0.58}, {-3.36, 0.32, -1.08}, {-2.81, 0.33, -1.38}, {3.35, 6.09, -6.54}},
            {{-1.37, 0.62, -1.58}, {-7.37, -2.40, -0.12}, {-5.44, 0.04, -1.58}, {4.01, 10.29, -7.30}},
            {{-1.49, 1.84, -2.87}, {-9.93, -3.82, 2.40}, {-8.32, -0.46, -1.02}, {2.90, 17.45, -3.75}},
            {{-5.66, 2.38, -1.30}, {-13.77, -11.14, 9.17}, {-10.34, -1.58, 1.85}, {1.13, 24.82, 0.13}},
            {{-3.25, 0.95, 1.37}, {-10.15, -19.33, 13.86}, {-8.59, -2.47, 4.48}, {0.12, 33.32, 5.55}},
            {{-1.02, 0.04, 1.37}, {-4.65, -22.07, 15.03}, {-5.14, -3.27, 5.80}, {-0.75, 40.73, 11.38}},
            {{0.03, -0.07, 0.55}, {3.73, -15.99, 10.75}, {-1.10, -1.83, 2.23}, {-0.80, 34.97, 7.71}},
            {{0.07, -0.01, 0.01}, {5.40, -7.32, 2.86}, {0.40, -0.53, -1.36}, {0.32, 28.29, 7.04}},
            {{-0.11, -0.07, 0.00}, {4.04, -5.35, 1.02}, {0.91, -0.21, -1.31}, {-0.07, 26.53, 7.46}},
            {{-0.42, -0.07, -0.11}, {2.39, -3.41, 0.46}, {0.73, -0.22, -0.97}, {0.85, 21.14, 6.31}},
            {{0.03, 0.00, -0.05}, {0.85, -1.38, 0.40}, {0.36, -0.34, -0.54}, {-0.57, 14.30, 5.02}},
            {{0.00, 0.00, 0.00}, {0.00, 0.00, 0.00}, {0.00, 0.00, 0.00}, {0.00, 0.00, 0.00}},
        };
        const int32 Collar=Ref.GetParentIndex(Top);
        const double Sample=After*60.-1.;
        if (Sample>0. && Sample<UE_ARRAY_COUNT(Keys)-1 && Pose.IsValidIndex(Collar))
        {
            const int32 I=FMath::FloorToInt(Sample);
            const auto Curve=[&](FVector FReturnKey::*Field)
            {
                const FVector A=Keys[I].*Field, B=Keys[I+1].*Field;
                const FVector Start=I>0 ? (B-Keys[I-1].*Field)*.5 : FVector::ZeroVector;
                const FVector EndTangent=I+2<UE_ARRAY_COUNT(Keys) ? (Keys[I+2].*Field-A)*.5 : FVector::ZeroVector;
                return FMath::CubicInterp(A,Start,B,EndTangent,Sample-I)*Lean;
            };
            const FVector Base=Pose[Collar].GetLocation(), Upper=Pose[Top].GetLocation()-Base;
            const FVector Pole=Pose[Mid].GetLocation()+Weapon.TransformVectorNoScale(Curve(&FReturnKey::Elbow));
            const FTransform Hand=Pose[End];
            const FVector Goal=Hand.GetLocation()+Weapon.TransformVectorNoScale(Curve(&FReturnKey::Wrist));
            const FVector Lift=Upper+Weapon.TransformVectorNoScale(Curve(&FReturnKey::Shoulder));
            TurnBranch(Pose,Ref,Collar,FQuat::FindBetweenVectors(Upper,Lift));
            const FVector Origin=Pose[Top].GetLocation(), Axis=(Goal-Origin).GetSafeNormal();
            const FVector From=FVector::VectorPlaneProject(Pose[Mid].GetLocation()-Origin,Axis).GetSafeNormal();
            const FVector To=FVector::VectorPlaneProject(Pole-Origin,Axis).GetSafeNormal();
            const double Swing=FMath::Atan2(FVector::DotProduct(Axis,FVector::CrossProduct(From,To)),FVector::DotProduct(From,To));
            Reach(Pose,Ref,Top,Mid,End,Goal,FMath::RadiansToDegrees(Swing));
            const FVector Degrees=Curve(&FReturnKey::Rotation);
            const FQuat Local=FQuat(FVector::UpVector,FMath::DegreesToRadians(Degrees.Z))*
                FQuat(FVector::RightVector,FMath::DegreesToRadians(Degrees.Y))*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Degrees.X));
            const FQuat Turn=Weapon.GetRotation()*Local*Weapon.GetRotation().Inverse();
            TurnBranch(Pose,Ref,End,(Turn*Hand.GetRotation()*Pose[End].GetRotation().Inverse()).GetNormalized());
        }
    }

    // Route the supporting palm outside the receiver on the way to and from the bolt.
    FVector Travel=FVector::ZeroVector;
    if (LoadShare<=0. && Focus>0.)
    {
        const double LiftOff=4.*Passing*(1.-Passing);
        const double Below=(1.-FMath::SmoothStep(.90,1.,Focus))*FMath::SmoothStep(.55,.85,Focus);
        Travel=FVector(0.,LiftOff,-5.*LiftOff-3.*Below);
    }
    else if (LoadShare>0.)
    {
        const double Free=FMath::SmoothStep(.955,.995,Phase)*(1.-FMath::SmoothStep(.04,.12,After));
        if (bRight)
        {
            const double Seated=FMath::SmoothStep(.71,.78,Phase)*(1.-FMath::SmoothStep(.95,1.,Phase));
            Travel=FVector(0.,-5.*Free,-5.*Free-(bRavenHands ? .4 : 1.2)*Seated);
        }
        else
        {
            const double ReachOut=FMath::SmoothStep(.68,.73,Phase)*(1.-FMath::SmoothStep(.75,.79,Phase));
            Travel=FVector(0.,9.*ReachOut+11.*Free,-2.*ReachOut-5.*Free);
        }
    }
    if (!Travel.IsNearlyZero())
    {
        const int32 Shoulder=Ref.FindBoneIndex(bRight ? TEXT("upperarm_l") : TEXT("upperarm_r"));
        const int32 Bend=Ref.FindBoneIndex(bRight ? TEXT("lowerarm_l") : TEXT("lowerarm_r"));
        const int32 Palm=Ref.FindBoneIndex(bRight ? TEXT("hand_l") : TEXT("hand_r"));
        if (!Pose.IsValidIndex(Shoulder) || !Pose.IsValidIndex(Bend) || !Pose.IsValidIndex(Palm)) return;
        const FTransform Hand=Pose[Palm];
        Reach(Pose,Ref,Shoulder,Bend,Palm,Hand.GetLocation()+Weapon.TransformVectorNoScale(Travel)*Lean,0.);
        TurnBranch(Pose,Ref,Palm,(Hand.GetRotation()*Pose[Palm].GetRotation().Inverse()).GetNormalized());
    }
    // Keep the elbow plane stable while the arm folds back to the pouch. Rolling
    // around the upper arm leaves the elbow, forearm and magazine in place.
    if (Reloading && bRight && Phase>.20 && Phase<.64)
    {
        const int32 Collar=Ref.FindBoneIndex(TEXT("clavicle_l"));
        const int32 Upper=Ref.FindBoneIndex(TEXT("upperarm_l"));
        const int32 Lower=Ref.FindBoneIndex(TEXT("lowerarm_l"));
        if (Pose.IsValidIndex(Collar) && Pose.IsValidIndex(Upper) && Pose.IsValidIndex(Lower))
        {
            const FQuat Rest=Pose[Collar].GetRotation()*Ref.GetRefBonePose()[Upper].GetRotation();
            const FVector Axis=(Pose[Lower].GetLocation()-Pose[Upper].GetLocation()).GetSafeNormal();
            FQuat Swing,Twist;
            (Pose[Upper].GetRotation()*Rest.Inverse()).GetNormalized().ToSwingTwist(Axis,Swing,Twist);
            const double Mix=Lean*FMath::SmoothStep(.20,.29,Phase)*(1.-FMath::SmoothStep(.55,.64,Phase));
            const FQuat Unwind=FQuat::Slerp(FQuat::Identity,Twist.Inverse(),Mix).GetNormalized();
            Pose[Upper].SetRotation((Unwind*Pose[Upper].GetRotation()).GetNormalized());
            for (const FName Name:{FName(TEXT("upperarm_twist_01_l")),FName(TEXT("upperarm_twist_02_l"))})
            {
                const int32 Bone=Ref.FindBoneIndex(Name);
                if (Pose.IsValidIndex(Bone)) Pose[Bone].SetRotation((Unwind*Pose[Bone].GetRotation()).GetNormalized());
            }
        }
    }

    // Roll the forearm under the finished palm. Keep the grip, fingers and line of fire fixed.
    const double Carry=FMath::SmoothStep(.94,.99,FMath::Abs(Weapon.GetUnitAxis(EAxis::X).Z));
    for (const bool Right:{false,true})
    {
        const double Blend=Lean*(1.-Carry)*(After<0. ? 1. : 1.-FMath::SmoothStep(.03,.095,After));
        if (Blend<=0.) continue;
        const int32 Fore=Ref.FindBoneIndex(Right ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
        const int32 Palm=Ref.FindBoneIndex(Right ? TEXT("hand_r") : TEXT("hand_l"));
        const int32 Thumb=Ref.FindBoneIndex(Right ? TEXT("thumb_01_r") : TEXT("thumb_01_l"));
        const int32 Middle=Ref.FindBoneIndex(Right ? TEXT("middle_01_r") : TEXT("middle_01_l"));
        if (!Pose.IsValidIndex(Fore) || !Pose.IsValidIndex(Palm) || !Pose.IsValidIndex(Thumb) || !Pose.IsValidIndex(Middle)) continue;
        const auto& Bind=Ref.GetRefBonePose();
        const FQuat Rest=Pose[Fore].GetRotation()*Bind[Palm].GetRotation();
        const FVector Axis=(Pose[Palm].GetLocation()-Pose[Fore].GetLocation()).GetSafeNormal();
        const FVector Normal=FVector::CrossProduct(Axis,Rest.RotateVector(Bind[Thumb].GetLocation())).GetSafeNormal();
        const int32 Metacarpal=Ref.GetParentIndex(Middle);
        const FVector Knuckle=(Metacarpal==Palm ? Bind[Middle].GetLocation() :
            Bind[Metacarpal].TransformPosition(Bind[Middle].GetLocation())).GetSafeNormal();
        const FVector Finger=Pose[Palm].GetRotation().RotateVector(Knuckle);
        const double Neutral=FMath::Asin(FVector::DotProduct(Rest.RotateVector(Knuckle),Normal));
        const double Y=FVector::DotProduct(Finger,Normal), Z=FVector::DotProduct(Finger,FVector::CrossProduct(Axis,Normal));
        const FQuat Relative=(Pose[Palm].GetRotation()*Rest.Inverse()).GetNormalized();
        const double Twist=FMath::UnwindRadians(2.*FMath::Atan2(FVector::DotProduct(FVector(Relative.X,Relative.Y,Relative.Z),Axis),Relative.W));
        const double Limit=FMath::DegreesToRadians(92.);
        double Angle=Twist-FMath::Clamp(Twist,-Limit,Limit);
        const double SideAngle=FMath::Asin(FMath::Clamp(Y*FMath::Cos(Angle)+Z*FMath::Sin(Angle),-1.,1.))-Neutral;
        const double Range=FMath::DegreesToRadians(Reloading && Right && bRight && Phase>.68 && Phase<.79 ? 24.7 : 23.);
        if (FMath::Abs(SideAngle)>Range)
        {
            const double Projected=FMath::Sqrt(Y*Y+Z*Z);
            const double Aim=FMath::Sin(Neutral+FMath::Sign(SideAngle)*Range);
            const double Centre=FMath::Atan2(Z,Y);
            const double Radius=FMath::Acos(FMath::Clamp(Aim/FMath::Max(.0001,Projected),-1.,1.));
            const double A=FMath::UnwindRadians(Centre+Radius), B=FMath::UnwindRadians(Centre-Radius);
            const auto Cost=[&](double Roll)
            {
                const double Bias=!Reloading && bRight==Right ? (Right ? -.6 : .6) : 0.;
                return FMath::Abs(Roll-Bias)+4.*FMath::Max(0.,FMath::Abs(Twist-Roll)-Limit);
            };
            Angle=Cost(A)<Cost(B) ? A : B;
        }
        if (FMath::Abs(Angle)>.0001)
            Pose[Fore].SetRotation((FQuat(Axis,FMath::Clamp(Angle,-1.15,1.15)*Blend)*Pose[Fore].GetRotation()).GetNormalized());
    }
}

void PryorsSupportGrip::Forearm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Weight,bool bRight)
{
    const int32 Mid=Ref.FindBoneIndex(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
    const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    if (Weight>0. && Pose.IsValidIndex(Mid) && Pose.IsValidIndex(Hand)) ShareTwist(Pose,Ref,Mid,Hand,Weight);
}

bool PryorsSupportGrip::ForearmApart(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,double& Turn)
{
    const int32 Mid=Ref.FindBoneIndex(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l")), Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    const int32 Twists[]={Ref.FindBoneIndex(bRight ? TEXT("lowerarm_twist_01_r") : TEXT("lowerarm_twist_01_l")),
        Ref.FindBoneIndex(bRight ? TEXT("lowerarm_twist_02_r") : TEXT("lowerarm_twist_02_l"))};
    if (!Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(Hand) || !Pose.IsValidIndex(Twists[0]) || !Pose.IsValidIndex(Twists[1])) return false;
    const FVector Along=Pose[Hand].GetLocation()-Pose[Mid].GetLocation(), Axis=Along.GetSafeNormal();
    const auto Still=[&](int32 Bone) { return Pose[Mid].GetRotation()*FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Mid).GetRotation().Inverse()*
        FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Bone).GetRotation(); };
    const auto Told=[&](int32 Bone)
    {
        FQuat Swing,Twist;
        (Pose[Bone].GetRotation()*Still(Bone).Inverse()).GetNormalized().ToSwingTwist(Axis,Swing,Twist);
        return FMath::UnwindRadians(2.*FMath::Atan2(FVector(Twist.X,Twist.Y,Twist.Z)|Axis,Twist.W));
    };
    double Whole=Told(Hand);
    if (FMath::Abs(Whole)>FMath::DegreesToRadians(140.) && Whole*Turn<0. && FMath::Abs(Turn)>FMath::DegreesToRadians(60.))
        Whole+=Turn>0. ? 2.*UE_DOUBLE_PI : -2.*UE_DOUBLE_PI;
    Turn=Whole;
    if (FMath::Abs(FMath::UnwindRadians(Told(Twists[0])-Told(Twists[1])))<FMath::DegreesToRadians(80.)) return false;
    for (const int32 Bone:Twists)
    {
        const double Share=FMath::Clamp((Pose[Bone].GetLocation()-Pose[Mid].GetLocation()).Size()/FMath::Max(1.,Along.Size()),0.,1.);
        Pose[Bone].SetRotation((FQuat(Axis,Whole*Share)*Still(Bone)).GetNormalized());
    }
    return true;
}

#include "PryorsArmClearance.inl"
#include "PryorsLongGunContacts.inl"
#include "PryorsPistolContacts.inl"
#include "PryorsTrialHands.inl"
#include "PryorsCarryHands.inl"

namespace
{
    // Every finger of one hand on a hold: V as in PryorsTrialHands. Shaped mixes from the pose, Shut opens the curls.
    void ShapeFingers(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,const double* V,double Shaped,double Shut)
    {
        // 0 to 3 are the fingers from the index, 4 the thumb, 5 and 6 the cup under the ring and little fingers, 7 stays at rest.
        struct FJoint { FName Bone; int32 Finger, Joint; FQuat Turn; };
        const auto Build=[](const TCHAR* Suffix)
        {
            TArray<FJoint> Out;
            static const TCHAR* const Digits[]={TEXT("index_0"),TEXT("middle_0"),TEXT("ring_0"),TEXT("pinky_0"),TEXT("thumb")};
            for (const auto& Finger:PryorsTrialHands::Rest)
            {
                const FString Name(Finger.Bone);
                int32 Digit=Name==TEXT("ring_metacarpal") ? 5 : Name==TEXT("pinky_metacarpal") ? 6 : 7;
                for (int32 F=0;F<5;++F) if (Name.StartsWith(Digits[F])) Digit=F;
                Out.Add({FName(*(Name+Suffix)),Digit,Name.EndsWith(TEXT("1")) ? 1 : Name.EndsWith(TEXT("2")) ? 2 : 3,
                    FQuat(Finger.Turn[0],Finger.Turn[1],Finger.Turn[2],Finger.Turn[3])});
            }
            return Out;
        };
        static const TArray<FJoint> Left=Build(TEXT("_l")), Right=Build(TEXT("_r"));
        const auto Bend=[](double X,double Y,double Z)
        {
            const FVector Axis(X,Y,Z);
            const double Angle=Axis.Size();
            return Angle<.0001 ? FQuat::Identity : FQuat(Axis/Angle,FMath::DegreesToRadians(Angle));
        };
        for (const FJoint& Finger:bRight ? Right : Left)
        {
            const int32 Bone=Ref.FindBoneIndex(Finger.Bone), F=Finger.Finger, Joint=Finger.Joint;
            if (!Pose.IsValidIndex(Bone)) continue;
            FQuat Local=Finger.Turn;
            if (F==5) Local*=Bend(0.,0.,-.5*V[28]);
            else if (F==6) Local*=Bend(0.,0.,-V[28]);
            else if (F==4) Local*=Joint==1 ? Bend(V[23],V[24],V[25]) : Bend(0.,0.,-V[24+Joint]);
            else if (F<4) Local*=Joint==1 ? Bend(0.,V[7+4*F],0.)*Bend(0.,0.,-V[8+4*F]*Shut) : Bend(0.,0.,-V[7+4*F+Joint]*Shut);
            const FQuat Parent=Pose[Ref.GetParentIndex(Bone)].GetRotation(), Now=Pose[Bone].GetRotation();
            const FQuat Close=Parent*FQuat::Slerp((Parent.Inverse()*Now).GetNormalized(),Local.GetNormalized(),Shaped);
            TurnBranch(Pose,Ref,Bone,(Close*Now.Inverse()).GetNormalized());
        }
    }
}

void PryorsSupportGrip::Own(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
    int32 Design,double Raised,double Low,bool bLeftShoulder,bool bRaven,double Weight,
    double Borrowed,float& Near,float Dt,float& Held,FLowHand& Kept)
{
    Held=0.f;
    using namespace PryorsTrialHands;
    static const TArray<FHold> Table=[]
    {
        TArray<FHold> Out(Holds,UE_ARRAY_COUNT(Holds));
#if !UE_BUILD_SHIPPING
        // -TrialHolds=<file>, one hold per line in the same order, while tuning.
        FString Path, Text;
        if (FParse::Value(FCommandLine::Get(),TEXT("TrialHolds="),Path) && FFileHelper::LoadFileToString(Text,*Path))
        {
            Out.Reset();
            TArray<FString> Lines, Parts;
            Text.ParseIntoArrayLines(Lines);
            for (const FString& Line:Lines)
            {
                if (Line.ParseIntoArrayWS(Parts)!=3+HoldValues) continue;
                FHold& Row=Out.AddZeroed_GetRef();
                Row.Design=FCString::Atoi(*Parts[0]); Row.Raven=FCString::Atoi(*Parts[1]); Row.Support=FCString::Atoi(*Parts[2]);
                for (int32 I=0;I<HoldValues;++I) Row.V[I]=FCString::Atod(*Parts[I+3]);
            }
        }
#endif
        return Out;
    }();
    const double Side=bLeftShoulder ? -1. : 1.;
    for (const FHold& Row:Table)
    {
        if (Row.Design!=Design || Row.Raven!=int32(bRaven)) continue;
        double W=FMath::Clamp(Row.Support ? Weight*Raised : Weight,0.,1.);
        // The path of this hand was drawn from the handguard of the borrowed clip, round the outside. Carried low it is
        // already beside its place, so between the two it stays on the weapon.
        double Close=0.;
        if (Row.Support && PryorsTrialFit::LongStock(Design))
        {
            if (Kept.Design!=Design || Kept.bLeft!=bLeftShoulder) Kept.Design=INDEX_NONE;
            const int32 Palm=Ref.FindBoneIndex(bLeftShoulder ? TEXT("hand_r") : TEXT("hand_l"));
            if (Raised<=.001 && Weight>.99 && Borrowed<=0. && Pose.IsValidIndex(Palm))
                Kept={Design,bLeftShoulder,Pose[Palm].GetRelativeTransform(Weapon)};
            else if (Kept.Design==Design && Raised>0. && Pose.IsValidIndex(Palm))
            {
                const FVector At=Kept.At.GetLocation();
                Close=(1.-FMath::SmoothStep(12.,20.,(At-FVector(Row.V[0],Row.V[1]*Side,Row.V[2])).Size()))*FMath::SmoothStep(0.,.15,Raised)*
                    FMath::SmoothStep(.8,1.,Weight)*(1.-FMath::Clamp(Borrowed,0.,1.));
                if (Close>0.)
                {
                    const FTransform OnGun=Kept.At*Weapon;
                    const int32 Below=Ref.GetParentIndex(Palm);
                    const FQuat To=FQuat::Slerp(Pose[Palm].GetRotation(),OnGun.GetRotation(),Close).GetNormalized();
                    Reach(Pose,Ref,Ref.GetParentIndex(Below),Below,Palm,FMath::Lerp(Pose[Palm].GetLocation(),OnGun.GetLocation(),Close),0.);
                    TurnBranch(Pose,Ref,Palm,(To*Pose[Palm].GetRotation().Inverse()).GetNormalized());
                }
            }
        }
        if (W<=.001 && !(Row.Support && (Borrowed>0. || Near>0.f))) continue;
        const TCHAR* Suffix=(Row.Support!=0)==bLeftShoulder ? TEXT("_r") : TEXT("_l");
        const auto Find=[&](const TCHAR* Name){ return Ref.FindBoneIndex(*(FString(Name)+Suffix)); };
        const int32 Top=Find(TEXT("upperarm")), Mid=Find(TEXT("lowerarm")), Hand=Find(TEXT("hand"));
        if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(Hand)) continue;
        const double* V=Row.V;
        // A borrowed reload brings the hand back to where the other weapon is held, inside this one. Near that place,
        // measured from this hold in cm, it takes its own hold instead, and leaves it as gradually as after a shot.
        if (Row.Support && (Borrowed>0. || Near>0.f) && PryorsTrialFit::LongStock(Design))
        {
            const FVector Place=Design==10 ? FVector(-6.4,-2.4,4.8) : Design==11 ? FVector(2.3,-1.,2.8) : FVector(.4,-1.5,17.5);
            const FVector Now=Weapon.InverseTransformPositionNoScale(Pose[Hand].GetLocation());
            const double Off=(FVector(Now.X,Now.Y*Side,Now.Z)-FVector(V[0],V[1],V[2])-Place).Size();
            Near=FMath::Clamp(FMath::Min(1.,Borrowed)*(1.-FMath::SmoothStep(4.,16.,Off)),double(Near-Dt/.15f),double(Near+Dt/.1f));
            W=FMath::Max(W,FMath::SmoothStep(0.,1.,double(Near)));
            if (W<=.001) continue;
        }
        // The support hand is in place before its fingers close, and they open before it leaves.
        // The long guns keep their own path: this one was measured worse on them.
        const bool bPlaceFirst=Row.Support && Design==9;
        const double Closing=W;
        if (bPlaceFirst)
        {
            W=FMath::SmoothStep(0.,.7,W);
            Held=float(W);
        }
        FQuat Turn(V[3],V[4],V[5],V[6]);
        // The other hand is this one reflected across the weapon, with the axes of its bones reversed.
        if (bLeftShoulder) Turn=FQuat(-Turn.X,Turn.Y,-Turn.Z,Turn.W)*FQuat(0.,1.,0.,0.);
        FVector Goal=Weapon.TransformPositionNoScale(FVector(V[0],V[1]*Side,V[2]));
        const FVector From=Pose[Hand].GetLocation();
        // The free hand comes round the weapon, not through it.
        if (Row.Support) Goal+=Weapon.TransformVectorNoScale(FVector(V[30],V[31]*Side,V[32]))*(4.*W*(1.-W)*(1.-Close));
        const FQuat Wanted=FQuat::Slerp(Pose[Hand].GetRotation(),(Weapon.GetRotation()*Turn).GetNormalized(),W).GetNormalized();
        double Swing=FMath::Lerp(V[32],FMath::Lerp(V[29],V[33],Low),Raised)*Side*W;
        // The firing shoulder draws back along the barrel to take the butt. The hand stays on its grip.
        if (const int32 Collar=Find(TEXT("clavicle")); !Row.Support && Raised>0. && Pose.IsValidIndex(Collar))
            TurnBranch(Pose,Ref,Collar,FQuat(Weapon.GetRotation().GetAxisZ(),FMath::DegreesToRadians(FMath::Lerp(V[30],V[31],Low)*Raised*W*Side)));
        const FVector Target=FMath::Lerp(From,Goal,W), Line=(Target-Pose[Top].GetLocation()).GetSafeNormal();
        if (Row.Support || !WeaponDesigns::IsPistol(Design))
        {
            // Crouched, the leaning chest leaves the clip's elbow pointing into the weapon. It hangs from the weapon's
            // own down instead, V[33] degrees outwards: the support arm in every stance, the firing arm only crouched. A
            // fixed direction also keeps the wrist on one side of its range, where the stride used to flip the forearm.
            const double Outside=(Row.Support ? -1. : 1.)*Side;
            const FVector Now=FVector::VectorPlaneProject(Pose[Mid].GetLocation()-Pose[Top].GetLocation(),Line).GetSafeNormal();
            const FVector Under=FVector::VectorPlaneProject(-Weapon.GetRotation().GetAxisZ(),Line).GetSafeNormal();
            FVector Out=FVector::CrossProduct(Line,Under);
            if ((Out|Weapon.GetRotation().GetAxisY())*Outside<0.) Out=-Out;
            const double Turned=FMath::DegreesToRadians(V[33]);
            const FVector Wish=Under*FMath::Cos(Turned)+Out*FMath::Sin(Turned);
            const double Swung=FMath::RadiansToDegrees(FMath::Atan2(FVector::CrossProduct(Now,Wish)|Line,Now|Wish))*W;
            Swing=Row.Support ? Swung : FMath::Lerp(Swing,Swung,Low*Raised);
        }
        Reach(Pose,Ref,Top,Mid,Hand,Target,Swing);
        TurnBranch(Pose,Ref,Hand,(Wanted*Pose[Hand].GetRotation().Inverse()).GetNormalized());
        if (const double Follow=Row.Support ? W : WeaponDesigns::IsPistol(Design) ? 0. : W*Low*Raised; Follow>0.)
        {
            // The forearm rolls with its hand. Left a quarter turn behind, the wrist had two equal ways back into its
            // range and each stride took the other one, weapon included.
            const FTransform& Bind=Ref.GetRefBonePose()[Hand];
            const FVector Axis=Bind.GetLocation().GetSafeNormal();
            const FQuat Rel=Pose[Mid].GetRotation().Inverse()*Pose[Hand].GetRotation()*Bind.GetRotation().Inverse();
            const double Roll=FMath::UnwindRadians(2.*FMath::Atan2(FVector(Rel.X,Rel.Y,Rel.Z)|Axis,Rel.W));
            // Only the forearm turns: the hand is already on the weapon.
            Pose[Mid].SetRotation((Pose[Mid].GetRotation()*FQuat(Axis,Roll*Follow)).GetNormalized());
        }
        ShareTwist(Pose,Ref,Mid,Hand);
        // The support hand arrives open and closes once it is there, so no finger sweeps through the weapon.
        const double Shut=bPlaceFirst ? FMath::Lerp(.1,1.,FMath::SmoothStep(.7,1.,Closing)) :
            Row.Support ? FMath::Lerp(FMath::Lerp(.2,1.,FMath::SmoothStep(.6,1.,W)),1.,Close) : 1., Shaped=Row.Support ? FMath::Min(1.,2.*W) : W;
        ShapeFingers(Pose,Ref,(Row.Support!=0)==bLeftShoulder,V,Shaped,Shut);
    }
}

void PryorsSupportGrip::Carry(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
    int32 Design,double Firing,double Support,double Back,bool bLeftShoulder,bool bRaven)
{
    const double Side=bLeftShoulder ? -1. : 1.;
    for (const auto& Row:PryorsCarryHands::Holds)
    {
        const double W=FMath::Clamp(Row.Support ? Support : Firing,0.,1.);
        if (Row.Design!=Design || Row.Raven!=int32(bRaven) || W<=.001) continue;
        const bool bRight=(Row.Support!=0)==bLeftShoulder;
        const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
        if (!Pose.IsValidIndex(Hand)) continue;
        const int32 Mid=Ref.GetParentIndex(Hand), Top=Ref.GetParentIndex(Mid);
        const double* V=Row.V;
        FQuat Turn(V[3],V[4],V[5],V[6]);
        // The other hand is this one reflected across the weapon, with the axes of its bones reversed.
        if (bLeftShoulder) Turn=FQuat(-Turn.X,Turn.Y,-Turn.Z,Turn.W)*FQuat(0.,1.,0.,0.);
        // A sliding fore-end takes the support hand with it.
        const FVector Goal=Weapon.TransformPositionNoScale(FVector(V[0]-(Row.Support ? Back : 0.),V[1]*Side,V[2]));
        const FQuat Wanted=FQuat::Slerp(Pose[Hand].GetRotation(),(Weapon.GetRotation()*Turn).GetNormalized(),W).GetNormalized();
        const FVector Target=FMath::Lerp(Pose[Hand].GetLocation(),Goal,W);
        double Swing=0.;
        if (Row.Elbow>PryorsCarryHands::Free)
        {
            // Left to the stride this elbow enters the waist. It hangs from the weapon's own down instead.
            const FVector Line=(Target-Pose[Top].GetLocation()).GetSafeNormal();
            const FVector Now=FVector::VectorPlaneProject(Pose[Mid].GetLocation()-Pose[Top].GetLocation(),Line).GetSafeNormal();
            const FVector Under=FVector::VectorPlaneProject(-Weapon.GetRotation().GetAxisZ(),Line).GetSafeNormal();
            FVector Out=FVector::CrossProduct(Line,Under);
            if ((Out|Weapon.GetRotation().GetAxisY())*(Row.Support ? -1. : 1.)*Side<0.) Out=-Out;
            const double Angle=FMath::DegreesToRadians(Row.Elbow);
            const FVector Wish=Under*FMath::Cos(Angle)+Out*FMath::Sin(Angle);
            Swing=FMath::RadiansToDegrees(FMath::Atan2(FVector::CrossProduct(Now,Wish)|Line,Now|Wish))*W;
        }
        Reach(Pose,Ref,Top,Mid,Hand,Target,Swing);
        TurnBranch(Pose,Ref,Hand,(Wanted*Pose[Hand].GetRotation().Inverse()).GetNormalized());
        ShareTwist(Pose,Ref,Mid,Hand);
        ShapeFingers(Pose,Ref,bRight,V,W,1.);
    }
}

void PryorsSupportGrip::Rejoin(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& OnWeapon,
    const FTransform& Weapon,bool bRight,double Held)
{
    const int32 Hand=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
    if (!Pose.IsValidIndex(Hand) || Held<=.001) return;
    const int32 Mid=Ref.GetParentIndex(Hand);
    const FTransform Place=OnWeapon*Weapon;
    const FVector Target=FMath::Lerp(Pose[Hand].GetLocation(),Place.GetLocation(),Held);
    const FQuat Wanted=FQuat::Slerp(Pose[Hand].GetRotation(),Place.GetRotation(),Held).GetNormalized();
    if (!Target.Equals(Pose[Hand].GetLocation(),.01)) Reach(Pose,Ref,Ref.GetParentIndex(Mid),Mid,Hand,Target,0.);
    if (!Wanted.Equals(Pose[Hand].GetRotation(),.0001))
        TurnBranch(Pose,Ref,Hand,(Wanted*Pose[Hand].GetRotation().Inverse()).GetNormalized());
}

void PryorsSupportGrip::Contacts(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,
    int32 Design,double Aim,bool bRight,bool bRaven,double Weight,double Supported)
{
    Design=PryorsTrialFit::HandProfile(Design);
    if (Design<0 || Design>=UE_ARRAY_COUNT(FiringFits) || Weight<=0.) return;
    if (Design==3 && Aim<1.)
    {
        // The wide AWX stock occupies the centre of the default palm in the up carry.
        const double Side=bRight ? 1. : -1.;
        const FVector Seat=bRaven ? FVector(-3.,2.5*Side,2.) : FVector(-2.,3.*Side,2.);
        Shift(Pose,Ref,Weapon.TransformVectorNoScale(Seat)*Weight*(1.-Aim),bRight);
    }
    if (HasHandguard(Design))
        PryorsLongGunContacts::Apply(Pose,Ref,Weapon,Design,Aim,bRight,bRaven,Weight);
    else
        PryorsPistolContacts::Apply(Pose,Ref,Weapon,Design,Aim,bRight,bRaven,Weight);

    // The free hand swings with the stride. Ease out only the excess lateral
    // bend, releasing this limit before the hand takes the fore-end.
    Aim=FMath::Max(Aim,Supported);
    if (Aim>=.25) return;
    const int32 Wrist=Ref.FindBoneIndex(bRight ? TEXT("hand_l") : TEXT("hand_r"));
    const int32 Thumb=Ref.FindBoneIndex(bRight ? TEXT("thumb_01_l") : TEXT("thumb_01_r"));
    const int32 Middle=Ref.FindBoneIndex(bRight ? TEXT("middle_01_l") : TEXT("middle_01_r"));
    if (!Pose.IsValidIndex(Wrist) || !Pose.IsValidIndex(Thumb) || !Pose.IsValidIndex(Middle)) return;
    const int32 Elbow=Ref.GetParentIndex(Wrist);
    const auto& Bind=Ref.GetRefBonePose();
    const FVector Axis=Bind[Wrist].GetLocation().GetSafeNormal();
    const FVector Normal=FVector::CrossProduct(Axis,Bind[Wrist].TransformVectorNoScale(Bind[Thumb].GetLocation())).GetSafeNormal();
    const int32 Meta=Ref.GetParentIndex(Middle);
    const FVector Finger=Meta==Wrist ? Bind[Middle].GetLocation() : Bind[Meta].TransformPosition(Bind[Middle].GetLocation());
    const FVector Neutral=Bind[Wrist].TransformVectorNoScale(Finger).GetSafeNormal();
    const FVector Plane=Pose[Elbow].TransformVectorNoScale(Normal);
    const FVector Along=Pose[Wrist].TransformVectorNoScale(Finger).GetSafeNormal();
    const double Deviation=FMath::Asin(FVector::DotProduct(Plane,Along))-FMath::Asin(FVector::DotProduct(Normal,Neutral));
    const double Excess=FMath::Abs(Deviation)-FMath::DegreesToRadians(17.);
    if (Excess<=0.) return;
    const double Correction=Excess*FMath::SmoothStep(0.,.20,Excess)*Weight*(1.-FMath::SmoothStep(0.,.25,Aim));
    const FVector Pivot=FVector::CrossProduct(Plane,Along).GetSafeNormal();
    if (!Pivot.IsNearlyZero()) TurnBranch(Pose,Ref,Wrist,FQuat(Pivot,FMath::Sign(Deviation)*Correction));
}
