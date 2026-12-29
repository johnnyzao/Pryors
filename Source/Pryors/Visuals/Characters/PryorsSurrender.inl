// Voluntary surrender over the live gait. The fall takes this pose on the first frame in cuffs.
namespace PryorsSurrender
{
    void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Lift)
    {
        const int32 Chest=Ref.FindBoneIndex(TEXT("spine_05"));
        if (!Pose.IsValidIndex(Chest) || Pose.Num()!=Ref.GetNum()) return;
        const auto Rest=[&](int32 Bone){ return FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Bone); };
        const FQuat ChestTurn=Pose[Chest].GetRotation()*Rest(Chest).GetRotation().Inverse();
        const FVector Ahead=ChestTurn.RotateVector(FVector::YAxisVector).GetSafeNormal2D();
        const FQuat Heading=FRotationMatrix::MakeFromYZ(Ahead,FVector::UpVector).ToQuat();
        const auto Frame=[](const FVector& Along,const FVector& Across)
        {
            return FRotationMatrix::MakeFromXY(Along,Across).ToQuat();
        };
        // Blend local rotations only, keeping the lengths and parent of every joint.
        const auto Blend=[&](int32 Bone,const FQuat& Local,double Weight)
        {
            const FQuat Now=Pose[Bone].GetRotation();
            const FQuat Goal=Pose[Ref.GetParentIndex(Bone)].GetRotation()*Local;
            const FQuat By=(FQuat::Slerp(Now,Goal,Weight)*Now.Inverse()).GetNormalized();
            TransformBranch(Pose,Ref,Bone,By,Pose[Bone].GetLocation());
        };
        for (int32 I=0;I<2;++I)
        {
            const double Side=Arms[I].Side;
            const int32 Collar=Ref.FindBoneIndex(I ? TEXT("clavicle_r") : TEXT("clavicle_l"));
            const int32 Upper=Ref.FindBoneIndex(Arms[I].Upper),Lower=Ref.FindBoneIndex(Arms[I].Lower);
            const int32 Wrist=Ref.FindBoneIndex(Arms[I].End);
            const int32 Middle=Ref.FindBoneIndex(I ? TEXT("middle_01_r") : TEXT("middle_01_l"));
            const int32 Index=Ref.FindBoneIndex(I ? TEXT("index_01_r") : TEXT("index_01_l"));
            const int32 Little=Ref.FindBoneIndex(I ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
            for (int32 Joint:{Collar,Upper,Lower,Wrist,Middle,Index,Little}) if (!Pose.IsValidIndex(Joint)) return;

            // Lead with the collar. Shape the elbow plane first, then orient the open palm
            // from its knuckles. X points to the wearer's left, Y forward, Z up.
            const FVector Arm=Rest(Lower).GetLocation()-Rest(Upper).GetLocation();
            const FVector Fore=Rest(Wrist).GetLocation()-Rest(Lower).GetLocation();
            const FVector Along=Rest(Middle).GetLocation()-Rest(Wrist).GetLocation();
            const FVector Palm=((Rest(Index).GetLocation()-Rest(Little).GetLocation())^Along)*Side;
            const FVector Out(.92*Side,.37,.15),Up(-.27*Side,.34,.92),Fingers(-.17*Side,.13,.98);
            const FQuat Shrug=FQuat(FVector::UpVector,FMath::DegreesToRadians(5.*Side))*
                FQuat(FVector::YAxisVector,FMath::DegreesToRadians(-12.*Side));
            const FQuat Shoulder=ChestTurn*Shrug*Rest(Collar).GetRotation();
            const FQuat Elbow=Heading*Frame(Out,Up)*Frame(Arm,Fore).Inverse()*Rest(Upper).GetRotation();
            const FQuat Bend=Heading*Frame(Up,Out)*Frame(Fore,Arm).Inverse()*Rest(Lower).GetRotation();
            const FQuat Hand=Heading*Frame(Fingers,FVector::YAxisVector)*Frame(Along,Palm).Inverse()*Rest(Wrist).GetRotation();
            Blend(Collar,Pose[Chest].GetRotation().Inverse()*Shoulder,FMath::SmoothStep(0.,.66,Lift));
            Blend(Upper,Shoulder.Inverse()*Elbow,FMath::SmoothStep(.02,.91,Lift));
            Blend(Lower,Elbow.Inverse()*Bend,FMath::SmoothStep(.07,1.,Lift));
            Blend(Wrist,Bend.Inverse()*Hand,FMath::SmoothStep(.09,1.,Lift));

            // The bind fingers already curl. Unroll the index first, then the other fingers.
            static const auto Names=[]
            {
                TArray<FName> Result;
                for (const TCHAR* Suffix:{TEXT("l"),TEXT("r")})
                    for (const TCHAR* Digit:{TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky"),TEXT("thumb")})
                        for (const TCHAR* Joint:{TEXT("metacarpal"),TEXT("01"),TEXT("02"),TEXT("03")})
                            Result.Emplace(*FString::Printf(TEXT("%s_%s_%s"),Digit,Joint,Suffix));
                return Result;
            }();
            static const double Open[]={0.,14.,12.,7.};
            for (int32 F=0;F<5;++F) for (int32 J=0;J<4;++J)
            {
                const int32 Bone=Ref.FindBoneIndex(Names[(I*5+F)*4+J]);
                if (!Pose.IsValidIndex(Bone)) continue;
                const FQuat Spread(FVector::UpVector,FMath::DegreesToRadians(F==4 ? 0. : Open[J]));
                Blend(Bone,Ref.GetRefBonePose()[Bone].GetRotation()*Spread,FMath::SmoothStep(.13+.02*F,.8+.02*F,Lift));
            }
            PryorsSupportGrip::Forearm(Pose,Ref,FMath::SmoothStep(0.,.25,Lift),I==1);
        }
    }
}
