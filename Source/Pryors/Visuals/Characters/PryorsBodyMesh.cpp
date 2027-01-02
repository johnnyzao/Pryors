#include "PryorsBodyMesh.h"
#include "PryorsBoxingPose.h"
#include "PryorsHideLocker.h"
#include "PryorsDumpster.h"
#include "PryorsStreet.h"
#include "PryorsLootGesture.h"
#include "PryorsSupportGrip.h"
#include "PryorsTrialFit.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsSoles.h"
#include "PryorsGesture10.inl"
#include "AnimationRuntime.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Engine/SkeletalMeshSocket.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/Skeleton.h"
#include "PryorsCharacter.h"
#include "PryorsReloadView.h"
#include "PryorsWeaponLevels.h"
#include "PryorsCylinderReload.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsCar.h"
#include "PryorsPassengerPose.h"
#include "PryorsBlockShop.h"
#include "PryorsImpactRules.h"
#include "PryorsRiseClip.h"
#include "PryorsSnortClip.h"
#include "PryorsMonstro.h"
#include "PryorsMedkit.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"

namespace
{
    namespace Capture
    {
        #include "PryorsMotionData.inl"

        // BVH axes converted to mesh space, tenths of cm and tenths of degrees.
        struct FTrack
        {
            double Hip, Sway, Pitch, Twist, ShoulderDelta;
            struct FLeg
            {
                FVector Foot;
                double ToePitch;
                FVector Knee;
                double Reach;
            } Legs[2];
        };

        template<int N>
        FTrack Read(const int16 (&Clip)[N][21],double Phase)
        {
            const double Frame=FMath::Clamp(Phase,0.,1.)*(N-1);
            const int32 A=FMath::Min(N-2,FMath::FloorToInt(Frame));
            const auto V=[&](int I){return FMath::Lerp(double(Clip[A][I]),double(Clip[A+1][I]),Frame-A)*.1;};
            const auto Leg=[&](int I)
            {
                return FTrack::FLeg{{V(I),V(I+1),V(I+2)},V(I+3),{V(I+4),V(I+5),V(I+6)},V(I+7)};
            };
            return {V(0),V(1),V(2),V(3),V(4),{Leg(5),Leg(13)}};
        }
    }

    struct FLimb
    {
        FName Upper, Lower, End;
        double Side;
    };

    const FLimb Legs[]={
        {TEXT("thigh_l"),TEXT("calf_l"),TEXT("foot_l"),1.},
        {TEXT("thigh_r"),TEXT("calf_r"),TEXT("foot_r"),-1.}
    };
    const FLimb Arms[]={
        {TEXT("upperarm_l"),TEXT("lowerarm_l"),TEXT("hand_l"),1.},
        {TEXT("upperarm_r"),TEXT("lowerarm_r"),TEXT("hand_r"),-1.}
    };

    // Weapon held low in the right hand, posed in Clay Graph on the Humanoit body (output/anim-clay).
    // The forearm leaves the pistol grip below the bore and on the inner side of the stock, as when
    // shooting, so the stock stays outside the forearm; the muzzle points down across the right shin.
    // Weapon is the mesh rotation in component space, Hand the wrist beside the pelvis, Bend the elbow.
    struct FCarry { FRotator Weapon; FVector Hand; FVector Bend; };
    const FCarry Carry{{-86.,90.,0.},{-31.5,4.7,2.3},{.155,-.965,-.212}};
    // Peak arm swing at full stride, in degrees about the shoulder.
    constexpr double CarrySwingDegrees=20.;

    // Right fingers closed round the pistol grip, the index along the frame: rotation of each finger
    // bone relative to hand_r, in component space.
    struct FGripFinger { const TCHAR* Bone; FQuat Rotation; };
    const FGripFinger GripFingers[]={
        {TEXT("index_01_r"),FQuat(-0.01763,-0.02686,-0.20833,0.97753)},
        {TEXT("index_02_r"),FQuat(-0.02017,0.03403,-0.54427,0.83798)},
        {TEXT("index_03_r"),FQuat(0.03222,-0.07491,0.75168,-0.65447)},
        {TEXT("middle_01_r"),FQuat(0.00275,-0.18432,0.73374,-0.65395)},
        {TEXT("middle_02_r"),FQuat(0.09251,-0.28011,0.95304,0.06847)},
        {TEXT("middle_03_r"),FQuat(0.13574,-0.28147,0.82209,0.47594)},
        {TEXT("ring_01_r"),FQuat(0.10443,0.14229,-0.68350,0.70829)},
        {TEXT("ring_02_r"),FQuat(-0.04192,-0.30705,0.94808,-0.07150)},
        {TEXT("ring_03_r"),FQuat(0.01275,-0.34969,0.88813,0.29796)},
        {TEXT("pinky_01_r"),FQuat(0.21308,0.09926,-0.67709,0.69735)},
        {TEXT("pinky_02_r"),FQuat(-0.14186,-0.31931,0.93548,-0.05279)},
        {TEXT("pinky_03_r"),FQuat(-0.07898,-0.38237,0.87820,0.27625)},
        {TEXT("thumb_01_r"),FQuat(-0.53253,0.30192,-0.09124,0.78545)},
        {TEXT("thumb_02_r"),FQuat(-0.57594,0.01732,-0.55622,0.59884)},
        {TEXT("thumb_03_r"),FQuat(0.45867,0.17360,0.80629,-0.33074)}};

    void TransformBranch(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Root,
        const FQuat& Rotation,const FVector& Target)
    {
        const FVector Origin=Pose[Root].GetLocation();
        for (int32 Bone=Root;Bone<Pose.Num();++Bone)
        {
            if (Bone!=Root && !Ref.BoneIsChildOf(Bone,Root)) continue;
            auto& Transform=Pose[Bone];
            Transform.SetLocation(Target+Rotation.RotateVector(Transform.GetLocation()-Origin));
            Transform.SetRotation((Rotation*Transform.GetRotation()).GetNormalized());
        }
    }

    // Desportiva 04. In mesh space +Y faces the road and +X is the driver's left.
    // Recline before aligning the face with the replicated seat anchor.
    void ReclineDriver(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref)
    {
        static const FName Chain[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),
            TEXT("neck_01"),TEXT("neck_02")};
        constexpr double Degrees[]={4.,4.,4.,-6.6,-5.4};
        int32 Bones[UE_ARRAY_COUNT(Chain)];
        for (int32 I=0;I<UE_ARRAY_COUNT(Chain);++I)
        {
            Bones[I]=Ref.FindBoneIndex(Chain[I]);
            if (!Pose.IsValidIndex(Bones[I])) return;
        }
        for (int32 I=0;I<UE_ARRAY_COUNT(Chain);++I)
            TransformBranch(Pose,Ref,Bones[I],FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Degrees[I])),
                Pose[Bones[I]].GetLocation());
    }

    // Preserve the toe curls while orienting the shoe.
    void OrientDriverShoe(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
        const FLimb& Limb,FName TipName,FVector Direction)
    {
        const int32 Joint=Ref.FindBoneIndex(Limb.End), Tip=Ref.FindBoneIndex(TipName), Lower=Ref.FindBoneIndex(Limb.Lower);
        if (!Pose.IsValidIndex(Joint) || !Pose.IsValidIndex(Tip) || !Pose.IsValidIndex(Lower)) return;
        const FVector Origin=Pose[Joint].GetLocation();
        const FVector Current=(Pose[Tip].GetLocation()-Origin).GetSafeNormal();
        const FVector Axis=(Origin-Pose[Lower].GetLocation()).GetSafeNormal();
        Direction.Normalize();
        if (Axis.IsNearlyZero() || Current.IsNearlyZero()) return;
        const double Angle=FMath::Acos(FVector::DotProduct(Axis,Direction));
        // The reference shoe points 68.5 degrees away from the shin.

        const double Limit=FMath::Clamp(Angle,FMath::DegreesToRadians(48.5),
            FMath::DegreesToRadians(118.5));
        if (Angle!=Limit)
        {
            const FVector Normal=FVector::CrossProduct(Axis,Direction).GetSafeNormal();
            if (Normal.IsNearlyZero()) return;
            Direction=FQuat(Normal,Limit).RotateVector(Axis);
        }
        TransformBranch(Pose,Ref,Joint,FQuat::FindBetweenNormals(Current,Direction),Origin);
    }

    // MM_Idle leans forward and to one side. Keep the approved hip offset
    // under the face while leaving the head orientation and spine length intact.
    void CentreDriver(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
        const FVector& Face,const FVector& Pelvis,double Scale,bool bRider)
    {
        const int32 Back=Ref.FindBoneIndex(TEXT("spine_01")), Neck=Ref.FindBoneIndex(TEXT("neck_01"));
        if (!Pose.IsValidIndex(Back) || !Pose.IsValidIndex(Neck)) return;
        const FVector Current=Pose[Neck].GetLocation()-Pose[Back].GetLocation();
        FVector Target=Current+Pelvis-Face+FVector(0,bRider ? 25.5 : -7.*Scale,0);
        const double HeightSq=Current.SizeSquared()-Target.SizeSquared2D();
        if (HeightSq<=0.) return;
        Target.Z=FMath::Sqrt(HeightSq);
        const FQuat Turn=FQuat::FindBetweenVectors(Current,Target);
        if (Turn.GetAngle()>FMath::DegreesToRadians(bRider ? 35. : 16.)) return;
        TransformBranch(Pose,Ref,Back,Turn,Pose[Back].GetLocation());
        TransformBranch(Pose,Ref,Neck,Turn.Inverse(),Pose[Neck].GetLocation());
    }

    // Additive rider layer in mesh space (+X left, +Y forward). The saddle,
    // handles and pegs stay in bike space while the chest follows the bend.
    struct FRiderLift
    {
        double Height=0., Pull=0., Catch=0., Impact=0.;
    };

    void LayerRider(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Hips,
                    const APryorsCar& Bike,double Scale,const FRiderLift& Lift)
    {
        const double Pace=FMath::SmoothStep(180.,2450.,double(Bike.Speed));
        const double Bank=FMath::Clamp(double(Bike.RiderBank()),-50.,50.);
        const double Load=FMath::Clamp(-double(Bike.RiderPitch())/1.5,-1.,1.);
        // Follow the filtered chassis roll, including the return through centre.
        const double Deep=FMath::SmoothStep(30.,48.,FMath::Abs(Bank));
        const double Side=Bank/(44.+6.*Deep);
        const bool Touring=Bike.FleetIndex()==8;
        const double Fast=FMath::SmoothStep(1350.,2900.,double(Bike.Speed));
        const double Fold=Fast*(Touring ? 10. : 8.)*(1.-.24*FMath::Max(0.,Load));
        const double Tuck=(Touring ? 9. : 6.)*Pace+3.*Load;
        const double Inside=((Touring ? 5. : 3.8)+2.5*Deep)*Side;
        const double Look=Side*(10.-2.*Deep);
        // The frame already pitches 24 degrees. Slide back during lift, follow the
        // tank with the chest and flex the upper body as the front settles.
        const double Brace=(Touring ? 7. : 6.)*Lift.Height*(1.-.65*Fast)
            -3.*Lift.Pull+3.*Lift.Catch+2.6*Lift.Impact;
        const double Balance=.52*Brace;
        const double Shift=(Touring ? 3.8 : 3.2)*Lift.Height+1.6*Lift.Pull;
        // Hinge over the saddle before solving the four fixed contact points.
        const FQuat Hinge=FQuat(FVector::RightVector,FMath::DegreesToRadians(-Side*(2.+2.*Deep)))*
            FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-Fold-.48*Brace));
        TransformBranch(Pose,Ref,Hips,Hinge,
            Pose[Hips].GetLocation()+FVector(-Side*(3.4+2.7*Deep),Load*.9-.16*Fold-Shift,-.6*Deep-.1*Fold-1.1*Lift.Catch-1.25*Lift.Impact)*Scale);
        const auto Rotate=[&](FName Name,double Tilt,double Roll,double Yaw)
        {
            const int32 Joint=Ref.FindBoneIndex(Name);
            if (!Pose.IsValidIndex(Joint)) return;
            const FQuat Delta=FQuat(FVector::UpVector,FMath::DegreesToRadians(Yaw))*
                FQuat(FVector::RightVector,FMath::DegreesToRadians(-Roll))*
                FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-Tilt));
            TransformBranch(Pose,Ref,Joint,Delta,Pose[Joint].GetLocation());
        };
        // Follow the moving outer grip with the shoulder girdle, keeping the hips planted.
        const auto* Bar=Bike.RiderBar();
        const double Steer=Bar ? Bar->GetRelativeRotation().Yaw : 0.;
        const double ReachTurn=Steer*FMath::SmoothStep(2.,16.,FMath::Abs(Steer));
        const double ReachFold=.008*ReachTurn*ReachTurn;
        Rotate(TEXT("spine_01"),16.+Tuck*.32+ReachFold+.32*Balance,Inside*.3-.32*ReachTurn,.10*ReachTurn);
        Rotate(TEXT("spine_03"),Tuck*.38+.38*Balance,Inside*.4-.17*ReachTurn,Look*.12+.22*ReachTurn);
        Rotate(TEXT("spine_05"),Tuck*.30+.30*Balance,Inside*.3,Look*.18+.21*ReachTurn);
        // Keep the horizon readable without exceeding the neck bend budget.
        const double Sight=20.*Lift.Height-Brace;
        const double Counter=-Side*(5.6-2.6*Deep);
        Rotate(TEXT("neck_01"),-Tuck*.49-4.-13.6+.55*Sight,Counter*.55+.25*ReachTurn,Look*.38-.17*ReachTurn);
        Rotate(TEXT("head"),-Tuck*.36-.28*Fold+.45*Sight,Counter*.45+.18*ReachTurn,Look*.32-.12*ReachTurn);
    }

    struct FWheelGrip
    {
        FVector Contact,Out,Normal,Up;
        double TubeRadius,ElbowWidth;
        bool bHandlebar=false;
        double SteerDegrees=0.;
    };

    FWheelGrip WheelGrip(int32 Model,double Input,double Side,double Pitch,double Speed,const UStaticMeshComponent* Bar)
    {
        const auto Fit=PryorsDrivingPose::Fit(Model);
        if (PryorsDrivingPose::IsRider(Model))
        {
            // Firm 04: place the heel of the palm above the rubber in sleeve coordinates.
            const FVector Root(Side*25.07,50.6-Fit.X,APryorsCharacter::SeatMeshHeight+39.24-Fit.Z);
            const FVector Across=FVector(-Side*20.01,7.935,.345).GetSafeNormal();
            const FVector Ahead=FVector::VectorPlaneProject(FVector(Side*.36734,.92861,-.05233),Across).GetSafeNormal();
            const FVector Up=(Ahead^Across)*Side;
            const double Tilt=FMath::DegreesToRadians(8.95);
            const FVector Wrist=-Across*12.85-Ahead*8.15+Up*(3.68+8.15*FMath::Sin(Tilt));
            const FVector Forward=FQuat(Across,Side*Tilt).RotateVector(Ahead);
            const FVector Outside=(Forward^Across).GetSafeNormal()*Side;
            // Rotate the wrist and closed glove around the actual tube, never the palm centre.
            // Negative mesh X is the throttle hand. Pitch is already damped on both peers.
            const double Drive=FMath::Clamp(Pitch/.55,-1.,1.);
            // Roll both palms around the sleeve as the shoulders lower over the tank.
            const double Tuck=FMath::SmoothStep(1350.,2900.,Speed);
            // Ease off the throttle roll when the right grip comes back under braking.
            const double Close=Bar ? FMath::SmoothStep(4.,17.,Bar->GetRelativeRotation().Yaw) : 0.;
            const double Throttle=Drive<0. ? Drive*(1.-.86*Close) : Drive;
            const double Twist=(Side<0. ? 8.*Throttle : -2.*FMath::Min(0.,Drive))
                -Side*(Model==8 ? 15. : 10.)*Tuck;
            const FQuat Roll(Across,FMath::DegreesToRadians(Twist));
            if (Bar)
            {
                const FVector Pivot(0,Bar->GetRelativeLocation().X-Fit.X,Root.Z);
                const FQuat Turn=Bar->GetRelativeRotation().Quaternion();
                // Let the inside wrist pivot around the sleeve as the elbow opens.
                const double Yaw=Bar->GetRelativeRotation().Yaw;
                const double Inside=FMath::SmoothStep(4.,20.,-Side*Yaw);
                const FVector Sleeve=-Across*(12.85+1.4*Inside);
                const FQuat Relax(FVector::UpVector,FMath::DegreesToRadians(Side*9.*Inside));
                const FQuat Hand=Turn*Relax*Roll;
                return {Pivot+Turn.RotateVector(Root-Pivot+Sleeve)+Hand.RotateVector(Wrist+Across*12.85),
                    Hand.RotateVector(Outside),Hand.RotateVector(Forward),Hand.RotateVector(Across),
                    Fit.TubeRadius,0.,true,Bar->GetRelativeRotation().Yaw};
            }
            return {Root+Roll.RotateVector(Wrist),Roll.RotateVector(Outside),
                Roll.RotateVector(Forward),Across,Fit.TubeRadius,0.,true};
        }
        const double Tilt=FMath::DegreesToRadians(PryorsDrivingPose::WheelTilt(Model));
        const FVector Axle(FMath::Cos(Tilt),0,FMath::Sin(Tilt));
        // Grip above the spoke junctions, at symmetric points on the rim.
        const FQuat Turn=PryorsDrivingPose::WheelRotation(Model,Input)*
            FQuat(Axle,FMath::DegreesToRadians(-16.*Side));
        const auto Rotate=[&](FVector Local)
        {
            const FVector Car=Turn.RotateVector(Local);
            return FVector(-Car.Y,Car.X,Car.Z);
        };
        // The face and the wheel share the same chassis Y. Convert the rim
        // centre once, then rotate the two grip radii about its axle.
        const FVector Centre(0,Fit.RimX-Fit.X,APryorsCharacter::SeatMeshHeight+Fit.RimZ-Fit.Z);
        const FVector Out=Rotate(FVector(0,-Side,0));
        return {Centre+Out*PryorsDrivingPose::Radius(Model),Out,
            Rotate(FVector(FMath::Cos(Tilt),0,FMath::Sin(Tilt))),
            Rotate(FVector(-FMath::Sin(Tilt),0,FMath::Cos(Tilt))),Fit.TubeRadius,Model==7 ? 19. : 24.};
    }

    void CloseWheelGrip(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
        int32 I,const FVector& Forward,const FVector& Across,const FVector& In)
    {
        // Absolute phalanx directions in the palm plane. The short fifth
        // finger curls earlier, the thumb opposes the other four from inside.
        static const struct FDigit { FName Bones[2][3]; double Curl[3]; } Digits[]={
            {{{TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l")},
              {TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r")}}, {67.,148.,198.}},
            {{{TEXT("middle_01_l"),TEXT("middle_02_l"),TEXT("middle_03_l")},
              {TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r")}}, {71.,153.,203.}},
            {{{TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l")},
              {TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r")}}, {64.,145.,195.}},
            {{{TEXT("pinky_01_l"),TEXT("pinky_02_l"),TEXT("pinky_03_l")},
              {TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")}}, {51.,130.,185.}}
        };
        const auto Align=[&](int32 Bone,const FVector& Dir)
        {
            if (!Pose.IsValidIndex(Bone)) return;
            const FVector Axis=Pose[Bone].GetRotation().GetAxisX()*Arms[I].Side;
            TransformBranch(Pose,Ref,Bone,FQuat::FindBetweenNormals(Axis,Dir),Pose[Bone].GetLocation());
        };
        for (const auto& Digit:Digits)
            for (int32 J=0;J<3;++J)
            {
                const double Angle=FMath::DegreesToRadians(Digit.Curl[J]);
                Align(Ref.FindBoneIndex(Digit.Bones[I][J]),Forward*FMath::Cos(Angle)+In*FMath::Sin(Angle));
            }
        Align(Ref.FindBoneIndex(I==0 ? TEXT("thumb_01_l") : TEXT("thumb_01_r")),
            (Forward*.61+Across*.48+In*.63).GetSafeNormal());
        Align(Ref.FindBoneIndex(I==0 ? TEXT("thumb_02_l") : TEXT("thumb_02_r")),
            (Forward*.74-Across*.12+In*.66).GetSafeNormal());
        Align(Ref.FindBoneIndex(I==0 ? TEXT("thumb_03_l") : TEXT("thumb_03_r")),
            (Forward*.94-Across*.30+In*.15).GetSafeNormal());
    }

    // Gesture 07. The capture script uses Python Rotator(roll, pitch, yaw).
    void ApplyGesture07(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,
        double Idle,double IdlePhase,double Run,double Stride)
    {
        static const FName Bones[]={TEXT("spine_03"),TEXT("spine_05"),TEXT("neck_01"),
            TEXT("clavicle_l"),TEXT("clavicle_r")};
        constexpr double Delay[]={0.,.35,.7,1.,1.};
        for (int32 I=0;I<UE_ARRAY_COUNT(Bones);++I)
        {
            const int32 Index=Ref.FindBoneIndex(Bones[I]);
            if (!Pose.IsValidIndex(Index)) continue;
            const double IdleWave=2.*UE_DOUBLE_PI*(IdlePhase-.10*Delay[I]);
            const double RunWave=2.*UE_DOUBLE_PI*(Stride-.25*Delay[I]);
            const double Turn=Idle*3.*FMath::Sin(IdleWave)+Run*18.*FMath::Sin(RunWave);
            const double Sway=Idle*FMath::Cos(IdleWave)+Run*3.*FMath::Cos(RunWave);
            const double Lean=Idle*6.*(1.+.45*FMath::Sin(2.*IdleWave))+Run*5.*(1.+.45*FMath::Sin(2.*RunWave));
            const FRotator Offsets[]={{Sway,Lean,Turn},{-.25*Sway,.4*Lean,.32*Turn},
                {-.65*Sway,-Lean,-.78*Turn},{-.4*Turn,Sway,0.},{.4*Turn,-Sway,0.}};
            const FQuat Bone=Pose[Index].GetRotation();
            TransformBranch(Pose,Ref,Index,Bone*Offsets[I].Quaternion()*Bone.Inverse(),Pose[Index].GetLocation());
        }
    }

    // Rounded shoe and outsole in the same bind space as PryorsRunnerAppearance::BuildLeg.
    double ShoeClearance(const USkeletalMesh& Mesh,const FTransform& Bind,int32 Toe,const FQuat& Orientation)
    {
        if (Mesh.GetFName()==PryorsStreet::RavenMeshName)
        {
            const FVector Up=Orientation.UnrotateVector(FVector::UpVector);
            double Support=-DBL_MAX;
            for (const FVector& Point:PryorsSoles::ForFoot(Bind.GetLocation().X>0 ? 0 : 1))
                Support=FMath::Max(Support,FVector::DotProduct(Up,Bind.GetLocation()-Point));
            return Support;
        }
        const auto Bounds=Mesh.GetImportedBounds();
        const double Scale=FMath::Clamp(Bounds.BoxExtent.Z/91.,.86,1.15);
        const FVector Ball=FAnimationRuntime::GetComponentSpaceTransformRefPose(Mesh.GetRefSkeleton(),Toe).GetLocation();
        FVector Offset=(Ball-Bind.GetLocation())*.63;
        Offset.Z=Bounds.Origin.Z-Bounds.BoxExtent.Z-Bind.GetLocation().Z;
        const FVector Up=Orientation.UnrotateVector(FVector::UpVector);
        const auto Bottom=[&](double Height,FVector Extent)
        {
            return Scale*(FVector::DotProduct(Up.GetAbs(),Extent)-Height*Up.Z)-FVector::DotProduct(Up,Offset);
        };
        return FMath::Max(Bottom(6.6,{6.55,12.75,5.7}),Bottom(2.,{6.9,13.2,1.95}));
    }

    template<class TMemory>
    void Reach(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FLimb& Limb,
        const FVector& Target,const FVector& Bend,float Weight,double SupportZ,double Contact,TMemory& History,double MaxTravel,bool bArm=false,
        int32 CarryDesign=INDEX_NONE)
    {
        const int32 Top=Ref.FindBoneIndex(Limb.Upper), Mid=Ref.FindBoneIndex(Limb.Lower), End=Ref.FindBoneIndex(Limb.End);
        if (Top<0 || Mid<0 || End<0 || End>=Pose.Num() || Weight<=0) return;
        const FVector Origin=Pose[Top].GetLocation();
        const FVector Upper=Pose[Mid].GetLocation()-Origin;
        const FVector Lower=Pose[End].GetLocation()-Pose[Mid].GetLocation();
        const double A=Upper.Size(), B=Lower.Size();
        const FVector Goal=Target-Origin;
        const double Length=Goal.Size();
        if (A<1. || B<1. || Length<1.) return;
        const FVector Axis=Goal/Length;
        FVector Pole=FVector::VectorPlaneProject(Bend,Axis).GetSafeNormal();
        if (Pole.IsNearlyZero()) Pole=FVector::VectorPlaneProject(Upper,Axis).GetSafeNormal();
        if (Pole.IsNearlyZero()) return;

        const double Distance=FMath::Clamp(Length,FMath::Abs(A-B)+.02,A+B-.02);
        const double Along=(A*A-B*B+Distance*Distance)/(2.*Distance);
        // The middle joint can move on a circle without stretching either segment.
        // Start on the animated side of that circle, then load the contact on landing.
        const FVector Animated=FVector::VectorPlaneProject(Upper,Axis).GetSafeNormal();
        // Turn about the limb from the animated bend towards the pole. A straight blend of two nearly opposite
        // directions passes through zero and flips the elbow half a turn in one frame.
        if (!Animated.IsNearlyZero())
        {
            const double Turn=FMath::Atan2(FVector::DotProduct(Axis,FVector::CrossProduct(Animated,Pole)),FVector::DotProduct(Animated,Pole));
            Pole=FQuat(Axis,Turn*FMath::SmoothStep(0.,.85,double(Weight))).RotateVector(Animated);
        }
        const double Radius=FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
        const FVector Centre=Origin+Axis*Along;
        const FVector Vertical=FVector::VectorPlaneProject(FVector::UpVector,Axis);
        const double Span=Vertical.Size()*Radius;
        if (Span>.01)
        {
            const FVector Up=Vertical.GetSafeNormal();
            const FVector Across=FVector::CrossProduct(Axis,Up);
            const double Height=FVector::DotProduct(Pole,Up);
            const double Rest=FMath::Clamp((SupportZ-Centre.Z)/Span,-1.,1.);
            const double Z=FMath::Lerp(Height,Rest,Contact);
            // The same wrist height admits two elbow locations. Keep the outside solution
            // under load instead of switching across the chest when the pole crosses zero.
            const double Sign=FVector::DotProduct(Across,Pole)>=0. ? 1. : -1.;
            const double Side=bArm && Contact>.01 ? Limb.Side : Sign;
            Pole=Up*Z+Across*(Side*FMath::Sqrt(FMath::Max(0.,1.-Z*Z)));
        }
        // Follow the bend around the reachable circle. This leaves the end effector and
        // both bone lengths intact, including while pushing up from the floor.
        if (History.bValid && Radius>1. && MaxTravel>0.)
        {
            const FVector Previous=FVector::VectorPlaneProject(History.Point-Centre,Axis).GetSafeNormal();
            if (!Previous.IsNearlyZero())
            {
                const double Angle=FMath::Atan2(FVector::DotProduct(Axis,FVector::CrossProduct(Previous,Pole)),
                    FVector::DotProduct(Previous,Pole));
                const double Limit=MaxTravel/Radius;
                if (FMath::Abs(Angle)>Limit)
                    Pole=FQuat(Axis,FMath::Clamp(Angle,-Limit,Limit)).RotateVector(Previous);
            }
        }
        const FVector Knee=Centre+Pole*Radius;
        History.Point=Knee;
        History.bValid=MaxTravel>0.;
        TransformBranch(Pose,Ref,Top,FQuat::FindBetweenVectors(Upper,Knee-Origin),Origin);
        const FVector Calf=Pose[End].GetLocation()-Pose[Mid].GetLocation();
        const FVector LowerGoal=Origin+Axis*Distance-Knee;
        FQuat LowerTurn=FQuat::FindBetweenVectors(Calf,LowerGoal);
        if (CarryDesign!=INDEX_NONE)
        {
            // Solve the hinge before seating the hand. Locomotion must not feed its
            // alternating arm swing into the wrist of a stationary grip.
            const double Roll=CarryDesign==4 ? -44. : WeaponDesigns::IsPistol(CarryDesign) ? -12. : -21.;
            const FQuat Current=Pose[Mid].GetRotation();
            LowerTurn=PryorsSupportGrip::ElbowFrame(Ref,End,Knee-Origin,LowerGoal,LowerTurn*Current,Roll,
                FMath::SmoothStep(.25,1.,double(Weight)))*Current.Inverse();
        }
        TransformBranch(Pose,Ref,Mid,LowerTurn.GetNormalized(),Pose[Mid].GetLocation());
    }

    void AlignSeatedPalm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 I,
        FVector Forward,FVector Across,const FVector* RimOutside=nullptr)
    {
        const auto& Arm=Arms[I];
        const int32 Wrist=Ref.FindBoneIndex(Arm.End),Elbow=Ref.FindBoneIndex(Arm.Lower);
        const int32 Shoulder=Ref.FindBoneIndex(Arm.Upper);
        if (!Pose.IsValidIndex(Wrist) || !Pose.IsValidIndex(Elbow) || !Pose.IsValidIndex(Shoulder)) return;
        const int32 Middle=Ref.FindBoneIndex(I==0 ? TEXT("middle_01_l") : TEXT("middle_01_r"));
        const int32 Index=Ref.FindBoneIndex(I==0 ? TEXT("index_01_l") : TEXT("index_01_r"));
        const int32 Pinky=Ref.FindBoneIndex(I==0 ? TEXT("pinky_01_l") : TEXT("pinky_01_r"));
        if (!Pose.IsValidIndex(Middle) || !Pose.IsValidIndex(Index) || !Pose.IsValidIndex(Pinky)) return;
        const FVector Origin=Pose[Wrist].GetLocation();
        const FVector Aim=Pose[Middle].GetLocation()-Origin;
        const FVector Span=Pose[Index].GetLocation()-Pose[Pinky].GetLocation();
        const FQuat Palm=FRotationMatrix::MakeFromXY(Aim,Span).ToQuat();
        const FVector Axis=(Origin-Pose[Elbow].GetLocation()).GetSafeNormal();
        const FVector Neutral=FVector::VectorPlaneProject(Pose[Shoulder].GetLocation()-Pose[Elbow].GetLocation(),Axis).GetSafeNormal();
        const FVector Thumb=FVector::VectorPlaneProject(Across,Axis).GetSafeNormal();
        if (!RimOutside)
        {
            // Keep the fingers along the thigh, with the thumb towards
            // the other knee. Limit lateral deviation relative to the arm.
            const double Deviation=FMath::Asin(FMath::Clamp(Forward|Thumb,-1.,1.));
            const FVector Sagittal=FVector::VectorPlaneProject(Forward,Thumb).GetSafeNormal();
            const double Bend=FMath::Atan2(Thumb|(Axis^Sagittal),Axis|Sagittal);
            const double SideAngle=FMath::Clamp(Deviation,-FMath::DegreesToRadians(24.),FMath::DegreesToRadians(24.));
            const FVector Pitch=FQuat(Thumb,FMath::Clamp(Bend,-1.15,1.15)).RotateVector(Axis);
            Forward=Pitch*FMath::Cos(SideAngle)+Thumb*FMath::Sin(SideAngle);
            Across=Thumb;
        }
        const double Roll=FMath::Atan2(Axis|(Neutral^Thumb),Neutral|Thumb);
        const double MaxRoll=FMath::DegreesToRadians(95.);
        const FQuat Limit(Axis,FMath::Clamp(Roll,-MaxRoll,MaxRoll)-Roll);
        Forward=Limit.RotateVector(Forward);
        Across=Limit.RotateVector(Across);
        const FQuat Desired=FRotationMatrix::MakeFromXY(Forward,Across).ToQuat();
        const FQuat Rotate=(Desired*Palm.Inverse()).GetNormalized();
        // The twist bones are siblings of the wrist, one and two thirds
        // down the forearm. Share only axial roll, never the wrist bend.
        const FVector Before=FVector::VectorPlaneProject(Palm.GetAxisY(),Axis).GetSafeNormal();
        const FVector After=Limit.RotateVector(Thumb);
        const double Twist=FMath::Clamp(FMath::Atan2(Axis|(Before^After),Before|After),-MaxRoll,MaxRoll);
        static const FName Twists[2][2]={
            {TEXT("lowerarm_twist_02_l"),TEXT("lowerarm_twist_01_l")},
            {TEXT("lowerarm_twist_02_r"),TEXT("lowerarm_twist_01_r")}};
        for (int32 J=0;J<2;++J)
        {
            const int32 Bone=Ref.FindBoneIndex(Twists[I][J]);
            if (Pose.IsValidIndex(Bone))
                TransformBranch(Pose,Ref,Bone,FQuat(Axis,Twist*(J+1)/3.),Pose[Bone].GetLocation());
        }
        TransformBranch(Pose,Ref,Wrist,Rotate,Origin);
        if (RimOutside) CloseWheelGrip(Pose,Ref,I,Forward,Across,Limit.RotateVector(-*RimOutside));
    }

    template<class TMemory>
    void HoldWheel(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 I,
        const FWheelGrip& Grip,double Scale,const FRiderLift& Action)
    {
        const auto& Arm=Arms[I];
        const int32 Wrist=Ref.FindBoneIndex(Arm.End),Elbow=Ref.FindBoneIndex(Arm.Lower);
        const int32 Collar=Ref.FindBoneIndex(I==0 ? TEXT("clavicle_l") : TEXT("clavicle_r"));
        const int32 Shoulder=Ref.FindBoneIndex(Arm.Upper);
        if (!Pose.IsValidIndex(Wrist) || !Pose.IsValidIndex(Elbow) || !Pose.IsValidIndex(Shoulder)) return;
        // The standing idle pulls one shoulder back. Protract the collar
        // towards the wheel and let it rise slightly with the higher hand.
        if (Pose.IsValidIndex(Collar))
        {
            const FVector Pivot=Pose[Collar].GetLocation();
            const FVector Rest=Pose[Shoulder].GetLocation()-Pivot;
            FVector Lift(Arm.Side,.29,-.10+.15*Grip.Out.Z);
            if (Grip.bHandlebar)
            {
                Lift.Y+=.10*Action.Pull-.12*Action.Height-.14*Action.Catch;
                Lift.Z-=.07*Action.Catch;
                Lift=FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-16.)).RotateVector(Lift);
                Lift=FQuat(FVector::UpVector,FMath::DegreesToRadians(.72*Grip.SteerDegrees)).RotateVector(Lift);
            }
            TransformBranch(Pose,Ref,Collar,FQuat::FindBetweenVectors(Rest,Lift),Pivot);
        }
        if (Grip.bHandlebar)
        {
            // The saddle shifts with bank, but the grip must stay fixed in bike space.
            const FVector A=Pose[Shoulder].GetLocation(),E=Pose[Elbow].GetLocation();
            const double Upper=(E-A).Size(),Lower=(Pose[Wrist].GetLocation()-E).Size();
            const FVector Delta=Grip.Contact-A;
            const double Distance=FMath::Max(Delta.Size(),.01);
            const FVector Axis=Delta/Distance;
            const double Along=(Upper*Upper-Lower*Lower+Distance*Distance)/(2.*Distance);
            const double Radius=FMath::Sqrt(FMath::Max(0.,Upper*Upper-Along*Along));
            // Follow the approved forearm direction on the reachable elbow circle.
            // Keep the outside solution and limit side bend during banking.
            const FVector Rest=Arm.Side>0. ? FVector(-9.35,-25.55,1.57) : FVector(8.99,-25.51,3.35);
            const FQuat Follow(FVector::UpVector,FMath::DegreesToRadians(.8*Grip.SteerDegrees));
            const double Inside=FMath::SmoothStep(3.,19.,-Arm.Side*Grip.SteerDegrees);
            // Keep the glove on its sleeve and steer the elbow around the reachable circle.
            const double Flare=1.8*Action.Height+1.6*Action.Catch;
            const FVector Open=Follow.RotateVector(Rest)+FVector(Arm.Side*(16.*Inside+Flare),0.,2.*Action.Pull-2.*Action.Catch);
            const FVector Preferred=FVector::VectorPlaneProject(Open,Axis).GetSafeNormal();
            FVector Pole=Preferred;
            const FVector CentreToWrist=Delta-Axis*Along;
            const double Limit=Lower*FMath::Sin(FMath::DegreesToRadians(10.+4.*Inside));
            const double SideBend=(CentreToWrist-Pole*Radius)|Grip.Up;
            const FVector Lateral=FVector::VectorPlaneProject(Grip.Up,Axis);
            const double Span=Radius*Lateral.Size();
            if (FMath::Abs(SideBend)>Limit && Span>.001)
            {
                const FVector Unit=Lateral.GetSafeNormal();
                const double U=FMath::Clamp(((CentreToWrist|Grip.Up)-FMath::Sign(SideBend)*Limit)/Span,-1.,1.);
                Pole=Unit*U+FVector::VectorPlaneProject(Preferred,Unit).GetSafeNormal()*FMath::Sqrt(1.-U*U);
            }
            TMemory Memory;
            Reach(Pose,Ref,Arm,Grip.Contact,Pole,1.f,0.,0.,Memory,0.,true);
            AlignSeatedPalm(Pose,Ref,I,Grip.Normal,Grip.Up,&Grip.Out);
            return;
        }
        // Oppose the thumb around the tube. Rotate the palm into the rim
        // rather than forcing the elbow to compensate for the wheel tilt.
        const double Wrap=FMath::DegreesToRadians(12.);
        const FVector Normal=Grip.Normal*FMath::Cos(Wrap)-Grip.Out*FMath::Sin(Wrap);
        const FVector Outside=Grip.Out*FMath::Cos(Wrap)+Grip.Normal*FMath::Sin(Wrap);
        const FVector OriginArm=Pose[Shoulder].GetLocation();
        const double UpperLength=FVector::Distance(OriginArm,Pose[Elbow].GetLocation());
        const double LowerLength=FVector::Distance(Pose[Wrist].GetLocation(),Pose[Elbow].GetLocation());
        const FVector Lateral(Arm.Side,0.,0.);
        FVector Target,Pole;
        FVector Forward=Normal,Across=Grip.Up;
        // Solve for the wrist behind the knuckles, then pitch the palm
        // along the rim to keep radial/ulnar deviation within 25 degrees.
        double Pitch=FMath::DegreesToRadians(8.);
        for (int32 Pass=0;Pass<5;++Pass)
        {
            Forward=Normal*FMath::Cos(Pitch)+Grip.Up*FMath::Sin(Pitch);
            Across=Grip.Up*FMath::Cos(Pitch)-Normal*FMath::Sin(Pitch);
            Target=Grip.Contact+Outside*(Grip.TubeRadius+2.7*Scale)-Forward*(7.7*Scale);
            // Intersect the elbow's reachable circle with a lateral plane
            // inside the door. Choose the lower branch, away from the glass.
            const FVector Goal=Target-OriginArm;
            const double H=FMath::Clamp(Goal.Size(),FMath::Abs(UpperLength-LowerLength)+.02,UpperLength+LowerLength-.02);
            const FVector D=Goal.GetSafeNormal();
            const double Along=(UpperLength*UpperLength-LowerLength*LowerLength+H*H)/(2.*H);
            const FVector Centre=OriginArm+D*Along;
            const double Arc=FMath::Sqrt(FMath::Max(0.,UpperLength*UpperLength-Along*Along));
            const FVector Horizontal=FVector::VectorPlaneProject(Lateral,D);
            const FVector SideAxis=Horizontal.GetSafeNormal();
            const FVector Lower=FVector::VectorPlaneProject(FVector::VectorPlaneProject(-FVector::UpVector,D),SideAxis).GetSafeNormal();
            const double U=FMath::Clamp((Grip.ElbowWidth-(Centre|Lateral))/FMath::Max(.01,Arc*Horizontal.Size()),-.95,.95);
            Pole=SideAxis*U+Lower*FMath::Sqrt(1.-U*U);
            const FVector Forearm=Target-(Centre+Pole*Arc);
            const double Angle=FMath::Atan2(Forearm|Grip.Up,Forearm|Normal);
            Pitch=FMath::Min(FMath::DegreesToRadians(68.),
                Angle-FMath::Clamp(Angle,-FMath::DegreesToRadians(18.),FMath::DegreesToRadians(18.)));
        }
        TMemory Memory;
        Reach(Pose,Ref,Arm,Target,Pole,1.f,0.,0.,Memory,0.,true);
        AlignSeatedPalm(Pose,Ref,I,Forward,Across,&Outside);
    }
}

#include "PryorsFootFloor.inl"
#include "PryorsSurrender.inl"
#include "PryorsConsumePose.inl"
#include "PryorsDownPose.inl"
#include "PryorsDownRules.h"
#include "PryorsTradeRules.h"
#include "PryorsConsume.h"
#include "PryorsDownClip.inl"

namespace
{
    struct FDownRig
    {
        TArray<FTransform> Bind;
        PryorsDownPose::FBones Bones;
        double Scale=1.;
    };

    const FDownRig* DownRig(const USkeletalMesh* Mesh)
    {
        if (!Mesh) return nullptr;
        static TMap<FObjectKey,FDownRig> Cache;
        FDownRig* Rig=Cache.Find(FObjectKey(Mesh));
        if (!Rig)
        {
            Rig=&Cache.Add(FObjectKey(Mesh));
            const auto& Ref=Mesh->GetRefSkeleton();
            Rig->Bones=PryorsDownPose::Find(Ref);
            PryorsDownPose::BindPose(Ref,Rig->Bind);
            if (Rig->Bones.bValid)
                Rig->Scale=FMath::Clamp(Ref.GetRefBonePose()[Rig->Bones.Pelvis].GetTranslation().Size()/91.,.85,1.15);
        }
        return Rig->Bones.bValid ? Rig : nullptr;
    }

    FVector BodyPoint(const USkeletalMeshComponent& Body,double Turned,const FVector& World)
    {
        return FQuat(FVector::UpVector,FMath::DegreesToRadians(-Turned)).RotateVector(Body.GetComponentTransform().InverseTransformPosition(World));
    }
}

namespace
{
    // State of the Downed clips (PryorsDownClip) that the body keeps between frames. Held here,
    // keyed by component, so the class layout stays as it is.
    struct FDownClipState
    {
        double RiseLength=0.;         // The patient's stand-up clip, 0 when none
        bool bRiseHelped=false;       // With the squad mate's hand (levantar) or alone (erguer)
        double DownTurned=0.;         // The body's turn while it lay on the floor
        double HelpRiseStart=-100.;   // The helper's finish beside the patient
        FVector HelperPlace=FVector::ZeroVector; // Where the helper stands from the patient, for this pair
        bool bLow=false;              // The helper started crouched and stays crouched
        int32 HeldDesign=INDEX_NONE;  // The weapon chosen when the crouched helper finished
        double Sit=0.;                // The knocked body: 0 on all fours, 1 sitting on the heels
        FTransform PatientFrame;      // World frame of the patient's body, held for the helper's stand-up
        TWeakObjectPtr<const APryorsCharacter> CameraPartner;
        double ReviveAt=-1.;          // Helper: the revive clip's time last frame, -1 when not reviving
        double AssistedAt=0.;         // Hold the last contact while a cancelled rescue blends out.
        float Still=1.f;              // Recovery can yield to movement only once.
        bool bLeaving=false;
        bool bInjecting=false;
        double ReleaseAt=-100.;
        double ArmSample=-100.;
        TArray<FTransform> ReleasePose;
        double Owns=0.;               // How much a clip owns the body; the eyes follow its head
    };

    FDownClipState& ClipState(const UPryorsBodyMesh* Body)
    {
        static TMap<FObjectKey,FDownClipState> States;
        return States.FindOrAdd(FObjectKey(Body));
    }

    // World frame of a body as the clips see it: +Y front, +X its left, floor at Z=0.
    FTransform BodyFrame(const USkeletalMeshComponent& Mesh,double Turned)
    {
        return FTransform(FQuat(FVector::UpVector,FMath::DegreesToRadians(Turned)))*Mesh.GetComponentTransform();
    }

    FTransform PatientFrameOf(const APryorsCharacter& Patient)
    {
        const auto* Mesh=Cast<UPryorsBodyMesh>(Patient.GetMesh());
        return Mesh ? BodyFrame(*Mesh,Mesh->ShownTurn()) : Patient.GetActorTransform();
    }

    // The helper's frame in the study: beside the patient's right shoulder, facing them.
    FTransform HelperFrame(const FDownClipState& St)
    {
        using namespace PryorsDownClip;
        return FTransform(FQuat(FVector::UpVector,FMath::DegreesToRadians(HelperYaw)),St.HelperPlace)*St.PatientFrame;
    }

    // The helper's finish is on screen. The crouched one lasts until the player does something else.
    bool HelperFinishing(const FDownClipState& St,double Now,bool bHush)
    {
        using namespace PryorsDownClip;
        return St.HelpRiseStart>0. && (St.bLow || Now-St.HelpRiseStart<Seconds(Of(EClip::HelpStand,bHush)));
    }
}

// Flattened by a car (PryorsImpact::RunOver), from the hit until back on their feet.
// The knockdown always takes priority.
static bool CarFloored(const APryorsCharacter& Runner)
{
    return !Runner.Downed() && Runner.Tumbling();
}

void UPryorsBodyMesh::UpdateDown(const APryorsCharacter& Runner,const FVector& Velocity,float Dt)
{
    using namespace PryorsDownPose;
    const double Now=Runner.Clock();
    const bool bDown=Runner.Downed();
    // ACharacter::OnStartCrouch/OnEndCrouch write the mesh offset without refreshing the transform.
    // A runner knocked or revived standing still would keep the old offset, 33 cm into the floor,
    // until it next moved. Refresh it while the knock owns the body.
    if ((bDown || bDownSeen || IsRising(Now) || HelperFinishing(ClipState(this),Now,!bRavenHands)) && GetAttachParent() &&
        !GetComponentTransform().Equals(GetRelativeTransform()*GetAttachParent()->GetSocketTransform(GetAttachSocketName()),.05))
        UpdateComponentToWorld();
    if (bDown && !bDownSeen)
    {
        auto& Fresh=ClipState(this);
        Fresh.HelpRiseStart=Fresh.ReleaseAt=Fresh.ArmSample=-100.;
        Fresh.bLeaving=Fresh.bInjecting=false;
        Fresh.Still=1.f;
        Fresh.ReleasePose.Reset();
        CrawlCycle=CrawlMove=0.f;
        // DownAt is the server's clock; a late joiner or a long hitch skips straight to the rest pose.
        const double FallLength=PryorsDownClip::Seconds(PryorsDownClip::EClip::Fall);
        FallStart=Runner.DownAt>0. ? FMath::Min(Now,Runner.DownAt) : Now-10.;
        bSnapFall=LastFinal.Num()>0 && Now-FallStart<FallLength;
        Fresh.Sit=Now-FallStart<FallLength ? 0. : 1.;
        if (bSnapFall) DownSnap=LastFinal;
        RiseStart=-100;
    }
    else if (!bDown && bDownSeen)
    {
        // Revived: the study's helped stand-up. Alone after the syringe: Self-rise.
        FDownClipState& St=ClipState(this);
        St.bRiseHelped=HelpWeight>.3f;
        St.RiseLength=PryorsDownClip::Seconds(St.bRiseHelped ? PryorsDownClip::Of(PryorsDownClip::EClip::HelpedRise,!bRavenHands) : PryorsDownClip::EClip::Rise);
        // The last part of the solo take is already upright. Hand it back
        // to the equipped pose as soon as the planted step is complete.
        if (!St.bRiseHelped) St.RiseLength=FMath::Min(St.RiseLength,2.18);
        St.Still=1.f;
        St.bLeaving=false;
        bSnapRise=!Runner.Out() && !Runner.Ride && St.RiseLength>0.;
        RiseStart=bSnapRise ? Now : -100.;
    }
    if (Runner.Out() || Runner.Ride) RiseStart=-100;
    bDownSeen=bDown;
    const double Speed=Velocity.Size2D();
    CrawlMove=FMath::FInterpTo(CrawlMove,bDown ? float(FMath::SmoothStep(5.,double(PryorsDown::CrawlSpeed),Speed)) : 0.f,Dt,8.f);
    if (bDown && Speed>5.)
    {
        CrawlTravel=FMath::Lerp(CrawlTravel,Velocity.GetSafeNormal2D(),1.-FMath::Exp(-10.*Dt)).GetSafeNormal2D(UE_SMALL_NUMBER,FVector(0,1,0));
        CrawlCycle=FMath::Frac(CrawlCycle+float(FMath::Min(Speed,double(PryorsDown::CrawlSpeed))*Dt/PryorsDownClip::CrawlStride));
    }
    const auto* Patient=Runner.Patient.Get();
    const bool bRevive=Runner.OnFootNow() && Patient && Patient->Downed() &&
        FVector::Dist(Patient->GetActorLocation(),Runner.GetActorLocation())<PryorsDown::ReviveKeep+60.;
    ReviveWeight=FMath::FInterpConstantTo(ReviveWeight,bRevive ? 1.f : 0.f,Dt,bRevive ? 1.f/.35f : 1.f/.4f);
    ReviveKneel=FMath::FInterpTo(ReviveKneel,1.f-float(FMath::SmoothStep(46.,114.,Speed)),Dt,6.f);
    const bool bHelp=bDown && Runner.Rescuer && Now>=Runner.RescueStart && Now<Runner.RescueEnd+.05;
    HelpWeight=FMath::FInterpConstantTo(HelpWeight,bHelp ? 1.f : 0.f,Dt,1.f/.4f);
    FDownClipState& St=ClipState(this);
    if (bHelp) St.AssistedAt=Now-Runner.RescueStart;
    const bool bInject=bDown && Runner.Consuming==PryorsTrade::Syringe && Runner.ConsumeStart>0. && Now<Runner.ConsumeEnd;
    if (bDown && bInject!=St.bInjecting && LastFinal.Num())
    {
        St.ReleaseAt=Now;
        St.ReleasePose=LastFinal;
    }
    St.bInjecting=bInject;
    // The crawls and the syringe start on all fours. Left alone, the body sits back on the heels.
    if (bDown)
    {
        const bool bSit=!bInject && Speed<=5. && CrawlMove<.15f && Now-FallStart>.8;
        St.Sit=FMath::Clamp(St.Sit+(bSit ? Dt/PryorsDownClip::SitDown : -Dt/PryorsDownClip::SitUp),0.,1.);
    }
    // The replicated rescue links clear before the paired stand-up finishes.
    if (bRevive) St.CameraPartner=Patient;
    else if (bHelp) St.CameraPartner=Runner.Rescuer.Get();
    if (bRevive)
    {
        St.HelpRiseStart=-100.;
        if (St.ReviveAt<0.)
        {
            const auto* Other=Cast<UPryorsBodyMesh>(Patient->GetMesh());
            St.bLow=Runner.bIsCrouched;
            St.HelperPlace=PryorsDownClip::HelperPlace(!bRavenHands,Other && !Other->bRavenHands,St.bLow);
        }
        St.ReviveAt=FMath::Max(0.,Now-Patient->RescueStart);
        St.PatientFrame=PatientFrameOf(*Patient);
    }
    else
    {
        // The two replicated links can clear on different ticks. A late cancellation
        // must never start a pull while the patient is still on the ground.
        const auto* Partner=St.CameraPartner.Get();
        if (St.ReviveAt>=PryorsDown::ReviveSeconds-.25 && Runner.OnFootNow() && Partner && Partner->OnFootNow())
        {
            St.Still=1.f;
            St.bLeaving=false;
            St.HelpRiseStart=Now;
            St.HeldDesign=Runner.DesignIndex();
            St.ReviveAt=-1.;
        }
        else if (ReviveWeight<=0.f || !Runner.OnFootNow()) St.ReviveAt=-1.;
    }
    const bool bFinishing=HelperFinishing(St,Now,!bRavenHands);
    if (bFinishing && !Runner.OnFootNow()) St.HelpRiseStart=-100.;
    else if (!bDown && !bRevive && (bFinishing || IsRising(Now)))
    {
        // The crouched pose also ends with standing up, a jump, another weapon or anything that takes the hands.
        if (bFinishing && St.bLow)
            St.bLeaving|=!Runner.bIsCrouched || Runner.HandsTaken() || Runner.HasCase() || Runner.DesignIndex()!=St.HeldDesign;
        St.bLeaving|=Speed>35. || Runner.Consuming!=0 || Runner.Utility!=0 ||
            Runner.ReloadUntil>Now || Runner.Aim>.2f || Now-Runner.ShownShotAt()<.12;
        if (St.bLeaving)
        {
            St.Still=FMath::Max(0.f,St.Still-Dt/.20f);
            if (St.Still<=0.f) RiseStart=St.HelpRiseStart=-100.;
        }
    }
    if (!bRevive && !bHelp && !IsRising(Now) && ReviveWeight<=0.f && HelpWeight<=0.f)
        St.CameraPartner.Reset();
}

const APryorsCharacter* UPryorsBodyMesh::RescueCameraPartner() const
{
    return ClipState(this).CameraPartner.Get();
}

bool UPryorsBodyMesh::ShowsOwnBody() const
{
    return ClipState(this).Owns>.5;
}

bool UPryorsBodyMesh::IsRising(double Now) const
{
    const FDownClipState& St=ClipState(this);
    return Now-RiseStart<FMath::Max(RiseSecondsVisual,St.RiseLength) ||
        (HelperFinishing(St,Now,!bRavenHands) && !(St.bLow && St.bLeaving));
}

FVector UPryorsBodyMesh::DownEyeAhead() const
{
    const FDownClipState& St=ClipState(this);
    const FDownRig* Rig=DownRig(GetSkeletalMeshAsset());
    const AActor* Owner=GetOwner();
    if (St.Owns<=0. || !Rig || !Owner || LastFinal.Num()!=Rig->Bind.Num()) return FVector::ZeroVector;
    const FVector Head=Owner->GetActorTransform().InverseTransformPosition(GetComponentTransform().TransformPosition(LastFinal[Rig->Bones.Head].GetLocation()));
    return FVector(Head.X,Head.Y,0.)*St.Owns;
}

float UPryorsBodyMesh::DownEye(const APryorsCharacter& Runner,float Standing) const
{
    // Knocked, standing up or reviving: the eyes ride with the clip's head, just above the head bone.
    const FDownClipState& St=ClipState(this);
    const FDownRig* Rig=DownRig(GetSkeletalMeshAsset());
    if (CarFloored(Runner))
    {
        // Run over: down to the knockdown's eye height at once, back up with the stand-up clip.
        namespace RunOver=PryorsImpact::RunOver;
        const double Now=Runner.Clock(), Since=Now-Runner.TumbleAt, Up=Since-RunOver::FallSeconds-RunOver::GroundSeconds;
        return float(Up<0. ? FMath::Lerp(double(Standing),74.,RunOver::Flat(Since))
            : FMath::Lerp(74.,double(Standing),FMath::SmoothStep(0.,1.,Up/RunOver::RiseSeconds)));
    }
    if (!Rig || LastFinal.Num()!=Rig->Bind.Num()) return Runner.Downed() ? 40.f : -1.f;
    const double Own=Runner.Downed() ? 1. : St.Owns;
    if (Own<=0.) return -1.f;
    return float(FMath::Lerp(double(Standing),LastFinal[Rig->Bones.Head].GetLocation().Z+7.,Own));
}

void UPryorsBodyMesh::BuildDown(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const APryorsCharacter& Runner,double Turned)
{
    // The approved Downed study, clip for clip (PryorsDownClip), in the body frame.
    using namespace PryorsDownClip;
    const USkeletalMesh* Mesh=GetSkeletalMeshAsset();
    if (!Mesh) return;
    const double Now=Runner.Clock(), Fall=Now-FallStart, Drop=Seconds(EClip::Fall);
    FMix Body, Part;
    // Both palms and knees support the body on all fours. At rest it sits back on the heels.
    if (!Sample(*Mesh,EClip::Downed,FMath::Max(0.,Fall-Drop),true,Body)) return;
    const double Sit=FMath::SmoothStep(0.,1.,ClipState(this).Sit);
    if (Sit>0. && Sample(*Mesh,Of(EClip::Rest,!bRavenHands),FMath::Max(0.,Fall-Drop),true,Part)) Mix(Body,Part,Sit);
    for (int32 K=2;K<DownClipContacts;++K) Body.Contacts[K]+=SitLift*4.*Sit*(1.-Sit);
    const double Move=FMath::SmoothStep(0.,1.,double(CrawlMove));
    if (Move>0.)
    {
        // The four crawls of the study, mixed by the travel in the body frame (+Y front, +X left).
        // Advance the support cycle by the distance travelled.
        const double Ways[4]={FMath::Max(0.,CrawlTravel.Y),FMath::Max(0.,-CrawlTravel.Y),FMath::Max(0.,CrawlTravel.X),FMath::Max(0.,-CrawlTravel.X)};
        static const EClip Clips[4]={EClip::Forward,EClip::Backward,EClip::Left,EClip::Right};
        const double At=double(CrawlCycle)*Seconds(EClip::Forward);
        FMix Crawl;
        double Sum=0.;
        for (int32 I=0;I<4;++I)
            if (Ways[I]>1e-3 && Sample(*Mesh,Clips[I],At,true,Part))
            {
                Sum+=Ways[I];
                Mix(Crawl,Part,Ways[I]/Sum);
            }
        Mix(Body,Crawl,Move*(1.-Sit));
    }
    // Revived: the patient's half of the study's revive, on the revive's own clock.
    const double Help=FMath::SmoothStep(0.,1.,double(HelpWeight));
    if (Help>0. && Sample(*Mesh,Of(EClip::Patient,!bRavenHands),ClipState(this).AssistedAt,false,Part)) Mix(Body,Part,Help);
    // Retain the distance-driven support cycle while the right hand injects.
    TArray<FTransform,TInlineAllocator<160>> Support;
    double Pin=0.;
    if (ClipState(this).bInjecting && Now>=Runner.ConsumeStart)
    {
        const double Weight=PryorsConsume::Blend(Runner.ConsumeStart,Runner.ConsumeEnd,Now)*FMath::SmoothStep(0.,SitUp,Now-Runner.ConsumeStart);
        const EClip Injection=SyringeClip();
        const double At=PryorsConsume::Progress(Runner.ConsumeStart,Runner.ConsumeEnd,Now)*Seconds(Injection);
        if (Weight>0. && Sample(*Mesh,Injection,At,false,Part))
        {
            if (Move>.001 && Fall>.73)
            {
                Support.SetNum(Pose.Num());
                if (Apply(*Mesh,Body,Support,1.))
                    Pin=Weight*FMath::SmoothStep(.73,.93,Fall)*FMath::SmoothStep(.001,.12,Move);
            }
            Mix(Body,Part,Weight);
        }
    }
    // Once the palms land, release the fall to movement or an early injection.
    if (Fall<Drop && Sample(*Mesh,EClip::Fall,Fall,false,Part))
        Mix(Body,Part,1.-FMath::SmoothStep(.73,.93,Fall));
    if (!Apply(*Mesh,Body,Pose,1.) || Pin<=0.) return;

    const auto& Skeleton=Mesh->GetRefSkeleton();
    const auto* Tracks=DownClipMap(*Mesh,DownClipLibrary().Clips[int32(EClip::Downed)]);
    const int32 Thigh=Skeleton.FindBoneIndex(TEXT("thigh_r"));
    if (!Tracks || Thigh<=0) return;
    const int32 Spine=Tracks->Spine, Wrist=Tracks->Arm[1][2];
    const FTransform Grip=Pose[Wrist].GetRelativeTransform(Pose[Thigh]);
    const FVector Shift=Support[Spine].GetLocation()-Pose[Spine].GetLocation();
    for (int32 I=0;I<Pose.Num();++I)
    {
        if (I==Spine || Skeleton.BoneIsChildOf(I,Spine)) Pose[I].AddToTranslation(Shift*Pin);
        else Pose[I].Blend(FTransform(Pose[I]),Support[I],float(Pin));
    }
    const FTransform Locked=Grip*Pose[Thigh];
    const double Contact=FMath::SmoothStep(.4,.8,Now-Runner.ConsumeStart)*
        FMath::SmoothStep(.4,.8,Runner.ConsumeEnd-Now);
    for (int32 Side=0;Side<2;++Side)
    {
        const auto* Chain=Tracks->Arm[Side];
        const int32 End=Chain[2];
        const FTransform& Goal=Side ? Locked : Support[End];
        const double Strength=Side ? Contact : Pin;
        ClipReach(Pose,Skeleton,Chain,FMath::Lerp(Pose[End].GetLocation(),Goal.GetLocation(),Strength));
        const FQuat Delta=Goal.GetRotation()*Pose[End].GetRotation().Inverse();
        ClipCarry(Pose,Skeleton,End,FQuat::Slerp(FQuat::Identity,Delta,Strength),Pose[End].GetLocation());
    }
}

void UPryorsBodyMesh::FinishDown(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const APryorsCharacter& Runner,double Turned)
{
    using namespace PryorsDownClip;
    const USkeletalMesh* Mesh=GetSkeletalMeshAsset();
    FDownClipState& St=ClipState(this);
    St.Owns=0.;
    if (!Mesh) return;
    const double Now=Runner.Clock();
    FMix Clip;
    if (Runner.Downed())
    {
        St.Owns=1.;
        St.DownTurned=Turned;
        // From the live pose into the fall over its first fifth of a second.
        const double T=Now-FallStart;
        if (Now-St.ReleaseAt<.16)
            PryorsDownPose::Blend(Pose,St.ReleasePose,Ref,FMath::SmoothStep(0.,.16,Now-St.ReleaseAt));
        else St.ReleasePose.Reset();
        // Keep the elbow and wrist on a continuous arc across hitches and
        // interrupted holds. Rotate descendants about their joint, never
        // interpolate bone positions through the elbow.
        if (T>.93 && St.ArmSample>=0. && LastFinal.Num()==Pose.Num())
        {
            const double Step=FMath::DegreesToRadians(FMath::Clamp((Now-St.ArmSample)*1080.,4.,36.));
            if (const auto* Tracks=DownClipMap(*Mesh,DownClipLibrary().Clips[int32(EClip::Downed)]))
            {
                for (const auto& Chain:Tracks->Arm)
                {
                    const FQuat Goals[]={Pose[Chain[0]].GetRotation(),Pose[Chain[1]].GetRotation(),Pose[Chain[2]].GetRotation()};
                    for (int32 J=0;J<3;++J)
                    {
                        const int32 Bone=Chain[J];
                        const FQuat From=LastFinal[Bone].GetRotation();
                        const double Angle=From.AngularDistance(Goals[J]);
                        const FQuat To=Angle>Step ? FQuat::Slerp(From,Goals[J],Step/Angle) : Goals[J];
                        const FQuat Adjust=(To*Pose[Bone].GetRotation().Inverse()).GetNormalized();
                        if (!Adjust.IsIdentity(1.e-6)) ClipCarry(Pose,Ref,Bone,Adjust,Pose[Bone].GetLocation());
                    }
                }
            }
        }
        St.ArmSample=Now;
        if (bSnapFall && T<.2 && DownSnap.Num()==Pose.Num()) PryorsDownPose::Blend(Pose,DownSnap,Ref,FMath::SmoothStep(0.,1.,T/.2));
        return;
    }
    // Standing back up where the body lay, then handing over to the standing layers. Walking off
    // hands over at once.
    const double Rise=Now-RiseStart;
    if (bSnapRise && Rise>=0. && Rise<St.RiseLength)
    {
        const double Weight=(1.-FMath::SmoothStep(St.RiseLength-.3,St.RiseLength,Rise))*St.Still;
        const FTransform Turn(FQuat(FVector::UpVector,FMath::DegreesToRadians(St.DownTurned)));
        if (Sample(*Mesh,St.bRiseHelped ? Of(EClip::HelpedRise,!bRavenHands) : EClip::Rise,Rise,false,Clip) && Apply(*Mesh,Clip,Pose,Weight,Turn))
            St.Owns=Weight;
        return;
    }
    // Reviving a squad mate, standing or crouched as the helper was, on the patient's clock.
    if (ReviveWeight>0.f && St.ReviveAt>=0.)
    {
        const double Weight=FMath::SmoothStep(0.,1.,double(ReviveKneelWeight()))*
            FMath::SmoothStep(StowSeconds,StowSeconds+(St.bLow ? .34 : .14),St.ReviveAt);
        const FTransform Place=HelperFrame(St)*GetComponentTransform().Inverse();
        if (Sample(*Mesh,Of(St.bLow ? EClip::ReviveLow : EClip::ReviveStand,!bRavenHands),St.ReviveAt,false,Clip) && Apply(*Mesh,Clip,Pose,Weight,Place))
            St.Owns=Weight;
        return;
    }
    // The revive done. Standing, the helper straightens up. Crouched, it settles and stays there, breathing.
    if (HelperFinishing(St,Now,!bRavenHands))
    {
        const EClip Finish=Of(St.bLow ? EClip::HelpLow : EClip::HelpStand,!bRavenHands);
        const double Length=Seconds(Finish);
        double Help=Now-St.HelpRiseStart;
        if (St.bLow && Help>Length) Help=Length-RestLoop+FMath::Fmod(Help-Length,RestLoop);
        const double Weight=(St.bLow ? 1. : 1.-FMath::SmoothStep(Length-.3,Length,Help))*St.Still;
        const FTransform Place=HelperFrame(St)*GetComponentTransform().Inverse();
        if (Sample(*Mesh,Finish,Help,false,Clip) && Apply(*Mesh,Clip,Pose,Weight,Place))
            St.Owns=Weight;
    }
}

namespace
{
    // The stock sighting clips blade the chest fifty degrees, which folds the trigger arm across the
    // neck. Posed in Clay Graph on this skeleton: open the chest towards the target and leave the
    // hands, the weapon and the eyes exactly where the sights need them.
    template<class TMemory>
    void SquareChest(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Keep,double Weight)
    {
        static const FName Chain[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04"),TEXT("spine_05")};
        constexpr double Share[]={.15,.20,.25,.20,.20};
        const int32 Chest=Ref.FindBoneIndex(Chain[4]), Neck=Ref.FindBoneIndex(TEXT("neck_01"));
        if (!Pose.IsValidIndex(Chest) || !Pose.IsValidIndex(Neck)) return;
        const FVector Front=(Pose[Chest].GetRotation()*FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Chest).GetRotation().Inverse())
            .RotateVector(FVector::RightVector);
        const double Yaw=FMath::RadiansToDegrees(FMath::Atan2(-Front.X,Front.Y));
        const double Turn=FMath::Max(0.,FMath::Abs(Yaw)-Keep)*FMath::Sign(Yaw)*Weight;
        if (FMath::Abs(Turn)<.01) return;
        FTransform Hands[2];
        FVector Elbows[2];
        for (int32 I=0;I<2;++I)
        {
            const int32 Top=Ref.FindBoneIndex(Arms[I].Upper), Mid=Ref.FindBoneIndex(Arms[I].Lower), End=Ref.FindBoneIndex(Arms[I].End);
            if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(End)) return;
            Hands[I]=Pose[End];
            Elbows[I]=Pose[Mid].GetLocation()-(Pose[Top].GetLocation()+Pose[End].GetLocation())*.5-FVector(0,0,.25*FMath::Abs(Turn));
        }
        const double Radians=FMath::DegreesToRadians(Turn);
        for (int32 I=0;I<UE_ARRAY_COUNT(Chain);++I)
        {
            const int32 Bone=Ref.FindBoneIndex(Chain[I]);
            TransformBranch(Pose,Ref,Bone,FQuat(FVector::UpVector,-Radians*Share[I]),Pose[Bone].GetLocation());
        }
        TransformBranch(Pose,Ref,Neck,FQuat(FVector::UpVector,Radians),Pose[Neck].GetLocation());
        for (int32 I=0;I<2;++I)
        {
            const int32 End=Ref.FindBoneIndex(Arms[I].End);
            TMemory Memory;
            Reach(Pose,Ref,Arms[I],Hands[I].GetLocation(),Elbows[I],1.f,0.,0.,Memory,0.,true);
            TransformBranch(Pose,Ref,End,Hands[I].GetRotation()*Pose[End].GetRotation().Inverse(),Pose[End].GetLocation());
        }
    }

    // A collar rises and swings about thirty degrees from rest before the sleeve tears from the chest.
    // Share the excess with the arm and keep the hand, and whatever it holds, exactly where it was.
    template<class TMemory>
    void EaseCollars(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref)
    {
        static const FName Collars[]={TEXT("clavicle_l"),TEXT("clavicle_r")};
        const int32 Chest=Ref.FindBoneIndex(TEXT("spine_05"));
        if (!Pose.IsValidIndex(Chest)) return;
        const FQuat BindChest=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Chest).GetRotation();
        for (int32 I=0;I<2;++I)
        {
            const int32 Collar=Ref.FindBoneIndex(Collars[I]), Top=Ref.FindBoneIndex(Arms[I].Upper);
            const int32 Mid=Ref.FindBoneIndex(Arms[I].Lower), End=Ref.FindBoneIndex(Arms[I].End);
            if (!Pose.IsValidIndex(Collar) || !Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(End)) continue;
            const FVector Rest=(Pose[Chest].GetRotation()*BindChest.Inverse()).RotateVector(
                FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Top).GetLocation()-
                FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Collar).GetLocation()).GetSafeNormal();
            const FVector Live=(Pose[Top].GetLocation()-Pose[Collar].GetLocation()).GetSafeNormal();
            const double Angle=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Rest,Live),-1.,1.)));
            // Untouched up to 12 degrees, then eased towards 24 without a visible stop.
            constexpr double Free=12., Span=12.;
            if (Angle<=Free) continue;
            const double Kept=Free+Span*(1.-FMath::Exp(-(Angle-Free)/Span));
            const FQuat Back=FQuat::Slerp(FQuat::Identity,FQuat::FindBetweenNormals(Live,Rest),1.-Kept/Angle);
            const FTransform Hand=Pose[End];
            const FVector Wrist=Hand.GetLocation();
            const FVector Elbow=Pose[Mid].GetLocation()-(Pose[Top].GetLocation()+Wrist)*.5;
            TransformBranch(Pose,Ref,Collar,Back,Pose[Collar].GetLocation());
            TMemory Memory;
            Reach(Pose,Ref,Arms[I],Wrist,Elbow,1.f,0.,0.,Memory,0.,true);
            TransformBranch(Pose,Ref,End,Hand.GetRotation()*Pose[End].GetRotation().Inverse(),Pose[End].GetLocation());
        }
    }
}

// Carry (approved 2026-12-18): every weapon is carried up in the right hand beside the head,
// over the GASP or Gesture 11 gait. The old one-hand carry at the side and the low and high ready studies were
// retired the same day.
#if !UE_BUILD_SHIPPING
#include "PryorsCarryStudy.h"
#endif
#include "PryorsCarryLimits.inl"
#include "PryorsThrowPose.inl"
namespace PryorsReady
{
#if !UE_BUILD_SHIPPING
    TAutoConsoleVariable<int32> CVarLowTorso(TEXT("Pryors.LowTorso"),1,TEXT("Crouched, shots raise only the arms. Set to 0 to compare with the torso rising."));
    TAutoConsoleVariable<int32> CVarStockPath(TEXT("Pryors.StockPath"),1,TEXT("The KA-47 keeps its distance to the head between standing and crouched. Set to 0 to compare without it."));
    TAutoConsoleVariable<float> CVarUp(TEXT("Pryors.CarryUp"),84.f,TEXT("Degrees the carried weapon points above the horizon, held up in the right hand beside the head."));
#endif
    double UpDegrees()
    {
#if UE_BUILD_SHIPPING
        return 84.;
#else
        return FMath::Clamp(double(CVarUp.GetValueOnAnyThread()),0.,88.);
#endif
    }

    // Drawing and holstering the KA-47: with the hand at the hip the forearm ran along the stock and through it.
    // The wrist turns the butt away from the arm, on the weapon's own axes, and the hand keeps its grip.
    void ClearStock(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Weight,double Stride,int32 GripBone,const FQuat& Hold)
    {
        const int32 Hand=Ref.FindBoneIndex(Arms[1].End);
        if (Weight<=.001 || !Pose.IsValidIndex(Hand) || !Pose.IsValidIndex(GripBone)) return;
        const FQuat Weapon=Pose[GripBone].GetRotation()*Hold;
        const FQuat Turn=FQuat(FVector::RightVector,FMath::DegreesToRadians(36.)*Weight)*
            FQuat(FVector::UpVector,FMath::DegreesToRadians(FMath::Lerp(24.,32.,Stride))*Weight);
        TransformBranch(Pose,Ref,Hand,Weapon*Turn*Weapon.Inverse(),Pose[Hand].GetLocation());
    }

    // The up carry: the weapon stands up in the right hand beside the head, muzzle to the sky,
    // grip at shoulder height and the elbow down. The left arm keeps the gait's swing. It is laid over the
    // sight pose and the draw gesture, with a weight that falls as the sights come up.
    void ApplyUp(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Weight,int32 GripBone,const FQuat& Hold,int32 Design,bool bFirearm)
    {
        if (Weight<=.001) return;
        // The KA-47's stock is long: the elbow opens away from it, and the barrel leans a little further forward
        // so the wrist stays inside its range.
        const bool bLongStock=Design==4;
        const int32 Shoulder[2]={Ref.FindBoneIndex(Arms[0].Upper),Ref.FindBoneIndex(Arms[1].Upper)};
        const int32 Elbow=Ref.FindBoneIndex(Arms[1].Lower), Hand=Ref.FindBoneIndex(Arms[1].End);
        if (!Pose.IsValidIndex(Shoulder[0]) || !Pose.IsValidIndex(Shoulder[1]) || !Pose.IsValidIndex(Elbow) ||
            !Pose.IsValidIndex(Hand) || !Pose.IsValidIndex(GripBone)) return;
        // Component space: +Y faces the runner's front, X is lateral (left) and Z is up.
        const FVector Right=Pose[Shoulder[1]].GetLocation();
        const FVector Across=(Pose[Shoulder[0]].GetLocation()-Right).GetSafeNormal();
        if (Across.IsNearlyZero()) return;
        const FVector Forward=FVector::CrossProduct(FVector::UpVector,Across).GetSafeNormal();
        // The weapon: barrel to the sky with a slight forward lean, its top towards the runner's back.
        const double Elevation=FMath::DegreesToRadians(UpDegrees()-(bLongStock ? 10. : 0.));
        const FVector Barrel=(Forward*FMath::Cos(Elevation)+FVector::UpVector*FMath::Sin(Elevation)).GetSafeNormal();
        const FVector Top=FVector::VectorPlaneProject(-Forward,Barrel).GetSafeNormal();
        const FQuat Weapon=FRotationMatrix::MakeFromXZ(Barrel,Top).ToQuat();
        // The grip bone carries the weapon through Hold, so the bone turns to Weapon * Hold^-1.
        const FQuat GripGoal=(Weapon*Hold.Inverse()).GetNormalized();
        const FQuat Delta=GripGoal*Pose[GripBone].GetRotation().Inverse();
        const FQuat HandGoal=(Delta*Pose[Hand].GetRotation()).GetNormalized();
        // Grip just in front of the shoulder and a little outside it, at collar height.
        const FVector Goal=Right+Forward*27.-Across*6.-FVector::UpVector*8.;
        const FVector Target=FMath::Lerp(Pose[Hand].GetLocation(),Goal,Weight);
        const FVector Bend=-FVector::UpVector-Across*(bLongStock ? .85 : .35);
        struct { FVector Point=FVector::ZeroVector; bool bValid=false; } Memory;
        // Fade the elbow pole with the grip so the stride owns the bend at release.
        Reach(Pose,Ref,Arms[1],Target,Bend,float(Weight),0.,0.,Memory,0.,true,bFirearm ? Design : INDEX_NONE);
        const FQuat Turn=FQuat::Slerp(Pose[Hand].GetRotation(),HandGoal,Weight).GetNormalized();
        TransformBranch(Pose,Ref,Hand,Turn*Pose[Hand].GetRotation().Inverse(),Pose[Hand].GetLocation());
    }
}

#include "PryorsRifleHold.inl"
#include "PryorsWeaponRoom.inl"
#include "PryorsStockRoom.inl"
#include "PryorsReloadRoom.inl"

void UPryorsBodyMesh::SetCarry(bool bCarry,bool bThrowing,float Dt)
{
    LowHold=FMath::FInterpConstantTo(LowHold,bThrowing ? 0.f : 1.f,Dt,1.f/.2f);
    // A pistol comes up 60 cm from the thigh for a reload. In 160 ms that was three frames.
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    const bool bReload=Runner && (bCarry ? Swapped.Running() && Swapped.Phase>.9 && (Swapped.Phase-1.)*Swapped.Span<.5 :
        PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex()));
    CarryWeight=FMath::FInterpConstantTo(CarryWeight,bCarry ? 1.f : 0.f,Dt,bReload ? 1.f/.34f : 1.f/.16f);
}

void UPryorsBodyMesh::UpdateFacing(float ActorYaw,float Dt)
{
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    const double Turn=bFacingReady ? FRotator::NormalizeAxis(ActorYaw-LastActorYaw) : 0.;
    LastActorYaw=ActorYaw;
    // Aim and fire keep the body locked to the view. A jump this large is a spawn or a teleport.
    bStrafing=ShootTarget>0.f || (Runner && Runner->bUseControllerRotationYaw && Runner->IsLocallyControlled());
    if (Runner && (Runner->PreparingThrow() || Runner->HoldingThrow() || Runner->WindingUp() ||
        (Runner->ThrowPoseAge()>=0. && Runner->ThrowPoseAge()<.36)))
    {
        bStrafing=true;
        Facing=FacingSpeed=0.;
    }
    if (!bFacingReady || IsSimulatingPhysics() || Dt>.1f || FMath::Abs(Turn)>100.)
    {
        bFacingReady=true;
        Facing=FacingSpeed=0.;
        return;
    }
    if (!bStrafing) Facing=FRotator::NormalizeAxis(Facing-Turn);
    // Critically damped and integrated exactly, so the turn reads the same at any frame rate.
    const double Omega=bStrafing ? 34. : 20.;
    const double Decay=FMath::Exp(-Omega*Dt), Push=FacingSpeed+Omega*Facing;
    Facing=(Facing+Push*Dt)*Decay;
    FacingSpeed=(FacingSpeed-Omega*Push*Dt)*Decay;
    if (FMath::Abs(Facing)<.01 && FMath::Abs(FacingSpeed)<.5) Facing=FacingSpeed=0.;
}

void UPryorsBodyMesh::BeginStrideBlend()
{
    if (!WasRecentlyRendered() || IsSimulatingPhysics()) return;
    // A quick reversal starts from the visible blend, before procedural IK.
    const auto& Local=GetBoneSpaceTransforms();
    if (PreviousStride.Num()==Local.Num())
    {
        const float Alpha=FMath::SmoothStep(0.f,.15f,BlendAge);
        for (int32 I=0;I<Local.Num();++I) PreviousStride[I].BlendWith(Local[I],Alpha);
    }
    else PreviousStride=Local;
    BlendAge=0.f;
}

// How a long gun is held away from the body: ahead, out and up, standing and then crouched without walking. The fourth
// of each is what walking crouched adds, ahead and then out. Then how far in and ahead it passes between the two, in cm, how many degrees the chest turns the support shoulder ahead, the seconds that passage takes to
// come in and to leave, and its height. Then the one place of the support hand, in cm back along the handguard, and
// how many degrees its collar may come forward to stay there. Last that wrist in the weapon with no slide.
// A row whose hand has no place leaves the weapon as it was.
static constexpr double StockLow=.3;
static constexpr int32 StockValues=19;
static const double* StockHoldValues(int32 Design)
{
    static double Rows[][StockValues]={
        {1.,1.5,0.,4., 6.,3.,1.,3., -2.5,10.5,0., .1,.35, 0., 6.,45., 29.37,-3.09,8.38}, // MK4-A
        {},
        {6.,4.,1.,0., 7.5,4.,1.,0., -6.,5.5,0., .1,.35, 0., 1.5,24., 35.,-6.3,-2.5}, // R-880, whose pump starts 3 cm behind the palm
        {8.5,3.,1.,0., 17.,5.,3.,0., -5.,10.,0., .1,.35, 1., 4.,60., 28.61,-3.59,2.1}, // AWX
        {4.5,2.5,1.,0., 8.5,4.,1.,0., -2.5,10.5,0., .1,.35, 0., 6.,45., 27.15,-3.06,1.91}, // KA-47
        {0.,0.,0.,0., 0.,0.,0.,0., -2.5,5.5,0., .1,.35, 0., 1.5,45., 12.7,-4.04,3.18}, // MX7
        {1.,.5,0.,0., 5.,3.,1.,0., -2.5,9.,0., .1,.35, 0., 4.,45., 31.59,-5.45,9.48}, // GR-12
        {.5,.5,0.,0., .5,.5,0.,0., -2.5,5.5,0., .1,.35, 0., 3.,45., 30.45,-2.91,8.37}, // VX-9
        {}, {}, // Desert Hawk, R-38
        // The trials' longer stocks start further ahead. No slide: SupportArm keeps the palm on its own grip.
        {7.5,4.,0.,4., 13.,4.5,0.,3., -2.5,13.,4., .1,.35, 0., 3.,45., 30.65,-3.44,0.}, // T-45
        {12.,4.,0.,8., 19.5,5.,1.,2.5, -2.5,19.5,0., .1,.35, 0., 4.,45., 20.,-3.1,2.5}, // LB-6
        {8.,3.5,0.,3., 13.,4.5,1.,1., -2.5,13.,4., .1,.35, 0., 4.,45., 23.,-3.1,-11.3}}; // G-200, from under the box
    static_assert(UE_ARRAY_COUNT(Rows)==WeaponDesigns::Count);

#if !UE_BUILD_SHIPPING
    static const bool bRead=[]
    {
        FString Text; // -StockHold="..." while tuning, for the weapon in the hands.
        TArray<FString> Parts;
        if (!FParse::Value(FCommandLine::Get(),TEXT("StockHold="),Text,false)) return false;
        Text.TrimQuotes().ParseIntoArrayWS(Parts);
        for (auto& Row:Rows) for (int32 I=0;I<StockValues && I<Parts.Num();++I) Row[I]=FCString::Atod(*Parts[I]);
        return true;
    }();
#endif
    return Design>=0 && Design<UE_ARRAY_COUNT(Rows) && Rows[Design][14]>0. ? Rows[Design] : nullptr;
}

void UPryorsBodyMesh::UpdateLocomotion(bool bCrouched,float Speed,float StrideYaw,const FVector& GroundVelocity,float Dt)
{
    PoseDelta=Dt;
    const int32 Pace=Motion.ArmPace();
    // In step with the arms, whatever they take from one hold to the next.
    const float HoldRate=1.f/float(FMath::Max(.1,Motion.HoldSpan()));
    CarryStride=FMath::FInterpConstantTo(CarryStride,Pace>=2 ? 1.f : 0.f,Dt,HoldRate);
    CarrySprint=FMath::FInterpConstantTo(CarrySprint,Pace==3 ? 1.f : 0.f,Dt,HoldRate);
    RoomWalk=FMath::FInterpConstantTo(RoomWalk,Motion.Stride()>=0. ? 1.f : 0.f,Dt,HoldRate);
    // The pose is mirrored for the left shoulder, so this step is always to the side of the weapon.
    RoomSide=FMath::FInterpConstantTo(RoomSide,Motion.Clip()==Gesture11::LowRight ? 1.f : 0.f,Dt,HoldRate);
    BlendAge+=Dt;
    if (BlendAge>=.15f) PreviousStride.Reset();
    const float ForwardSpeed=GroundVelocity.Y;
    const float RunTarget=!bCrouched ? FMath::SmoothStep(188.f,268.f,ForwardSpeed) : 0.f;
    RunWeight=FMath::Lerp(RunWeight,RunTarget,1.f-FMath::Exp(-22.f*Dt));
    RunPhase=FMath::Frac(RunPhase+PryorsLocomotion::Cadence(ForwardSpeed)*Dt);
    const float GroundWeight=bCrouched ? 1.f : 0.f;
    CrouchWeight=FMath::Lerp(CrouchWeight,GroundWeight,1.f-FMath::Exp(-16.f*Dt));
    CrouchUpperRaw=FMath::FInterpConstantTo(CrouchUpperRaw,GroundWeight,Dt,1.f/.3f);
    CrouchUpper=FMath::SmoothStep(0.f,1.f,CrouchUpperRaw);
    // It leaves slower than it comes, so pressing Ctrl over and over keeps the weapon there instead of swinging it.
    const bool bPassing=CrouchUpperRaw>0.f && CrouchUpperRaw<1.f;
    const auto* Holder=Cast<APryorsCharacter>(GetOwner());
    const double* Hold=StockHoldValues(Holder ? int32(Holder->DesignIndex()) : INDEX_NONE);
    StockPassing=Hold ? FMath::FInterpConstantTo(StockPassing,bPassing ? 1.f : 0.f,Dt,1.f/float(Hold[bPassing ? 11 : 12])) : 0.f;
    // A mirrored (left-handed) body reverses lateral motion afterwards; feed it reversed so it reads the right way.
    const float Lateral=MirrorWeight>.5f ? -1.f : 1.f;
    // Filter the vector as a whole so a reversal shortens the step through zero.
    const FVector Travel=bCrouched
        ? FVector(GroundVelocity.X*Lateral,GroundVelocity.Y,GroundVelocity.Z).GetSafeNormal2D()*FMath::Clamp(Speed/102.f,0.f,1.f) : FVector::ZeroVector;
    StepDirection=FMath::Lerp(StepDirection,Travel,1.f-FMath::Exp(-16.f*Dt));
    LegYaw=FMath::Lerp(LegYaw,StrideYaw*Lateral,1.f-FMath::Exp(-14.f*Dt));
    if (!Travel.IsZero()) Cycle=FMath::Fmod(Cycle+Speed*Dt*.042f,2.f*PI);
}

float UPryorsBodyMesh::ShoulderHeight() const
{
    // Feet-relative. Crouching lowers the held weapon by 21 cm, so the camera drops the same and keeps its height over it.
    constexpr float Standing=92.f+68.f, Crouched=Standing-21.f;
    return FMath::Lerp(Standing,Crouched,CrouchWeight);
}

void UPryorsBodyMesh::SetAim(float Pitch,float Weight,const FQuat& Grip,float Dt,bool bInstant)
{
    const float View=FMath::Clamp(FRotator::NormalizeAxis(Pitch),-85.f,85.f);
    ViewPitch=bInstant ? View : FMath::FInterpTo(ViewPitch,View,Dt,22.f);
    Pitch=ShownPitch(Pitch);
    // Remote pitch arrives quantised. Locally the barrel must match the view on the shot frame.
    AimPitch=bInstant ? Pitch : FMath::FInterpTo(AimPitch,Pitch,Dt,22.f);
    AimWeight=FMath::FInterpTo(AimWeight,FMath::Clamp(Weight,0.f,1.f),Dt,11.f);
    if (AimWeight<.001f) AimWeight=0;
    AimGrip=Grip;
}

void UPryorsBodyMesh::JoinHolds(double Seconds)
{
    UpLinear=StrideUp=1.f;
    BeginPoseBlend(Seconds);
}

void UPryorsBodyMesh::SetUpCarry(bool bWant,float Dt)
{
    // Linear ramp read through a smoothstep: the hold leaves and settles without the exponential snap.
    // A weapon that makes way for another leaves its hold as one that is put away.
    const bool bUp=bWant && !(HandGesture.Initialized && HandGesture.bLeaving);
    UpLinear=FMath::FInterpConstantTo(UpLinear,bUp ? 1.f : 0.f,Dt,bUp ? 1.f/.28f : 1.f/.2f);
    const bool bStride=bWant || (HandGesture.Initialized && HandGesture.bAway);
    StrideUp=FMath::FInterpConstantTo(StrideUp,bStride ? 1.f : 0.f,Dt,bStride ? 1.f/.28f : 1.f/.2f);
}

bool UPryorsBodyMesh::ClosingPump() const
{
    return ShotPump.At>=0. || (!Load.bOn && Load.Ended>=0. && Load.Tick-Load.Ended<PryorsPump::Return+(Load.bStroke ? PryorsPump::Stroke : 0.));
}

void UPryorsBodyMesh::UpdateLoad(const APryorsCharacter& Runner)
{
    using namespace PryorsPump;
    const double Now=Runner.Clock(), Length=PryorsFps::ReloadSeconds(Design,Runner.WeaponLevel());
    const double Dt=FMath::Clamp(Now-Load.Tick,0.,.1);
    if (Runner.DesignIndex()!=Design || Runner.Utility || Runner.HasCase() || !Runner.OnFootNow() || Runner.Downed() ||
        Runner.HandsTaken() || (HandGesture.Model!=INDEX_NONE && HandGesture.Model!=Design))
    {
        Load={};
        return;
    }
    Load.Tick=Now;
    Load.Body=FMath::Lerp(PryorsReload::Running(Runner.ReloadUntil,Now,Design) && ShootTarget<.5f ? 1. : 0.,Load.Body,FMath::Exp(-Dt/.06));
    if (PryorsReload::Running(Runner.ReloadUntil,Now,Design))
    {
        // Only the owner and the server know the count. The others are told that more shells follow.
        const bool bKnown=Runner.HasAuthority() || Runner.IsLocallyControlled();
        const double Start=Runner.ReloadUntil-Length;
        if (!Load.bOn) { Load.Fore=Load.Ended>=0. ? Load.Fore : ShootWeight; Load.bEmpty=bKnown ? Runner.Ammo()==0 : Runner.bReloadChain; Load.Shells=0; Load.Arm.Reset(); }
        if (!Load.bOn || FMath::Abs(Start-Load.Start)>.5*Length)
        {
            if (Load.bOn) { ++Load.Shells; Load.bEmpty=true; }
            Load.From=Load.Hand;
            Load.StartWeight=Load.Weight;
            Load.bFalling=false;
            // Another player's clock can run behind the server's. The shell then starts as it arrives, not at a time still to come.
            Load.Lag=FMath::Max(0.,Start-Now);
        }
        Load.bOn=true;
        Load.Ended=-1.;
        Load.Start=Start;
        Load.Until=Runner.ReloadUntil;
        Load.Phase=FMath::Clamp((Now+Load.Lag-Start)/Length,0.,1.);
        // The free hand is by the belt already. From the fore-end it has further to go.
        Load.Weight=FMath::Lerp(Load.StartWeight,1.,FMath::SmoothStep(0.,.38,Load.Phase));
        Load.Back=FMath::Max(0.,Load.Back-Dt*60.);
        Load.bShell=ShellShown(Load.Phase);
        return;
    }
    if (Load.bOn)
    {
        const bool bWhole=Now+Load.Lag>=Load.Until-(Runner.HasAuthority() || Runner.IsLocallyControlled() ? .03 : .1);
        Load.bOn=false;
        Load.Ended=Now-Dt;
        Load.EndWeight=Load.Weight;
        Load.bStroke=bWhole && Load.bEmpty;
        bLoadCued=false;
        Load.Stroke=1.;
        // Cut short, the hand runs on a little instead of stopping dead.
        if (bWhole) Load.Speed=FVector::ZeroVector;
        // Cut short: the shell still between the fingers falls.
        ShellsEnded=bWhole ? Load.Ended : -1.;
        Load.bShell=!bWhole && Load.bShell && Load.Phase<.5*(AtGate+Seated) && HeldModel.IsValid();
        Load.bSecond=!bWhole && Load.bSecond && HeldModel.IsValid();
        Load.bFalling=Load.bShell || Load.bSecond;
        if (Load.bShell) Load.Drop=Load.Shell*HeldModel->GetComponentTransform();
        if (Load.bSecond) Load.SecondDrop=Load.Second*HeldModel->GetComponentTransform();
    }
    if (Load.Ended<0.) return;
    Load.Fore=FMath::Min(1.,Load.Fore+Dt/.12);
    const double Since=Now-Load.Ended, Closed=Return+(Load.bStroke ? Stroke : 0.);
    Load.Weight=Load.EndWeight*(Load.Speed.IsZero() ? 1.-FMath::SmoothStep(0.,Return,Since) : FMath::Max(0.,1.-Since/Return));
    constexpr double Run=.045;
    Load.Hand.AddToTranslation(Load.Speed*Run*(FMath::Exp(-FMath::Max(0.,Since-Dt)/Run)-FMath::Exp(-Since/Run)));
    // A shot does not wait for the pump.
    if (ShootRecoil>0.f || !Load.bStroke) Load.Stroke=FMath::Max(0.,Load.Stroke-Dt/.06);
    Load.Back=Load.bStroke ? PryorsPump::Back(Since)*Load.Stroke : 0.;
    if (Load.bStroke && Load.Stroke>=1. && !bLoadCued && Since>=Cue(Return,Stroke))
    {
        bLoadCued=true;
        PumpCue=1;
    }
    if (Load.bFalling)
    {
        if (Since>.55) Load.bFalling=Load.bShell=Load.bSecond=false;
        // The hand is long back by then: nothing is left to do.
        if (!Load.bFalling && Since>=Closed) Load={};
    }
    else if (Since>=Closed) Load={};
}

void UPryorsBodyMesh::UpdateShotPump(const APryorsCharacter& Runner)
{
    using namespace PryorsPump;
    // The owner and the server keep the time of the shot, the others the time it reached them.
    const double Now=Runner.Clock(), Shot=FMath::Max(Now-Runner.ShotAge(),Runner.RemoteAt), Dt=FMath::Clamp(Now-ShotPump.Tick,0.,.1);
    ShotPump.Tick=Now;
    if (Runner.DesignIndex()!=Design || Runner.Utility || Runner.HasCase() || !Runner.OnFootNow() || Runner.Downed() ||
        Runner.HandsTaken() || (HandGesture.Model!=INDEX_NONE && HandGesture.Model!=Design))
    {
        // A shot from another weapon never works this one.
        ShotPump.At=-1.;
        ShotPump.Back=0.;
        ShotPump.Seen=Shot;
        PumpCue=-1;
        return;
    }
    if (Shot>ShotPump.Seen+.001)
    {
        ShotPump.Seen=Shot;
        ShotPump.At=Shot;
        ShotPump.bCued=false;
        PumpCue=-1;
    }
    if (Load.bOn)
    {
        // The reload came first: its closing stroke is this shot's.
        if (ShotPump.At>=0.) Load.bEmpty=true;
        ShotPump.At=-1.;
        ShotPump.Back=FMath::Max(0.,ShotPump.Back-Dt*60.);
        PumpCue=-1;
        return;
    }
    if (ShotPump.At>=0. && Now-ShotPump.At>=ShotWait+ShotStroke) ShotPump.At=-1.;
    ShotPump.Back=ShotPump.At>=0. ? PryorsPump::Back(Now-ShotPump.At,ShotWait,ShotStroke) : 0.;
    if (ShotPump.At>=0. && !ShotPump.bCued && Now-ShotPump.At>=Cue(ShotWait,ShotStroke))
    {
        ShotPump.bCued=true;
        PumpCue=1;
    }
}

double UPryorsBodyMesh::BoltSeconds() const
{
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    return Runner && BoltShot.At>=0. ? FMath::Clamp(Runner->Clock()-BoltShot.At,0.,PryorsBolt::ShotEnd) : BoltShot.Seconds;
}

PryorsBolt::FShot UPryorsBodyMesh::BoltState() const
{
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    if (!Runner || !WorkingBolt()) return {};
    const double Share=BoltShot.At>=0. ? 1. : 1.-FMath::SmoothStep(0.,PryorsBolt::ShotCut,Runner->Clock()-BoltShot.CutAt);
    return PryorsBolt::Shot(BoltSeconds(),Share);
}

void UPryorsBodyMesh::UpdateBoltShot(const APryorsCharacter& Runner)
{
    using namespace PryorsBolt;
    // The same clocks as the pump: the shot itself for the owner and the server, its arrival for the others.
    const double Now=Runner.Clock(), Shot=FMath::Max(Now-Runner.ShotAge(),Runner.RemoteAt);
    if (Runner.DesignIndex()!=Design || Runner.Utility || Runner.HasCase() || !Runner.OnFootNow() || Runner.Downed() ||
        Runner.HandsTaken() || (HandGesture.Model!=INDEX_NONE && HandGesture.Model!=Design))
    {
        BoltShot={};
        // A shot from another weapon never works this one.
        BoltShot.Seen=Shot;
        return;
    }
    // Runs after UpdateShotPump, which asks for silence on every other weapon.
    PumpCue=0;
    if (Shot>BoltShot.Seen+.001)
    {
        BoltShot.Seen=BoltShot.At=Shot;
        BoltShot.CutAt=-1.;
        BoltShot.bCued=false;
        PumpCue=-1;
    }
    // After the last round the reload takes over, and closes the bolt itself. The hand and the bolt go home from where they were.
    if (BoltShot.At>=0. && Runner.ReloadUntil>Now)
    {
        BoltShot.Seconds=FMath::Clamp(Now-BoltShot.At,0.,ShotEnd);
        BoltShot.At=-1.;
        BoltShot.CutAt=Now;
        if (BoltShot.bCued) PumpCue=-1;
    }
    if (BoltShot.At>=0. && Now-BoltShot.At>=ShotEnd) BoltShot.At=-1.;
    if (BoltShot.CutAt>=0. && Now-BoltShot.CutAt>=ShotCut) BoltShot.CutAt=-1.;
    if (BoltShot.At<0.) return;
    BoltShot.Seconds=Now-BoltShot.At;
    if (!BoltShot.bCued && BoltShot.Seconds>=ShotCue)
    {
        BoltShot.bCued=true;
        PumpCue=1;
    }
}

void UPryorsBodyMesh::SetShellParts(UStaticMeshComponent* Fore,UStaticMeshComponent* Hull,UStaticMeshComponent* Head,
    UStaticMeshComponent* InNextHull,UStaticMeshComponent* InNextHead)
{
    ForeEnd=Fore;
    ShellHull=Hull;
    ShellHead=Head;
    NextHull=InNextHull;
    NextHead=InNextHead;
}

bool UPryorsBodyMesh::SetMagParts(UStaticMeshComponent* Piece,UStaticMeshComponent* Style,const FTransform& Bind)
{
    MagPiece=Piece;
    MagStyle=Style;
    MagBind=Bind;
    return Magazine.bOn || Pull.bCarries || Swapped.Running();
}

void UPryorsBodyMesh::UpdateMag(const APryorsCharacter& Runner)
{
    const double Now=Runner.Clock(), Dt=FMath::Clamp(Now-Magazine.Tick,0.,.1);
    Magazine.Tick=Now;
    if (!Runner.OnFootNow() || Runner.Downed() || Runner.HasCase() || Runner.HandsTaken()) { Magazine={}; return; }
    if (Runner.DesignIndex()==PryorsMag::Design && !Runner.Utility && Runner.ReloadUntil>Now)
    {
        Magazine.bOn=true;
        Magazine.Until=Runner.ReloadUntil;
        Magazine.Phase=FMath::Clamp(1.-(Runner.ReloadUntil-Now)/PryorsFps::ReloadSeconds(PryorsMag::Design,Runner.WeaponLevel()),0.,1.);
        Magazine.Weight=PryorsMag::Hand(Magazine.Phase);
        return;
    }
    // Cut short: the hand leaves from where it was instead of jumping to the next pose.
    Magazine.bOn=false;
    Magazine.Weight=FMath::Max(0.,Magazine.Weight-Dt/.18);
}

void UPryorsBodyMesh::ShowExchange(bool bFree,bool bArms,bool bInHand)
{
    auto& Runner=*CastChecked<APryorsCharacter>(GetOwner());
    const auto* Held=Cast<UStaticMeshComponent>(HeldModel.Get());
    const int32 Design=Runner.DesignIndex(), Level=Held ? PryorsWeaponLevels::LevelOf(Design,Held->GetStaticMesh()) : INDEX_NONE;
    const bool bKnown=Runner.IsLocallyControlled() && !Runner.IsBot();
    PryorsReloadClip::FInput In;
    In.Design=Design;
    In.bRight=MirrorWeight>.5f;
    In.Cross=FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*double(MirrorWeight)));
    // Only its owner knows that the GR-12 was empty.
    In.Variant=PryorsReloadClip::Variant(Design,Level>=0 && (PryorsWeaponLevels::Parts[Design].Magazines & (1<<Level)),
        bKnown && (Runner.bReloadEmpty || Runner.Ammo()==0),In.bRight);
    In.Now=Runner.Clock();
    In.Until=Runner.ReloadUntil;
    In.Span=PryorsFps::ReloadSeconds(Design,Runner.WeaponLevel());
    In.Dt=PoseDelta;
    In.bFree=bFree;
    In.bArms=bArms;
    In.bShot=In.Now-Runner.ShownShotAt()<.3;
    if (const auto* Pulled=PryorsPull::Of(Design)) In.Leave=Pulled->Off/Pulled->Length+.2/In.Span;
    // Over the left shoulder the hand of the magazine also works the bolt.
    else if (Design==PryorsBolt::Design && In.bRight) In.Leave=.79;
    else if (Design==PryorsPump::Design)
    {
        const bool bTail=!Load.bOn && ShellsEnded>=0. && In.Now-ShellsEnded<1.2;
        In.Until=Load.bOn ? In.Now+1. : 0.;
        In.Shell=Load.Shells;
        In.Cycle=Load.Phase;
        In.Since=bTail ? In.Now-ShellsEnded : -1.;
        // The others are only told that more shells follow when it was empty.
        In.bAnother=Runner.HasAuthority() || Runner.IsLocallyControlled() ? Runner.ShellFollows() : Runner.bReloadChain;
        // The pump waits for the hand.
        if (Load.bStroke) In.Leave=PryorsPump::Return;
        if (Load.bOn) ShellsEnded=-1.;
    }
    PryorsReloadClip::Update(Swapped,In);
    if (!Swapped.Active()) return;
    const auto* Mesh=GetSkeletalMeshAsset();
    auto& Settled=GetEditableComponentSpaceTransforms();
    // The limits of the next frame start from the arms underneath.
    if (UnderGesture.Num()!=Settled.Num())
    {
        UnderGesture=Settled;
        UnderWeapon=Held ? Held->GetRelativeTransform().GetRotation() : FQuat::Identity;
    }
    const FTransform Weapon=bInHand && Held ? Held->GetRelativeTransform() : HeldGrip*GripRight*Settled[GripBone];
    PryorsReloadClip::Apply(Swapped,Settled,Mesh->GetRefSkeleton(),Weapon,CrouchUpper,bRavenHands);
    if (!Swapped.Running()) return;
    if (Design==PryorsPump::Design)
    {
        if (!Load.bOn) return;
        // The two take turns: the one on its way in, and the one that waits.
        const int32 Now=Load.Shells%2, Next=1-Now;
        Load.bShell=Swapped.bPart[Now];
        Load.bSecond=Swapped.bPart[Next];
        if (Load.bShell) Load.Shell=Swapped.Part[Now];
        if (Load.bSecond) Load.Second=Swapped.Part[Next];
        PlaceShell();
        return;
    }
    if (!Swapped.bPart[0]) return;
    if (FPryorsCylinder::Loads(Design)) Runner.WorldReload.Cylinder().Carry(Swapped.Part[0]);
    else if (MagPiece.IsValid())
    {
        MagPiece->SetRelativeTransform(Swapped.Part[0]);
        if (MagStyle.IsValid()) MagStyle->SetRelativeTransform(MagBind*Swapped.Part[0]);
    }
}

void UPryorsBodyMesh::PlaceShell()
{
    if (auto* Fore=ForeEnd.Get())
    {
        Fore->SetRelativeTransform(FTransform(FVector(-PumpBack(),0.,0.)));
        if (Fore->bHiddenInGame) Fore->SetHiddenInGame(false);
    }
    // The basic cylinder stands on Z. The brass closes the rear of the hull, slightly wider.
    static const FQuat Lie=FQuat::FindBetweenNormals(FVector::UpVector,FVector::ForwardVector);
    const FTransform Red(Lie,FVector::ZeroVector,FVector(.021,.021,.055)), Brass(Lie,FVector(-2.6,0.,0.),FVector(.0235,.0235,.017));
    const auto Put=[&](UStaticMeshComponent* Hull,UStaticMeshComponent* Head,bool bSeen,const FTransform& InHand,const FTransform& Drop)
    {
        if (!Hull || !Head) return;
        if (Hull->bHiddenInGame==bSeen) Hull->SetHiddenInGame(!bSeen);
        if (Head->bHiddenInGame==bSeen) Head->SetHiddenInGame(!bSeen);
        if (!bSeen) return;
        if (!Load.bFalling)
        {
            Hull->SetRelativeTransform(Red*InHand);
            Head->SetRelativeTransform(Brass*InHand);
            return;
        }
        const double Fall=Load.Tick-Load.Ended;
        FTransform At=Drop;
        At.AddToTranslation(FVector(0.,0.,-490.*Fall*Fall));
        At.SetRotation(At.GetRotation()*FRotator(-Fall*260.,0.,Fall*90.).Quaternion());
        Hull->SetWorldTransform(Red*At);
        Head->SetWorldTransform(Brass*At);
    };
    Put(ShellHull.Get(),ShellHead.Get(),Load.bShell,Load.Shell,Load.Drop);
    Put(NextHull.Get(),NextHead.Get(),Load.bSecond,Load.Second,Load.SecondDrop);
}

void UPryorsBodyMesh::SetShootPose(const UAnimSequence* Clip,float Weight,float Recoil,float Dt,bool bCalled)
{
    constexpr float Called=.215f/.05f;
    ShootClip=Clip;
    const float Target=Clip ? FMath::Clamp(Weight,0.f,1.f) : 0.f;
    const int32 Mode=Motion.Clip()==Gesture11::StartStop
        ? (Motion.Seconds()<2.98 ? Gesture11::Walk : Gesture11::Idle) : Motion.Clip();
    ShootTarget=Target;
    // The shells go in with the weapon at the shoulder, as when it fires, until the hand is back on the fore-end.
    const auto* Loader=Cast<APryorsCharacter>(GetOwner());
    const bool bShells=Loader && Loader->DesignIndex()==PryorsPump::Design && !Loader->Utility && !Loader->HasCase() && Loader->OnFootNow() &&
        (PryorsReload::Running(Loader->ReloadUntil,Loader->Clock(),PryorsPump::Design) || ClosingPump());
    // The AWX also stays there until its bolt is closed, even when a sprint starts.
    const float Raised=Clip && (bShells || BoltShot.At>=0.) ? 1.f : Target;
    const float Hurry=bCalled && Target>0.f ? Called : 1.f;
    CallLeft=Hurry>1.f && ShootWeight<.999f ? .1f : FMath::Max(0.f,CallLeft-Dt);
    FreeArm.Tick(Mode,Raised,Dt,Motion.Stride(),Hurry);
    // The world rig shares one reversible 215 ms envelope across the chest,
    // both shoulders and both hands.
    if (HandGesture.Initialized)
    {
        if (Raised!=ShootGoal)
        {
            ShootGoal=Raised;
            ShootFrom=ShootWeight;
            ShootAge=0.f;
        }
        ShootAge+=Dt*Hurry;
        // The sights come up on that envelope. They go down over 420 ms with soft ends, so stopping or walking off never
        // drops the weapon, and raising them again starts from wherever they are.
        const auto Along=[this](float Span)
        {
            const float T=FMath::Clamp(ShootAge/Span,0.f,1.f);
            return FMath::Lerp(T,FMath::SmoothStep(0.f,1.f,T),.5f);
        };
        ShootWeight=Raised>0.f ? FMath::Max(float(FreeArm.Focus),ShootFrom>0.f ? FMath::Lerp(ShootFrom,Raised,Along(.215f)) : 0.f) :
            ShootFrom*(1.f-Along(.42f));
    }
    else
    {
        // A shot raises it at once. A reload takes the time the hand needs to reach the belt, and starts from rest.
        if (Raised>Target)
        {
            if (Load.Rise<=0.) Load.RiseFrom=ShootWeight;
            Load.Rise=FMath::Min(1.,Load.Rise+double(Dt)/.25);
            ShootWeight=float(FMath::Lerp(Load.RiseFrom,1.,FMath::SmoothStep(0.,1.,Load.Rise)));
        }
        else
        {
            Load.Rise=0.;
            ShootWeight=FMath::FInterpTo(ShootWeight,Target,Dt,Target>ShootWeight ? 20.f*Hurry : 7.f);
        }
        if (ShootWeight<.001f) ShootWeight=0;
    }
    ShootRecoil=Recoil;
}

bool UPryorsBodyMesh::SampleShootPose(const FReferenceSkeleton& Ref)
{
    const UAnimSequence* Clip=ShootClip.Get();
    const int32 Root=Ref.FindBoneIndex(TEXT("spine_01"));
    if (!Clip || Root==INDEX_NONE) return false;
    if (CachedShootClip.Get()!=Clip || ShootLocal.Num()!=Ref.GetNum())
    {
        // Sample the first frame once per clip. Bones are matched by name so the
        // shared mannequin clips also drive bodies built on a compatible skeleton.
        CachedShootClip=Clip;
        const USkeleton* Source=Clip->GetSkeleton();
        if (!Source) return false;
        const FReferenceSkeleton& ClipRef=Source->GetReferenceSkeleton();
        const FAnimExtractContext Start(0.0);
        ShootLocal.SetNum(Ref.GetNum());
        ShootTracked.Init(false,Ref.GetNum());
        TArray<FQuat> Component;
        Component.SetNum(Ref.GetNum());
        for (int32 Bone=0;Bone<Ref.GetNum();++Bone)
        {
            ShootLocal[Bone]=Ref.GetRefBonePose()[Bone].GetRotation();
            const int32 ClipBone=ClipRef.FindBoneIndex(Ref.GetBoneName(Bone));
            if (ClipBone!=INDEX_NONE)
            {
                FTransform Local;
                Clip->GetBoneTransform(Local,FSkeletonPoseBoneIndex(ClipBone),Start,false);
                ShootLocal[Bone]=Local.GetRotation();
                ShootTracked[Bone]=true;
            }
            const int32 Parent=Ref.GetParentIndex(Bone);
            Component[Bone]=Parent==INDEX_NONE ? ShootLocal[Bone] : Component[Parent]*ShootLocal[Bone];
        }
        ShootRoot=Component[Root];
    }
    return true;
}

// Each clip carries its own palm: between the idle and the jog the knuckles moved up to 0.7 cm, and the support grip,
// which is solved from them, turned with it at every change of direction. A ready weapon keeps the idle clip's palm.
void UPryorsBodyMesh::SteadyPalms(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref)
{
    const UAnimSequence* Clip=ShootClip.Get();
    if (!bPalmsReady || !Clip || Pose.Num()!=Ref.GetNum()) return;
    if (PalmClip.Get()!=Clip || PalmMesh.Get()!=GetSkeletalMeshAsset())
    {
        const UAnimInstance* Player=GetAnimInstance();
        if (!Player || !Player->GetRequiredBones().IsValid()) return;
        const FBoneContainer& Bones=Player->GetRequiredBones();
        FMemMark Mark(FMemStack::Get());
        FCompactPose Sample;
        Sample.SetBoneContainer(&Bones);
        FBlendedCurve Curve;
        Curve.InitFrom(Bones);
        UE::Anim::FStackAttributeContainer Attributes;
        FAnimationPoseData Data(Sample,Curve,Attributes);
        // Through the player's own retargeting, as the clip is shown.
        Clip->GetAnimationPose(Data,FAnimExtractContext(0.0));
        TArray<TPair<int32,FVector>> Found;
        for (const FLimb& Arm:Arms)
        {
            const int32 Hand=Ref.FindBoneIndex(Arm.End);
            for (int32 Bone=0;Bone<Ref.GetNum();++Bone)
            {
                if (Hand==INDEX_NONE || Ref.GetParentIndex(Bone)!=Hand) continue;
                const FCompactPoseBoneIndex Compact=Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bone));
                // A far level of detail without fingers has nothing to keep.
                if (!Sample.IsValidIndex(Compact)) return;
                Found.Emplace(Bone,Sample[Compact].GetTranslation());
            }
        }
        Palms=MoveTemp(Found);
        PalmClip=Clip;
        PalmMesh=GetSkeletalMeshAsset();
    }
    for (const auto& Knuckle:Palms)
        TransformBranch(Pose,Ref,Knuckle.Key,FQuat::Identity,Pose[Ref.GetParentIndex(Knuckle.Key)].TransformPosition(Knuckle.Value));
}

// The right fingers close round the grip as they do at the sights. The gait clips leave that hand open.
void UPryorsBodyMesh::CloseGrip(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Weight)
{
    if (Weight<=.001 || Pose.Num()!=Ref.GetNum() || !SampleShootPose(Ref)) return;
    for (const TCHAR* Finger:{TEXT("thumb"),TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")})
        for (const TCHAR* Joint:{TEXT("metacarpal"),TEXT("01"),TEXT("02"),TEXT("03")})
        {
            const int32 Bone=Ref.FindBoneIndex(*FString::Printf(TEXT("%s_%s_r"),Finger,Joint));
            if (!Pose.IsValidIndex(Bone) || !ShootTracked[Bone]) continue;
            const FQuat Parent=Pose[Ref.GetParentIndex(Bone)].GetRotation(), Now=Pose[Bone].GetRotation();
            const FQuat Wanted=Parent*FQuat::Slerp(Parent.Inverse()*Now,ShootLocal[Bone],Weight);
            TransformBranch(Pose,Ref,Bone,(Wanted*Now.Inverse()).GetNormalized(),Pose[Bone].GetLocation());
        }
}

void UPryorsBodyMesh::ApplyShootPose(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref)
{
    const int32 Root=Ref.FindBoneIndex(TEXT("spine_01"));
    if (!Pose.IsValidIndex(Root) || Pose.Num()!=Ref.GetNum() || !SampleShootPose(Ref)) return;
    const float W=ShootWeight;
    // Keep each bone's current offset from its parent and change only the rotations, so
    // bone lengths stay those of the body. The torso ignores the stride's pelvis twist.
    TArray<FTransform,TInlineAllocator<96>> Local;
    Local.SetNum(Pose.Num());
    for (int32 Bone=Root+1;Bone<Pose.Num();++Bone)
        if (Ref.BoneIsChildOf(Bone,Root)) Local[Bone]=Pose[Bone].GetRelativeTransform(Pose[Ref.GetParentIndex(Bone)]);
    Pose[Root].SetRotation(FQuat::Slerp(Pose[Root].GetRotation(),ShootRoot,W).GetNormalized());
    for (int32 Bone=Root+1;Bone<Pose.Num();++Bone)
    {
        if (!Ref.BoneIsChildOf(Bone,Root)) continue;
        FTransform Part=Local[Bone];
        if (ShootTracked[Bone]) Part.SetRotation(FQuat::Slerp(Part.GetRotation(),ShootLocal[Bone],W).GetNormalized());
        Pose[Bone]=Part*Pose[Ref.GetParentIndex(Bone)];
    }
}

// Keeps the head inside what a neck allows over the chest, measured from the reference pose like Tests/amplitudes.py.
// With the chest leaning, the sighted head would otherwise bend it past its range. X is lateral, Y forward, Z up.
static FQuat NeckRange(const FReferenceSkeleton& Ref,int32 Chest,int32 Head,const FQuat& ChestNow,const FQuat& HeadNow)
{
    const auto Bind=[&Ref](int32 Bone)
    {
        FQuat Turn=FQuat::Identity;
        for (;Bone!=INDEX_NONE;Bone=Ref.GetParentIndex(Bone)) Turn=Ref.GetRefBonePose()[Bone].GetRotation()*Turn;
        return Turn.GetNormalized();
    };
    const FQuat ChestTurn=ChestNow*Bind(Chest).Inverse(), HeadBind=Bind(Head);
    const FQuat Bend=ChestTurn.Inverse()*HeadNow*HeadBind.Inverse();
    const FVector Face=Bend.RotateVector(FVector::RightVector);
    const double Pitch=FMath::Asin(FMath::Clamp(-Face.Z,-1.,1.));
    const double Roll=FMath::Atan2(Bend.RotateVector(FVector::ForwardVector).Z,Bend.RotateVector(FVector::UpVector).Z);
    const double Up=FMath::DegreesToRadians(58.), Down=FMath::DegreesToRadians(48.), Side=FMath::DegreesToRadians(38.);
    if (Pitch>=-Up && Pitch<=Down && FMath::Abs(Roll)<=Side) return HeadNow;
    const FQuat Kept=FQuat(FVector::UpVector,-FMath::Atan2(Face.X,Face.Y))*
        FQuat(FVector::ForwardVector,-FMath::Clamp(Pitch,-Up,Down))*FQuat(FVector::RightVector,-FMath::Clamp(Roll,-Side,Side));
    return (ChestTurn*Kept*HeadBind).GetNormalized();
}

// 1 where the chest leans as far as it does walking crouched, 0 standing crouched, which leans about 32 degrees.
static double LowLean(TArrayView<const FTransform> Pose,const FReferenceSkeleton& Ref)
{
    const int32 Chest=Ref.FindBoneIndex(TEXT("spine_05"));
    if (!Pose.IsValidIndex(Chest)) return 0.;
    const FVector Front=(Pose[Chest].GetRotation()*FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Chest).GetRotation().Inverse()).RotateVector(FVector::RightVector);
    return FMath::SmoothStep(40.,70.,FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(-Front.Z,-1.,1.))));
}

// Crouched, a shot or a reload moves only the arms: the spine and the neck keep the crouch, so the head and its
// hit area do not rise with every trigger pull. The hold comes over whole from the standing pose and keeps its place
// beside the head, so the barrel stays on the view.
void UPryorsBodyMesh::KeepLowTorso(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,TArrayView<const FTransform> Rest,double Weight,int32 Design)
{
    static const FName Chain[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04"),TEXT("spine_05"),TEXT("neck_01"),TEXT("neck_02")};
    const int32 Head=Ref.FindBoneIndex(TEXT("head"));
    if (Weight<=.001 || Rest.Num()!=Pose.Num() || !Pose.IsValidIndex(Head)) return;
    const FTransform Sighted=Pose[Head];
    FTransform Hands[2];
    FVector Elbows[2], Shoulders[2];
    for (int32 I=0;I<2;++I)
    {
        const int32 Top=Ref.FindBoneIndex(Arms[I].Upper), Mid=Ref.FindBoneIndex(Arms[I].Lower), End=Ref.FindBoneIndex(Arms[I].End);
        if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(End)) return;
        Hands[I]=Pose[End];
        Shoulders[I]=Pose[Top].GetLocation();
        Elbows[I]=Pose[Mid].GetLocation()-Pose[End].GetLocation();
    }
    for (const FName Name:Chain)
    {
        const int32 Bone=Ref.FindBoneIndex(Name);
        if (!Pose.IsValidIndex(Bone)) continue;
        const FQuat Now=Pose[Bone].GetRotation();
        TransformBranch(Pose,Ref,Bone,(FQuat::Slerp(Now,Rest[Bone].GetRotation(),Weight)*Now.Inverse()).GetNormalized(),Pose[Bone].GetLocation());
    }
    // The eyes stay on the sights, as far as the neck allows.
    const int32 Chest=Ref.FindBoneIndex(TEXT("spine_05"));
    if (!Pose.IsValidIndex(Chest)) return;
    // Sidestepping crouched leaves the support shoulder behind the other one, and it would pull the GR-12's stock into
    // the chest. The spine turns level, without rising, until that shoulder is 8 cm ahead. The three long K trials need 5.
    if (const double Apart=Design==PryorsDrum::Design ? 8. : PryorsTrialFit::LongStock(Design) ? 5. : 0.; Apart>0.)
    {
        const FVector Front=(Pose[Chest].GetRotation()*FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Chest).GetRotation().Inverse()).RotateVector(FVector::RightVector);
        const double Lean=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(-Front.Z,-1.,1.)));
        const FVector Across=Pose[Ref.FindBoneIndex(Arms[0].Upper)].GetLocation()-Pose[Ref.FindBoneIndex(Arms[1].Upper)].GetLocation();
        const double Short=FMath::Asin(FMath::Min(1.,Apart/FMath::Max(1.,Across.Size2D())))-FMath::Atan2(Across.Y,Across.X);
        // Eased around zero, so a stride that crosses the limit never snaps.
        const double Turn=.5*(Short+FMath::Sqrt(Short*Short+.01))*FMath::SmoothStep(40.,70.,Lean)*Weight*FMath::SmoothStep(0.,1.,double(ShootWeight));
        for (int32 I=0;I<5 && Turn>0.;++I)
            if (const int32 Bone=Ref.FindBoneIndex(Chain[I]); Pose.IsValidIndex(Bone))
                TransformBranch(Pose,Ref,Bone,FQuat(FVector::UpVector,Turn/5.),Pose[Bone].GetLocation());
    }
    const FQuat Look=NeckRange(Ref,Chest,Head,Pose[Chest].GetRotation(),Sighted.GetRotation());
    TransformBranch(Pose,Ref,Head,(Look*Pose[Head].GetRotation().Inverse()).GetNormalized(),Pose[Head].GetLocation());
    FVector Shift=Pose[Head].GetLocation()-Sighted.GetLocation();
    // The crouch pushes the head ahead of the shoulders and turns the chest while strafing. Bring the weapon back
    // with the shoulder that stays furthest behind, so both hands still reach their grips.
    for (int32 I=0;I<2;++I)
    {
        const FVector Moved=Pose[Ref.FindBoneIndex(Arms[I].Upper)].GetLocation()-Shoulders[I];
        Shift.Y=FMath::Min(Shift.Y,Moved.Y);
        Shift.Z=FMath::Min(Shift.Z,Moved.Z);
    }
    // The weapon goes round the head with the view, and here the chest does not follow: looking steeply down over a crouched
    // walk it came back into the face, and looking steeply up it went over the shoulder. Past 30 degrees down and 45 up the
    // barrel keeps following the view, and the hands only a quarter of it. Any sooner, looking up put the stock in the chest.
    {
        const double Free=AimPitch<0.f ? 30. : 45.;
        const double Past=FMath::Max(0.,FMath::Abs(double(AimPitch))-Free)*.75*(AimPitch<0.f ? LowLean(Pose,Ref) : 1.);
        const double Back=(AimPitch<0.f ? 1. : -1.)*Past*AimWeight*FMath::SmoothStep(0.,1.,double(ShootWeight));
        const FVector Out=Hands[1].GetLocation()-Sighted.GetLocation();
        Shift+=(FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Back)).RotateVector(Out)-Out)*Weight;
    }
    // Looking up from there, the VX-9's stock rested inside the cheek.
    if (Design==7) Shift+=FVector(-1.5,2.,-1.)*(FMath::SmoothStep(15.,45.,double(AimPitch))*Weight*FMath::SmoothStep(0.,1.,double(ShootWeight)));
    // Walking crouched with the eyes on the ground, the two longest bodies reached the jaw.
    if (Design==11 || Design==12)
        Shift+=FVector(-1.,0.,Design==11 ? -3.8 : -1.5)*(FMath::SmoothStep(15.,40.,-double(AimPitch))*LowLean(Pose,Ref)*Weight*FMath::SmoothStep(0.,1.,double(ShootWeight)));
    // Walking crouched the chest leans over 70 degrees and the shoulder behind it takes the stock into the body. The
    // weapon goes ahead of the chest and the support hand slides back to reach it. Standing crouched leans about 32.
    static constexpr double Clear[][3]={{10.,7.,7.3},{},{6.,5.,3.},{},{8.,6.,5.},{6.,5.,4.},{9.,8.,10.},{7.,5.,5.}}; // forward, down, slide. The AWX has its own below
    const int32 ClearanceProfile=PryorsTrialFit::HandProfile(Design);
    if (ClearanceProfile>=0 && ClearanceProfile<UE_ARRAY_COUNT(Clear))
    {
        const double Bow=LowLean(Pose,Ref)*Weight*FMath::SmoothStep(0.,1.,double(ShootWeight));
        const auto& Clearance=Clear[ClearanceProfile];
        Shift+=FVector(0.,Clearance[0],-Clearance[1])*Bow;
        LowSlide=Clearance[2]*Bow;
        // Strafing towards the weapon's side brings that shoulder ahead of the other, up to 8 cm, and the KA-47's stock back
        // into the chest. The support arm is already straight, so the weapon goes under the chest and inwards. Walking
        // ahead keeps this shoulder at least 5 cm behind.
        if (Design==4 || Design==0)
        {
            const double Lead=Pose[Ref.FindBoneIndex(Arms[1].Upper)].GetLocation().Y-Pose[Ref.FindBoneIndex(Arms[0].Upper)].GetLocation().Y;
            // The MK4-A's shorter stock only needs a little of it.
            Shift+=(Design==4 ? FVector(3.5,1.,-7.) : FVector(0.,3.,-2.5))*(FMath::SmoothStep(-2.8,2.,Lead)*Bow);
        }
        else if (PryorsTrialFit::LongStock(Design))
        {
            const double Lead=Pose[Ref.FindBoneIndex(Arms[1].Upper)].GetLocation().Y-Pose[Ref.FindBoneIndex(Arms[0].Upper)].GetLocation().Y;
            Shift+=FVector(-4.,5.,0.)*(FMath::SmoothStep(-2.8,2.,Lead)*Bow);
        }
        // Hush's forearm is thicker than Raven's and would lie inside the R-880's straight stock: his elbow swings out
        // beside it, and the weapon moves out as well, clear of the ribs on a sidestep and with the wrist straighter.
        if (Design==2 && !bRavenHands)
        {
            Shift.X-=2.*Bow;
            LowElbow=7.*Bow;
        }
        // Between standing and crouched the shoulders fall behind the head and would draw the stock through the
        // neck. The weapon keeps its distance to the head instead, and only the crouch moves it:
        // strides, shots and turns never do. FreeStock carries it on once standing, where this pose no longer runs.
        if (StockHoldValues(Design))
        {
            double Path=FMath::SmoothStep(0.,1.,double(StockPassing))*FMath::SmoothStep(0.,StockLow,double(CrouchUpperRaw))*FMath::SmoothStep(0.,1.,double(ShootWeight));
#if !UE_BUILD_SHIPPING
            if (!PryorsReady::CVarStockPath.GetValueOnAnyThread()) Path=0.;
#endif
            const double Ahead=Pose[Head].GetLocation().Y-Sighted.GetLocation().Y-5.*CrouchUpper-3.;
            Shift.Y=FMath::Lerp(Shift.Y,Ahead,Path);
        }
    }
    // Reloading, the leaning chest folds the firing elbow past its range. The three long K trials go further ahead.
    if (PryorsTrialFit::LongStock(Design))
        Shift.Y+=6.*FMath::SmoothStep(0.,1.,double(TrialReload))*LowLean(Pose,Ref)*Weight;
    // The AWX's stock is the longest and reaches the chest and the upper arm, so it needs more than a shift: the chest
    // turns level until the support shoulder leads by Blade, that collarbone comes forward for the straight support arm
    // and the firing elbow swings about the line from shoulder to wrist. A reload has its own hold, and the right hand
    // needs another to work the bolt.
    double Swing=0.;
    if (Design==PryorsBolt::Design)
    {
        struct FHold { double Ahead, Down, Slide, Collar, Elbow, Aside, Blade; }; // cm and degrees
        static constexpr FHold Aim={6.,9.5,2.,42.,24.,2.3,31.}, Refill={-3.,-4.,0.,30.,-30.,-11.,30.}, Lever={-10.,11.5,0.,42.,40.,4.5,36.};
        if (const auto* Shooter=Cast<APryorsCharacter>(GetOwner()); Shooter && Shooter->ReloadUntil>Shooter->Clock())
            LowBolt=FMath::SmoothStep(.67,.79,1.-(Shooter->ReloadUntil-Shooter->Clock())/PryorsFps::ReloadSeconds(Design,Shooter->WeaponLevel()));
        // Over the left shoulder the free hand works the bolt and the hold stays. The elbow leads and the weapon follows.
        const double Turned=LowBolt*(1.-MirrorWeight), Moved=FMath::SmoothStep(0.,.7,Turned);
        const double Raised=FMath::SmoothStep(0.,1.,double(ShootWeight)), Loading=1.-FMath::SmoothStep(0.,1.,double(CarryWeight));
        const double Share=Raised*(1.-Loading)+Loading, Bow=LowLean(Pose,Ref)*Weight*FMath::Min(1.,Share);
        const auto Mix=[&](double FHold::*Part,double At){ return FMath::Lerp(Aim.*Part,FMath::Lerp(Refill.*Part,Lever.*Part,At),Loading/FMath::Max(.001,Share)); };
        const int32 Far=Ref.FindBoneIndex(Arms[0].Upper), Collar=Ref.FindBoneIndex(TEXT("clavicle_l"));
        const FVector Across=Pose[Far].GetLocation()-Pose[Ref.FindBoneIndex(Arms[1].Upper)].GetLocation();
        const double Turn=FMath::Clamp(Mix(&FHold::Blade,Moved)-FMath::RadiansToDegrees(FMath::Atan2(Across.Y,Across.X)),-40.,40.)*Bow;
        const double Before=Pose[Head].GetLocation().X;
        for (const TCHAR* Name:{TEXT("spine_04"),TEXT("spine_05")})
            if (const int32 Bone=Ref.FindBoneIndex(Name); Pose.IsValidIndex(Bone))
                TransformBranch(Pose,Ref,Bone,FQuat(FVector::UpVector,FMath::DegreesToRadians(.5*Turn)),Pose[Bone].GetLocation());
        const FQuat Again=NeckRange(Ref,Chest,Head,Pose[Chest].GetRotation(),Sighted.GetRotation());
        TransformBranch(Pose,Ref,Head,(Again*Pose[Head].GetRotation().Inverse()).GetNormalized(),Pose[Head].GetLocation());
        // The hold keeps its place beside the head. It passes ahead of the arm as the elbow changes sides.
        Shift.X+=Pose[Head].GetLocation().X-Before;
        // Clear the upper arm early, then give the support hand its reach back as the lever comes round.
        const double Crossing=4.*Turned*(1.-Turned)*Loading;
        Shift+=FVector(Mix(&FHold::Aside,Moved),Mix(&FHold::Ahead,Moved)+17.*Crossing,-Mix(&FHold::Down,Moved))*Bow;
        LowSlide=Mix(&FHold::Slide,Moved)*Bow;
        // Let the butt clear the upper arm before leading with the elbow.
        const double ElbowLead=FMath::SmoothStep(.08,.44,Turned);
        Swing=(Mix(&FHold::Elbow,Turned)+60.*ElbowLead*Crossing)*Bow;
        if (Pose.IsValidIndex(Collar))
            TransformBranch(Pose,Ref,Collar,FQuat(FVector::CrossProduct(Pose[Far].GetLocation()-Pose[Collar].GetLocation(),FVector::RightVector).GetSafeNormal(),
                FMath::DegreesToRadians(Mix(&FHold::Collar,Moved)*Bow)),Pose[Collar].GetLocation());
    }
    for (int32 I=0;I<2;++I)
    {
        const int32 End=Ref.FindBoneIndex(Arms[I].End);
        FBendMemory Bend;
        // Aim the elbow at where the forearm lies straight behind the approved wrist.
        const FVector Goal=Hands[I].GetLocation()+Shift;
        const FVector Pole=Goal+Elbows[I]-Pose[Ref.FindBoneIndex(Arms[I].Upper)].GetLocation();
        Reach(Pose,Ref,Arms[I],Goal,Pole,1.f,0.,0.,Bend,0.,true);
        if (const int32 Top=Ref.FindBoneIndex(Arms[I].Upper); I==1 && Swing!=0.)
            TransformBranch(Pose,Ref,Top,FQuat((Pose[End].GetLocation()-Pose[Top].GetLocation()).GetSafeNormal(),FMath::DegreesToRadians(Swing)),Pose[Top].GetLocation());
        TransformBranch(Pose,Ref,End,(Hands[I].GetRotation()*Pose[End].GetRotation().Inverse()).GetNormalized(),Pose[End].GetLocation());
    }
}

// Aiming still, a long stock ran into the shoulder standing and into the chest crouched. The weapon is held a
// little ahead and outwards, by a fixed amount for each stance.
// Walking crouched has its own room in KeepLowTorso. Only the stance and the hold move it, never the stride or a shot.
template<class FBendMemory>
static void FreeStock(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const double* Hold,double Weight,double Low,double Raw,double Passing,double Pitch,double& Slide)
{
    if (!Hold || Weight<=.001) return;
#if !UE_BUILD_SHIPPING
    if (!PryorsReady::CVarStockPath.GetValueOnAnyThread()) return;
#endif
    FTransform Held[2];
    FVector Moved=FVector::ZeroVector;
    for (int32 I=0;I<2;++I)
    {
        const int32 End=Ref.FindBoneIndex(Arms[I].End);
        if (!Pose.IsValidIndex(End)) return;
        Held[I]=Pose[End];
    }
    // The longest stocks and the furthest grips: a level turn of the chest gives room to the stock and reach to the
    // support arm at once. Standing, the walk already takes most of the spine's range, crouched it leaves far more. The eyes stay on the target and the weapon follows the head.
    if (const int32 Head=Ref.FindBoneIndex(TEXT("head")); Hold[10]!=0. && Pose.IsValidIndex(Head))
    {
        const FTransform Sighted=Pose[Head];
        static const FName Chain[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04"),TEXT("spine_05")};
        for (const FName Name:Chain)
            if (const int32 Bone=Ref.FindBoneIndex(Name); Pose.IsValidIndex(Bone))
                TransformBranch(Pose,Ref,Bone,FQuat(FVector::UpVector,FMath::DegreesToRadians(Hold[10]*FMath::Lerp(1.,4.,Low)*Weight/UE_ARRAY_COUNT(Chain))),Pose[Bone].GetLocation());
        TransformBranch(Pose,Ref,Head,(Sighted.GetRotation()*Pose[Head].GetRotation().Inverse()).GetNormalized(),Pose[Head].GetLocation());
        Moved=Pose[Head].GetLocation()-Sighted.GetLocation();
    }
    const double Upright=1.-FMath::SmoothStep(0.,StockLow,Raw); // KeepLowTorso holds the weapon 3 cm back until here
    const double Still=1.-LowLean(Pose,Ref)*Low, Rise=FMath::DegreesToRadians(Pitch);
    const auto Mix=[&](int32 I){ return FMath::Lerp(Hold[I],Hold[I+4]*Still,Low)*Weight; };
    // Without walking it never passes closer to the body than it is held.
    const double Pass=FMath::Lerp(Hold[9],FMath::Max(Hold[9],FMath::Lerp(Hold[0],Hold[4],Low)),Still);
    const double Ahead=FMath::Lerp(Mix(0),(Pass-3.*Upright)*Weight,Passing);
    const FVector Shift=FVector(0.,FMath::Cos(Rise),FMath::Sin(Rise))*Ahead+FVector(-Mix(1),0.,Mix(2))+
        FVector(Hold[8],0.,Hold[13])*(Passing*Weight)+FVector(-Hold[7],Hold[3],0.)*((1.-Still)*Low*(1.-Passing)*Weight)+Moved;
    // The support hand keeps one place on the handguard in every stance. Its collar gives the reach, in SupportArm.
    Slide=FMath::Lerp(Slide,Hold[14],Weight);
    for (int32 I=0;I<2;++I)
    {
        const int32 Top=Ref.FindBoneIndex(Arms[I].Upper), Mid=Ref.FindBoneIndex(Arms[I].Lower), End=Ref.FindBoneIndex(Arms[I].End);
        if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Mid) || !Pose.IsValidIndex(End)) return;
        const FQuat Hand=Held[I].GetRotation();
        const FVector Goal=Held[I].GetLocation()+Shift, Pole=Pose[Mid].GetLocation()+Shift-Pose[Top].GetLocation();
        FBendMemory Bend;
        Reach(Pose,Ref,Arms[I],Goal,Pole,1.f,0.,0.,Bend,0.,true);
        TransformBranch(Pose,Ref,End,(Hand*Pose[End].GetRotation().Inverse()).GetNormalized(),Pose[End].GetLocation());
    }
}

void UPryorsBodyMesh::SetHandMirror(float Target,float Dt,bool bInstant)
{
    Target=FMath::Clamp(Target,0.f,1.f);
    // Same pace as the camera's shoulder swap, so the weapon changes hands while the lens crosses.
    MirrorLinear=bInstant ? Target : FMath::FInterpConstantTo(MirrorLinear,Target,Dt,1.f/.18f);
    MirrorWeight=FMath::SmoothStep(0.f,1.f,MirrorLinear);
}

void UPryorsBodyMesh::BuildMirror(const FReferenceSkeleton& Ref)
{
    MirrorMesh=GetSkeletalMeshAsset();
    const int32 Count=Ref.GetNum();
    // The whole body from the pelvis down and up changes sides; only the root stays.
    MirrorHips=Ref.FindBoneIndex(TEXT("pelvis"));
    MirrorSpine=MirrorHips;
    MirrorPartner.SetNum(Count);
    MirrorFix.SetNum(Count);
    MirrorUpper.Init(false,Count);
    TArray<FTransform> Bind;
    Bind.SetNum(Count);
    for (int32 Bone=0;Bone<Count;++Bone)
    {
        const int32 Parent=Ref.GetParentIndex(Bone);
        Bind[Bone]=Parent==INDEX_NONE ? Ref.GetRefBonePose()[Bone] : Ref.GetRefBonePose()[Bone]*Bind[Parent];
        MirrorUpper[Bone]=MirrorSpine!=INDEX_NONE && (Bone==MirrorSpine || Ref.BoneIsChildOf(Bone,MirrorSpine));
    }
    // Component space: X is lateral, so the body's plane of symmetry is X=0.
    const FMatrix Flip=FScaleMatrix(FVector(-1,1,1));
    for (int32 Bone=0;Bone<Count;++Bone)
    {
        int32 Partner=Bone;
        FString Name=Ref.GetBoneName(Bone).ToString();
        if (Name.Len()>2 && Name[Name.Len()-2]==TEXT('_'))
        {
            TCHAR& End=Name[Name.Len()-1];
            const TCHAR Swap=End==TEXT('l') ? TEXT('r') : End==TEXT('r') ? TEXT('l') : End==TEXT('L') ? TEXT('R') : End==TEXT('R') ? TEXT('L') : 0;
            if (Swap)
            {
                End=Swap;
                const int32 Found=Ref.FindBoneIndex(FName(*Name));
                if (Found!=INDEX_NONE && MirrorUpper[Found]==MirrorUpper[Bone]) Partner=Found;
            }
        }
        MirrorPartner[Bone]=Partner;
        // Fix * Bind(partner) * Flip == Bind(bone): the bind pose mirrors onto itself.
        MirrorFix[Bone]=Bind[Bone].ToMatrixWithScale()*Flip*Bind[Partner].ToMatrixWithScale().Inverse();
    }
    // HandGrip_R is a socket on the current bodies and a bone on older rigs.
    static const FName GripName(TEXT("HandGrip_R"));
    const USkeletalMeshSocket* Socket=MirrorMesh.Get() ? MirrorMesh->FindSocket(GripName) : nullptr;
    GripBone=Ref.FindBoneIndex(Socket ? Socket->BoneName : GripName);
    GripRight=Socket ? Socket->GetSocketLocalTransform() : FTransform::Identity;
    GripPartner=GripBone!=INDEX_NONE ? MirrorPartner[GripBone] : INDEX_NONE;
    if (GripBone!=INDEX_NONE && GripPartner!=GripBone)
    {
        // Socket to left hand, still reflected. PlaceHeldModel turns the model about its own side axis.
        GripLeft=GripRight.ToMatrixWithScale()*Bind[GripBone].ToMatrixWithScale()*Flip*Bind[GripPartner].ToMatrixWithScale().Inverse();
    }
}

void UPryorsBodyMesh::ApplyMirror(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref)
{
    if (MirrorMesh.Get()!=GetSkeletalMeshAsset() || MirrorPartner.Num()!=Ref.GetNum()) BuildMirror(Ref);
    if (!Pose.IsValidIndex(MirrorHips) || !Pose.IsValidIndex(MirrorSpine) || Pose.Num()!=Ref.GetNum()) return;
    // Mirror across the runner's own plane: the rifle stance's hip turn becomes the left-handed one.
    // UpdateLocomotion already reversed the lateral inputs, so strafes still read the right way.
    const FMatrix Flip=FScaleMatrix(FVector(-1,1,1));
    TArray<FTransform,TInlineAllocator<128>> Original,Mirrored;
    Original.SetNum(Pose.Num());
    Mirrored.SetNum(Pose.Num());
    for (int32 Bone=MirrorSpine;Bone<Pose.Num();++Bone)
    {
        if (!MirrorUpper[Bone]) continue;
        Original[Bone]=Pose[Bone];
        Mirrored[Bone]=FTransform(MirrorFix[Bone]*Pose[MirrorPartner[Bone]].ToMatrixWithScale()*Flip);
    }
    // Blend local transforms so the limbs keep their length while the hands cross.
    const float W=MirrorWeight;
    for (int32 Bone=MirrorSpine;Bone<Pose.Num();++Bone)
    {
        if (!MirrorUpper[Bone]) continue;
        const int32 Parent=Ref.GetParentIndex(Bone);
        const bool bInside=MirrorUpper[Parent];
        FTransform Local=Mirrored[Bone].GetRelativeTransform(bInside ? Mirrored[Parent] : Pose[Parent]);
        if (W<1.f)
        {
            FTransform Mixed;
            Mixed.Blend(Original[Bone].GetRelativeTransform(bInside ? Original[Parent] : Pose[Parent]),Local,W);
            Local=Mixed;
        }
        Pose[Bone]=Local*Pose[Parent];
        Pose[Bone].NormalizeRotation();
    }
}

void UPryorsBodyMesh::PlaceHeldModel(TArrayView<const FTransform> Pose,const FReferenceSkeleton& Ref)
{
    USceneComponent* Model=HeldModel.Get();
    if (!Model || Model->GetAttachParent()!=this || Model->GetAttachSocketName()!=NAME_None) return;
    if (MirrorMesh.Get()!=GetSkeletalMeshAsset() || MirrorPartner.Num()!=Ref.GetNum()) BuildMirror(Ref);
    if (!Pose.IsValidIndex(GripBone)) return;
    FTransform Hold=HeldGrip*GripRight*Pose[GripBone];
    if (MirrorWeight>0.f && Pose.IsValidIndex(GripPartner) && GripPartner!=GripBone)
    {
        // The model is not reflected: it turns about its own side axis (local Y), like a
        // left-handed shooter holding the same weapon. Barrel and top keep their mirrored directions.
        const FMatrix Side=FScaleMatrix(FVector(1,-1,1));
        FTransform Left(Side*HeldGrip.ToMatrixWithScale()*GripLeft);
        Left.NormalizeRotation();
        FTransform Mixed;
        Mixed.Blend(Hold,Left*Pose[GripPartner],MirrorWeight);
        Hold=Mixed;
    }
    Hold.SetScale3D(Model->GetRelativeScale3D());
    Model->SetRelativeTransform(Hold);
}

void UPryorsBodyMesh::ApplyAim(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,float Weight,float Upper)
{
    // HandGrip_R is a socket on the current bodies and a bone on older rigs.
    static const FName GripName(TEXT("HandGrip_R"));
    const USkeletalMeshSocket* Socket=GetSkeletalMeshAsset() ? GetSkeletalMeshAsset()->FindSocket(GripName) : nullptr;
    const int32 Grip=Ref.FindBoneIndex(Socket ? Socket->BoneName : GripName);
    if (!Pose.IsValidIndex(Grip)) return;
    const FQuat Hold=Socket ? Socket->GetSocketLocalTransform().GetRotation()*AimGrip : AimGrip;
    // Component space: +Y faces the runner's front, X is lateral and Z is up.
    const FVector Barrel=(Pose[Grip].GetRotation()*Hold).RotateVector(FVector::ForwardVector).GetSafeNormal();
    // Going down, the bend of the raised pose fades with the pose. Following the barrel down would lean the chest back.
    const bool bDown=HandGesture.Initialized && ShootGoal<=0.f && ShootWeight>0.f;
    const float Linear=FMath::Lerp(1.f,ShootWeight,Upper);
    if (Barrel.Y<.2 && !bDown) return;
    Weight*=float(FMath::SmoothStep(.2,.6,Barrel.Y));
    // Correct the lateral bias of the held pose before mirroring. Move both
    // arm chains together, leaving the head, camera and damage volumes alone.
    const double Blend=FMath::SmoothStep(.35,1.,double(ShootWeight))*AimWeight*Weight;
    const double Yaw=FMath::Clamp(FMath::Atan2(Barrel.X,Barrel.Y),
        -FMath::DegreesToRadians(10.),FMath::DegreesToRadians(10.))*Blend;
    const FQuat Align(FVector::UpVector,Yaw);
    if (FMath::Abs(Yaw)>.0001)
    {
        static const FName Collars[]={TEXT("clavicle_l"),TEXT("clavicle_r")};
        for (const FName Collar : Collars)
        {
            const int32 Joint=Ref.FindBoneIndex(Collar);
            if (Pose.IsValidIndex(Joint)) TransformBranch(Pose,Ref,Joint,Align,Pose[Joint].GetLocation());
        }
    }
    const double Lateral=FMath::Clamp(Align.RotateVector(Barrel).X,-.95,.95);
    const double Plane=FMath::Sqrt(1.-Lateral*Lateral);
    const double Rise=FMath::Clamp(FMath::Sin(FMath::DegreesToRadians(double(AimPitch))),-Plane,Plane);
    // A turn about X changes only the elevation inside the sagittal plane.
    const double Current=FMath::Atan2(Barrel.Z,Align.RotateVector(Barrel).Y);
    const double Target=FMath::Atan2(Rise,FMath::Sqrt(FMath::Max(0.,Plane*Plane-Rise*Rise)));
    double Correction=FMath::Clamp(Target-Current,-FMath::DegreesToRadians(82.),FMath::DegreesToRadians(82.))*Weight;
    if (ShootWeight<=0.f) { AimBend=AimSlack=0.; AimBendAt=1.f; }
    else if (bDown) Correction=FMath::Lerp(Correction,AimBend*Linear/FMath::Max(AimBendAt,.01f),double(Upper));
    else
    {
        // Raised again halfway down, it leaves from where the chest is.
        if (bAimWasDown) { AimSlack=AimBent-Correction; AimSlackFrom=ShootWeight; }
        Correction+=AimSlack*(1.-FMath::Clamp(double(ShootWeight-AimSlackFrom)/FMath::Max(1.-AimSlackFrom,.01),0.,1.));
        AimBend=Correction;
        AimBendAt=Linear;
    }
    bAimWasDown=bDown;
    AimBent=Correction;
    Correction*=AimWeight;
    // The chest kicks up briefly after each shot, on top of the aim correction below.
    const int32 Chest=Ref.FindBoneIndex(TEXT("spine_05"));
    if (ShootRecoil>0.f && Pose.IsValidIndex(Chest))
        TransformBranch(Pose,Ref,Chest,FQuat(FVector::ForwardVector,FMath::DegreesToRadians(3.2*ShootRecoil*AimWeight)),
            Pose[Chest].GetLocation());
    if (FMath::Abs(Correction)<1.e-4) return;
    // Spread the bend along the spine. The shares sum to one, so the barrel ends on the view pitch.
    static const FName Chain[]={TEXT("spine_01"),TEXT("spine_03"),TEXT("spine_05")};
    constexpr double Share[]={.22,.36,.42};
    double Left=Correction;
    for (int32 I=0;I<UE_ARRAY_COUNT(Chain);++I)
    {
        const int32 Bone=Ref.FindBoneIndex(Chain[I]);
        if (!Pose.IsValidIndex(Bone)) continue;
        const double Turn=I+1<UE_ARRAY_COUNT(Chain) ? Correction*Share[I] : Left;
        Left-=Turn;
        TransformBranch(Pose,Ref,Bone,FQuat(FVector::ForwardVector,Turn),Pose[Bone].GetLocation());
    }
}

// DrawIn, WallLoose and HangArm: a raised weapon beside an obstacle.
#include "PryorsWallHold.inl"
#include "PryorsPistolHold.inl"

void UPryorsBodyMesh::TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* TickFunction)
{
    // An occluded proxy can receive the replicated pose without refreshing its hand socket.
    // Keep the normal visibility budget outside the hold and its release frame.
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    // The closed cabin can occlude the driver for many frames (especially
    // the van). The steering IK must still run on both network peers.
    const bool bDriving=Runner && Runner->Ride;
    if (Runner && Runner->DesignIndex()==PryorsPump::Design && !Runner->Utility && !Runner->HasCase() && Runner->OnFootNow() &&
        PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),PryorsPump::Design))
        if (auto* Node=GetSingleNodeInstance())
            if (const auto* Clip=Cast<UAnimSequence>(Node->GetCurrentAsset()); Clip && Clip!=ReloadJog.Get())
            {
                // The shells are loaded by the hand alone. The shared clip would change a magazine in half a second.
                double Hold=.02;
#if !UE_BUILD_SHIPPING
                static double Tuned=-1.;
                static const bool bTuned=FParse::Value(FCommandLine::Get(),TEXT("ShellClip="),Tuned);
                if (bTuned) Hold=Tuned;
#endif
                SetPlayRate(0.f);
                SetPosition(float(Hold*Clip->GetPlayLength()),false);
            }
    // The fork moves in PostPhysics. Solve both arms after it on driver and observer.
    AActor* Bike=bDriving && Runner->RideSeat==0 && Runner->Ride->IsMotorcycle() ? Runner->Ride.Get() : nullptr;
    if (Bike!=RiderTickSource.Get())
    {
        if (auto* Previous=RiderTickSource.Get()) RemoveTickPrerequisiteActor(Previous);
        RiderTickSource=Bike;
        RiderSupport=RiderLiftLag=RiderCompression=0.f;
        if (Bike) AddTickPrerequisiteActor(Bike);
    }
    if (Bike)
    {
        const auto& Ride=*Runner->Ride;
        const double Speed=FMath::Abs(double(Ride.Speed));
        // A short body response delay separates the pull from the landing on both peers.
        RiderLiftLag=FMath::Lerp(RiderLiftLag,Ride.WheelieAlpha(),1.f-FMath::Exp(-10.f*DeltaTime));
        // Follow replicated fork travel with a slower release. The grip solver
        // bends the elbows as the shoulders move towards the anchored hands.
        // A rear-first landing loads the seat before the rider braces on
        // the bars. Extended wheels must not contribute to the impact.
        const float FrontLoad=FMath::Max(0.f,Ride.WheelStroke(0));
        const float RearLoad=FMath::Max(0.f,Ride.WheelStroke(1));
        const float Compression=FMath::SmoothStep(.35f,4.4f,FMath::Max(FrontLoad,.72f*RearLoad));
        const float Response=Compression>RiderCompression ? 26.f : 12.f;
        RiderCompression=FMath::Lerp(RiderCompression,Compression,1.f-FMath::Exp(-Response*DeltaTime));
        if (RiderLiftLag<.0001f) RiderLiftLag=0.f;
        // Start reaching just before rest. Retract rapidly on launch, including reverse.
        const float Goal=Ride.IsAirborne() || Ride.WheelieAlpha()>.001f ? 0.f :
            float(1.-FMath::SmoothStep(4.,105.,Speed));
        RiderSupport=FMath::FInterpConstantTo(RiderSupport,Goal,DeltaTime,Goal>RiderSupport ? 3.8f : 5.f);
    }
    // Behind the scope the own body is hidden, but its weapon still sets where the tracer starts.
    const bool bScoped=Runner && bOwnerNoSee && Runner->IsLocallyControlled();
    bool bRefresh=bDriving || bScoped || (Runner && (Runner->Surrendered() || SurrenderLift>0.f));
#if !UE_BUILD_SHIPPING
    bRefresh|=bTraceSurrender;
#endif
    if (bRefresh || bWasRefreshed)
    {
        bWasRefreshed=bRefresh;
        TGuardValue<EVisibilityBasedAnimTickOption> Refresh(VisibilityBasedAnimTickOption,
            EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones);
        Super::TickComponent(DeltaTime,TickType,TickFunction);
        return;
    }
    Super::TickComponent(DeltaTime,TickType,TickFunction);
}

void UPryorsBodyMesh::FinalizeBoneTransform()
{
    if (PoseDelta>.1f || (RunWeight<.001f && CrouchWeight<.001f))
        for (int I=0;I<2;++I) Knees[I].bValid=false;
    const auto* Mesh=GetSkeletalMeshAsset();
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    const bool bLoot=bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner &&
        Runner->OnFootNow() && !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics() &&
        Runner->BoxingPhase()<0.f && PryorsLootGesture::Phase(*Runner)>=0.;
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->Ride &&
        !Runner->Out() && !IsSimulatingPhysics())
    {
        const auto& Ref=Mesh->GetRefSkeleton();
        auto& Pose=GetEditableComponentSpaceTransforms();
        const int32 Hips=Ref.FindBoneIndex(TEXT("pelvis")), HeadIndex=Ref.FindBoneIndex(TEXT("head"));
        if (Pose.IsValidIndex(Hips) && Pose.IsValidIndex(HeadIndex))
        {
            const bool bDriver=Runner->RideSeat==0 && PryorsDrivingPose::HasProfile(Runner->Ride->FleetIndex());
            const bool bRider=bDriver && PryorsDrivingPose::IsRider(Runner->Ride->FleetIndex());
            const int32 Model=Runner->Ride->FleetIndex();
            const bool bPassenger=PryorsPassengerPose::HasSeat(Model,Runner->RideSeat);
            const bool bRear=bPassenger && Runner->RideSeat==2;
            // Use the current motion bank's neutral take only. Never feed an
            // interrupted run or jump to seated IK, or restart the gait clock.
            if (bRider && Motion.Clip()==Gesture11::Idle && Motion.Sample(*Mesh))
                Motion.ApplyUpper(Ref,Pose,.32);
            if ((bDriver || bPassenger) && !bRider) ReclineDriver(Pose,Ref);
            const auto Fit=(bDriver || bPassenger) ? PryorsPassengerPose::Fit(Model,Runner->RideSeat) : PryorsDrivingPose::FFit{};
            // Centre the visible face on the same seat anchor used by the server, including on idle frames.
            const auto Bind=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,HeadIndex);
            const auto SeatMeshBounds=Mesh->GetImportedBounds();
            const double Scale=FMath::Clamp(SeatMeshBounds.BoxExtent.Z/91.,.86,1.15);
            FVector Face=Bind.GetLocation();
            Face.Z=SeatMeshBounds.Origin.Z+SeatMeshBounds.BoxExtent.Z-11.2*Scale;
            const FVector LocalFace=Bind.InverseTransformPosition(Face);
            if (bDriver || bPassenger) CentreDriver(Pose,Ref,Pose[HeadIndex].TransformPosition(LocalFace),Pose[Hips].GetLocation(),Scale,bRider);
            const FVector Offset=FVector(0,0,APryorsCharacter::SeatMeshHeight)-
                Pose[HeadIndex].TransformPosition(LocalFace);
            const FVector Base=Pose[Hips].GetLocation()+Offset;
            TransformBranch(Pose,Ref,Hips,FQuat::Identity,Base);
            const double Height=bRider ? Runner->Ride->WheelieAlpha() : 0.;
            const double Transfer=bRider ? Height-RiderLiftLag : 0.;
            const FRiderLift RiderLift{Height,FMath::SmoothStep(0.,.15,Transfer),FMath::SmoothStep(0.,.19,-Transfer)*FMath::SmoothStep(0.,.42,Height),bRider ? double(RiderCompression) : 0.};
            const double Plant=bRider ? FMath::SmoothStep(0.,1.,double(RiderSupport)) : 0.;
            if (bRider)
            {
                LayerRider(Pose,Ref,Hips,*Runner->Ride,Scale,RiderLift);
                // Settle onto the narrow part of the saddle so the legs reach without stretching.
                if (Plant>0.)
                    TransformBranch(Pose,Ref,Hips,FQuat::Identity,Pose[Hips].GetLocation()+FVector(0,1.8,-5.2)*Plant);
            }
            // Base is the unshifted saddle anchor. The lateral hip shift must
            // never move the boot targets or feed back into the handlebar IK.
            for (int32 I=0;I<2;++I)
            {
                FBendMemory Memory;
                const double Side=Legs[I].Side;
                const FVector Foot=(bPassenger || bDriver) ? FVector(Side*(bRider ? 25. : bRear ? 8. : 14.),Fit.FootForward,Fit.FootHeight) : FVector(Side*14.,69.,-9.)*Scale;
                FVector TargetFoot=Base+Foot;
                FQuat GroundShoe=FQuat::Identity;
                const int32 Ankle=Ref.FindBoneIndex(Legs[I].End);
                const int32 Toe=Ref.FindBoneIndex(I==0 ? TEXT("ball_l") : TEXT("ball_r"));
                const bool Grounding=Plant>0. && Pose.IsValidIndex(Ankle) && Pose.IsValidIndex(Toe);
                if (Grounding)
                {
                    const auto BindFoot=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Ankle);
                    const FQuat Shoe=FQuat(FVector::UpVector,FMath::DegreesToRadians(-Side*9.))*
                        FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-44.));
                    GroundShoe=Shoe*BindFoot.GetRotation();
                    const auto& Frame=GetComponentTransform();
                    FVector Landing(Side*28.,Base.Y+6.,APryorsCharacter::SeatMeshHeight-Fit.Z-73.);
                    // Probe beneath the forefoot in mesh space, excluding the bike and rider.
                    const FVector Probe=Frame.TransformPosition(Landing+FVector(Side*3.,9.,0.));
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(RiderSupport),false,Runner);
                    Query.AddIgnoredActor(Runner->Ride.Get());
                    FHitResult Hit;
                    if (GetWorld()->LineTraceSingleByChannel(Hit,Probe+FVector(0,0,20.),Probe-FVector(0,0,20.),ECC_WorldStatic,Query)
                        && Hit.ImpactNormal.Z>.65)
                        Landing.Z=Frame.InverseTransformPosition(Hit.ImpactPoint).Z;
                    Landing.Z+=ShoeClearance(*Mesh,BindFoot,Toe,Shoe);
                    TargetFoot=FMath::Lerp(TargetFoot,Landing,Plant);
                    TargetFoot.X+=Side*5.*4.*Plant*(1.-Plant);
                }
                Reach(Pose,Ref,Legs[I],TargetFoot,bRider ? FVector(Side*.37,1.,0.) : FVector(bRear ? 0. : Side*.36,1,1),1.f,0.,0.,Memory,0.);
                if (!bDriver)
                {
                    // Rest each wrist beside its thigh. Follow the actual knee
                    // height instead of using a fixed point above the seat.
                    const int32 Knee=Ref.FindBoneIndex(Legs[I].Lower);
                    if (Pose.IsValidIndex(Knee))
                    {
                        const FVector Thigh=Pose[Knee].GetLocation()-Base;
                        const FVector Rest=Base+FVector(Side*(bRear ? 14. : 17.)*Scale,
                            Thigh.Y*.56,Thigh.Z*.56+14.*Scale);
                        FBendMemory ArmMemory;
                        Reach(Pose,Ref,Arms[I],Rest,FVector(Side*.43,-.45,-1.),1.f,0.,0.,ArmMemory,0.,true);
                        AlignSeatedPalm(Pose,Ref,I,Thigh.GetSafeNormal(),FVector(-Side,0.,0.));
                    }
                }
                if (bDriver || bPassenger)
                {
                    if (bRider)
                    {
                        // Keep the ankle neutral relative to the IK calf on the peg.
                        const int32 Boot=Ref.FindBoneIndex(Legs[I].End);
                        if (Pose.IsValidIndex(Boot) && Pose.IsValidIndex(Ref.GetParentIndex(Boot)))
                        {
                            const FQuat Rest=Pose[Ref.GetParentIndex(Boot)].GetRotation()*Ref.GetRefBonePose()[Boot].GetRotation();
                            const FQuat BootPose=Grounding ? FQuat::Slerp(Rest,GroundShoe,Plant).GetNormalized() : Rest;
                            TransformBranch(Pose,Ref,Boot,BootPose*Pose[Boot].GetRotation().Inverse(),Pose[Boot].GetLocation());
                        }
                    }
                    else OrientDriverShoe(Pose,Ref,Legs[I],I==0 ? TEXT("ball_l") : TEXT("ball_r"),FVector(Side*.06,.99,.432));
                    if (bDriver) HoldWheel<FBendMemory>(Pose,Ref,I,WheelGrip(Runner->Ride->FleetIndex(),Runner->Ride->SteeringPose(),Side,Runner->Ride->RiderPitch(),Runner->Ride->Speed,Runner->Ride->RiderBar()),Scale,RiderLift);
                }
            }
        }
    }
    double DrumCarry=0.;
    // How far the support hand holds the handguard of a long gun carried through the walk and the run.
    double StrideSupport=0.;
    // How far the firing hand carries a long gun on its own hold, through the stand and every stride.
    double CarryFirm=0.;
    // Over a stride PryorsRifleHold already keeps the stock clear, so the frame by frame clearance stands down.
    double StrideRelief=0.;
    // A mirrored weapon is placed on the mesh before the final arm solve.
    // Keep its last displayed rotation before PlaceHeldModel writes this frame.
    const auto* PreviousModel=bNeedToFlipSpaceBaseBuffers && IsInGameThread() ? HeldModel.Get() : nullptr;
    const bool WasPlaced=PreviousModel && PreviousModel->GetAttachParent()==this &&
        PreviousModel->GetAttachSocketName()==NAME_None;
    const FQuat PreviousWeapon=WasPlaced ? PreviousModel->GetRelativeTransform().GetRotation() : FQuat::Identity;
    // Off the hand socket this very frame the model still has its rotation in the hand, which means nothing on the mesh.
    const bool LeftSocket=WasPlaced && PreviousWeapon.AngularDistance(HeldGrip.GetRotation())<.001;
    // Those gestures are added over the settled arms. The limits on the arms start from the pose under them: from the one on
    // screen the same turn was added again on every frame, and the arm spun with the weapon.
    TArray<FTransform> Under;
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread()) Swap(Under,UnderGesture);
    if (Under.Num()!=GetComponentSpaceTransforms().Num()) Under.Reset();
    const TArray<FTransform>& ShownArms=Under.Num() ? Under : GetComponentSpaceTransforms();
    bool bSampled=false;
    // Let the crouched gait drive the free arm until the shooting pose takes over.
    const bool LowCarry=Motion.CrouchStudy() && ShootClip.Get() && Runner &&
        !Runner->HandsTaken() && !Runner->HasCase();
    // The crouched torso stays with the gait through shots and reloads as well (KeepLowTorso). Throws still rise.
    float LowTorsoShare=LowCarry ? FMath::SmoothStep(0.f,1.f,LowHold) : 0.f;
#if !UE_BUILD_SHIPPING
    if (!PryorsReady::CVarLowTorso.GetValueOnAnyThread()) LowTorsoShare=0.f;
#endif
    const float LowRest=LowCarry ? CrouchUpper*(1.f-ShootWeight*(1.f-LowTorsoShare)) : 0.f;
    const double Upper=!bMotionFree && Runner ? FMath::SmoothStep(0.,1.,double(CarryWeight))*
        (1.-FMath::Min(1.f,CrouchUpper-LowRest)) : 0.;
    // Reloading keeps the approved Gesture 11 stride: the legs and pelvis walk, the reload clip keeps the torso.
    // The compact jog below is only the fallback when the stride is not sampled.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->StandingOnFoot() && !IsSimulatingPhysics())
    {
        const auto* Movement=Runner->GetCharacterMovement();
        const double GroundOffset=Movement->IsMovingOnGround() ? -FMath::Clamp(double(Movement->CurrentFloor.GetDistanceToFloor()),0.,4.) : 0.;
        auto& Animated=GetEditableComponentSpaceTransforms();
        SteadyPalms(Animated,Mesh->GetRefSkeleton());
        bSampled=Motion.Apply(*Mesh,Animated,bMotionFree,GroundOffset);
        // No backwards crouch was authored. Keep the approved lift and redirect the swing.
        if (bSampled && Motion.BackwardLow>0. && Motion.Clip()==Gesture11::LowWalk)
        {
            const auto& Ref=Mesh->GetRefSkeleton();
            for (const FLimb& Leg:Legs)
            {
                const int32 Foot=Ref.FindBoneIndex(Leg.End);
                const FVector Ankle=Animated[Foot].GetLocation();
                FVector Goal=Ankle;
                Goal.Y*=1.-2.*Motion.BackwardLow;
                const FQuat Before=Animated[Foot].GetRotation();
                FBendMemory Bend;
                Reach(Animated,Ref,Leg,Goal,FVector(Leg.Side*.32,1,0),1.f,0.,0.,Bend,0.);
                TransformBranch(Animated,Ref,Foot,Before*Animated[Foot].GetRotation().Inverse(),Animated[Foot].GetLocation());
            }
        }
        if (bSampled && Movement->IsMovingOnGround()) PryorsFootFloor::Keep(Animated,Mesh->GetRefSkeleton(),GroundOffset);
        if (bSampled && Throw.Active() && Movement->IsMovingOnGround())
        {
            const auto& Ref=Mesh->GetRefSkeleton();
            const int32 Hips=Ref.FindBoneIndex(TEXT("pelvis"));
            const PryorsCarryLimits::FRig Rig{Animated,Ref,Ref,1.,false};
            // Track the metatarsal in world space. Keep the planted point
            // under the moving capsule, then shed the offset on the return.
            const bool Lateral=Motion.Clip()==Gesture11::Left || Motion.Clip()==Gesture11::Right;
            const bool ContinueStep=LastStrideFrame+1==GFrameCounter && PoseDelta>0.f && PoseDelta<.1f;
            LastStrideFrame=GFrameCounter;
            for (int32 I=0;I<2;++I)
            {
                auto& Plant=GrenadeFeet[I];
                const FLimb& Limb=Legs[I];
                const int32 Ball=Ref.FindBoneIndex(I==0 ? TEXT("ball_l") : TEXT("ball_r"));
                const int32 Foot=Ref.FindBoneIndex(Limb.End), Hip=Ref.FindBoneIndex(Limb.Upper), Knee=Ref.FindBoneIndex(Limb.Lower);
                if (!Lateral || Ball<0 || Foot<0 || Hip<0 || Knee<0 || !ContinueStep) { Plant={}; continue; }
                const FTransform& World=GetComponentTransform();
                const FVector Point=Animated[Ball].GetLocation();
                const FVector Now=World.TransformPosition(Point);
                const FVector Travel=(Now-Plant.LastBall).GetSafeNormal2D()*FVector::Dist2D(Now,Plant.LastBall);
                const double Lift=Point.Z-GroundOffset-Rig.Bind(Ball).Z;
                const double FootLoad=1.-FMath::SmoothStep(1.5,4.5,Lift);
                // Reject swing, teleports and network corrections. Never move
                // the capsule or stretch a leg to satisfy an unreachable lock.
                const double Contact=FMath::Min(FootLoad,Plant.Load)*(1.-FMath::SmoothStep(180.,390.,Travel.Size()/PoseDelta));
                Plant.LastBall=Now;
                Plant.Load=FootLoad;
                Plant.Offset=(Plant.Offset*FMath::Exp(-38.*PoseDelta*(1.-Contact))-Travel*Contact).GetClampedToMaxSize(6.);
                if (Plant.Offset.IsNearlyZero(.01)) continue;
                const FVector Ankle=Animated[Foot].GetLocation();
                const FVector Goal=Ankle+World.InverseTransformVector(Plant.Offset);
                const FVector Bend=Animated[Knee].GetLocation()-.5*(Animated[Hip].GetLocation()+Ankle);
                const FQuat Sole=Animated[Foot].GetRotation();
                FBendMemory Memory;
                Reach(Animated,Ref,Limb,Goal,Bend,1.f,0.,0.,Memory,0.);
                TransformBranch(Animated,Ref,Foot,Sole*Animated[Foot].GetRotation().Inverse(),Animated[Foot].GetLocation());
            }
            // Opposite strides can converge midway through the stop blend.
            // Separate the shins along their closest horizontal axis before
            // solving ankle limits, leaving an already open stance untouched.
            const int32 LK=Ref.FindBoneIndex(Legs[0].Lower), RK=Ref.FindBoneIndex(Legs[1].Lower);
            const int32 LF=Ref.FindBoneIndex(Legs[0].End), RF=Ref.FindBoneIndex(Legs[1].End);
            if (LK>=0 && RK>=0 && LF>=0 && RF>=0)
            {
                FVector L,R;
                FMath::SegmentDistToSegmentSafe(Animated[LK].GetLocation(),Animated[LF].GetLocation(),
                    Animated[RK].GetLocation(),Animated[RF].GetLocation(),L,R);
                const double Gap=(L-R).Size();
                if (Gap<13.)
                {
                    const FVector Out=(L-R).GetSafeNormal2D(.0001,FVector::ForwardVector);
                    for (const FLimb& Leg:Legs)
                    {
                        const int32 Hip=Ref.FindBoneIndex(Leg.Upper);
                        if (Hip<0) continue;
                        const FVector Lever=(Leg.Side>0. ? L : R)-Animated[Hip].GetLocation();
                        const FVector Target=Lever+Out*(Leg.Side*FMath::Min(6.,(13.-Gap)*.65));
                        Rig.Rotate(Hip,FQuat::FindBetweenVectors(Lever,Target));
                    }
                }
            }
            if (Hips>=0) for (const FLimb& Leg:Legs)
            {
                const int32 Foot=Ref.FindBoneIndex(Leg.End);
                if (Foot<0) continue;
                // The trailing toe can skim the ground during a crouched crossover.
                // Give it clearance only as the heel rises.
                const double Height=Animated[Foot].GetLocation().Z-GroundOffset-Rig.Bind(Foot).Z;
                const double Clearance=3.5*CrouchUpper*FMath::SmoothStep(3.,11.,Height);
                const int32 Hip=Ref.FindBoneIndex(Leg.Upper), Knee=Ref.FindBoneIndex(Leg.Lower);
                if (Hip<0 || Knee<0) continue;
                const FQuat Base=Rig.Frame(Hips);
                const FVector Direction=Base.UnrotateVector(Rig.Dir(Hip,Knee));
                const FVector Rest=(Rig.Bind(Knee)-Rig.Bind(Hip)).GetSafeNormal();
                const double Excess=FMath::Asin(Leg.Side*Direction.X)-FMath::Asin(Leg.Side*Rest.X)-FMath::DegreesToRadians(43.);
                if (Excess>0.)
                {
                    const FVector Axis=FVector::CrossProduct(Direction,FVector(-Leg.Side,0.,0.)).GetSafeNormal();
                    Rig.Rotate(Hip,FQuat(Base.RotateVector(Axis),Excess));
                }
                Rig.Leg(Hip,Knee,Foot,
                    Ref.FindBoneIndex(Leg.Side>0. ? TEXT("ball_l") : TEXT("ball_r")),Hips,GroundOffset-.55+Clearance,true);
            }
            PryorsFootFloor::Keep(Animated,Ref,GroundOffset+.65);
        }
    }
    if (!bSampled && bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->StandingOnFoot() &&
        !IsSimulatingPhysics() && (JogWeight>0.f || RunWeight>.001f || PreviousStride.Num()>0 || CrouchWeight>.001f || FMath::Abs(LegYaw)>.15f))
    {
        const FReferenceSkeleton& Ref=Mesh->GetRefSkeleton();
        auto& Pose=GetEditableComponentSpaceTransforms();
        // Replace only leg rotations before the existing sprint and floor correction.
        const UAnimSequence* Jog=ReloadJog.Get();
        if (JogWeight>0.f && Jog && Jog->GetSkeleton() && Pose.Num()==Ref.GetNum())
        {
            const auto& Source=Jog->GetSkeleton()->GetReferenceSkeleton();
            const FAnimExtractContext Sample(double(JogTime),false);
            for (const FLimb& Leg:Legs)
            {
                for (FName Name:{Leg.Upper,Leg.Lower,Leg.End})
                {
                    const int32 Bone=Ref.FindBoneIndex(Name);
                    const int32 Track=Source.FindBoneIndex(Name);
                    if (Bone==INDEX_NONE || Track==INDEX_NONE) continue;
                    FTransform Local;
                    Jog->GetBoneTransform(Local,FSkeletonPoseBoneIndex(Track),Sample,false);
                    const FQuat Target=Pose[Ref.GetParentIndex(Bone)].GetRotation()*Local.GetRotation();
                    const FQuat Current=Pose[Bone].GetRotation();
                    const FQuat Delta=FQuat::Slerp(Current,Target,JogWeight)*Current.Inverse();
                    TransformBranch(Pose,Ref,Bone,Delta,Pose[Bone].GetLocation());
                }
            }
        }
        if (!PreviousStride.IsEmpty() && PreviousStride.Num()==Pose.Num() && Pose.Num()==Ref.GetNum())
        {
            // Recover local rotations before blending so the limbs keep their length.
            const float Alpha=FMath::SmoothStep(0.f,.15f,BlendAge);
            for (int32 I=Pose.Num()-1;I>0;--I)
            {
                const FTransform Local=Pose[I].GetRelativeTransform(Pose[Ref.GetParentIndex(I)]);
                Pose[I].Blend(PreviousStride[I],Local,Alpha);
            }
            for (int32 I=1;I<Pose.Num();++I) Pose[I]*=Pose[Ref.GetParentIndex(I)];
        }
        const int32 Hips=Ref.FindBoneIndex(TEXT("pelvis"));
        if (Pose.IsValidIndex(Hips))
        {
            // These are in-place poses. The character component supplies all displacement and collision.
            const auto& Floor=Runner->GetCharacterMovement()->CurrentFloor;
            const bool bSupported=Floor.IsWalkableFloor() && Runner->GetCharacterMovement()->IsMovingOnGround();
            const FVector Normal=bSupported ? GetComponentTransform().InverseTransformVectorNoScale(Floor.HitResult.ImpactNormal) : FVector::UpVector;
            const double FloorZ=bSupported ? -FMath::Clamp(double(Floor.GetDistanceToFloor()),0.,4.) : 0.;
            FVector Base=Pose[Hips].GetLocation();
            const double Scale=FMath::Clamp(Ref.GetRefBonePose()[Hips].GetTranslation().Size()/91.,.85,1.15);
            const double Ground=double(CrouchWeight);
            const float LowWeight=FMath::Clamp(float(Ground),0.f,1.f);
            const auto Run=Capture::Read(Capture::Sprint,RunPhase);
            const double Sprint=RunWeight*(1.-LowWeight);
            // Move the pelvis over the supporting leg and compress at double support.
            const double StepWeight=StepDirection.Size2D();
            const double SwingSide=FMath::Cos(Cycle);
            const FVector CrouchTarget=FVector(0,-12,60)+
                FVector(-3.2*SwingSide,0.,2.*SwingSide*SwingSide-1.)*StepWeight;
            Base=FMath::Lerp(Base,FVector(Run.Sway,0,Run.Hip-7.)*Scale,double(RunWeight));
            FVector Target=Base*(1.-Ground)+Scale*CrouchTarget*Ground;
            const double Pitch=22.*Ground+.45*Sprint*Run.Pitch;
            const FQuat PitchRotation(FVector::ForwardVector,FMath::DegreesToRadians(-Pitch));
            const FQuat RollRotation(FVector::RightVector,FMath::DegreesToRadians(-.7*Sprint*Run.ShoulderDelta));
            FVector AnimatedFeet[2];
            FQuat AnimatedSoles[2];
            for (int I=0;I<2;++I)
            {
                const int32 Foot=Ref.FindBoneIndex(Legs[I].End);
                AnimatedFeet[I]=Pose.IsValidIndex(Foot) ? Pose[Foot].GetLocation() : Base;
                AnimatedSoles[I]=Pose.IsValidIndex(Foot) ? Pose[Foot].GetRotation() : FQuat::Identity;
            }
            const double Twist=Run.Twist*Sprint*.45;
            const FQuat Torso(FVector::UpVector,FMath::DegreesToRadians(Twist));
            TransformBranch(Pose,Ref,Hips,Torso*RollRotation*PitchRotation,Target);

            const double Stride=FMath::Sin(Cycle);
            const FQuat StrideFacing(FVector::UpVector,FMath::DegreesToRadians(LegYaw*(1.f-LowWeight)));
            for (const FLimb& Leg:Legs)
            {
                const int32 Thigh=Ref.FindBoneIndex(Leg.Upper);
                if (Pose.IsValidIndex(Thigh))
                    TransformBranch(Pose,Ref,Thigh,StrideFacing,Target+StrideFacing.RotateVector(Pose[Thigh].GetLocation()-Target));
                const double Drive=FMath::Min(1.,LowWeight+Sprint);
                if (Drive<=.001) continue;
                const double Step=Stride*Leg.Side;
                const double Swing=FMath::Max(0.,SwingSide*Leg.Side);
                // Limit the inward step so the soles never cross during a strafe.
                const FVector CrouchFoot=
                    FVector(Leg.Side*14.+Step*StepDirection.X*7.,Step*StepDirection.Y*22.,0.);
                const double StepLift=Swing*Swing*StepWeight;
                const int I=Leg.Side>0 ? 0 : 1;
                const auto& Gait=Run.Legs[I];
                const FVector Foot=Scale*CrouchFoot;
                const FVector Bend=FVector(0,1,0)*Ground;
                const FVector Running=StrideFacing.RotateVector(FVector(Gait.Foot.X+Leg.Side*4.,Gait.Foot.Y,Gait.Foot.Z)*Scale);
                FVector Goal=FMath::Lerp(FMath::Lerp(AnimatedFeet[I],Running,double(RunWeight)),Foot,LowWeight);
                const int32 Ankle=Ref.FindBoneIndex(Leg.End);
                const int32 Toe=Ref.FindBoneIndex(I==0 ? TEXT("ball_l") : TEXT("ball_r"));
                if (!Pose.IsValidIndex(Ankle) || !Pose.IsValidIndex(Toe)) continue;
                const auto Bind=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Ankle);
                const double Turn=Leg.Side*10.;
                const double RunPitch=FMath::Clamp(Gait.ToePitch+24.,-95.,16.);
                const double FootPitch=RunPitch*Sprint;
                const FQuat Shoe=FQuat(FVector::UpVector,FMath::DegreesToRadians(LegYaw*Sprint))*
                    FQuat(FVector::UpVector,FMath::DegreesToRadians(Turn))*
                    FQuat(FVector::ForwardVector,FMath::DegreesToRadians(FootPitch));
                const FQuat Rotation=FQuat::Slerp(AnimatedSoles[I],Shoe*Bind.GetRotation(),FMath::SmoothStep(0.,.85,Drive));
                const double Clearance=ShoeClearance(*Mesh,Bind,Toe,Rotation*Bind.GetRotation().Inverse());
                const double Lift=StepLift*9.*Ground;
                Goal.Z=FMath::Max(Clearance,FMath::Lerp(FMath::Lerp(AnimatedFeet[I].Z,Running.Z,double(RunWeight)),Clearance,double(LowWeight)))+Lift;
                const FVector RunBend=
                    FVector(.012*Gait.Knee.X,1.,.01*Gait.Knee.Y);
                const FVector Pole=Bend+StrideFacing.RotateVector(RunBend)*Sprint;
                Reach(Pose,Ref,Leg,Goal,Pole,Drive,8.5*Scale,0.,Knees[I],590.*PoseDelta);
                TransformBranch(Pose,Ref,Ankle,Rotation*Pose[Ankle].GetRotation().Inverse(),Pose[Ankle].GetLocation());
            }
            if (bSupported && LowWeight>0.f && Normal.Z>.65)
            {
                const FQuat Tilt=FQuat::FindBetweenNormals(FVector::UpVector,FMath::Lerp(FVector::UpVector,Normal,double(LowWeight)).GetSafeNormal());
                TransformBranch(Pose,Ref,Hips,Tilt,Tilt.RotateVector(Target)+FVector(0,0,FloorZ*LowWeight));
            }
            if (bSupported) PryorsFootFloor::Keep(Pose,Ref,FloorZ);
        }
    }
    if (!(bSampled && bMotionFree) && bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner &&
        Runner->StandingOnFoot() && !IsSimulatingPhysics())
    {
        if (Upper>0. && (bSampled || Motion.Sample(*Mesh)))
        {
            // The sight pose keeps the joints it was approved with, so they return as the weapon comes up. The
            // weapon hand takes the grip's fingers before the model shows, at 36% of the gesture.
            const double Open=HandGesture.Model==INDEX_NONE ? 1. : 1.-FMath::SmoothStep(.1,.34,HandGesture.Time/HandGesture.Gesture());
            Motion.ApplyUpper(Mesh->GetRefSkeleton(),GetEditableComponentSpaceTransforms(),Upper,
                Upper*(1.-FMath::SmoothStep(0.,1.,double(ShootWeight))),Open);
        }
        // The eyes still follow the view while the weapon hangs.
        const int32 Neck=Mesh->GetRefSkeleton().FindBoneIndex(TEXT("neck_01"));
        const double LowTorso=double(LowTorsoShare)*CrouchUpper;
        const double Look=FMath::Clamp(.45*AimPitch,-28.,28.)*Upper*(1.-ShootWeight*(1.-LowTorso))*AimWeight;
        if (Neck!=INDEX_NONE && FMath::Abs(Look)>.01)
            TransformBranch(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Neck,
                FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Look)),GetEditableComponentSpaceTransforms()[Neck].GetLocation());
        // What is left of the old torso layers while the gait owns the chest.
        const double Legacy=1.-Upper;
        // Carry: the up carry replaces the old one-hand carry, the free left arm and the old collar sway. It is laid
        // over the draw and holster gesture further down, so it rides the gesture's own clock.
        const double Carried=ShootClip.Get() ? 0. : 1.;
        // Third person only since 2026-12-18: the own body is always seen.
        const float UpHold=ShootClip.Get() && !Runner->HandsTaken() && !Runner->HasCase()
            ? float(FMath::SmoothStep(0.,1.,double(UpLinear)))*
                (LowCarry ? 1.f : 1.f-CrouchUpper) : 0.f;
        LowSlide=LowElbow=0.;
        // Keep the last lever pose through the return blend only.
        if (CarryWeight>=1.f) LowBolt=0.;
        TArray<FTransform> LowRestPose;
        // A reload takes the torso from the gait, so the crouched one is sampled whole instead of read from the pose.
        if (LowTorso>0. && bSampled && (ShootWeight>0.f || CarryWeight<1.f))
        {
            LowRestPose=GetEditableComponentSpaceTransforms();
            Motion.ApplyUpper(Mesh->GetRefSkeleton(),LowRestPose,1.);
        }
        if (ShootWeight>0.f) ApplyShootPose(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton());
        // Third person only since 2026-12-18: every body, the owner's included, is seen from outside.
        const bool bOutside=true;
        // The shot takes the chest back from the gait as the sights come up.
        if (bOutside && AimWeight>0.f)
            SquareChest<FBendMemory>(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),AimChest,
                FMath::Lerp(1.-Upper,1.,double(ShootWeight))*AimWeight);
        // A carried item used to run a second, independent sprint clock on top of Eco.
        // Derive the arm phase from the actual feet, including the blend into the stride.
        const bool bCarryRun=bSampled && bOutside && !HandGesture.Active() && CarryStride>0.;
        if (bOutside && !Runner->HandsTaken() && !Runner->HasCase() &&
            Runner->GetCharacterMovement()->IsMovingOnGround())
        {
            const double Weight=Legacy*Carried*(1.-ShootWeight)*(1.-CrouchUpper);
            const double Idle=Weight*(1.-RunWeight)*(1.-FMath::SmoothStep(0.,110.,Runner->GetVelocity().Size2D()));
            const double LegacyRun=bCarryRun ? 0. : Weight*RunWeight;
            if (Idle+LegacyRun>.001)
                ApplyGesture07(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),
                    Idle,GetWorld()->GetTimeSeconds()/1.4,LegacyRun,RunPhase);
        }
        const float Posture=bOutside && !Runner->HandsTaken() && !Runner->HasCase()
            ? AimWeight*(1.f-CrouchUpper) : 0.f;
        if (Posture>.001f)
        {
            auto& Pose=GetEditableComponentSpaceTransforms();
            const auto& Ref=Mesh->GetRefSkeleton();
            // Lean into the hold before the existing pitch correction. Both
            // hands stay in the model's authored grip as the chest moves.
            static const FName Spine(TEXT("spine_01"));
            const int32 Root=Ref.FindBoneIndex(Spine);
            if (Pose.IsValidIndex(Root) && ShootWeight>0.f)
                TransformBranch(Pose,Ref,Root,FQuat(FVector::ForwardVector,
                    FMath::DegreesToRadians(-6.*Posture*ShootWeight)),Pose[Root].GetLocation());
        }
        // A lowered weapon is not on the line of fire: correct the pitch only as the sights come up.
        if (AimWeight>0.f) ApplyAim(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),float(FMath::Lerp(1.,FMath::SmoothStep(.35,1.,double(ShootWeight)),Upper)),float(Upper));
        if (LowRestPose.Num()) KeepLowTorso(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),LowRestPose,LowTorso,Runner->Utility ? INDEX_NONE : int32(Runner->DesignIndex()));
        if (!Runner->Utility)
            FreeStock<FBendMemory>(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),StockHoldValues(int32(Runner->DesignIndex())),FMath::SmoothStep(0.,1.,double(ShootWeight))*FMath::SmoothStep(0.,1.,double(CarryWeight)),CrouchUpper,CrouchUpperRaw,FMath::SmoothStep(0.,1.,double(StockPassing)),AimPitch,LowSlide);
        // The AWX gives in the hands as its bolt is worked: both collars turn about the barrel and across it, and the torso stays.
        if (const auto Bolt=BoltState(); ShootWeight>0.f && (Bolt.Roll!=0. || Bolt.Pitch!=0.))
        {
            auto& Pose=GetEditableComponentSpaceTransforms();
            const auto& Ref=Mesh->GetRefSkeleton();
            const double Rise=FMath::DegreesToRadians(double(AimPitch)), Give=FMath::DegreesToRadians(double(ShootWeight));
            // The mirror comes later and would turn the roll round.
            const FQuat Sway=FQuat(FVector(0.,FMath::Cos(Rise),FMath::Sin(Rise)),Bolt.Roll*Give*(1.-2.*MirrorWeight))*
                FQuat(FVector::ForwardVector,Bolt.Pitch*Give);
            for (const TCHAR* Collar:{TEXT("clavicle_l"),TEXT("clavicle_r")})
                if (const int32 Joint=Ref.FindBoneIndex(Collar); Pose.IsValidIndex(Joint))
                    TransformBranch(Pose,Ref,Joint,Sway,Pose[Joint].GetLocation());
        }
        // Loading shells: the shoulder of the free hand drops with it to the belt, the weapon gives as each shell is
        // pushed home and the eyes go down to the gate. Nothing moves while aiming. The left shoulder mirrors it later.
        if (const double Live=Load.Body*ShootWeight; Live>.001)
        {
            auto& Pose=GetEditableComponentSpaceTransforms();
            const auto& Ref=Mesh->GetRefSkeleton();
            const int32 Ribs=Ref.FindBoneIndex(TEXT("spine_03")), Nape=Ref.FindBoneIndex(TEXT("neck_01"));
            const FQuat Turn(FVector::UpVector,FMath::DegreesToRadians(LastTurned));
            const double Reach=Load.bOn ? PryorsPump::Pouch(Load.Phase) : 0.;
            const double Push=Load.bOn ? FMath::SmoothStep(PryorsPump::AtGate-.06,.5*(PryorsPump::AtGate+PryorsPump::Seated),Load.Phase)*
                (1.-FMath::SmoothStep(.5*(PryorsPump::AtGate+PryorsPump::Seated),1.,Load.Phase)) : 0.;
            const auto Tilt=[&](const FVector& Axis,double Degrees){ return FQuat(Turn.RotateVector(Axis),FMath::DegreesToRadians(Degrees*Live)); };
            if (Pose.IsValidIndex(Ribs))
                TransformBranch(Pose,Ref,Ribs,Tilt(FVector::RightVector,4.*Reach)*Tilt(FVector::ForwardVector,1.6*Push-1.5*Reach),Pose[Ribs].GetLocation());
            // The head stays level and looks down.
            if (Pose.IsValidIndex(Nape))
                TransformBranch(Pose,Ref,Nape,Tilt(FVector::RightVector,-3.*Reach)*Tilt(FVector::ForwardVector,-9.),Pose[Nape].GetLocation());
        }
        // The same hand target is used at rest and in motion. Only the pump
        // and torso lean follow the stride. Keep the waist contact unmodified.
        // How much of the empty-handed idle the carry uses. Standing still, drawing or not, the free left arm
        // and both collars stay in the idle clip: the walking pose of the free arm turned the left hand palm
        // out at the end of every draw. Eased, so the first step never snaps from one pose to the other.
        {
            const double Goal=bOutside ? (1.-double(RunWeight))*(1.-double(CarryStride)) : 0.;
            const double Dt=GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.;
            CarryStill=Dt>0. && Dt<.25 ? FMath::Lerp(CarryStill,Goal,1.-FMath::Exp(-Dt/.25)) : Goal;
        }
        float HoldWeight=Posture;
        // Walking and running, the draw and the holster move the arms alone. Moving is the share of every stride and Paced
        // the share of those two: the sprint keeps the whole gesture and its own hold. A draw keeps
        // the share it started with, also when the sprint begins or ends in the middle of it.
        const double Moving=bSampled ? Motion.Carry() : 0.;
        const double Dash=FMath::SmoothStep(0.,1.,double(CarrySprint)), DrawDash=HandGesture.PaceOf(Dash), Paced=Moving*(1.-DrawDash);
        const double Lowered=1.-FMath::SmoothStep(0.,1.,double(ShootWeight));
        const double Raised=HandGesture.Raised();
        if (HandGesture.Active() && bOutside && !Runner->HandsTaken() && !Runner->HasCase())
        {
            const double Speed=Runner->GetVelocity().Size2D();
            PryorsGesture10::Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),HandGesture,Speed,
                GetPosition()/.6,RunPhase,Speed>=188. && RunWeight>.1f,GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.,
                1.-Paced,FMath::Lerp(double(CrouchUpper),1.,DrawDash));
            HoldWeight=float(FMath::SmoothStep(6.,14.,HandGesture.Sample()))*
                (1.f-CrouchUpper);
        }
        // The next gesture starts from the speed it finds, not from where the last one left the mix.
        else HandGesture.Still.bReady=HandGesture.Fast.bReady=HandGesture.RunClock.bReady=false;
        if (HandGesture.Initialized && Raised<1. && bOutside && !Runner->HandsTaken() && !Runner->HasCase())
            PryorsGesture10::Holster(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),HandGesture,
                Runner->GetVelocity().Size2D(),HandGesture.Hold()*Paced*Lowered);
        // The up carry over the gesture: the holster lowers the weapon out of the up hold as the clip runs back, and
        // the draw lifts it from the holster straight into it, so neither passes through the low carry.
        const double UpGesture=!HandGesture.Active() ? 1. : HandGesture.Model==INDEX_NONE ? 0. :
            FMath::SmoothStep(.62,1.,HandGesture.Time/HandGesture.Gesture());
        // Full before the weapon shows at 36% of the gesture, gone where the up hold has the arm. Holstering drops
        // the hold faster than the clip, so it counts the hold itself.
        const double Clear=HandGesture.Moving && HandGesture.Model==4 && !Runner->HandsTaken() && !Runner->HasCase()
            ? FMath::SmoothStep(.1,.32,HandGesture.Time/HandGesture.Gesture())*(1.-FMath::SmoothStep(0.,1.,double(UpLinear))*UpGesture)*(1.-Moving) : 0.;
        // The hold of the stride leaves for the holster and comes back on the gesture's own ramp.
        const double StrideHold=ShootClip.Get() && !Runner->HandsTaken() && !Runner->HasCase() ?
            FMath::Lerp(FMath::SmoothStep(0.,1.,double(StrideUp))*(LowCarry ? 1. : 1.-CrouchUpper)*Raised,UpHold*HandGesture.Takeover(),DrawDash) : 0.;
        // The sprint keeps its clearance for as long as the weapon shows, through the draw and the holster too.
        const double Gripped=ShootClip.Get() && !Runner->HandsTaken() && !Runner->HasCase() ? DrawDash*HandGesture.Closed()*Lowered : 0.;
        if (UpHold*UpGesture>.001 || StrideHold*Moving>.001 || (Raised<1. && HandGesture.Hold()*Paced>.001) ||
            Gripped*Moving>.001 || Clear>.001)
        {
            auto& Pose=GetEditableComponentSpaceTransforms();
            const auto& Ref=Mesh->GetRefSkeleton();
            static const FName GripName(TEXT("HandGrip_R"));
            const USkeletalMeshSocket* Socket=Mesh->FindSocket(GripName);
            const int32 Grip=Ref.FindBoneIndex(Socket ? Socket->BoneName : GripName);
            const FQuat Sight=Socket ? Socket->GetSocketLocalTransform().GetRotation()*AimGrip : AimGrip;
#if !UE_BUILD_SHIPPING
            if (bSampled && PryorsCarryLayers::WeightFor(Runner)>.001 &&
                Runner->GetCharacterMovement()->IsMovingOnGround() && ShootRecoil==0.f)
                Motion.LayerCarry(Ref,Pose,UpHold*UpGesture*(1.-CrouchUpper)*(1.-FMath::SmoothStep(0.,1.,double(ShootWeight))));
#endif
            // Walking, running and sprinting carry the weapon as their own clips do. Standing has its own pose of them.
            // The weapon arm goes straight from one hold to the other. The free arm returns with the share itself.
            const double Carrying=Upper*StrideHold*Lowered;
            Motion.ApplyCarry(Ref,Pose,Carrying*Moving,Carrying*FMath::SmoothStep(0.,.35,Moving));
            // Each design has its own place in that hold and, walking and running, beside the hip, clear of the body.
            const int32 Rifle=HandGesture.Initialized && HandGesture.Kept!=INDEX_NONE ? HandGesture.Kept : int32(Runner->DesignIndex());
            if (Moving>0. && !Runner->Utility && !Runner->HandsTaken() && !Runner->HasCase())
                PryorsRifleHold::Apply(Pose,Ref,Grip,Sight,PryorsRifleHold::At(Rifle,bRavenHands,
                    FMath::SmoothStep(0.,1.,double(CarryStride)),Dash,
                    FMath::Max(Carrying,Upper*Gripped)*Moving*(1.-Motion.LeapShare()),HandGesture.Hold()*(1.-Raised)*Paced*Lowered));
            PryorsRifleHold::Raise(Pose,Ref,Motion.Rise()*Carrying*Moving);
            // The free hand lets go of the handguard first and takes hold of it last, once the weapon is up.
            StrideSupport=bSampled ? Motion.Support()*(Raised<1. ? FMath::SmoothStep(.8,1.,StrideHold) : StrideHold) : 0.;
            // Raising the sights eases out of the up hold on the same curve the shot pose eases in.
            PryorsReady::ApplyUp(Pose,Ref,UpHold*UpGesture*(1.-FMath::SmoothStep(0.,1.,double(ShootWeight)))*(1.-Moving),Grip,Sight,Runner->DesignIndex(),
                bPalmsReady && !Runner->Utility && !bLoot && (!HandGesture.Moving || HandGesture.Model==Runner->DesignIndex()));
            // Between the up carry and the shot the KA-47's stock sweeps past the forearm. The elbow gives way about the line
            // from shoulder to wrist, so the hand and the weapon keep their path.
            if (const double Rise=FMath::SmoothStep(0.,1.,double(ShootWeight)); LowRestPose.Num() && Runner->DesignIndex()==4 && !Runner->Utility && Rise>0. && Rise<1.)
            {
                const int32 Top=Ref.FindBoneIndex(Arms[1].Upper), End=Ref.FindBoneIndex(Arms[1].End);
                if (Pose.IsValidIndex(Top) && Pose.IsValidIndex(End))
                {
                    const FTransform Hand=Pose[End];
                    const double Swing=28.*(1.-FMath::Pow(2.*Rise-1.,4.))*LowLean(Pose,Ref)*LowTorso*(1.-Moving);
                    TransformBranch(Pose,Ref,Top,FQuat((Hand.GetLocation()-Pose[Top].GetLocation()).GetSafeNormal(),FMath::DegreesToRadians(Swing)),Pose[Top].GetLocation());
                    TransformBranch(Pose,Ref,End,(Hand.GetRotation()*Pose[End].GetRotation().Inverse()).GetNormalized(),Pose[End].GetLocation());
                }
            }
            PryorsReady::ClearStock(Pose,Ref,Clear,FMath::Max(double(RunWeight),double(CarryStride)),Grip,Sight);
        }
        PryorsGesture10::Change(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),SwapArm,
            ShootClip.Get() && HandGesture.Initialized && !Runner->Utility && !Runner->HandsTaken() && !Runner->HasCase() ? HandGesture.Model : INDEX_NONE,PoseDelta);
        // Apply the weapon's sampled finger rotations before mirroring the hand.
        // Leave the authored socket transform unchanged for both shoulders.
        // They stay on it until the hand has left it for a grenade.
        if (ShootClip.Get() && (!Runner->Utility || (Throw.bGun && Throw.Draw<.7)) && !Runner->HandsTaken() && !Runner->HasCase())
        {
            // Over a stride the fingers stay closed for as long as the weapon shows.
            const double Closing=FMath::Lerp(UpGesture,HandGesture.Closed(),Moving);
            const bool Drum=(HandGesture.Active() ? HandGesture.Model : int32(Runner->DesignIndex()))==PryorsDrum::Design;
            if (Drum && Runner->ReloadUntil<=Runner->Clock()) DrumCarry=Closing;
            if (!Drum || DrumCarry>0.)
                CloseGrip(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Closing);
        }
        const float Swing=HoldWeight*(1.f-ShootWeight)*float(Carried);
        if (Swing<=.001f || ShootRecoil!=0.f) CarryElbow.bValid=false;
        if (Swing>.001f && ShootRecoil==0.f)
        {
            auto& Pose=GetEditableComponentSpaceTransforms();
            const auto& Ref=Mesh->GetRefSkeleton();
            const int32 Pelvis=Ref.FindBoneIndex(TEXT("pelvis"));
            const int32 Spine=Ref.FindBoneIndex(TEXT("spine_01"));
            if (Pose.IsValidIndex(Pelvis) && Pose.IsValidIndex(Spine))
            {
                const FVector Base=Pose[Pelvis].GetLocation();
                // The carry was posed on a square stance. Follow the hips when the stance turns, so the hand
                // stays beside the thigh instead of drifting in front of the body.
                FQuat Stance=FQuat::Identity;
                {
                    const int32 ThighL=Ref.FindBoneIndex(Legs[0].Upper), ThighR=Ref.FindBoneIndex(Legs[1].Upper);
                    if (Pose.IsValidIndex(ThighL) && Pose.IsValidIndex(ThighR))
                    {
                        const FVector Hips=(Pose[ThighL].GetLocation()-Pose[ThighR].GetLocation()).GetSafeNormal2D();
                        const FVector Bind=(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,ThighL).GetLocation()-
                            FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,ThighR).GetLocation()).GetSafeNormal2D();
                        // Eased, so the idle sway of the hips does not twist the hand on the weapon.
                        if (!Hips.IsNearlyZero() && !Bind.IsNearlyZero())
                        {
                            const double Raw=FMath::RadiansToDegrees(FMath::Atan2(Bind.X*Hips.Y-Bind.Y*Hips.X,Bind.X*Hips.X+Bind.Y*Hips.Y));
                            const double Dt=GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.;
                            CarryStanceYaw=Dt>0. && Dt<.25 ? FMath::Lerp(CarryStanceYaw,Raw,1.-FMath::Exp(-Dt/.3)) : Raw;
                            Stance=FQuat(FVector::UpVector,FMath::DegreesToRadians(CarryStanceYaw));
                        }
                    }
                }
                double Pump=0.;
                if (bCarryRun)
                {
                    const int32 L=Ref.FindBoneIndex(Legs[0].End), R=Ref.FindBoneIndex(Legs[1].End);
                    if (Pose.IsValidIndex(L) && Pose.IsValidIndex(R))
                    {
                        const double Stride=(Pose[R].GetLocation().Y-Pose[L].GetLocation().Y)/82.;
                        Pump=FMath::SmoothStep(0.,1.,double(CarryStride))*FMath::Sin(UE_HALF_PI*FMath::Clamp(Stride,-1.,1.));
                    }
                }
                else
                {
                    const auto Gait=Capture::Read(Capture::Sprint,RunPhase);
                    const double Drive=FMath::Clamp((Gait.Legs[1].Foot.Y-Gait.Legs[0].Foot.Y)/78.,-1.,1.);
                    Pump=RunWeight*Drive*(1.38-.38*Drive*Drive);
                }
                const FQuat Lean=FQuat(FVector::UpVector,FMath::DegreesToRadians((bCarryRun ? 5. : 10.)*Pump*Swing*Legacy))*
                    FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-10.*RunWeight*Swing*Legacy));
                TransformBranch(Pose,Ref,Spine,Lean,Pose[Spine].GetLocation());
                // Standing still with the weapon is the empty-handed idle: only the right arm changes, holding the
                // weapon low. Walking and running keep the carry below.
                const double Still=CarryStill;
                // Carrying keeps both collars at their bind angle on the chest, as with empty hands. The weight
                // hangs from the right hand; neither shoulder drops nor rolls back behind the torso.
                for (const TCHAR* Name : {TEXT("clavicle_l"),TEXT("clavicle_r")})
                {
                    const int32 Collar=Ref.FindBoneIndex(Name), Parent=Collar>0 ? Ref.GetParentIndex(Collar) : INDEX_NONE;
                    if (!Pose.IsValidIndex(Collar) || !Pose.IsValidIndex(Parent)) continue;
                    const FQuat Bind=Pose[Parent].GetRotation()*Ref.GetRefBonePose()[Collar].GetRotation();
                    const FQuat Now=Pose[Collar].GetRotation();
                    const FQuat Target=FQuat::Slerp(Now,Bind,double(Swing)*(1.-Still)).GetNormalized();
                    TransformBranch(Pose,Ref,Collar,Target*Now.Inverse(),Pose[Collar].GetLocation());
                }
                for (const auto& Arm : Arms)
                {
                    const int32 Wrist=Ref.FindBoneIndex(Arm.End);
                    if (!Pose.IsValidIndex(Wrist)) continue;
                    if (Arm.Side>0) continue;
                    const FVector Goal=Base+Stance.RotateVector(Carry.Hand);
                    const FQuat Before=Pose[Wrist].GetRotation();
                    Reach(Pose,Ref,Arm,FMath::Lerp(Pose[Wrist].GetLocation(),Goal,double(Swing)),
                        Stance.RotateVector(Carry.Bend),Swing,0.,0.,CarryElbow,260.*PoseDelta,true);
                    {
                        const FQuat Socket=GetSocketTransform(TEXT("HandGrip_R"),RTS_ParentBoneSpace).GetRotation();
                        const FQuat Down=Stance*Carry.Weapon.Quaternion()*(Socket*AimGrip).Inverse();
                        const FQuat Grip=FQuat::Slerp(Before,Down,Swing).GetNormalized();
                        TransformBranch(Pose,Ref,Wrist,Grip*Pose[Wrist].GetRotation().Inverse(),Pose[Wrist].GetLocation());
                    }
                    for (const FGripFinger& Finger : GripFingers)
                    {
                        const int32 Bone=Ref.FindBoneIndex(Finger.Bone);
                        if (!Pose.IsValidIndex(Bone)) continue;
                        const FQuat Now=Pose[Bone].GetRotation();
                        const FQuat Closed=FQuat::Slerp(Now,Pose[Wrist].GetRotation()*Finger.Rotation,Swing).GetNormalized();
                        TransformBranch(Pose,Ref,Bone,Closed*Now.Inverse(),Pose[Bone].GetLocation());
                    }
                    // Open the fist around the MK4-A grip without passing through it, fitted against the weapon mesh:
                    // degrees about each chain's curl axis at the 01, 02 and 03 joints, then a sideways swing at 01.
                    static const struct { const TCHAR* Chain[4]; double Angle[4]; } GripOpen[]={
                        {{TEXT("index_metacarpal_r"),TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r")},{0.,4.,0.,6.}},
                        {{TEXT("middle_metacarpal_r"),TEXT("middle_01_r"),TEXT("middle_02_r"),TEXT("middle_03_r")},{-35.,-35.,0.,0.}},
                        {{TEXT("ring_metacarpal_r"),TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r")},{-24.,-8.,-14.,0.}},
                        {{TEXT("pinky_metacarpal_r"),TEXT("pinky_01_r"),TEXT("pinky_02_r"),TEXT("pinky_03_r")},{-25.,-15.,-14.,0.}},
                        {{TEXT("hand_r"),TEXT("thumb_01_r"),TEXT("thumb_02_r"),TEXT("thumb_03_r")},{-20.,-1.,0.,-20.}}};
                    for (const auto& Finger : GripOpen)
                    {
                        int32 J[4];
                        bool bValid=true;
                        for (int32 K=0;K<4;++K) bValid&=Pose.IsValidIndex(J[K]=Ref.FindBoneIndex(Finger.Chain[K]));
                        if (!bValid) continue;
                        const FVector A=Pose[J[2]].GetLocation()-Pose[J[1]].GetLocation(), B=Pose[J[3]].GetLocation()-Pose[J[2]].GetLocation();
                        const FVector Curl=(A^B).GetSafeNormal(), Side=A.GetSafeNormal()^Curl;
                        if (Curl.IsNearlyZero()) continue;
                        for (int32 K=0;K<3;++K)
                        {
                            FQuat Turn(Curl,FMath::DegreesToRadians(Finger.Angle[K]*Swing));
                            if (K==0) Turn=FQuat(Side,FMath::DegreesToRadians(Finger.Angle[3]*Swing))*Turn;
                            TransformBranch(Pose,Ref,J[K+1],Turn,Pose[J[K+1]].GetLocation());
                        }
                    }
                    // The arm swings from the shoulder and the weapon follows the hand, never the other way
                    // round: the forearm keeps its place beside the stock while the muzzle sways with the stride.
                    const int32 Shoulder=Ref.FindBoneIndex(Arm.Upper);
                    if (Pose.IsValidIndex(Shoulder))
                    {
                        const double Breath=1.2*FMath::Sin(GetWorld()->GetTimeSeconds()*2.*UE_DOUBLE_PI/3.6)*(1.-RunWeight);
                        const double Angle=(-CarrySwingDegrees*Pump+Breath)*Swing;
                        TransformBranch(Pose,Ref,Shoulder,FQuat(Stance.RotateVector(FVector::ForwardVector),FMath::DegreesToRadians(Angle)),
                            Pose[Shoulder].GetLocation());
                    }
                }
            }
        }
        if (bOutside && !Runner->HandsTaken() && !Runner->HasCase() && HandGesture.Model!=INDEX_NONE)
        {
            const double Draw=FMath::SmoothStep(.65,1.,HandGesture.Time/HandGesture.Gesture());
            FreeArm.Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),
                Draw*(1.-FreeArm.Focus)*Posture*(1.-CarryStill)*Carried);
        }
        if ((SightRoom<SightReach || DrawRise>0.) && ShootWeight>0.f && !Runner->HandsTaken() && !Runner->HasCase())
            DrawIn(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton());
        else DrawRise=-1.;
        if (bOutside) EaseCollars<FBendMemory>(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton());
    }
    // The grenade: over the stride of the empty hands and before mirroring, so both shoulders share it.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Throw.Active() && Runner->StandingOnFoot() &&
        !Runner->HasCase() && !Runner->HandsTaken() && !IsSimulatingPhysics())
    {
        static const FName Grip(TEXT("HandGrip_R"));
        const USkeletalMeshSocket* Socket=Mesh->FindSocket(Grip);
        PryorsThrowPose::Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Throw,Runner->GetVelocity().Size2D(),
            CrouchUpper,1.-FMath::SmoothStep(0.,1.,double(ShootWeight)),Runner->Clock(),Socket ? Socket->GetSocketLocalTransform() : FTransform::Identity);
    }
    // Left shoulder: the torso, arms and head take the mirrored hold, after every procedural layer above.
    if (!(bSampled && bMotionFree) && bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && MirrorWeight>0.f &&
        Runner->StandingOnFoot() && !IsSimulatingPhysics())
        ApplyMirror(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton());
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->ShowConsumeGesture() &&
        Runner->OnFootNow() && !IsSimulatingPhysics())
    {
        // Cocaine: the recorded Back of the hand upper body over the run (PryorsSnortClip).
        // Held but not used yet, it waits with the bag out, as at 0.8 s of the study.
        const bool bSnort=PryorsConsume::For(Runner->SupplyInHand())==PryorsConsume::EGesture::Snort;
        const double Snort=PryorsSnortClip::Seconds();
        const double At=Runner->Consuming ? Snort*PryorsConsume::HandProgress(Runner->Consuming,Runner->ConsumeStart,Runner->ConsumeEnd,Runner->Clock()) : .8;
        const auto Use=PryorsConsume::For(Runner->SupplyInHand());
        const bool bRecorded=Use==PryorsConsume::EGesture::Energy ?
            PryorsMonstro::Apply(*Mesh,GetEditableComponentSpaceTransforms(),bRavenHands,
                PryorsConsume::Progress(Runner->ConsumeStart,Runner->ConsumeEnd,Runner->Clock())) :
            (Use==PryorsConsume::EGesture::Kit || Use==PryorsConsume::EGesture::Plate || Use==PryorsConsume::EGesture::Eat) &&
            PryorsMedkit::Apply(*Mesh,GetEditableComponentSpaceTransforms(),
                Use==PryorsConsume::EGesture::Plate ? PryorsMedkit::EAction::Plate :
                    Use==PryorsConsume::EGesture::Eat ? PryorsMedkit::EAction::Pills : PryorsMedkit::EAction::Kit,
                PryorsConsume::HandProgress(Runner->Consuming,Runner->ConsumeStart,Runner->ConsumeEnd,Runner->Clock()),Runner->GetVelocity().Size2D());
        if (!bRecorded && (!bSnort || !PryorsSnortClip::Apply(*Mesh,GetEditableComponentSpaceTransforms(),At,1.)))
            ApplyConsumeArms<FBendMemory>(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),*Runner);
    }
    // A clip that starts or ends in one frame (the end of a reload, a weapon swap, a new crouch clip) would
    // snap the body. Ease from the last pose shown into the new one instead, in each bone's parent space.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->StandingOnFoot() && !IsSimulatingPhysics() && !Runner->Downed())
    {
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        const double Dt=GetWorld()->GetDeltaSeconds();
        if (PoseBlendAge<PoseBlendTime && PoseBlendFrom.Num()==Pose.Num() && Pose.Num()==Ref.GetNum())
        {
            // A shot does not wait for the blend.
            PoseBlendAge+=CallLeft>0.f ? Dt*4.3 : Dt;
            const double Alpha=FMath::SmoothStep(0.,1.,FMath::Clamp(PoseBlendAge/PoseBlendTime,0.,1.));
            TArray<FTransform,TInlineAllocator<128>> Local;
            Local.SetNum(Pose.Num());
            // Only the upper body: the legs and pelvis keep the locomotion, so the feet never slide.
            static const FName Waist(TEXT("spine_01"));
            const int32 Spine=Ref.FindBoneIndex(Waist);
            for (int32 I=0;I<Pose.Num();++I)
            {
                const int32 Parent=Ref.GetParentIndex(I);
                if (Spine!=INDEX_NONE && I!=Spine && !Ref.BoneIsChildOf(I,Spine))
                {
                    Local[I]=Parent>=0 ? Pose[I].GetRelativeTransform(Pose[Parent]) : Pose[I];
                    continue;
                }
                const FTransform Now=Parent>=0 ? Pose[I].GetRelativeTransform(Pose[Parent]) : Pose[I];
                const FTransform From=Parent>=0 ? PoseBlendFrom[I].GetRelativeTransform(PoseBlendFrom[Parent]) : PoseBlendFrom[I];
                Local[I].SetRotation(FQuat::Slerp(From.GetRotation(),Now.GetRotation(),Alpha).GetNormalized());
                Local[I].SetTranslation(FMath::Lerp(From.GetTranslation(),Now.GetTranslation(),Alpha));
                Local[I].SetScale3D(Now.GetScale3D());
            }
            for (int32 I=0;I<Pose.Num();++I)
            {
                const int32 Parent=Ref.GetParentIndex(I);
                Pose[I]=Parent>=0 ? Local[I]*Pose[Parent] : Local[I];
            }
        }
        if (bPoseBlendQueued && PoseBlendLast.Num()==Pose.Num())
        {
            // Start from what was on screen last frame, before this frame's new clip.
            PoseBlendFrom=PoseBlendLast;
            PoseBlendAge=0.;
            // The upper body starts from last frame, expressed on this frame's pelvis.
            static const FName Waist(TEXT("spine_01"));
            const int32 Spine=Ref.FindBoneIndex(Waist);
            for (int32 I=0;I<Pose.Num();++I)
            {
                if (Spine==INDEX_NONE || (I!=Spine && !Ref.BoneIsChildOf(I,Spine))) continue;
                const int32 Parent=Ref.GetParentIndex(I);
                Pose[I]=PoseBlendFrom[I].GetRelativeTransform(PoseBlendFrom[Parent])*Pose[Parent];
            }
        }
        bPoseBlendQueued=false;
        PoseBlendLast=Pose;
    }
    // No arm sinks into the visible body's own trunk, hips or thighs (AGENTS.md anatomy rule, Tests/skin.py).
    // Hands on the weapon at the sight or in another hold keep the pose those layers placed.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->StandingOnFoot() && !IsSimulatingPhysics() &&
        !Runner->Downed() && !CarFloored(*Runner) && !Runner->HasCase())
    {
        const bool Using=Runner->ShowConsumeGesture();
        const bool Study=PryorsConsume::RepairGASP();
        const bool Repair=Study && Using && Runner->Consuming &&
            PryorsConsume::For(Runner->SupplyInHand())==PryorsConsume::EGesture::Repair;
        // The hands are still at the thighs at the start and end. Hand off the
        // skin solver to the tool IK only once the elbows have cleared the ribs.
        const double GestureWeight=Repair ? PryorsConsume::HandBlend(Runner->Consuming,Runner->ConsumeStart,Runner->ConsumeEnd,Runner->Clock()) : (Using ? 1. : 0.);
        const double Rest=1.-FMath::SmoothStep(.35,.85,GestureWeight);
        if (GestureWeight<1.)
        {
            const USkeletalMeshComponent* Worn=nullptr;
            for (const USceneComponent* Child : GetAttachChildren())
                if (const auto* Part=Cast<USkeletalMeshComponent>(Child); Part && Part->ComponentHasTag(TEXT("PryorsStreet"))) Worn=Part;
            // AimWeight only says the weapon is ready in hand; the sight hold is ShootWeight.
            // The left-shoulder carry (MirrorWeight) is no exception: its free arm sinks the same way.
            const double Free=Rest*(1.-ShootWeight);
            const double Weight[2]={Free,Free};
            SkinClearance.Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Worn,Weight,GetWorld()->GetDeltaSeconds());
            // The outgoing weapon pose can still bend the wrist after the repair IK during the blend.
            if (Repair)
            {
                const auto& Skeleton=Mesh->GetRefSkeleton();
                const int32 RepairHand=Skeleton.FindBoneIndex(TEXT("hand_r"));
                if (RepairHand>0) SupportRepairWrist(GetEditableComponentSpaceTransforms(),Skeleton,RepairHand,1.);
                const int32 BraceHand=Skeleton.FindBoneIndex(TEXT("hand_l"));
                if (BraceHand>0 && Runner->PerspectiveOptions.PreferredSide()<0.f)
                    SupportRepairWrist(GetEditableComponentSpaceTransforms(),Skeleton,BraceHand,Rest,true);
            }
        }
    }
    // The actor may have turned since the last update. Hold the eased heading, not the offset.
    const double Turned=Runner && bFacingReady && !bStrafing ? FRotator::NormalizeAxis(VisibleYaw()-Runner->GetActorRotation().Yaw) : Facing;
    if (bNeedToFlipSpaceBaseBuffers) LastTurned=0.;
    const bool bDownPose=bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->Downed() && !IsSimulatingPhysics();
    if (bDownPose) BuildDown(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),*Runner,Turned);
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && CarFloored(*Runner) && !IsSimulatingPhysics())
    {
        // Run over (PryorsImpact::RunOver): down into the first frame of the study's
        // Self-rise, held on the ground, then the whole clip, sped up to the time given. It hands back to the
        // standing layers over its last quarter second.
        using namespace PryorsImpact::RunOver;
        const double Since=Runner->Clock()-Runner->TumbleAt, Up=Since-FallSeconds-GroundSeconds;
        const double Weight=Up<0. ? Flat(Since) : 1.-FMath::SmoothStep(RiseSeconds-.25,RiseSeconds,Up);
        PryorsRiseClip::Apply(*Mesh,GetEditableComponentSpaceTransforms(),
            FMath::Max(0.,Up)*PryorsRiseClip::Seconds()/RiseSeconds,Weight);
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Turned!=0. &&
        (Runner->StandingOnFoot() || bDownPose || CarFloored(*Runner)) && !IsSimulatingPhysics())
    {
        // Every layer above works in the body's own frame. Turn the finished pose as one piece.
        const FQuat Turn(FVector::UpVector,FMath::DegreesToRadians(Turned));
        LastTurned=Turned;
        for (FTransform& Bone:GetEditableComponentSpaceTransforms())
        {
            Bone.SetLocation(Turn.RotateVector(Bone.GetLocation()));
            Bone.SetRotation((Turn*Bone.GetRotation()).GetNormalized());
        }
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && !Runner->Out() && !Runner->Ride && !IsSimulatingPhysics())
    {
        // Knock blend, revive kneel and the stand-up work on the finished, turned pose.
        FinishDown(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),*Runner,Turned);
        LastFinal=GetEditableComponentSpaceTransforms();
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh)
        PlaceHeldModel(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton());
    // Evaluate the final component pose, after mirroring and the weapon layers.
    // The sighted chest stays on target. Turn the lower body about the pelvis,
    // leaving a small amount of lead; unarmed, correct only excess spine motion.
    // The support hand takes the MK4-A's, the AWX's, the KA-47's, the MX7's, the GR-12's and the VX-9's handguard when the sights come up.
    // The R-880's fetches each shell, thumbs it in and goes back to the fore-end (UpdateLoad).
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Runner)
    {
        UpdateLoad(*Runner);
        UpdateShotPump(*Runner);
        UpdateBoltShot(*Runner);
        UpdateMag(*Runner);
    }
    // The GR-12's support hand takes the drum out and in, and works the charging handle when it was empty.
    // That is only known to the player who holds it, and the handle is out of reach from the left shoulder.
    const bool bDrum=Runner && Runner->DesignIndex()==PryorsDrum::Design && Runner->ReloadUntil>Runner->Clock() && !Runner->HasCase() && !Runner->Utility;
    const double DrumPhase=bDrum ? 1.-(Runner->ReloadUntil-Runner->Clock())/PryorsFps::ReloadSeconds(Runner->DesignIndex(),Runner->WeaponLevel()) : 1.;
    const bool bDrumEmpty=bDrum && Runner->IsLocallyControlled() && !Runner->IsBot() && (Runner->bReloadEmpty || Runner->Ammo()==0);
    const float RestWeight=(bDrum ? 1.f : FMath::Max(1.f-(1.f-ShootWeight)*(1.f-float(StrideSupport)),float(Load.Weight)));
    // The AWX's takes the magazine out and in, then holds the fore-end while the right hand works the bolt (UpdateMag).
    const bool bMag=Magazine.bOn || Magazine.Weight>0.;
    const float SupportWeight=bMag ? 1.f : RestWeight;
    // The arm is solved whole on a small part in the hand and mixed joint by joint with the one it comes from, so the wrist
    // stays within its range on the way. Pole is where the elbow goes at the weapon (last three) and by the belt, by Down.
    // Settle may change the joints it comes from. Curl closes the ring and little fingers on the palm, in degrees per joint.
    const auto CarryPart=[&](TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Part,int32 PartGrip,const FVector& PalmAt,
        const double (&Pole)[6],double Down,double Share,bool bRight,TFunctionRef<void(TArray<FQuat>&)> Settle,const double* Curl=nullptr)
    {
        const auto& Arm=Arms[bRight ? 1 : 0];
        const int32 Top=Ref.FindBoneIndex(Arm.Upper);
        if (!Pose.IsValidIndex(Top) || !Pose.IsValidIndex(Ref.GetParentIndex(Top))) return;
        TArray<int32,TInlineAllocator<48>> Branch;
        for (int32 Bone=Top;Bone<Pose.Num();++Bone) if (Bone==Top || Ref.BoneIsChildOf(Bone,Top)) Branch.Add(Bone);
        const auto Locals=[&](TArray<FQuat>& Out)
        {
            Out.Reset(Branch.Num());
            for (int32 Bone:Branch) Out.Add((Pose[Ref.GetParentIndex(Bone)].GetRotation().Inverse()*Pose[Bone].GetRotation()).GetNormalized());
        };
        TArray<FVector,TInlineAllocator<48>> Lengths;
        for (int32 Bone:Branch) Lengths.Add(Pose[Ref.GetParentIndex(Bone)].InverseTransformPosition(Pose[Bone].GetLocation()));
        TArray<FQuat> From;
        if (Share<1.)
        {
            Locals(From);
            Settle(From);
        }
        {
            const FQuat Turn(FVector::UpVector,FMath::DegreesToRadians(LastTurned));
            const FVector Side=Turn.RotateVector(FMath::Lerp(FVector(Arm.Side*Pole[3],Pole[4],Pole[5]),FVector(Arm.Side*Pole[0],Pole[1],Pole[2]),Down));
            FBendMemory Bend;
            Reach(Pose,Ref,Arm,Part.TransformPosition(PalmAt),Side.GetSafeNormal(),1.f,0.,0.,Bend,0.,true);
        }
        PryorsSupportGrip::Apply(Pose,Ref,Part,PartGrip,1.,bRight);
        if (Curl)
            for (const TCHAR* Finger:{TEXT("ring"),TEXT("pinky")})
                for (int32 Joint=0;Joint<3;++Joint)
                {
                    const int32 Bone=Ref.FindBoneIndex(*FString::Printf(TEXT("%s_0%d_%s"),Finger,Joint+1,bRight ? TEXT("r") : TEXT("l")));
                    if (!Pose.IsValidIndex(Bone)) continue;
                    const FQuat Wanted=Pose[Ref.GetParentIndex(Bone)].GetRotation()*Ref.GetRefBonePose()[Bone].GetRotation()*
                        FQuat(FVector::UpVector,FMath::DegreesToRadians(-Curl[Joint]));
                    TransformBranch(Pose,Ref,Bone,(Wanted*Pose[Bone].GetRotation().Inverse()).GetNormalized(),Pose[Bone].GetLocation());
                }
        if (Share>=1.) return;
        TArray<FQuat> To;
        Locals(To);
        for (int32 I=0;I<Branch.Num();++I)
        {
            const int32 Bone=Branch[I], Parent=Ref.GetParentIndex(Bone);
            // Only the rotations are mixed. The lengths are the body's own.
            Pose[Bone].SetRotation((Pose[Parent].GetRotation()*FQuat::Slerp(From[I],To[I],Share)).GetNormalized());
            if (Bone!=Top) Pose[Bone].SetLocation(Pose[Parent].TransformPosition(Lengths[I]));
        }
    };
#if !UE_BUILD_SHIPPING
    const auto TuneShells=[](const TCHAR* Name,double* Values,int32 Count)
    {
        FString Text;
        TArray<FString> Parts;
        if (!FParse::Value(FCommandLine::Get(),Name,Text,false)) return false;
        Text.TrimQuotes().ParseIntoArrayWS(Parts);
        for (int32 I=0;I<Count && I<Parts.Num();++I) Values[I]=FCString::Atod(*Parts[I]);
        return true;
    };
#endif
    const auto SupportArm=[&](TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,FTransform Weapon,double Weight,bool bRight)
    {
        auto* Held=HeldModel.Get();
        if (bDrum)
        {
            const double OnDrum=PryorsDrum::Hand(DrumPhase,bDrumEmpty,bDrumEmpty && !bRight), OnHandle=bRight ? 0. : PryorsDrum::HandleHand(DrumPhase,bDrumEmpty);
            // Back on the handguard the hand closes round it, also without the sights.
            PryorsSupportGrip::Apply(Pose,Ref,Weapon,PryorsDrum::Design,Weight*FMath::Max(double(ShootWeight),FMath::SmoothStep(.84,.92,DrumPhase))*
                (1.-FMath::Max(OnDrum,OnHandle)),bRight);
            // Standard and Enhanced bring a straight magazine, far narrower than the drum.
            const auto* Shown=Cast<UStaticMeshComponent>(Held);
            const int32 Level=Shown ? PryorsWeaponLevels::LevelOf(PryorsDrum::Design,Shown->GetStaticMesh()) : INDEX_NONE;
            const bool bBox=Level!=INDEX_NONE && (PryorsWeaponLevels::Parts[PryorsDrum::Design].Magazines & (1<<Level));
            const FTransform Magazine=PryorsDrum::Pose(DrumPhase,bDrumEmpty)*Weapon;
            PryorsSupportGrip::Apply(Pose,Ref,bBox ? PryorsDrum::Box()*Magazine : Magazine,
                bBox ? PryorsSupportGrip::Box : PryorsSupportGrip::Drum,Weight*OnDrum,bRight,0.,6.);
            PryorsSupportGrip::Apply(Pose,Ref,Weapon,PryorsSupportGrip::DrumHandle,Weight*OnHandle,bRight,PryorsDrum::Handle(DrumPhase),6.);
            return;
        }
        // Cut short, the hand is back before the shells are on the ground.
        if (!HandlingShells() || !Held || (Load.bFalling && Load.Weight<=0.))
        {
            const double Lift=Runner->DesignIndex()==PryorsPump::Design ? 9. : 0.;
            // Further back the GR-12's handguard is wider: the palm stays up to 4.5 mm further out.
            if (Runner->DesignIndex()==PryorsDrum::Design)
                Weapon.AddToTranslation(Weapon.TransformVectorNoScale(FVector(0.,(bRight ? .045 : -.045)*LowSlide,0.)));
            // KeepLowTorso borrows a slide from another weapon. Start at the trial's
            // actual grip and let the collar solve take up the difference.
            const int32 SupportDesign=Runner->DesignIndex();
            const bool bTrial=WeaponDesigns::IsTrial(SupportDesign);
            double Slide=bTrial ? 0. : LowSlide;
            // The weapon is held further ahead than the support arm reaches. That collar comes forward instead of the
            // hand sliding along the handguard. Only what the collar cannot give is left to the hand.
            const double* Hold=StockHoldValues(SupportDesign);
            if (const int32 Collar=Ref.FindBoneIndex(bRight ? TEXT("clavicle_r") : TEXT("clavicle_l")), Top=Ref.FindBoneIndex(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l")),
                Mid=Ref.FindBoneIndex(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l")), End=Ref.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
                Hold && (Slide>0. || bTrial) && Pose.IsValidIndex(Collar) && Pose.IsValidIndex(Top) && Pose.IsValidIndex(Mid) && Pose.IsValidIndex(End))
            {
                const double Share=FMath::SmoothStep(0.,1.,Weight)*(bTrial ? 1. : FMath::SmoothStep(0.,1.,double(ShootWeight)));
                // A trial's collar comes forward while the elbow still bends.
                const double Full=((Pose[Mid].GetLocation()-Pose[Top].GetLocation()).Size()+(Pose[End].GetLocation()-Pose[Mid].GetLocation()).Size())*(bTrial ? .97 : 1.)-.4;
                const FVector Along=Weapon.TransformVectorNoScale(FVector::ForwardVector), Root=Pose[Collar].GetLocation();
                FVector LocalWrist(Hold[16]-PumpBack()-Slide,Hold[17],Hold[18]);
                if (bRight) LocalWrist.Y=-LocalWrist.Y;
                const FVector Wrist=Weapon.TransformPositionNoScale(LocalWrist);
                const FVector Bone=Pose[Top].GetLocation()-Root, Way=Wrist-Root;
                const double L=Bone.Size(), D=Way.Size();
                const double Now=FMath::Acos(FMath::Clamp(Bone.Dot(Way)/(L*D),-1.,1.));
                const double Need=FMath::Acos(FMath::Clamp((L*L+D*D-Full*Full)/(2.*L*D),-1.,1.));
                // Eased around zero, so the arm never locks from one frame to the next.
                const double Turn=FMath::Min(.5*(Now-Need+FMath::Sqrt(FMath::Square(Now-Need)+.005)),FMath::Min(Now,FMath::DegreesToRadians(Hold[15])));
                TransformBranch(Pose,Ref,Collar,FQuat(FVector::CrossProduct(Bone,Way).GetSafeNormal(),Turn*Share),Root);
                const FVector Left=Wrist-Pose[Top].GetLocation();
                if (const double Over=Left.SizeSquared()-Full*Full; Over>0.)
                {
                    const double Ahead=Left.Dot(Along);
                    Slide+=(Ahead-FMath::Sqrt(FMath::Max(0.,Ahead*Ahead-Over)))*Share;
                }
            }
            // Keep the palm under the G-200 box and on the LB-6 fore-end.
            if (SupportDesign==PryorsTrialFit::G200) Slide=FMath::Clamp(Slide,0.,4.);
            if (SupportDesign==PryorsTrialFit::LB6) Slide=FMath::Clamp(Slide,0.,3.);
            const double Carried=StrideSupport*(1.-FMath::SmoothStep(0.,1.,double(ShootWeight)));
            PryorsSupportGrip::Apply(Pose,Ref,Weapon,SupportDesign,Weight,bRight,PumpBack()+Slide,0.,Lift,nullptr,bRavenHands,
                Carried,Carried*Motion.LeapShare());
            return;
        }
        const double Share=RestWeight>0.f ? Weight/RestWeight : 0.;
        if (Load.Weight<1.) PryorsSupportGrip::Apply(Pose,Ref,Weapon,Runner->DesignIndex(),Share*ShootWeight*Load.Fore,bRight,PumpBack());
        if (Load.Weight<=0.) return;
        if (const int32 Hips=Ref.FindBoneIndex(TEXT("pelvis")); Load.bOn && Pose.IsValidIndex(Hips))
        {
            // The pouch hangs from the belt, ahead of the hip on the side of the free hand: lateral, forward, up, the pitch and the roll.
            // The nose points where the fingers do, so the shell never turns inside the hand.
            // There the palm faces the thigh, and it turns up on the way to the gate.
            double Spot[5]={17.,15.,9.,-50.,70.};
#if !UE_BUILD_SHIPPING
            static double Tuned[5]={};
            static const bool bTuned=TuneShells(TEXT("ShellPouch="),Tuned,5);
            if (bTuned) for (int32 I=0;I<5;++I) Spot[I]=Tuned[I];
#endif
            const double Out=bRight ? -1. : 1.;
            const FQuat Turn(FVector::UpVector,FMath::DegreesToRadians(LastTurned));
            const FTransform Pouch(Turn*FRotator(Spot[3],90.,Out*Spot[4]).Quaternion(),
                Pose[Hips].GetLocation()+Turn.RotateVector(FVector(Out*Spot[0],Spot[1],Spot[2])));
            const FTransform Gate=PryorsPump::Gate(Load.Phase)*Weapon;
            // The first shell goes straight for the pouch. The next ones leave from the gate.
            const double Down=!Load.Shells && Load.Phase<PryorsPump::Leave ? 1. : PryorsPump::Pouch(Load.Phase);
            FTransform Goal(FQuat::Slerp(Gate.GetRotation(),Pouch.GetRotation(),Down).GetNormalized(),
                FMath::Lerp(Gate.GetLocation(),Pouch.GetLocation(),Down)+Turn.RotateVector(FVector(Out*5.,2.,-3.))*(4.*Down*(1.-Down)));
            Load.Down=Down;
            const FVector Before=Load.Hand.GetLocation();
            Load.Hand=Goal.GetRelativeTransform(Weapon);
            // A new shell starts where the hand was, wherever the last one left it.
            if (const double Settle=FMath::SmoothStep(0.,.3,Load.Phase); Load.StartWeight>0. && Settle<1.)
                Load.Hand.Blend(FTransform(Load.From),FTransform(Load.Hand),Settle);
            if (PoseDelta>0.f) Load.Speed=(Load.Hand.GetLocation()-Before)/PoseDelta;
            Load.Shell=Load.Phase<PryorsPump::AtGate ? Load.Hand : PryorsPump::Shell(Load.Phase);
        }
        // The elbow goes back and out by the belt, clear of the backpack, and stays outside the belly at the gate.
        // The grip keeps that side.
        double Pole[6]={1.,-.7,.1, 1.2,.1,-.6};
#if !UE_BUILD_SHIPPING
        static double Bent[6]={};
        static const bool bBent=TuneShells(TEXT("ShellElbow="),Bent,6);
        if (bBent) for (int32 I=0;I<6;++I) Pole[I]=Bent[I];
#endif
        CarryPart(Pose,Ref,Load.Hand*Weapon,PryorsSupportGrip::Shell,FVector(-11.,0.,-4.),Pole,Load.Down,
            FMath::SmoothStep(0.,1.,Share*Load.Weight),bRight,[&](TArray<FQuat>& From)
            {
                // The first shell leaves from the arm as the reload found it.
                if (!Load.bOn || Load.Shells || Load.StartWeight>0.) return;
                if (Load.Arm.IsEmpty()) { Load.Arm=From; Load.bArmRight=bRight; }
                // A running arm keeps some of its swing instead of freezing at once.
                if (const double Settled=FMath::SmoothStep(0.,.2,Load.Phase); Load.bArmRight==bRight && Load.Arm.Num()==From.Num())
                    for (int32 I=0;I<From.Num();++I) From[I]=FQuat::Slerp(From[I],Load.Arm[I],Settled);
            });
    };
    // The AWX's magazine in the support hand, over whatever that hand was doing.
    const auto MagArm=[&](TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,double Weight,bool bRight)
    {
        using namespace PryorsMag;
        const double T=Magazine.Phase;
        // From the magazine the left hand goes straight to the fore-end. The right one goes to the bolt instead.
        if (Magazine.bOn && !bRight && T>.5*(Take+Release))
            PryorsSupportGrip::Apply(Pose,Ref,Weapon,Design,Weight*(1.-FMath::SmoothStep(.95,1.,T)),false);
        const int32 Hips=Ref.FindBoneIndex(TEXT("pelvis"));
        // It leaves the magazine only for the bolt, so it never drops in between.
        const double Bolt=bRight && Magazine.bOn ? PryorsBolt::Hand(T,true) : 0.;
        const double Held=Bolt>0. ? (T<.85 ? 1. : 0.) : Magazine.Weight;
        if (!Pose.IsValidIndex(Hips)) return;
        const FQuat Turn(FVector::UpVector,FMath::DegreesToRadians(LastTurned));
        const double Out=bRight ? -1. : 1., Down=PryorsMag::Pouch(T);
        // By the belt: lateral, forward and up from the hips, the pitch and roll of the hand and the turn of the magazine in it.
        // The rifle is not held as a mirror image over the left shoulder, so the right elbow hangs lower.
        double Spot[6]={17.,15.,9.,-50.,120.,20.}, Pole[6]={1.2,-.7,0., 2.,bRight ? -1.2 : -.8,bRight ? -1. : -.2};
#if !UE_BUILD_SHIPPING
        static double Tuned[6]={}, Bent[6]={};
        static const bool bTuned=TuneShells(TEXT("MagPouch="),Tuned,6), bBent=TuneShells(TEXT("MagElbow="),Bent,6);
        for (int32 I=0;I<6;++I)
        {
            if (bTuned) Spot[I]=Tuned[I];
            if (bBent) Pole[I]=Bent[I];
        }
#endif
        if (Magazine.bOn)
        {
            const FTransform Belt(Turn*FRotator(Spot[3],90.,Out*Spot[4]).Quaternion()*FQuat(FVector::UpVector,FMath::DegreesToRadians(-Out*Spot[5])),
                Pose[Hips].GetLocation()+Turn.RotateVector(FVector(Out*Spot[0],Spot[1],Spot[2])));
            const FTransform At=Well(T)*Weapon;
            // It comes up from the belt outside the weapon and under the well.
            const FTransform Goal(FQuat::Slerp(At.GetRotation(),Belt.GetRotation(),Down).GetNormalized(),
                FMath::Lerp(At.GetLocation(),Belt.GetLocation(),Down)+Turn.RotateVector(FVector(Out*5.,2.,-3.))*(4.*Down*(1.-Down)));
            Magazine.Part=Goal.GetRelativeTransform(Weapon);
            Magazine.Last=Goal;
        }
        // A level with a magazine of its own is 5 cm deeper: the hand goes to its floor and the magazine keeps its place.
        const auto* Gun=Cast<APryorsCharacter>(GetOwner());
        const int32 Level=Gun && Gun->OuterProp ? PryorsWeaponLevels::LevelOf(Design,Gun->OuterProp->GetStaticMesh()) : INDEX_NONE;
        const bool bDeep=Level!=INDEX_NONE && (PryorsWeaponLevels::Parts[Design].Magazines & (1<<Level));
        if (Held>0. && Bolt<1.)
            CarryPart(Pose,Ref,bDeep ? FTransform(FVector(0.,0.,-5.))*Magazine.Last : Magazine.Last,PryorsSupportGrip::Mag,FVector(-9.,0.,-8.),Pole,Down,
                FMath::Clamp(Weight*Held,0.,1.),bRight,[](TArray<FQuat>&){});
        if (Bolt>0.)
        {
            double Knob[6]={1.,0.,0., 1.6,-.3,-.6};
#if !UE_BUILD_SHIPPING
            static double Turned[6]={};
            static const bool bTurned=TuneShells(TEXT("KnobElbow="),Turned,6);
            if (bTurned) for (int32 I=0;I<6;++I) Knob[I]=Turned[I];
#endif
            const FTransform Lever=PryorsBolt::At(T);
            CarryPart(Pose,Ref,FTransform(Lever.GetRotation(),Lever.TransformPosition(PryorsBolt::Knob))*Weapon,PryorsSupportGrip::Handle,
                FVector(-8.,5.,-2.),Knob,0.,FMath::Clamp(Weight*Bolt,0.,1.),bRight,[](TArray<FQuat>&){});
        }
    };
    const auto PumpArm=[&](TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,double Weight,bool bRight)
    {
        // Weight comes with SupportWeight in it.
        if (!bMag) { SupportArm(Pose,Ref,Weapon,Weight,bRight); return; }
        const double Share=SupportWeight>0.f ? Weight/SupportWeight : 0.;
        if (RestWeight>0.f && PryorsSupportGrip::HasHandguard(Runner->DesignIndex())) SupportArm(Pose,Ref,Weapon,RestWeight*Share,bRight);
        MagArm(Pose,Ref,Weapon,Weight,bRight);
    };
    // GR-12: its stock is taller and wider than the others, so the head goes up 10 degrees and leans 11 away from it.
    // Side is 1 with the weapon on the right shoulder and -1 on the left.
    const auto ClearCheek=[&](TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FQuat& Weapon,double Side)
    {
        const int32 Neck=Runner->DesignIndex()==PryorsDrum::Design && !Runner->Utility ? Ref.FindBoneIndex(TEXT("neck_01")) : INDEX_NONE;
        if (!Pose.IsValidIndex(Neck)) return;
        const double Weight=ShootWeight*(Side>0. ? 1.-MirrorWeight : double(MirrorWeight));
        const FQuat Up(Weapon.GetRightVector(),FMath::DegreesToRadians(-10.*Weight)), Away(Weapon.GetForwardVector(),FMath::DegreesToRadians(11.*Side*Weight));
        TransformBranch(Pose,Ref,Neck,Away*Up,Pose[Neck].GetLocation());
        const int32 Head=Ref.FindBoneIndex(TEXT("head")), Chest=Ref.FindBoneIndex(TEXT("spine_05"));
        if (CrouchUpper<=.001f || !Pose.IsValidIndex(Head) || !Pose.IsValidIndex(Chest)) return;
        const FQuat Now=Pose[Head].GetRotation(), Look=NeckRange(Ref,Chest,Head,Pose[Chest].GetRotation(),Now);
        TransformBranch(Pose,Ref,Head,(Look*Now.Inverse()).GetNormalized(),Pose[Head].GetLocation());
    };
    // Its grip is also thicker than the shared fist: the fingers of the hand that holds it open by a share of their bend.
    const auto EaseFist=[&](TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,bool bRight)
    {
        if (Runner->DesignIndex()!=PryorsDrum::Design || Runner->Utility) return;
        static FVector2D Open(.45,.5);
#if !UE_BUILD_SHIPPING
        static const bool bTuned=FParse::Value(FCommandLine::Get(),TEXT("FistReload="),Open.X) | FParse::Value(FCommandLine::Get(),TEXT("FistAim="),Open.Y);
#endif
        // The shared clip keeps its fist for a moment after the reload.
        constexpr double Linger=.35;
        if (bDrum) FistDone=Runner->Clock();
        const double Hold=bDrum ? FMath::SmoothStep(0.,.1,DrumPhase) : FistDone>=0. ? 1.-FMath::SmoothStep(.5*Linger,Linger,Runner->Clock()-FistDone) : 0.;
        // Keep the wider grip through locomotion. The reload owns the fingers until release.
        const double GripPose=FMath::Max(double(ShootWeight),DrumCarry*(1.-Hold));
        const double Share=FMath::Max(Open.X*Hold,Open.Y*GripPose)*(bRight ? 1.-MirrorWeight : double(MirrorWeight));
        if (Share<=0.) return;
        for (const TCHAR* Finger:{TEXT("thumb"),TEXT("middle"),TEXT("ring"),TEXT("pinky")})
            for (int32 Joint=1;Joint<4;++Joint)
            {
                const int32 Bone=Ref.FindBoneIndex(*FString::Printf(TEXT("%s_0%d_%s"),Finger,Joint,bRight ? TEXT("r") : TEXT("l")));
                if (!Pose.IsValidIndex(Bone)) continue;
                const FQuat Parent=Pose[Ref.GetParentIndex(Bone)].GetRotation(), Now=Pose[Bone].GetRotation();
                const FQuat Wanted=Parent*FQuat::Slerp(Parent.Inverse()*Now,Ref.GetRefBonePose()[Bone].GetRotation(),Share);
                TransformBranch(Pose,Ref,Bone,(Wanted*Now.Inverse()).GetNormalized(),Pose[Bone].GetLocation());
            }
    };
    const bool bSupportGrip=Runner && (bMag || PryorsSupportGrip::HasHandguard(Runner->DesignIndex()));
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && bSupportGrip && SupportWeight>0.f &&
        MirrorWeight<1.f && Runner->StandingOnFoot() && !Runner->Downed() && !IsSimulatingPhysics())
    {
        // Raised weapon: the left hand closes round the handguard, as in the camera arms (PryorsSupportGrip).
        static const FName GripName(TEXT("HandGrip_R"));
        const FReferenceSkeleton& Ref=Mesh->GetRefSkeleton();
        const USkeletalMeshSocket* Socket=Mesh->FindSocket(GripName);
        const int32 Grip=Ref.FindBoneIndex(Socket ? Socket->BoneName : GripName);
        auto& Pose=GetEditableComponentSpaceTransforms();
        if (Pose.IsValidIndex(Grip))
        {
            const FTransform Weapon=HeldGrip*(Socket ? Socket->GetSocketLocalTransform() : FTransform::Identity)*Pose[Grip];
            PumpArm(Pose,Ref,Weapon,SupportWeight*(1.f-MirrorWeight),false);
            ClearCheek(Pose,Ref,Weapon.GetRotation(),1.);
        }
    }
    // On the left shoulder the right hand is the support one, and closes round the model where it was placed.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && bSupportGrip && SupportWeight*MirrorWeight>0.f &&
        Runner->StandingOnFoot() && !Runner->Downed() && !IsSimulatingPhysics())
    {
        if (const auto* Held=HeldModel.Get(); Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None)
        {
            PumpArm(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Held->GetRelativeTransform(),SupportWeight*MirrorWeight,true);
            ClearCheek(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Held->GetRelativeTransform().GetRotation(),-1.);
        }
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->StandingOnFoot() && !Runner->Downed() &&
        !Runner->HasCase() && !IsSimulatingPhysics())
        for (const bool bRight:{true,false}) EaseFist(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),bRight);
#if !UE_BUILD_SHIPPING
    if (bSampled && Runner && ShootClip.Get() && !Runner->Downed() && !Runner->HandsTaken() &&
        !Runner->HasCase() && !CarFloored(*Runner) &&
        (Runner->GetCharacterMovement()->IsMovingOnGround() || Runner->GetCharacterMovement()->IsFalling()))
    {
        // Joint limits remain active through the draw and flight. Only the ground
        // contact solver needs support beneath the feet.
        const double Weight=PryorsCarryLayers::WeightFor(Runner)*
            (1.-CrouchUpper);
        if (Weight>.001)
        {
            for (const USceneComponent* Child:GetAttachChildren())
            {
                const auto* Worn=Cast<USkeletalMeshComponent>(Child);
                if (!Worn || !Worn->ComponentHasTag(TEXT("PryorsStreet")) || !Worn->GetSkeletalMeshAsset()) continue;
                auto& Bones=GetEditableComponentSpaceTransforms();
                const auto* Movement=Runner->GetCharacterMovement();
                bool HasSupport=Movement->IsMovingOnGround();
                double Floor=HasSupport ? -FMath::Clamp(double(Movement->CurrentFloor.GetDistanceToFloor()),0.,4.) : 0.;
                // On spawn or just before landing the capsule can still be in flight
                // while the animation already puts the toes below a nearby surface.
                if (!HasSupport && Movement->Velocity.Z<=0.)
                {
                    const FVector Start=GetComponentLocation();
                    FHitResult Hit;
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(CarryFootSupport),false,Runner);
                    if (GetWorld()->LineTraceSingleByChannel(Hit,Start+FVector(0,0,10.),Start-FVector(0,0,16.),
                        ECC_WorldStatic,Query) && Movement->IsWalkable(Hit))
                    {
                        Floor=GetComponentTransform().InverseTransformPosition(Hit.ImpactPoint).Z;
                        HasSupport=true;
                    }
                }
                const bool InitialHold=HandGesture.Model==0 && !HandGesture.Moving && UpLinear<.25 && !Runner->Utility &&
                    Movement->IsFalling() && !FPryorsMotionPlayer::GroundedForPose(*Runner);
                const bool StowingRifle=HandGesture.Moving && HandGesture.Model==0 && HandGesture.Model!=Runner->DesignIndex() && !Runner->Utility;
                if (InitialHold || StowingRifle)
                {
                    const int32 ArmBone=Mesh->GetRefSkeleton().FindBoneIndex(TEXT("upperarm_r"));
                    if (ArmBone>=0 && MirrorWeight<1.f)
                    {
                        const FVector Pivot=Bones[ArmBone].GetLocation();
                        const double Out=.06*Weight*(1.-Motion.Carry())*(1.-MirrorWeight)*(InitialHold ? 1. : 1.-FMath::SmoothStep(0.,.16,HandGesture.Entry));
                        TransformBranch(Bones,Mesh->GetRefSkeleton(),ArmBone,FQuat(FVector::YAxisVector,Out),Pivot);
                    }
                }
                if (HandGesture.Moving && HandGesture.Model==4 && !Runner->Utility)
                {
                    const double Phase=HandGesture.Time/HandGesture.Gesture();
                    const double Clearance=FMath::SmoothStep(.16,.34,Phase)*(1.-FMath::SmoothStep(.54,.77,Phase))*(1.-Motion.Carry());
                    const int32 CarryUpperBone=Mesh->GetRefSkeleton().FindBoneIndex(MirrorWeight>.5f ? TEXT("upperarm_l") : TEXT("upperarm_r"));
                    if (CarryUpperBone>=0 && Clearance>0.)
                        TransformBranch(Bones,Mesh->GetRefSkeleton(),CarryUpperBone,FQuat(FVector::YAxisVector,
                            (MirrorWeight>.5f ? -.12 : .12)*Weight*Clearance),Bones[CarryUpperBone].GetLocation());
                }
                double Lean=0.;
                // Bring both palms to the exchange before interpolating sockets.
                // Keep the forearms on opposite sides and leave the gait untouched.
                if (MirrorWeight>0.f && MirrorWeight<1.f && HandGesture.Model==4 && !Runner->Utility && HeldModel.IsValid())
                {
                    const auto& Skeleton=Mesh->GetRefSkeleton();
                    const int32 Chest=Skeleton.FindBoneIndex(TEXT("spine_05"));
                    const int32 HeadBone=Skeleton.FindBoneIndex(TEXT("head"));
                    if (HeadBone>=0 && Chest>=0)
                        Lean=FMath::SmoothStep(10.,23.,Bones[HeadBone].GetLocation().Y-Bones[Chest].GetLocation().Y);
                    const double Transfer=FMath::SmoothStep(0.,.275,double(MirrorWeight))*
                        FMath::SmoothStep(0.,.275,1.-MirrorWeight)*Weight;
                    for (int32 I=0;I<2 && Chest>=0;++I)
                    {
                        const int32 Wrist=Skeleton.FindBoneIndex(Arms[I].End);
                        const int32 Finger=Skeleton.FindBoneIndex(I==0 ? TEXT("middle_01_l") : TEXT("middle_01_r"));
                        if (Wrist<0 || Finger<0) continue;
                        const double Side=I==0 ? 1. : -1.;
                        const FVector Palm=FMath::Lerp(Bones[Wrist].GetLocation(),Bones[Finger].GetLocation(),.64);
                        // Approach the barrel from outside until the stock is clear of the right palm.
                        const double Outside=I==0 ? 7.5*(1.-FMath::SmoothStep(.47,.73,double(MirrorWeight))) : 0.;
                        // Pass below the face while the landing clip folds the torso forward.
                        const double Follow=FMath::SmoothStep(.59,.72,double(MirrorWeight));
                        const FVector Goal=Bones[Chest].GetLocation()+FVector(
                            Side*(9.-2.*Lean)+Outside*(1.-.75*Lean),40.+Side*5.+4.*Follow+6.*Lean,-4.+Side*5.-6.*Lean);
                        const FQuat Orientation=Bones[Wrist].GetRotation();
                        FBendMemory Bend;
                        Reach(Bones,Skeleton,Arms[I],Bones[Wrist].GetLocation()+(Goal-Palm)*Transfer,
                            FVector(Side*1.6,-.15,-.7),float(Transfer),0.,0.,Bend,0.,true);
                        TransformBranch(Bones,Skeleton,Wrist,Orientation*Bones[Wrist].GetRotation().Inverse(),Bones[Wrist].GetLocation());
                    }
                }
                PryorsCarryLimits::Apply(Bones,Mesh->GetRefSkeleton(),Worn->GetSkeletalMeshAsset()->GetRefSkeleton(),
                    Weight,ShootWeight,MirrorWeight>.5f,Floor,HasSupport,PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex()));
                PlaceHeldModel(Bones,Mesh->GetRefSkeleton());
                break;
            }
        }
    }
#endif
    // R-880: the hand that holds it goes from the shared grip to the wrist of the stock. The model stays where it was placed.
    if (FTransform Stock; bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && !Runner->Utility &&
        WeaponDesigns::StockGrip(HandGesture.Model==INDEX_NONE ? Runner->DesignIndex() : HandGesture.Model,Stock) &&
        Runner->StandingOnFoot() && !Runner->Downed() && !Runner->HasCase() && !Runner->HandsTaken() && !IsSimulatingPhysics())
    {
        const auto* Held=HeldModel.Get();
        auto& Pose=GetEditableComponentSpaceTransforms();
        if (Held && Held->GetVisibleFlag() && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Pose.IsValidIndex(GripBone))
        {
            if (MirrorWeight<1.f)
                PryorsSupportGrip::Stock(Pose,Mesh->GetRefSkeleton(),Held->GetRelativeTransform(),Stock*GripRight*Pose[GripBone],1.-MirrorWeight,true);
            if (MirrorWeight>0.f && Pose.IsValidIndex(GripPartner))
            {
                FTransform Left(FScaleMatrix(FVector(1,-1,1))*Stock.ToMatrixWithScale()*GripLeft);
                Left.NormalizeRotation();
                PryorsSupportGrip::Stock(Pose,Mesh->GetRefSkeleton(),Held->GetRelativeTransform(),Left*Pose[GripPartner],MirrorWeight,false);
            }
        }
    }
    // After the carry layers. Release before the hands exchange roles on a shoulder switch.
    const bool bHolding=bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && ShootClip.Get() && Runner->StandingOnFoot() &&
        !Runner->Downed() && !Runner->HasCase() && !Runner->HandsTaken() && !IsSimulatingPhysics();
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread())
    {
        const auto* Held=HeldModel.Get();
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        const bool bFiring=bHolding && bPlaced && bPalmsReady && ShootWeight>0.f && !Runner->Utility && !bLoot && !HandGesture.Moving &&
            !PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex());
        FiringShare=bHolding && bPlaced ? FMath::Clamp(FiringShare+(bFiring ? 1.f : -1.f)*PoseDelta/.15f,0.f,1.f) : 0.f;
        if (FiringShare>0.f)
        {
            const double FitWeight=FMath::SmoothStep(0.,1.,double(FiringShare))*ShootWeight*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
            const int32 FiringDesign=Runner->DesignIndex();
            if (FiringDesign==PryorsPump::Design || (!bRavenHands && WeaponDesigns::IsPistol(FiringDesign)==false))
            {
                // Seat the palm before solving the trigger finger. Ease out into the
                // dedicated low-stock poses as the player crouches.
                const double Side=MirrorWeight<=.5f ? 1. : -1.;
                FVector Seat=FVector::ZeroVector;
                switch (PryorsTrialFit::HandProfile(FiringDesign))
                {
                case 0: Seat=FVector(0.,.5*Side,1.); break;
                case 2: Seat=bRavenHands ? FVector(1.,-.5*Side,.5) : FVector(1.5,.5*Side,1.); break;
                case 4: Seat=FVector(-.5,0.,-.25); break;
                case 6: Seat=FVector(-.75,.25*Side,.75); break;
                case 7: Seat=FVector(-.5,0.,-.5); break;
                }
                if (!Seat.IsNearlyZero())
                    PryorsSupportGrip::Shift(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),
                        Held->GetRelativeTransform().TransformVectorNoScale(Seat)*FitWeight*(1.-CrouchUpper),MirrorWeight<=.5f);
            }
            PryorsSupportGrip::Relax(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Held->GetRelativeTransform(),Runner->DesignIndex(),
                FitWeight,MirrorWeight<=.5f);
        }
    }
    // The elbow turns about the line from the shoulder to the wrist, so the hand stays on the stock (KeepLowTorso).
    if (bHolding && LowElbow>0. && !Runner->Utility && !bLoot)
    {
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        const bool bLeft=MirrorWeight>.5f;
        const int32 Top=Ref.FindBoneIndex(Arms[bLeft ? 0 : 1].Upper), End=Ref.FindBoneIndex(Arms[bLeft ? 0 : 1].End);
        if (Pose.IsValidIndex(Top) && Pose.IsValidIndex(End))
        {
            const FQuat Hand=Pose[End].GetRotation();
            const FVector Line=(Pose[End].GetLocation()-Pose[Top].GetLocation()).GetSafeNormal();
            TransformBranch(Pose,Ref,Top,FQuat(Line,FMath::DegreesToRadians(LowElbow*(1.-2.*MirrorWeight))),Pose[Top].GetLocation());
            TransformBranch(Pose,Ref,End,(Hand*Pose[End].GetRotation().Inverse()).GetNormalized(),Pose[End].GetLocation());
        }
    }
    if (bHolding && ShootWeight>0.f && !Runner->Utility && !bLoot && !HandGesture.Moving &&
        !PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex()))
    {
        const auto* Held=HeldModel.Get();
        const double Contact=ShootWeight*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        if (MirrorMesh.Get()!=Mesh || MirrorPartner.Num()!=Ref.GetNum()) BuildMirror(Ref);
        if (Contact>0. && Pose.IsValidIndex(GripBone))
        {
            // The default shoulder uses HandGrip_R directly, even before the first mirror.
            const FTransform Weapon=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None
                ? Held->GetRelativeTransform() : HeldGrip*GripRight*Pose[GripBone];
            const auto Fit=WeaponDesigns::IsPistol(Runner->DesignIndex()) ? PryorsSupportGrip::Pistol : PryorsSupportGrip::LongGun;
            Fit(Pose,Ref,Weapon,Runner->DesignIndex(),Contact,MirrorWeight>.5f,bRavenHands);
        }
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Runner && LoadingShells()) PlaceShell();
    // Keep the wrist in line as the free hand reaches for the next magazine.
    // Move the new magazine with the palm and leave the dropped one to physics.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && bHolding && Magazine.bOn &&
        Runner->DesignIndex()==PryorsBolt::Design && CrouchUpper>0.f && HeldModel.IsValid() &&
        Magazine.Phase>PryorsMag::Release && Magazine.Phase<PryorsMag::AtWell)
    {
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        const auto& Arm=Arms[MirrorWeight>.5f ? 1 : 0];
        const int32 Fore=Ref.FindBoneIndex(Arm.Lower), Palm=Ref.FindBoneIndex(Arm.End);
        const double Free=FMath::SmoothStep(PryorsMag::Release,.37,Magazine.Phase)*(1.-FMath::SmoothStep(.54,PryorsMag::AtWell,Magazine.Phase));
        const double Weight=Free*LowLean(Pose,Ref)*CrouchUpper*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
        const int32 Top=Ref.FindBoneIndex(Arm.Upper);
        const int32 Middle=Ref.FindBoneIndex(MirrorWeight>.5f ? TEXT("middle_01_r") : TEXT("middle_01_l"));
        const int32 Thumb=Ref.FindBoneIndex(MirrorWeight>.5f ? TEXT("thumb_01_r") : TEXT("thumb_01_l"));
        if (Weight>0. && Pose.IsValidIndex(Fore) && Pose.IsValidIndex(Palm) && Pose.IsValidIndex(Top) &&
            Pose.IsValidIndex(Middle) && Pose.IsValidIndex(Thumb))
        {
            // Keep a little reach at the pouch. Move the loose magazine with the palm,
            // never shorten the bones or pull the seated magazine out of its socket.
            const FVector Original=Pose[Palm].GetLocation();
            const FVector Shoulder=Pose[Top].GetLocation(), Elbow=Pose[Fore].GetLocation();
            const double UpperLength=(Elbow-Shoulder).Size(), LowerLength=(Original-Elbow).Size();
            const double MinReach=FMath::Sqrt(UpperLength*UpperLength+LowerLength*LowerLength+2.*UpperLength*LowerLength*FMath::Cos(FMath::DegreesToRadians(143.)));
            const double Distance=(Original-Shoulder).Size();
            const double Extend=LowLean(Pose,Ref)*CrouchUpper*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight))*
                FMath::SmoothStep(PryorsMag::Release,.29,Magazine.Phase)*(1.-FMath::SmoothStep(.56,PryorsMag::AtWell,Magazine.Phase));
            if (Distance<MinReach && Distance>.01 && Extend>0.)
            {
                const FQuat Grip=Pose[Palm].GetRotation();
                const FVector Direction=(Original-Shoulder)/Distance;
                const double ReachLength=FMath::Lerp(Distance,MinReach,Extend);
                const double Along=(UpperLength*UpperLength-LowerLength*LowerLength+ReachLength*ReachLength)/(2.*ReachLength);
                const FVector Pole=FVector::VectorPlaneProject(Elbow-Shoulder,Direction).GetSafeNormal();
                const FVector Bend=Direction*Along+Pole*FMath::Sqrt(FMath::Max(0.,UpperLength*UpperLength-Along*Along));
                TransformBranch(Pose,Ref,Top,FQuat::FindBetweenVectors(Elbow-Shoulder,Bend),Shoulder);
                TransformBranch(Pose,Ref,Fore,FQuat::FindBetweenVectors(Pose[Palm].GetLocation()-Pose[Fore].GetLocation(),
                    Direction*ReachLength-Bend),Pose[Fore].GetLocation());
                TransformBranch(Pose,Ref,Palm,(Grip*Pose[Palm].GetRotation().Inverse()).GetNormalized(),Pose[Palm].GetLocation());
            }
            const FVector Pivot=Pose[Palm].GetLocation();
            const FVector Axis=(Pivot-Pose[Fore].GetLocation()).GetSafeNormal();
            const FVector Normal=FVector::CrossProduct(Pose[Fore].GetLocation()-Pose[Top].GetLocation(),Axis).GetSafeNormal();
            const FVector Hand=Pose[Middle].GetLocation()-Pivot;
            const FQuat Current=FRotationMatrix::MakeFromXZ(Hand,FVector::CrossProduct(Hand,Pose[Thumb].GetLocation()-Pivot)).ToQuat();
            const FQuat Target=FRotationMatrix::MakeFromXZ(Axis,Normal).ToQuat();
            // Turn the long end away from the torso before taking the fresh magazine.
            const double Outward=Arm.Side*105.*Weight*FMath::SmoothStep(.33,PryorsMag::Take,Magazine.Phase);
            const FQuat Turn=(FQuat(Axis,FMath::DegreesToRadians(Outward))*
                FQuat::Slerp(FQuat::Identity,Target*Current.Inverse(),Weight)).GetNormalized();
            TransformBranch(Pose,Ref,Palm,Turn,Pivot);
            // The arm solver can roll the forearm as the elbow folds. Keep its axis and share
            // the palm's roll without changing either joint position or the finger contacts.
            const FQuat Rest=Pose[Fore].GetRotation()*Ref.GetRefBonePose()[Palm].GetRotation();
            FQuat Swing,Twist;
            (Pose[Palm].GetRotation()*Rest.Inverse()).GetNormalized().ToSwingTwist(Axis,Swing,Twist);
            Pose[Fore].SetRotation((FQuat::Slerp(FQuat::Identity,Twist,Weight)*Pose[Fore].GetRotation()).GetNormalized());
            if (Magazine.Phase>=PryorsMag::Take)
            {
                const FTransform Rifle=HeldModel->GetRelativeTransform();
                FTransform Part=Magazine.Part*Rifle;
                Part.SetLocation(Pivot+Turn.RotateVector(Part.GetLocation()-Original));
                Part.SetRotation((Turn*Part.GetRotation()).GetNormalized());
                Magazine.Part=Part.GetRelativeTransform(Rifle);
            }
        }
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Magazine.bOn && MagPiece.IsValid())
    {
        // Seated it belongs to the weapon again.
        const FTransform At=FTransform(-PryorsMag::Centre)*(Magazine.Phase<PryorsMag::Seated ? Magazine.Part : PryorsMag::Well(1.));
        MagPiece->SetRelativeTransform(At);
        if (MagStyle.IsValid()) MagStyle->SetRelativeTransform(MagBind*At);
    }
    // AWX: once the magazine is in, the right hand works the bolt while the model stays where it was held.
    // Over the left shoulder it is the free hand, and goes there from the magazine (MagArm).
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->DesignIndex()==PryorsBolt::Design &&
        Runner->ReloadUntil>Runner->Clock() && Runner->OnFootNow() && !Runner->Downed() && !Runner->HasCase() && !IsSimulatingPhysics())
    {
        const double Phase=1.-(Runner->ReloadUntil-Runner->Clock())/PryorsFps::ReloadSeconds(Runner->DesignIndex(),Runner->WeaponLevel());
        const double Weight=PryorsBolt::Hand(Phase)*(1.-MirrorWeight);
        const auto* Held=HeldModel.Get();
        auto& Pose=GetEditableComponentSpaceTransforms();
        if (Weight>0. && Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Pose.IsValidIndex(GripBone))
        {
            const FTransform Bolt=PryorsBolt::At(Phase);
            const double Lift=FMath::RadiansToDegrees(Bolt.GetRotation().GetAngle());
            PryorsSupportGrip::Bolt(Pose,Mesh->GetRefSkeleton(),Held->GetRelativeTransform(),HeldGrip*GripRight*Pose[GripBone],
                Bolt.TransformPosition(PryorsBolt::Knob),50.+.5*Lift,Weight);
        }
    }
    // AWX after a shot: the right hand takes the knob over either shoulder, after the grips are fitted.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && WorkingBolt() && Runner->DesignIndex()==PryorsBolt::Design &&
        Runner->OnFootNow() && !Runner->Downed() && !Runner->HasCase() && !IsSimulatingPhysics())
    {
        const auto Shot=BoltState();
        const auto* Held=HeldModel.Get();
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        // Out of the way while the weapon changes shoulders.
        const bool bLeft=MirrorWeight>.5f;
        const double Contact=FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)), Hand=FMath::Clamp(Shot.Hand*Contact,0.,1.);
        if (Contact>0. && Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None)
        {
            const FTransform Weapon=Held->GetRelativeTransform();
            // Crouched the hand comes back beside the face: the head goes up and away from it.
            const int32 Neck=Ref.FindBoneIndex(TEXT("neck_01")), Head=Ref.FindBoneIndex(TEXT("head")), Chest=Ref.FindBoneIndex(TEXT("spine_05"));
            if (const double Lean=Shot.Lean*Contact*CrouchUpper; Lean>0. && Pose.IsValidIndex(Neck) && Pose.IsValidIndex(Head) && Pose.IsValidIndex(Chest))
            {
                TransformBranch(Pose,Ref,Neck,FQuat(Weapon.GetUnitAxis(EAxis::Z),FMath::DegreesToRadians((bLeft ? -8. : -6.)*Lean))*
                    FQuat(Weapon.GetUnitAxis(EAxis::Y),FMath::DegreesToRadians((bLeft ? -10. : -6.)*Lean)),Pose[Neck].GetLocation());
                const FQuat Now=Pose[Head].GetRotation(), Look=NeckRange(Ref,Chest,Head,Pose[Chest].GetRotation(),Now);
                TransformBranch(Pose,Ref,Head,(Look*Now.Inverse()).GetNormalized(),Pose[Head].GetLocation());
            }
            // The fingers come off the grip before the hand moves.
            if (const double Open=Shot.Open*Contact; Open>0.)
                for (const TCHAR* Finger:{TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky"),TEXT("thumb")})
                    for (int32 Joint=1;Joint<4;++Joint)
                    {
                        const int32 Bone=Ref.FindBoneIndex(*FString::Printf(TEXT("%s_0%d_r"),Finger,Joint));
                        if (!Pose.IsValidIndex(Bone)) continue;
                        const FQuat Parent=Pose[Ref.GetParentIndex(Bone)].GetRotation(), Now=Pose[Bone].GetRotation();
                        const FQuat Wanted=Parent*FQuat::Slerp(Parent.Inverse()*Now,Ref.GetRefBonePose()[Bone].GetRotation(),Open);
                        TransformBranch(Pose,Ref,Bone,(Wanted*Now.Inverse()).GetNormalized(),Pose[Bone].GetLocation());
                    }
            if (Hand>0.)
            {
                // The knob is a ball: the hand hardly follows the lever's 50 degrees.
                const FTransform Part=FTransform(FQuat(FVector::ForwardVector,FMath::DegreesToRadians(bLeft ? 4.*Shot.Lift : 0.))*PryorsBolt::Stem,
                    Shot.Lever().TransformPosition(PryorsBolt::Knob))*Weapon;
                const double Right[6]={0.,0.,0., 1.34,-.57,-1.14}, Left[6]={0.,0.,0., -.37,.16,-.74};
                const double RightCurl[3]={60.,80.,45.}, LeftCurl[3]={70.,90.,50.};
                CarryPart(Pose,Ref,Part,bLeft ? PryorsSupportGrip::KnobLeft : PryorsSupportGrip::KnobRight,FVector(-6.174,-7.403,.279),
                    bLeft ? Left : Right,0.,Hand,true,[](TArray<FQuat>&){},bLeft ? LeftCurl : RightCurl);
                // On the way it bows out of the stock and the fore-end. Nothing at either end.
                PryorsSupportGrip::Shift(Pose,Ref,Weapon.TransformVectorNoScale(bLeft ? FVector(5.,6.,-3.) : FVector(-3.,5.,2.))*(4.*Hand*(1.-Hand)),true);
            }
        }
    }
    // The crouched stride tips the shoulder over the AWX. Keep the model on its
    // authored path and solve the firing hand around the grip in model space.
    if (bHolding && Runner->DesignIndex()==PryorsBolt::Design && !Runner->Utility && !bLoot &&
        !HandGesture.Moving && CrouchUpper>0.f && HeldModel.IsValid())
    {
        const auto* Rifle=HeldModel.Get();
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        const bool bRight=MirrorWeight<.5f;
        const double Lean=LowLean(Pose,Ref)*CrouchUpper*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
        if (Lean>0. && Rifle->GetAttachParent()==this && Rifle->GetAttachSocketName()==NAME_None)
        {
            const FTransform Weapon=Rifle->GetRelativeTransform();
            const double After=Runner->Clock()-Magazine.Until;
            const bool Returning=!Magazine.bOn && Magazine.Phase>.95 && Magazine.Until>0. && After>=0. && After<.27;
            if (Magazine.bOn || Returning || ShootWeight>0.f)
                PryorsSupportGrip::LowAWX(Pose,Ref,Weapon,bRight,bRavenHands,Lean,ShootWeight,
                    Magazine.bOn ? Magazine.Phase : 1.,Returning ? After : -1.,
                    WorkingBolt() && !bRight ? BoltState().Hand : 0.);
        }
    }
    if (Mesh && Runner && !Runner->Dumpster && Runner->LockerAction==4 && bNeedToFlipSpaceBaseBuffers && IsInGameThread())
    {
        const double T=Runner->Clock()-Runner->LockerStart;
        const double Weight=FMath::Min((T-.05)/.065,(.28-T)/.055);
        if (Weight>0.)
        {
            const double Angle=APryorsHideLocker::Angle(T-APryorsHideLocker::Approach,true);
            const FVector Pivot=APryorsHideLocker::Place()+FVector(-42.1,46.7,111.);
            const FVector Bar=Pivot+FRotator(0,Angle,0).RotateVector(FVector(-2.35,-89.2,0));
            const FQuat Frame=FRotationMatrix::MakeFromXY(FVector::UpVector,FRotator(0,15.-Angle*.65,0).RotateVector(FVector::RightVector)).ToQuat();
            const FTransform Grip=FTransform(Frame,Bar).GetRelativeTransform(GetComponentTransform());
            double Miss=0.;
            PryorsSupportGrip::Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Grip,
                PryorsSupportGrip::LockerBar,FMath::Min(1.,Weight),true,0.,0.,0.,&Miss);
#if !UE_BUILD_SHIPPING
            if (Weight>=1. && FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
                UE_LOG(LogTemp,Display,TEXT("LOCKER_GRIP enter=%d local=%d phase=%.3f"),int32(Runner->LockerAction==4),int32(Runner->IsLocallyControlled()),T);
#endif
        }
    }
    if (Mesh && Runner && Runner->Dumpster && Runner->LockerMoving() && bNeedToFlipSpaceBaseBuffers && IsInGameThread())
    {
        #include "PryorsDumpsterPose.inl"
    }
    if (bHolding && bPalmsReady && !Runner->Utility && !bLoot && !HandGesture.Moving &&
        !WorkingBolt() && !HandlingShells() && !Runner->LockerMoving() && !PryorsDrink::Active(*Runner) &&
        !PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex()))
    {
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto* Held=HeldModel.Get();
        // The socket is needed on the default shoulder before the first aim or mirror.
        if (MirrorMesh.Get()!=Mesh || MirrorPartner.Num()!=Mesh->GetRefSkeleton().GetNum())
            BuildMirror(Mesh->GetRefSkeleton());
        const double Share=FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight))*
            FMath::SmoothStep(0.,1.,double(CarryWeight));
        if (Share>0. && Pose.IsValidIndex(GripBone))
        {
            const FTransform Weapon=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None
                ? Held->GetRelativeTransform() : HeldGrip*GripRight*Pose[GripBone];
            const double Raised=FMath::SmoothStep(0.,1.,double(ShootWeight));
            const int32 ModelIndex=Runner->DesignIndex();
            if (Raised>0. && (ModelIndex==3 || ModelIndex==4))
            {
                const double Side=MirrorWeight<=.5f ? 1. : -1.;
                const FVector Seat=ModelIndex==3
                    ? (bRavenHands ? FVector(0.,-.25*Side,-.75) : FVector(.25,0.,-1.))
                    : (bRavenHands ? FVector(-.25,-.5*Side,-.75) : FVector(0.,-Side,-.5));
                PryorsSupportGrip::Shift(Pose,Mesh->GetRefSkeleton(),
                    Weapon.TransformVectorNoScale(Seat)*Share*Raised*(1.-CrouchUpper),MirrorWeight>.5f);
            }
            PryorsSupportGrip::Contacts(Pose,Mesh->GetRefSkeleton(),Weapon,ModelIndex,Raised,MirrorWeight<=.5f,bRavenHands,Share,StrideSupport);
        }
    }
    // The K trials close their own hands on their own meshes, over everything borrowed above. Eased in and out, so a
    // draw or a reload takes the hands from here without a jump.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread())
    {
        const auto* Held=HeldModel.Get();
        const bool bTrial=bHolding && WeaponDesigns::IsTrial(Runner->DesignIndex()) && !Runner->Utility && !bLoot && Held &&
            Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        const bool bOwn=bTrial && bPalmsReady && !HandGesture.Moving && !Runner->LockerMoving() && !PryorsDrink::Active(*Runner) &&
            !PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex());
        TrialShare=bTrial ? FMath::Clamp(TrialShare+(bOwn ? 1.f : -1.f)*PoseDelta/.15f,0.f,1.f) : 0.f;
        TrialReload=bTrial ? FMath::Clamp(TrialReload+(!HandGesture.Moving && PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),
            Runner->DesignIndex()) ? .4f : -1.f)*PoseDelta/.15f,0.f,1.f) : 0.f;
        if (!bTrial) TrialNear=0.f;
        TrialHeld=0.f;
        if (TrialShare>0.f || TrialReload>0.f || TrialNear>0.f)
        {
            PryorsSupportGrip::Own(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Held->GetRelativeTransform(),
                Runner->DesignIndex(),FMath::SmoothStep(0.,1.,double(ShootWeight)),double(CrouchUpper),MirrorWeight>.5f,bRavenHands,
                FMath::SmoothStep(0.,1.,double(TrialShare))*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)),
                FMath::SmoothStep(.6,1.,double(TrialReload))*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)),TrialNear,PoseDelta,TrialHeld,TrialLow);
            CarryFirm=FMath::SmoothStep(0.,1.,double(TrialShare))*(1.-FMath::SmoothStep(0.,1.,double(ShootWeight)))*Motion.Carry();
            const auto& Placed=GetEditableComponentSpaceTransforms();
            const int32 Other=Mesh->GetRefSkeleton().FindBoneIndex(MirrorWeight>.5f ? TEXT("hand_r") : TEXT("hand_l"));
            if (Placed.IsValidIndex(Other)) TrialSupport=Placed[Other].GetRelativeTransform(Held->GetRelativeTransform());
        }
        // The standard weapons have their own hands over the strides, the stand and the crouch. Aiming keeps its own.
        // Taking loot does not change them: its gesture comes later and moves the free arm alone.
        const int32 CarryDesign=Runner ? int32(Runner->DesignIndex()) : INDEX_NONE;
        const bool bStandard=bHolding && !Runner->Utility && CarryDesign>=0 && CarryDesign<WeaponDesigns::StandardCount;
        const bool bWanted=bStandard && Motion.Carry()>0. && bPalmsReady && !HandGesture.Moving && !WorkingBolt() && !HandlingShells() &&
            !Runner->LockerMoving() && !PryorsDrink::Active(*Runner) &&
            !PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),CarryDesign);
        const bool bAtRoot=bStandard && Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        CarryHands=bAtRoot ? FMath::Clamp(CarryHands+(bWanted ? 1.f : -1.f)*PoseDelta/.15f,0.f,1.f) : 0.f;
        // On the way out they stay the hands of the weapon they were on.
        if (bWanted) CarryModel=CarryDesign;
        bCarryHands=bWanted || CarryHands>0.f;
        if (bAtRoot && bCarryPlaced && GetEditableComponentSpaceTransforms().IsValidIndex(GripBone))
        {
            // Where the socket would have it after every layer above, so leaving it and coming back never shows.
            const FTransform Socket=HeldGrip*GripRight*GetEditableComponentSpaceTransforms()[GripBone];
            HeldModel->SetRelativeLocationAndRotation(Socket.GetLocation(),Socket.GetRotation());
        }
        if (CarryHands>0.f)
        {
            const double Share=FMath::SmoothStep(0.,1.,double(CarryHands))*(1.-FMath::SmoothStep(0.,1.,double(ShootWeight)))*
                FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
            const FTransform Weapon=Held->GetRelativeTransform();
            CarryFirm=Share*Motion.Carry();
            PryorsSupportGrip::Carry(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Weapon,CarryModel,
                Share*Motion.Carry(),Share*StrideSupport,PumpBack(),MirrorWeight>.5f,bRavenHands);
            const auto& Closed=GetEditableComponentSpaceTransforms();
            const int32 Other=Mesh->GetRefSkeleton().FindBoneIndex(MirrorWeight>.5f ? TEXT("hand_r") : TEXT("hand_l"));
            if (!WeaponDesigns::IsPistol(CarryModel) && Closed.IsValidIndex(Other))
            {
                TrialSupport=Closed[Other].GetRelativeTransform(Weapon);
                TrialHeld=float(Share*StrideSupport);
            }
        }
    }
    // Every layer above may turn a hand. Share that turn with the forearm once, on the finished arms: shared any earlier it
    // goes stale, and twist bones turned against the hand pinch the skin of the wrist.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread())
    {
        const bool Seating=bHolding && !Runner->Utility && !bLoot && (HandGesture.Moving ||
            PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex()) ||
            Magazine.bOn || HandlingShells());
        const bool Handling=Seating || (bHolding && !Runner->Utility && !bLoot && WorkingBolt());
        ForearmShare=FMath::Clamp(ForearmShare+(bHolding && (bPalmsReady || Handling) ? 1.f : -1.f)*PoseDelta/.15f,0.f,1.f);
        if (ForearmShare>0.f && bHolding && !(Runner->Dumpster && Runner->LockerMoving()))
        {
            auto& Finished=GetEditableComponentSpaceTransforms();
            const auto& Skeleton=Mesh->GetRefSkeleton();
            const int32 Equipped=HandGesture.Moving && HandGesture.Model!=INDEX_NONE ? HandGesture.Model : int32(Runner->DesignIndex());
            const bool Firearm=Equipped>=0 && Equipped<WeaponDesigns::Count && !Runner->Utility && !bLoot &&
                !Runner->LockerMoving() && !PryorsDrink::Active(*Runner) &&
                (Handling || CarryWeight>0.f || ShootWeight>0.f);
            const bool Continuous=LastGripFrame+1==GFrameCounter && LastGripDesign==Equipped && PoseDelta>0.f && PoseDelta<.1f;
            if (Firearm) LastGripFrame=GFrameCounter;
            LastGripDesign=Firearm ? Equipped : INDEX_NONE;
            auto* Gun=HeldModel.Get();
            if (Firearm && !WeaponDesigns::IsPistol(Equipped) && Finished.IsValidIndex(GripBone))
            {
                const bool RootPlaced=Gun && Gun->GetAttachParent()==this && Gun->GetAttachSocketName()==NAME_None;
                FTransform Relative=RootPlaced
                    ? Gun->GetRelativeTransform() : HeldGrip*GripRight*Finished[GripBone];
                // Keep elbow room through the passage between the drawn,
                // raised and reloading poses. Release it at either endpoint.
                const double Lift=HandGesture.Moving && HandGesture.Model!=INDEX_NONE ?
                    FMath::SmoothStep(.62,1.,HandGesture.Time/HandGesture.Gesture()) : 1.;
                const double High=FMath::Lerp(FMath::SmoothStep(0.,1.,double(UpLinear))*Lift,
                    FMath::SmoothStep(0.,1.,double(StrideUp))*HandGesture.Raised(),Motion.Carry()*(1.-FMath::SmoothStep(0.,1.,double(CarrySprint))));
                const double Aim=FMath::SmoothStep(0.,1.,double(ShootWeight));
                const double Remaining=Runner->ReloadUntil-Runner->Clock();
                const double ReloadSpan=Remaining>0. ? PryorsFps::ReloadSeconds(Equipped,Runner->WeaponLevel()) : 0.;
                const double ReloadArc=ReloadSpan>0. ? FMath::SmoothStep(0.,.24,Remaining)*
                    FMath::SmoothStep(0.,.24,ReloadSpan-Remaining) : 0.;
                const double Moving=Motion.Carry();
                const double Passage=FMath::Max(FMath::Max3(4.*High*(1.-High),4.*Aim*(1.-Aim),ReloadArc),4.*Moving*(1.-Moving)*High*(1.-Aim));
                // Sweep the butt inboard while crossing the arm. Release before
                // the sight pose and avoid the magazine transfer itself.
                const bool RightSide=MirrorWeight<=.5f;
                const int32 ShoulderIndex=Skeleton.FindBoneIndex(RightSide ? TEXT("upperarm_r") : TEXT("upperarm_l"));
                if (Finished.IsValidIndex(ShoulderIndex) && (HandGesture.Moving || ReloadArc>0.))
                {
                    const FVector RootAt=Relative.InverseTransformPositionNoScale(Finished[ShoulderIndex].GetLocation());
                    const double Across=FMath::SmoothStep(-2.,12.,RootAt.Z)*(1.-FMath::SmoothStep(23.,39.,-RootAt.X));
                    const double DrawArc=HandGesture.Moving ? FMath::SmoothStep(.08,.29,HandGesture.Time/HandGesture.Gesture())*
                        (1.-FMath::SmoothStep(.60,1.,Lift))*(1.-Motion.Carry()) : 0.;
                    const double ReturnArc=ReloadArc*(1.-FMath::SmoothStep(.46,.93,Remaining));
                    const double Sweep=Across*FMath::Max(DrawArc,ReturnArc)*(1.-Aim)*
                        FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
                    // The pump stock passes the elbow earlier, while the
                    // shoulder is still aft of the receiver. Yaw the grip
                    // first and hand over to the bank as the stock lowers.
                    const double PumpYaw=Equipped==2 && HandGesture.Moving ?
                        FMath::SmoothStep(26.,41.,-RootAt.X)*FMath::SmoothStep(5.,15.,RootAt.Z)*
                        FMath::SmoothStep(.04,.18,1.-HandGesture.Time/HandGesture.Gesture())*
                        (1.-Aim)*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)) : 0.;
                    if (Sweep>.001 || PumpYaw>.001)
                    {
                        const double SideSign=RightSide ? 1. : -1.;
                        const double Degrees=Equipped==3 ? 34. : Equipped==4 ? 29. : Equipped==6 || PryorsTrialFit::LongStock(Equipped) ? 22. : 12.;
                        // Cant about the gripping wrist, away from the rising
                        // forearm, so the butt can pass without extending the arm.
                        const int32 WristBone=Skeleton.FindBoneIndex(RightSide ? TEXT("hand_r") : TEXT("hand_l"));
                        // The GR-12's high stock clears better on the grip pivot without a bank.
                        const double Cant=Equipped==3 ? 46. : Equipped==4 || Equipped==5 ? 36. :
                            Equipped==2 ? 42. : Equipped==0 ? 20. : 0.;
                        const FVector Pivot=Cant>0. && Finished.IsValidIndex(WristBone) ? Finished[WristBone].GetLocation() :
                            Relative.TransformPositionNoScale(FVector(-3.,0.,-4.));
                        const FVector SweepAxis=Relative.TransformVectorNoScale(FVector(0.,-.8,.6*SideSign));
                        const FQuat Bank(Relative.GetUnitAxis(EAxis::X),FMath::DegreesToRadians(SideSign*Cant*Sweep));
                        const FQuat Lead(Relative.GetUnitAxis(EAxis::Z),FMath::DegreesToRadians(21.*SideSign*PumpYaw));
                        const FQuat Turn=Lead*FQuat(SweepAxis,FMath::DegreesToRadians(Degrees*Sweep))*Bank;
                        PryorsSupportGrip::SweepHands(Finished,Skeleton,Relative,Pivot,Turn,RightSide);
                        Relative.SetLocation(Pivot+Turn.RotateVector(Relative.GetLocation()-Pivot));
                        Relative.SetRotation((Turn*Relative.GetRotation()).GetNormalized());
                        if (RootPlaced) Gun->SetRelativeLocationAndRotation(Relative.GetLocation(),Relative.GetRotation());
                    }
                }
                // The upright elbow clearance here would force the wrist out of its grip twice a second as the shoulder rolls.
                StrideRelief=Moving*(1.-Aim)*(1.-ReloadArc);
                PryorsSupportGrip::ClearStock(Finished,Skeleton,Relative,Equipped,MirrorWeight<=.5f,bRavenHands,
                    FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight))*(1.-StrideRelief),Passage);
            }
            const FReferenceSkeleton* Anatomy=&Skeleton;
            if (Firearm)
            {
                for (const USceneComponent* Child:GetAttachChildren())
                {
                    const auto* Worn=Cast<USkeletalMeshComponent>(Child);
                    if (Worn && Worn->ComponentHasTag(TEXT("PryorsStreet")) && Worn->GetSkeletalMeshAsset())
                        Anatomy=&Worn->GetSkeletalMeshAsset()->GetRefSkeleton();
                }
            }
            // Solve the gripping arm first. Any correction moves the prop
            // and its fingers together, before fitting the other arm.
            const bool GripOnRight=MirrorWeight<=.5f;
            const bool LongStock=Firearm && (Equipped==0 || Equipped==3 || Equipped==4 || Equipped==6);
            const bool Passing=(ShootWeight>0.f && ShootWeight<1.f) || (UpLinear>0.f && UpLinear<1.f) ||
                (Motion.Carry()>0. && Motion.Carry()<1.);
            // A magazine can be seated while the gun is still returning.
            // Do not continue to steer a settled pose or a different gun.
            StockPassage=LongStock && Seating ? .2f :
                (LongStock && Continuous && Passing ? FMath::Max(0.f,StockPassage-float(PoseDelta)) : 0.f);
            const bool FitStock=LongStock && (Seating || Passing);
            // StockTurn searches a new angle every frame, which only the draw and the stow need. With a hand on the bolt or
            // on the magazine, or the weapon on its way to or from the sights, it shook the weapon. It stands down there
            // until the weapon has settled again.
            StockRest=!HandGesture.Moving && (Handling || ShootWeight>0.f || (StockRest && Continuous && Passing));
            StockShare=!StockRest ? (FitStock ? 1.f : 0.f) : Continuous ? FMath::Max(0.f,StockShare-float(PoseDelta)/.12f) : 0.f;
            const bool Planted=StockPassage<=0.f && Equipped!=6;
            // Stay active through the last return to idle. The input goal releases
            // this constraint immediately when the player aims or shoots.
            const bool Handoff=Firearm && Continuous && !Handling && !Runner->HandsTaken() &&
                ShootTarget<=0.f && CrouchUpper<=0.f && (MirrorWeight==0.f || MirrorWeight==1.f) &&
                Runner->GetCharacterMovement()->IsMovingOnGround();
            // The weapon called up by a shot is there in 50 ms. At the pace of the sights the arms came 100 ms after it.
            const float ArmTime=PoseDelta*(CallLeft>0.f ? 4.3f : 1.f);
            for (const bool bRight:{GripOnRight,!GripOnRight})
            {
                // Socket weapons already follow the settled wrist. Keep the same
                // wrist-relative fit on the mirrored side and on placed models.
                const bool Trial=WeaponDesigns::IsTrial(Equipped) && TrialShare>0.f;
                const bool Follows=Firearm && bRight==GripOnRight && (Trial || bCarryPlaced || (Handoff && ShootWeight<=0.f)) && Gun &&
                    Gun->GetAttachParent()==this && Gun->GetAttachSocketName()==NAME_None;
                const int32 GripWrist=Skeleton.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
                const FTransform InHand=Follows ? Gun->GetRelativeTransform().GetRelativeTransform(Finished[GripWrist]) : FTransform::Identity;
                const double JumpSupport=bRight!=GripOnRight && !WeaponDesigns::IsPistol(Equipped)
                    ? Motion.LeapShare()*StrideSupport*(1.-FMath::SmoothStep(0.,1.,double(ShootWeight))) : 0.;
                if (Firearm) PryorsSupportGrip::SettleArm(Finished,Skeleton,*Anatomy,bRight,
                    PreviousForearm[bRight ? 1 : 0],Continuous ? ArmTime : 0.,
                    !WeaponDesigns::IsPistol(Equipped) && bRight==GripOnRight,
                    ((FitStock && !Planted) || JumpSupport>.01) && bRight!=GripOnRight,
                    CastChecked<APryorsCharacter>(GetOwner())->WorldReload.Cylinder().Under(ShownArms),ArmTime,
                    !WeaponDesigns::IsPistol(Equipped) && bRight==GripOnRight ? CarryFirm : 0.,
                    FMath::SmoothStep(0.,.08,JumpSupport));
                if (Follows)
                {
                    const FTransform Kept=InHand*Finished[GripWrist];
                    Gun->SetRelativeLocationAndRotation(Kept.GetLocation(),Kept.GetRotation());
                    // Everything since Own that moved the weapon left the support hand behind.
                    if (Trial || TrialHeld>0.f) PryorsSupportGrip::Rejoin(Finished,Skeleton,TrialSupport,Gun->GetRelativeTransform(),!bRight,TrialHeld);
                }
                // Keep the entire grip together when a short input reverses the
                // raised/stride handoff. Resolve the stock first, then bound
                // the combined turn about the wrist in body space.
                if ((FitStock || Handoff) && bRight==GripOnRight && Finished.IsValidIndex(GripBone))
                {
                    const bool Placed=Gun && Gun->GetAttachParent()==this && Gun->GetAttachSocketName()==NAME_None;
                    const FTransform AtGrip=Placed ? Gun->GetRelativeTransform() : HeldGrip*GripRight*Finished[GripBone];
                    const double StockWeight=(1.-StrideRelief)*StockShare;
                    FQuat Correction=FitStock && StockWeight>0. ? PryorsSupportGrip::StockTurn(Finished,Skeleton,*Anatomy,AtGrip,
                        Equipped,bRight,Planted,ShownArms,PoseDelta) : FQuat::Identity;
                    // Searched again every frame, it shook the weapon through the whole draw and let go of it at the end.
                    if (StockWeight<1.) Correction=FQuat::Slerp(FQuat::Identity,Correction,StockWeight).GetNormalized();
                    if (Handoff && Placed==WasPlaced && ShownArms.IsValidIndex(GripBone))
                    {
                        FQuat From=Placed && !LeftSocket ? (Under.Num() ? UnderWeapon : PreviousWeapon) : (HeldGrip*GripRight*ShownArms[GripBone]).GetRotation();
                        // The cylinder gesture of the R-38 is another layer: start from the weapon in the hand under it.
                        if (const auto Rested=CastChecked<APryorsCharacter>(GetOwner())->WorldReload.Cylinder().Under(ShownArms); Rested.GetData()!=ShownArms.GetData())
                            From=(Rested[GripWrist].GetRotation()*ShownArms[GripWrist].GetRotation().Inverse()*From).GetNormalized();
                        const FQuat To=(Correction*AtGrip.GetRotation()).GetNormalized();
                        const double Arc=From.AngularDistance(To);
                        const double Limit=FMath::DegreesToRadians(720.*PoseDelta);
                        if (Arc>Limit)
                            Correction=(FQuat::Slerp(From,To,Limit/Arc)*AtGrip.GetRotation().Inverse()).GetNormalized();
                    }
                    if (!Correction.IsIdentity(1.e-6))
                    {
                        const int32 Joint=Skeleton.FindBoneIndex(bRight ? TEXT("hand_r") : TEXT("hand_l"));
                        const FVector Centre=Finished[Joint].GetLocation();
                        PryorsSupportGrip::SweepHands(Finished,Skeleton,AtGrip,Centre,Correction,bRight);
                        if (Placed) Gun->SetRelativeLocationAndRotation(Centre+Correction.RotateVector(AtGrip.GetLocation()-Centre),
                            (Correction*AtGrip.GetRotation()).GetNormalized());
                    }
                }
                if (SurrenderLift<=0.f) PryorsSupportGrip::Forearm(Finished,Skeleton,ForearmShare,bRight);
            }
        }
        // The left shoulder returns to the unarmed stance just after the
        // firearm disappears. The weapon IK no longer runs on that frame.
        if (Mesh && Runner && SurrenderLift<=0.f && Runner->bHolstered && !Runner->Utility && !bLoot &&
            !Runner->HandsTaken() && Runner->StandingOnFoot() && !Runner->Downed() && !Runner->HasCase() &&
            !IsSimulatingPhysics() && LastGripFrame && GFrameCounter>LastGripFrame &&
            GFrameCounter-LastGripFrame<=20 && PoseDelta>0.f && PoseDelta<.1f)
        {
            PryorsSupportGrip::ReleaseArms(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),
                ShownArms,PoseDelta);
        }
    }
    // The R-38 opens its cylinder over the finished arms, and gives them back where they were.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner)
    {
        auto* Held=HeldModel.Get();
        auto& Reloader=*CastChecked<APryorsCharacter>(GetOwner());
        Reloader.WorldReload.Cylinder().Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),Reloader,
            {Cast<UStaticMeshComponent>(Held),bHolding && !bLoot && !Runner->Utility && !HandGesture.Moving && !Runner->LockerMoving() &&
                !PryorsDrink::Active(*Runner),bRavenHands,MirrorWeight,FMath::SmoothStep(0.,1.,double(ShootWeight)),CrouchUpper,LastTurned,PoseDelta});
        if (PryorsUnlock::Active(*Runner) || PryorsHackGesture::Active(*Runner) || PryorsSmash::Active(*Runner))
        {
            UnderGesture=GetEditableComponentSpaceTransforms();
            UnderWeapon=Held ? Held->GetRelativeTransform().GetRotation() : FQuat::Identity;
        }
        #include "PryorsWeaponRoomPose.inl"
        const bool bInHand=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        const bool bPlacedInHand=bInHand || GetEditableComponentSpaceTransforms().IsValidIndex(GripBone);
        const bool bFreeHand=bHolding && !bLoot && !Runner->Utility && !HandGesture.Moving && !Runner->HandsTaken() && !Runner->HasCase() &&
            !Runner->LockerMoving() && !PryorsDrink::Active(*Runner);
        const bool bWholeArms=bPlacedInHand && Runner->OnFootNow() && !Runner->Downed() && !IsSimulatingPhysics();
        PryorsPull::Update(Pull,Runner->DesignIndex(),Runner->ReloadUntil,Runner->Clock(),
            PryorsFps::ReloadSeconds(Runner->DesignIndex(),Runner->WeaponLevel()),MirrorWeight>.5f,bFreeHand,bWholeArms,PoseDelta);
        if (Pull.Gesture && Pull.Share>0.)
        {
            auto& Settled=GetEditableComponentSpaceTransforms();
            const FTransform Weapon=bInHand ? Held->GetRelativeTransform() : HeldGrip*GripRight*Settled[GripBone];
            // The limits of the next frame start from the arms underneath.
            if (UnderGesture.Num()!=Settled.Num())
            {
                UnderGesture=Settled;
                UnderWeapon=Held ? Held->GetRelativeTransform().GetRotation() : FQuat::Identity;
            }
            PryorsPull::Apply(Pull,Settled,Mesh->GetRefSkeleton(),Weapon,bRavenHands);
        }
        if (Pull.bCarries && MagPiece.IsValid())
        {
            MagPiece->SetRelativeTransform(Pull.Magazine);
            if (MagStyle.IsValid()) MagStyle->SetRelativeTransform(MagBind*Pull.Magazine);
        }
        // The exchange itself covers the pull until the magazine is in, and leaves the hand to it.
        ShowExchange(bFreeHand,bWholeArms,bInHand);
    }
    if (bLoot)
    {
        auto& Animated=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        const int32 Holding=Ref.FindBoneIndex(Arms[Runner->Loot.bMirror ? 0 : 1].End);
        auto* Held=HeldModel.Get();
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Animated.IsValidIndex(Holding);
        const FTransform Model=bPlaced ? Held->GetRelativeTransform().GetRelativeTransform(Animated[Holding]) : FTransform::Identity;
        PryorsLootGesture::Apply(Animated,Ref,*Runner);
        // Already placed by the layers above: it goes with the hand that holds it.
        if (bPlaced)
        {
            const FTransform Moved=Model*Animated[Holding];
            Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
        }
    }
    // The elbows of a raised pistol open. Beside an obstacle the support hand lets go before its arm twists, and comes back for its work.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner)
    {
        const bool bPistol=WeaponDesigns::IsPistol(Runner->DesignIndex());
        const bool bMay=bHolding && (bPistol || PryorsSupportGrip::HasHandguard(Runner->DesignIndex())) && !Runner->Utility && !bLoot &&
            !HandGesture.Moving && !WorkingBolt() && !HandlingShells() && !ClosingPump() && !Runner->LockerMoving() &&
            !PryorsDrink::Active(*Runner) && !PryorsUnlock::Active(*Runner) && !PryorsHackGesture::Active(*Runner) &&
            !PryorsSmash::Active(*Runner) && !PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),Runner->DesignIndex());
        const double Settling=FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
        const double Loose=WallLoose(Runner->DesignIndex(),bMay)*Settling;
        // Work for the hands, a reload for one, closes them over a moment and not in one frame.
        PistolFree=FMath::FInterpConstantTo(PistolFree,bPistol && bMay && Runner->OnFootNow() && !Runner->HandsTaken() && !Runner->HasCase() ? 1.f : 0.f,PoseDelta,6.f);
        const double Open=bPistol && bHolding ? FMath::SmoothStep(0.,1.,double(PistolFree))*FMath::SmoothStep(.5,1.,double(ShootWeight))*
            AimWeight*Settling*(1.-FMath::SmoothStep(0.,.5,DrawRise)) : 0.;
        if (Loose>0. || Open>0.)
        {
            auto& Settled=GetEditableComponentSpaceTransforms();
            // The limits of the next frame start from the arms underneath.
            if (UnderGesture.Num()!=Settled.Num())
            {
                UnderGesture=Settled;
                UnderWeapon=HeldModel.IsValid() ? HeldModel->GetRelativeTransform().GetRotation() : FQuat::Identity;
            }
            const auto& Ref=Mesh->GetRefSkeleton();
            const int32 Fist=Ref.FindBoneIndex(Arms[MirrorWeight<=.5f ? 1 : 0].End);
            if (USceneComponent* Held=HeldModel.Get(); Open>0. && Held && Settled.IsValidIndex(Fist))
            {
                // The held model hangs from the hand, or was placed over the pose. Then it goes with the hand.
                const bool bPlaced=Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
                const FTransform Before=Settled[Fist], Weapon=bPlaced ? Held->GetRelativeTransform() : Held->GetRelativeTransform()*Before;
                PryorsPistolHold::Open(Settled,Ref,Weapon.GetRotation().RotateVector(FVector::ForwardVector).GetSafeNormal(),MirrorWeight<=.5f,Open);
                if (bPlaced)
                {
                    const FTransform Moved=Weapon.GetRelativeTransform(Before)*Settled[Fist];
                    Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
                }
            }
            HangArm(Settled,Ref,MirrorWeight>.5f,Loose,LastTurned);
        }
    }
    // Whatever the layers above did with the weapon, an elbow only bends.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner)
    {
        const bool bArmed=bHolding && !bLoot && !Runner->Utility && !Runner->HasCase() && !Runner->HandsTaken() && Runner->OnFootNow() &&
            !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics() && SurrenderLift<=0.f;
        auto& Settled=GetEditableComponentSpaceTransforms();
        TArray<FTransform> Before;
        // From the moment the aim is let go until the weapon is down the support arm is pulled almost straight.
        const bool bBolt=BoltShot.At>=0., bLowers=bArmed && ShootTarget<=0.f && ShootWeight>0.f && !bBolt;
        LetGo=FMath::FInterpConstantTo(LetGo,bLowers ? 1.f : 0.f,PoseDelta,bLowers ? 10.f : 7.f);
        if (bArmed || Relief.Share[0]>0. || Relief.Share[1]>0. || Steady.Busy() || Calm.Busy()) Before=Settled;
        // The R-38 is worked crouched with the elbow down: turned up to the ear it was no relief.
        // Crouched with the R-880, the support elbow also stays under the shoulder-hand line instead of flipping up.
        const double Low=Before.Num() && bArmed && FPryorsCylinder::Loads(int32(Runner->DesignIndex())) ? 12.*FMath::Clamp(double(CrouchUpper),0.,1.) : 0.;
        const double PumpLow=Before.Num() && bArmed && Runner->DesignIndex()==PryorsPump::Design ? 20.*FMath::Clamp(double(CrouchUpper),0.,1.) : 0.;
        bool bEased=Before.Num() && PryorsReloadClip::Relieve(Relief,Settled,Mesh->GetRefSkeleton(),bRavenHands,bArmed,PoseDelta,
            MirrorWeight<=.5f ? FVector2D(PumpLow,Low) : FVector2D(Low,PumpLow));
        // The arms still go back to the aim after it, also when the reload was cut short.
        LoadedAgo=Runner->Clock()<Runner->ReloadUntil ? 0.f : LoadedAgo+PoseDelta;
        const bool bLoads=bArmed && LoadedAgo<.9f;
        if (Before.Num() && PryorsReloadClip::Steady(Steady,Settled,Mesh->GetRefSkeleton(),bRavenHands,bLoads,PoseDelta)) bEased=true;
        // A body that fell or was not posed for a while starts again. A reload has its own limit: here the rest only runs out.
        if (GFrameCounter>CalmFrame+8 || Runner->Downed() || IsSimulatingPhysics()) Calm={};
        CalmFrame=GFrameCounter;
        if (Before.Num() && PryorsReloadClip::Calm(Calm,Settled,Mesh->GetRefSkeleton(),bRavenHands,
            bLoads ? 0. : FMath::SmoothStep(0.,1.,double(LetGo)),!bLoads && bArmed && (bBolt || LetGo>0.f),PoseDelta)) bEased=true;
        if (Before.Num() && PryorsSupportGrip::ForearmApart(Settled,Mesh->GetRefSkeleton(),false,ForearmTurn.X)) bEased=true;
        if (Before.Num() && PryorsSupportGrip::ForearmApart(Settled,Mesh->GetRefSkeleton(),true,ForearmTurn.Y)) bEased=true;
        if (bEased && UnderGesture.Num()!=Settled.Num())
        {
            // The limits of the next frame start from the arms underneath.
            UnderGesture=MoveTemp(Before);
            UnderWeapon=HeldModel.IsValid() ? HeldModel->GetRelativeTransform().GetRotation() : FQuat::Identity;
        }
    }
    // ADREX and ORVEX: the free hand drinks over the finished pose and the other keeps the weapon.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && PryorsDrink::Active(*Runner) &&
        Runner->OnFootNow() && !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics())
    {
        auto& Animated=GetEditableComponentSpaceTransforms();
        const int32 Holding=Mesh->GetRefSkeleton().FindBoneIndex(Arms[Runner->Drink.bMirror ? 0 : 1].End);
        auto* Held=HeldModel.Get();
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Animated.IsValidIndex(Holding);
        const FTransform Model=bPlaced ? Held->GetRelativeTransform().GetRelativeTransform(Animated[Holding]) : FTransform::Identity;
        PryorsDrink::Apply(Animated,*Mesh,*CastChecked<APryorsCharacter>(GetOwner()),LastTurned);
        if (bPlaced)
        {
            const FTransform Moved=Model*Animated[Holding];
            Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
        }
    }
    // A locked piece: both hands on the lock over the finished pose, and the weapon round the side on its way there and back.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && PryorsUnlock::Active(*Runner) &&
        Runner->OnFootNow() && !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics())
    {
        auto& Animated=GetEditableComponentSpaceTransforms();
        const int32 Holding=Mesh->GetRefSkeleton().FindBoneIndex(Arms[MirrorWeight>.5f ? 0 : 1].End);
        auto* Held=HeldModel.Get();
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Animated.IsValidIndex(Holding);
        const FTransform Model=bPlaced ? Held->GetRelativeTransform().GetRelativeTransform(Animated[Holding]) : FTransform::Identity;
        PryorsUnlock::Apply(Animated,*Mesh,*CastChecked<APryorsCharacter>(GetOwner()));
        if (bPlaced)
        {
            const FTransform Moved=Model*Animated[Holding];
            Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
        }
    }
    // The Terminal at the gate device: both hands over the finished pose, and the weapon round the side on its way there and back.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && PryorsHackGesture::Active(*Runner) &&
        Runner->OnFootNow() && !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics())
    {
        auto& Animated=GetEditableComponentSpaceTransforms();
        const int32 Holding=Mesh->GetRefSkeleton().FindBoneIndex(Arms[MirrorWeight>.5f ? 0 : 1].End);
        auto* Held=HeldModel.Get();
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Animated.IsValidIndex(Holding);
        const FTransform Model=bPlaced ? Held->GetRelativeTransform().GetRelativeTransform(Animated[Holding]) : FTransform::Identity;
        PryorsHackGesture::Apply(Animated,*Mesh,*CastChecked<APryorsCharacter>(GetOwner()));
        if (bPlaced)
        {
            const FTransform Moved=Model*Animated[Holding];
            Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
        }
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && BoxingWeight>0.f && bMotionFree &&
        !bLoot && Runner->OnFootNow() && !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics())
    {
        PryorsBoxingPose::Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),*Runner,BoxingWeight);
    }
    // The glass of a display: the blow over the finished pose, with the weapon or, without one, with the free fist.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && PryorsSmash::Active(*Runner) &&
        Runner->OnFootNow() && !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics())
    {
        auto& Animated=GetEditableComponentSpaceTransforms();
        const int32 Holding=Mesh->GetRefSkeleton().FindBoneIndex(Arms[Runner->Smash.bMirror ? 0 : 1].End);
        auto* Held=HeldModel.Get();
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Animated.IsValidIndex(Holding);
        const FTransform Model=bPlaced ? Held->GetRelativeTransform().GetRelativeTransform(Animated[Holding]) : FTransform::Identity;
        PryorsSmash::Apply(Animated,*Mesh,*CastChecked<APryorsCharacter>(GetOwner()),LastTurned);
        if (bPlaced)
        {
            const FTransform Moved=PryorsSmash::Hold(*Runner,Model)*Animated[Holding];
            Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
        }
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->OnFootNow() &&
        !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics())
        Motion.ApplySwim(*Mesh,GetEditableComponentSpaceTransforms(),Runner->GetActorRotation().Yaw);
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && Runner->OnFootNow() &&
        !Runner->Downed() && !CarFloored(*Runner) && !IsSimulatingPhysics())
    {
        #include "PryorsWeaponRoomOver.inl"
    }
    if (SurrenderLift>0.f && bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner &&
        Runner->StandingOnFoot() && !IsSimulatingPhysics())
    {
        PryorsSurrender::Apply(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton(),SurrenderLift);
        LastFinal=GetEditableComponentSpaceTransforms();
    }
    // The wheel and the support grip can be over a quarter turn apart. Keep the
    // displayed transition out of the next grip solve, just like a hand gesture.
    // It also runs from handlebars and under a weapon that rises to aim or fire: cut short, the arm jumped.
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner)
    {
        constexpr float Duration=.2f;
        if (Runner->Ride)
            SeatRelease=Duration;
        else if (SeatRelease>0.f)
        {
            auto& Target=GetEditableComponentSpaceTransforms();
            const auto& Seen=GetComponentSpaceTransforms();
            const auto& Skeleton=Mesh->GetRefSkeleton();
            const float Before=SeatRelease;
            SeatRelease=bHolding && !Runner->bHolstered && !Runner->Utility &&
                !bLoot && !HandGesture.Moving && Seen.Num()==Target.Num() ?
                FMath::Max(0.f,Before-PoseDelta) : 0.f;
            if (SeatRelease>0.f)
            {
                const float Step=1.f-FMath::SmoothStep(0.f,Duration,SeatRelease)/FMath::SmoothStep(0.f,Duration,Before);
                auto* Held=HeldModel.Get();
                const int32 Wrist=Skeleton.FindBoneIndex(Arms[MirrorWeight>.5f ? 0 : 1].End);
                const bool Placed=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None && Target.IsValidIndex(Wrist);
                const FTransform Offset=Placed ? Held->GetRelativeTransform().GetRelativeTransform(Target[Wrist]) : FTransform::Identity;
                if (UnderGesture.Num()!=Target.Num())
                {
                    UnderGesture=Target;
                    UnderWeapon=Held ? Held->GetRelativeTransform().GetRotation() : FQuat::Identity;
                }
                // Follow the chest immediately. Interpolate each joint in its parent's
                // frame so that elbows, twist helpers and fingers keep their lengths.
                const TArray<FTransform> Goal=Target;
                for (const FName CollarName : {FName(TEXT("clavicle_l")),FName(TEXT("clavicle_r"))})
                {
                    const int32 Collar=Skeleton.FindBoneIndex(CollarName);
                    if (!Target.IsValidIndex(Collar)) continue;
                    Target[Collar].SetRotation(FQuat::Slerp(Seen[Collar].GetRotation(),Goal[Collar].GetRotation(),Step));
                    for (int32 Bone=Collar+1;Bone<Target.Num();++Bone)
                    {
                        if (!Skeleton.BoneIsChildOf(Bone,Collar)) continue;
                        const int32 Parent=Skeleton.GetParentIndex(Bone);
                        FTransform Local=Goal[Bone].GetRelativeTransform(Goal[Parent]);
                        const FQuat From=Seen[Parent].GetRotation().Inverse()*Seen[Bone].GetRotation();
                        Local.SetRotation(FQuat::Slerp(From,Local.GetRotation(),Step));
                        Target[Bone]=Local*Target[Parent];
                    }
                }
                if (Placed)
                {
                    const FTransform Moved=Offset*Target[Wrist];
                    Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
                }
            }
        }
    }
    // Reloading beside a wall: the whole trunk turns with the arms and the weapon, so the gesture itself does not change.
    if (WallTurn>0.f && bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner && bHolding && Runner->StandingOnFoot() &&
        !Runner->Downed() && !IsSimulatingPhysics())
    {
        auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        auto* Held=HeldModel.Get();
        const int32 Wrist=Ref.FindBoneIndex(Arms[MirrorWeight>.5f ? 0 : 1].End);
        if (Pose.IsValidIndex(Wrist))
        {
            if (UnderGesture.Num()!=Pose.Num())
            {
                UnderGesture=Pose;
                UnderWeapon=Held ? Held->GetRelativeTransform().GetRotation() : FQuat::Identity;
            }
            const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
            const FTransform InHand=bPlaced ? Held->GetRelativeTransform().GetRelativeTransform(Pose[Wrist]) : FTransform::Identity;
            const auto Turn=[&](const TCHAR* Name,double Degrees)
            {
                if (const int32 Bone=Ref.FindBoneIndex(Name); Pose.IsValidIndex(Bone))
                    TransformBranch(Pose,Ref,Bone,FQuat(FVector::UpVector,FMath::DegreesToRadians(Degrees)),Pose[Bone].GetLocation());
            };
            const double Whole=WallTurn*(1.-2.*MirrorWeight);
            for (const TCHAR* Name:{TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04"),TEXT("spine_05")}) Turn(Name,.2*Whole);
            // The eyes stay ahead.
            for (const TCHAR* Name:{TEXT("neck_01"),TEXT("neck_02"),TEXT("head")}) Turn(Name,-.25*Whole);
            if (bPlaced)
            {
                const FTransform Moved=InHand*Pose[Wrist];
                Held->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
            }
        }
    }
    if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && !Runner && NpcPose.bActive && !IsSimulatingPhysics())
    {
        auto& Animated=GetEditableComponentSpaceTransforms();
        PryorsNpcPose::Apply(Animated,*Mesh,NpcPose);
    }
#if !UE_BUILD_SHIPPING
    static const bool bCustodyPose=FParse::Param(FCommandLine::Get(),TEXT("PryorsCustodyPose"));
    if (bCustodyPose && bNeedToFlipSpaceBaseBuffers && IsInGameThread() && Mesh && Runner &&
        (Runner->Surrendered() || bTraceSurrender))
    {
        const auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        const auto Point=[&](FName JointName)
        {
            const int32 Joint=Ref.FindBoneIndex(JointName);
            return Pose.IsValidIndex(Joint) ? Pose[Joint].GetLocation() : FVector::ZeroVector;
        };
        const double HeadHeight=Point(TEXT("head")).Z;
        const FVector L=Point(Arms[0].End),R=Point(Arms[1].End);
        const FVector Forward=(FVector::UpVector^(Point(Arms[0].Upper)-Point(Arms[1].Upper))).GetSafeNormal();
        const FVector LPalm=((Point(TEXT("index_01_l"))-Point(TEXT("pinky_01_l")))^(Point(TEXT("middle_01_l"))-L)).GetSafeNormal();
        const FVector RPalm=((Point(TEXT("pinky_01_r"))-Point(TEXT("index_01_r")))^(Point(TEXT("middle_01_r"))-R)).GetSafeNormal();
        const bool bDone=!Runner->Surrendered() && SurrenderLift<=0.f && (!HandGesture.Moving || Runner->Downed());
        bTraceSurrender=!bDone;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_SURRENDER local=%d held=%d lift=%.3f left=%.2f right=%.2f palmL=%.3f palmR=%.3f gun=%d done=%d"),
            int32(Runner->IsLocallyControlled()),int32(Runner->Surrendered()),SurrenderLift,
            L.Z-HeadHeight,R.Z-HeadHeight,LPalm|Forward,RPalm|Forward,
            int32(Runner->OuterProp && Runner->OuterProp->GetVisibleFlag()),int32(bDone));
    }
    static const bool bCaptureCarry=FParse::Param(FCommandLine::Get(),TEXT("PoseCarryForward")) || FParse::Param(FCommandLine::Get(),TEXT("PoseCarryTurns")) || FParse::Param(FCommandLine::Get(),TEXT("PoseCarryReversal"));
    if (bCaptureCarry && bHolding && Runner->IsLocallyControlled())
    {
        const auto& Pose=GetEditableComponentSpaceTransforms();
        const auto& Ref=Mesh->GetRefSkeleton();
        const int32 Wrist=Ref.FindBoneIndex(Arms[MirrorWeight>.5f ? 0 : 1].End);
        const int32 Shoulder=Ref.FindBoneIndex(Arms[1].Upper), Other=Ref.FindBoneIndex(Arms[0].Upper);
        if (Pose.IsValidIndex(Wrist) && Pose.IsValidIndex(Shoulder) && Pose.IsValidIndex(Other))
        {
            // Sample after the body turns. The input tick still reads the preceding pose.
            const auto W=Pose[Wrist]*GetComponentTransform();
            const auto Q=W.GetRotation();
            const auto V=W.GetLocation()-Runner->GetActorLocation();
            const auto Across=GetComponentTransform().TransformVectorNoScale(Pose[Other].GetLocation()-Pose[Shoulder].GetLocation());
            UE_LOG(LogTemp,Display,TEXT("FINAL_CARRY %d %d %llu %.3f %.3f %.3f %.3f %.3f %.5f %.5f %.5f %.5f %.2f %.2f %.2f"),
                Runner->DesignIndex(),int32(MirrorWeight>.5f),GFrameCounter,Runner->GetActorRotation().Yaw,LastActorYaw,LastTurned,Across.Rotation().Yaw,ShootWeight,Q.X,Q.Y,Q.Z,Q.W,V.X,V.Y,V.Z);
        }
    }
#endif
    Super::FinalizeBoneTransform();
}

void APryorsCharacter::UpdateLowPose(float Dt)
{
    auto* Body=CastChecked<UPryorsBodyMesh>(GetMesh());
    const FVector Velocity=GetVelocity();
    Body->UpdateFacing(GetActorRotation().Yaw,Dt);
    const double Facing=GetActorRotation().Yaw+Body->FacingOffset();
    const FVector Local=FRotator(0,-Body->FacingOffset(),0).RotateVector(Body->GetComponentTransform().InverseTransformVectorNoScale(Velocity));
    const float Speed=Velocity.Size2D();
    const bool bGrounded=FPryorsMotionPlayer::GroundedForPose(*this);
    const float StrideYaw=Speed>85.f && bGrounded
        ? FMath::Clamp(float(FMath::RadiansToDegrees(FMath::Atan2(-Local.X,FMath::Abs(Local.Y)))),-48.f,48.f) : 0.f;
    // Keep the jog clock running independently of the one-shot upper body clip.
    auto* Jog=Motions.IsValidIndex(5) ? Motions[5].Get() : nullptr;
    Body->ReloadJog=Jog;
    const bool bMovingReload=PryorsReload::Running(ReloadUntil,Clock(),DesignIndex()) && !bIsCrouched && bGrounded;
    Body->JogWeight=bMovingReload ? FMath::SmoothStep(5.f,85.f,Speed) : 0.f;
    if (Jog && Jog->GetPlayLength()>0.f)
    {
        if (LastPose==1 || LastPose==5) Body->JogTime=Body->GetPosition();
        else if (Body->JogWeight>0.f)
            Body->JogTime=FMath::Fmod(Body->JogTime+Dt*FMath::Clamp(Speed/257.f,.35f,1.85f),float(Jog->GetPlayLength()));
    }
    // Free hands are never mirrored, so their gait keeps its own side.
    // Drinking and breaking glass take one arm later and leave the weapon low in the other.
    const bool bArmed=!Body->bMotionFree && Body->ShowsWeapon() && !Utility && !HandsTaken() && !HasCase();
    // Both hands are busy: the legs walk free and the hold waits, whole, for them to come back.
    const bool bWaiting=HandsTaken() && !bHolstered && !Utility && !HasCase();
    // Drawing and putting away at a walk or a run, the arms go through the gesture and the legs and torso change once.
    // In the sprint they change with the weapon: once it is out of sight the empty hand goes straight back to its swing.
    auto& Draw=Body->HandGesture;
    Draw.HoldPace(Body->SprintShare());
    const auto Class=[](int32 Design){ return Design==INDEX_NONE ? 0 : WeaponDesigns::IsPistol(Design) ? 2 : 1; };
    const bool bDrawing=bArmed && Draw.Initialized;
    // Until the next weapon takes its place, the body still carries the one in the hand: changed as the key was pressed, the
    // arm swung as with a pistol under the long gun and the elbow twisted behind the back.
    const int32 Hands=!bArmed || (bDrawing && Draw.bBare && (Draw.Pace<.5 || (Draw.bAway && !Draw.Visible()))) ? 0 :
        Class(bDrawing && Draw.Model!=INDEX_NONE ? Draw.Model : int32(DesignIndex()));
    // A weapon that has just taken the place of another at the holster starts from its own hold, not from the other's.
    const int32 Carried=bWaiting ? Class(DesignIndex()) : !bArmed ? 0 : !bDrawing ? Hands : Draw.Active() || Draw.Hip>0. ? Class(Draw.Kept) : Hands;
    Body->Motion.Update(*this,Dt,
        {Facing,Body->IsStrafing(),Body->HandMirror()>.5f && !Body->bMotionFree,Body->bMotionFree,
        Body->bRavenHands ? 0 : 1,Hands,Carried,!bWaiting && (!bDrawing || (Draw.Rise>0. && !Draw.bSwapped)),!Draw.Visible(),
        Draw.Initialized && Draw.Kept!=INDEX_NONE ? Draw.Kept : int32(DesignIndex())});
    Body->UpdateDown(*this,bGrounded ? Local : FVector::ZeroVector,Dt);
    Body->UpdateLocomotion(bIsCrouched,Speed,StrideYaw,bGrounded ? Local : FVector::ZeroVector,Dt);
}
