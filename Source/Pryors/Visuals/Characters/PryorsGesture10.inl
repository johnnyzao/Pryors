#include "PryorsGesture10.h"


namespace PryorsGesture10
{
    #include "PryorsGesture10Data.inl"
    // Walk is the clock of the walking pace and Run the stride of the feet; State.RunClock says which one
    // drives the keys, so handing over from one to the other is a blend of poses, not a jump of phase.
    // Share is what the strides leave to it and Torso how much of the chest, the neck and the free arm it may lean:
    // the strides keep their own.
    void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,FPryorsGesture10& State,
               double Speed,double Walk,double Run,bool bRunClock,double Dt,double Left,double Torso)
    {
        const int32 Root=Ref.FindBoneIndex(TEXT("spine_01"));
        if (!Pose.IsValidIndex(Root) || Pose.Num()!=Ref.GetNum()) return;
        const double Stage=State.Sample();
        const int32 A=FMath::FloorToInt(Stage), B=FMath::Min(22,A+1);
        const auto& Data=Keys[State.Small()?1:0];
        // The keys come in three sets: still (1 frame), walking (12) and running (18). Blend them by speed
        // instead of switching at a threshold, so starting to move during a draw never jumps.
        const double Still=FMath::Clamp(State.Still.Step(1.-FMath::SmoothStep(4.,70.,Speed),Dt),0.,1.);
        const double Fast=FMath::Clamp(State.Fast.Step(FMath::SmoothStep(140.,228.,Speed),Dt),0.,1.);
        const double Clock=FMath::Clamp(State.RunClock.Step(bRunClock ? 1. : 0.,Dt),0.,1.);
        // Hand over to the live posture after waist contact, in either direction.
        const double Weight=State.Weight()*(1.-State.KeysOut(Stage))*Left;
        if (Weight<=0.) return;
        const int32 Arm=Ref.FindBoneIndex(TEXT("upperarm_r"));
        TArray<FTransform,TInlineAllocator<128>> Parts;
        Parts.SetNum(Pose.Num());
        for (int32 J=Root+1;J<Pose.Num();++J)
            if (Ref.BoneIsChildOf(J,Root))
                Parts[J]=Pose[J].GetRelativeTransform(Pose[Ref.GetParentIndex(J)]);
        for (int32 T=0;T<UE_ARRAY_COUNT(Tracks);++T)
        {
            const int32 J=Ref.FindBoneIndex(Tracks[T]);
            if (J!=Root && (J<=Root || !Ref.BoneIsChildOf(J,Root))) continue;
            const bool bArm=Arm!=INDEX_NONE && (J==Arm || Ref.BoneIsChildOf(J,Arm));
            const auto Set=[&](int32 Count,int32 Start,double Phase)
            {
                const auto Read=[&](int32 K,int32 S)
                {
                    const int16* Q=&Data[Start+K][S][4*T];
                    return FQuat(Q[0]/32767.,Q[1]/32767.,Q[2]/32767.,Q[3]/32767.).GetNormalized();
                };
                const auto At=[&](int32 K){return FQuat::Slerp(Read(K,A),Read(K,B),Stage-A);};
                const double Frame=FMath::Frac(Phase)*Count;
                const int32 I=FMath::FloorToInt(Frame);
                return FQuat::Slerp(At(I),At((I+1)%Count),Frame-I);
            };
            const auto Moving=[&](double Phase){ return FQuat::Slerp(Set(12,1,Phase),Set(18,13,Phase),Fast).GetNormalized(); };
            FQuat Rotation=Clock<=0. ? Moving(Walk) : Clock>=1. ? Moving(Run) :
                FQuat::Slerp(Moving(Walk),Moving(Run),Clock).GetNormalized();
            // Standing still the draw moves only the right arm. The chest, the collars and the free arm stay
            // in the empty-handed idle, so nothing shifts when the gesture hands over to the idle at the end.
            double Share=Weight;
            if (bArm) Rotation=FQuat::Slerp(Rotation,Set(1,0,0.),Still).GetNormalized();
            else Share*=(1.-Still)*Torso;
            if (Share<=0.) continue;
            auto& Part=J==Root ? Pose[J] : Parts[J];
            Part.SetRotation(FQuat::Slerp(Part.GetRotation(),Rotation,Share).GetNormalized());
        }
        for (int32 J=Root+1;J<Pose.Num();++J)
            if (Ref.BoneIsChildOf(J,Root)) Pose[J]=Parts[J]*Pose[Ref.GetParentIndex(J)];
    }

    // Each weapon has its own place at the holster. When one takes the place of another in the hand, the shoulder and the
    // elbow go from the first to the second instead of jumping there in one frame. The hand takes the new grip at once.
    void Change(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,FPryorsArmChange& State,int32 Model,double Dt)
    {
        const int32 Arm[4]={Ref.FindBoneIndex(TEXT("clavicle_r")),Ref.FindBoneIndex(TEXT("upperarm_r")),
            Ref.FindBoneIndex(TEXT("lowerarm_r")),Ref.FindBoneIndex(TEXT("hand_r"))};
        if (Model==INDEX_NONE || Pose.Num()!=Ref.GetNum() || Arm[0]<=0 || Arm[1]<0 || Arm[2]<0 || Arm[3]<0)
        {
            State.Model=INDEX_NONE;
            State.Left=0.;
            return;
        }
        const auto Local=[&](int32 I){ return (Pose[Ref.GetParentIndex(Arm[I])].GetRotation().Inverse()*Pose[Arm[I]].GetRotation()).GetNormalized(); };
        State.Left=FMath::Max(0.,State.Left-Dt/FPryorsArmChange::Span);
        if (State.Model!=INDEX_NONE && State.Model!=Model)
        {
            State.Left=1.;
            for (int32 I=0;I<3;++I) State.Gap[I]=(Local(I).Inverse()*State.Was[I]).GetNormalized();
        }
        State.Model=Model;
        if (const double Share=FMath::SmoothStep(0.,1.,State.Left); Share>0.)
        {
            const FQuat Grip=Pose[Arm[3]].GetRotation();
            TArray<TPair<int32,FTransform>,TInlineAllocator<48>> Parts;
            for (int32 J=Arm[0];J<Pose.Num();++J)
                if (J==Arm[0] || Ref.BoneIsChildOf(J,Arm[0])) Parts.Emplace(J,Pose[J].GetRelativeTransform(Pose[Ref.GetParentIndex(J)]));
            for (auto& Entry:Parts)
            {
                for (int32 I=0;I<3;++I)
                    if (Arm[I]==Entry.Key)
                        Entry.Value.SetRotation((Entry.Value.GetRotation()*FQuat::Slerp(FQuat::Identity,State.Gap[I],Share)).GetNormalized());
                Pose[Entry.Key]=Entry.Value*Pose[Ref.GetParentIndex(Entry.Key)];
                if (Entry.Key==Arm[3]) Pose[Entry.Key].SetRotation(Grip);
            }
        }
        for (int32 I=0;I<3;++I) State.Was[I]=Local(I);
    }

    // The weapon arm at the holster over a stride. The hand goes to the place beside the hip that the standing gesture
    // gives it and keeps that wrist, so the grip never bends. The shoulder and the elbow take up the lean of the stride.
    void Holster(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const FPryorsGesture10& State,double Speed,double Weight)
    {
        const int32 Root=Ref.FindBoneIndex(TEXT("spine_01"));
        const int32 Arm[4]={Ref.FindBoneIndex(TEXT("clavicle_r")),Ref.FindBoneIndex(TEXT("upperarm_r")),
            Ref.FindBoneIndex(TEXT("lowerarm_r")),Ref.FindBoneIndex(TEXT("hand_r"))};
        if (Weight<=0. || !Pose.IsValidIndex(Root) || Pose.Num()!=Ref.GetNum()) return;
        for (int32 I=0;I<4;++I)
            if (Arm[I]<=Root || !Ref.BoneIsChildOf(Arm[I],I ? Arm[I-1] : Root)) return;
        const bool bSmall=WeaponDesigns::IsPistol(State.Kept);
        const double Lift=State.Lift();
        const auto& Key=Keys[bSmall ? 1 : 0][0];
        const auto Turn=[&](int32 Bone,const FQuat& Fallback)
        {
            const FName Name=Ref.GetBoneName(Bone);
            for (int32 T=0;T<UE_ARRAY_COUNT(Tracks);++T)
            {
                if (Name!=FName(Tracks[T])) continue;
                const auto Read=[&](int32 S)
                {
                    const int16* Q=&Key[S][4*T];
                    return FQuat(Q[0]/32767.,Q[1]/32767.,Q[2]/32767.,Q[3]/32767.).GetNormalized();
                };
                return FQuat::Slerp(Read(6),Read(7),Lift).GetNormalized();
            }
            return Fallback;
        };
        // The standing gesture on this pelvis, from the waist to the hand.
        TArray<int32,TInlineAllocator<16>> Chain;
        for (int32 J=Arm[3];J!=Root;J=Ref.GetParentIndex(J)) Chain.Insert(J,0);
        FQuat Local[4];
        FTransform Still(Turn(Root,Pose[Root].GetRotation()),Pose[Root].GetLocation(),Pose[Root].GetScale3D());
        FVector Elbow=FVector::ZeroVector;
        for (const int32 J:Chain)
        {
            FTransform Part=Pose[J].GetRelativeTransform(Pose[Ref.GetParentIndex(J)]);
            Part.SetRotation(Turn(J,Part.GetRotation()));
            for (int32 I=0;I<4;++I) if (Arm[I]==J) Local[I]=Part.GetRotation();
            Still=Part*Still;
            if (J==Arm[2]) Elbow=Still.GetLocation();
        }
        // The rising thigh comes up to the barrel, of a long gun in the sprint and of a pistol in the run: both are held
        // a little further out.
        const double Lean=bSmall ? FMath::SmoothStep(140.,228.,Speed) : FMath::SmoothStep(300.,480.,Speed);
        const FVector Goal=Still.GetLocation()+FVector(-4.,2.,3.)*Lean;
        Elbow+=FVector(-4.,0.,-8.)*Lean;
        // The same arm on the chest of the stride, bent to reach that place.
        FTransform Part[4], Posed[4];
        for (int32 I=0;I<4;++I)
        {
            Part[I]=Pose[Arm[I]].GetRelativeTransform(Pose[Ref.GetParentIndex(Arm[I])]);
            Part[I].SetRotation(Local[I]);
            Posed[I]=Part[I]*(I ? Posed[I-1] : Pose[Ref.GetParentIndex(Arm[0])]);
        }
        const FVector Top=Posed[1].GetLocation();
        const double A=(Posed[2].GetLocation()-Top).Size(), B=(Posed[3].GetLocation()-Posed[2].GetLocation()).Size();
        const FVector Way=(Goal-Top).GetSafeNormal();
        const FVector Side=FVector::VectorPlaneProject(Elbow-Top,Way).GetSafeNormal();
        const double Reach=FMath::Clamp((Goal-Top).Size(),FMath::Abs(A-B)+.5,(A+B)*.995);
        if (A<1. || B<1. || Way.IsNearlyZero() || Side.IsNearlyZero()) return;
        const double Along=(A*A-B*B+Reach*Reach)/(2.*Reach);
        const FVector Bend=Top+Way*Along+Side*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along)), End=Top+Way*Reach;
        const auto Aim=[&](int32 I,const FVector& From,const FVector& To)
        {
            const FQuat Now=Posed[I].GetRotation();
            const FQuat Next=(FQuat::FindBetweenVectors(From,To)*Now).GetNormalized();
            Local[I]=(Now*Local[I].Inverse()).Inverse()*Next;
            Part[I].SetRotation(Local[I].GetNormalized());
            for (int32 K=I;K<4;++K) Posed[K]=Part[K]*(K ? Posed[K-1] : Pose[Ref.GetParentIndex(Arm[0])]);
        };
        Aim(1,Posed[2].GetLocation()-Top,Bend-Top);
        Aim(2,Posed[3].GetLocation()-Posed[2].GetLocation(),End-Posed[2].GetLocation());
        // Only the rotations are mixed: the lengths stay the body's own, and the fingers belong to the grip.
        TArray<TPair<int32,FTransform>,TInlineAllocator<48>> Parts;
        for (int32 J=Arm[0];J<Pose.Num();++J)
            if (J==Arm[0] || Ref.BoneIsChildOf(J,Arm[0])) Parts.Emplace(J,Pose[J].GetRelativeTransform(Pose[Ref.GetParentIndex(J)]));
        for (auto& Entry:Parts)
        {
            for (int32 I=0;I<4;++I)
                if (Arm[I]==Entry.Key)
                    Entry.Value.SetRotation(FQuat::Slerp(Entry.Value.GetRotation(),Part[I].GetRotation(),Weight).GetNormalized());
            Pose[Entry.Key]=Entry.Value*Pose[Ref.GetParentIndex(Entry.Key)];
        }
    }
}
