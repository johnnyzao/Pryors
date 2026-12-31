#include "PryorsPullReload.h"
#include "PryorsSupportGrip.h"
#include "ReferenceSkeleton.h"

namespace
{
    using namespace PryorsPull;

    #include "PryorsPullHands.inl"

    // Weapon space seen in a mirror along the barrel, so one gesture serves both shoulders.
    FTransform Mirrored(const FTransform& Bone)
    {
        const FVector At=Bone.GetLocation();
        return FTransform((FQuat(0.,1.,0.,0.)*Bone.GetRotation()).GetNormalized(),FVector(At.X,-At.Y,At.Z));
    }

    FTransform MirroredPart(const FTransform& Part)
    {
        const FVector At=Part.GetLocation();
        const FQuat Q=Part.GetRotation();
        return FTransform(FQuat(-Q.X,Q.Y,-Q.Z,Q.W),FVector(At.X,-At.Y,At.Z));
    }

    FTransform Mix(const FTransform& A,const FTransform& B,double Share)
    {
        return FTransform(FQuat::Slerp(A.GetRotation(),B.GetRotation(),Share).GetNormalized(),FMath::Lerp(A.GetLocation(),B.GetLocation(),Share));
    }

    FTransform Moved(FTransform Hand,const FVector& By)
    {
        Hand.AddToTranslation(By);
        return Hand;
    }

    struct FPullHandKey { double Time; FTransform Hand; };

    // Smooth through the keys and never past them, at rest where two share a place.
    FTransform Path(TConstArrayView<FPullHandKey> Keys,double Time)
    {
        const int32 Count=Keys.Num();
        Time=FMath::Clamp(Time,Keys[0].Time,Keys[Count-1].Time);
        int32 I=0;
        while (I<Count-2 && Time>=Keys[I+1].Time) ++I;
        FVector At;
        for (int32 Axis=0;Axis<3;++Axis)
        {
            const auto Step=[&](int32 K){ return Keys[K+1].Time-Keys[K].Time; };
            const auto Rate=[&](int32 K){ return (Keys[K+1].Hand.GetLocation()[Axis]-Keys[K].Hand.GetLocation()[Axis])/Step(K); };
            const auto End=[](double H0,double H1,double D0,double D1)
            {
                const double Slope=((2.*H0+H1)*D0-H0*D1)/(H0+H1);
                if (Slope*D0<=0.) return 0.;
                return D0*D1<0. && FMath::Abs(Slope)>3.*FMath::Abs(D0) ? 3.*D0 : Slope;
            };
            const auto Slope=[&](int32 K)
            {
                if (K==0) return End(Step(0),Step(1),Rate(0),Rate(1));
                if (K==Count-1) return End(Step(K-1),Step(K-2),Rate(K-1),Rate(K-2));
                const double D0=Rate(K-1), D1=Rate(K), H0=Step(K-1), H1=Step(K);
                return D0*D1<=0. ? 0. : (3.*(H0+H1))/((2.*H1+H0)/D0+(H1+2.*H0)/D1);
            };
            const double H=Step(I), T=(Time-Keys[I].Time)/H, T2=T*T, T3=T2*T;
            At[Axis]=(2.*T3-3.*T2+1.)*Keys[I].Hand.GetLocation()[Axis]+(T3-2.*T2+T)*H*Slope(I)+
                (3.*T2-2.*T3)*Keys[I+1].Hand.GetLocation()[Axis]+(T3-T2)*H*Slope(I+1);
        }
        return FTransform(FQuat::Slerp(Keys[I].Hand.GetRotation(),Keys[I+1].Hand.GetRotation(),
            FMath::SmoothStep(Keys[I].Time,Keys[I+1].Time,Time)).GetNormalized(),At);
    }

    FTransform Place(const FHand& Hand)
    {
        const double* V=Hand.At;
        return FTransform(FQuat(V[3],V[4],V[5],V[6]).GetNormalized(),FVector(V[0],V[1],V[2]));
    }

    void Branch(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Root,const FQuat& Turn,const FVector& To)
    {
        const FVector From=Pose[Root].GetLocation();
        for (int32 Bone=Root;Bone<Pose.Num();++Bone)
        {
            if (Bone!=Root && !Ref.BoneIsChildOf(Bone,Root)) continue;
            Pose[Bone].SetLocation(To+Turn.RotateVector(Pose[Bone].GetLocation()-From));
            Pose[Bone].SetRotation((Turn*Pose[Bone].GetRotation()).GetNormalized());
        }
    }

    struct FArm { int32 Upper, Lower, Hand; int32 Finger[Fingers]; };

    bool Find(const FReferenceSkeleton& Ref,int32 Bones,bool bRight,FArm& Out)
    {
        const TCHAR* Side=bRight ? TEXT("_r") : TEXT("_l");
        const auto Bone=[&](const TCHAR* Name){ return Ref.FindBoneIndex(*(FString(Name)+Side)); };
        Out.Upper=Bone(TEXT("upperarm"));
        Out.Lower=Bone(TEXT("lowerarm"));
        Out.Hand=Bone(TEXT("hand"));
        bool bAll=Out.Upper>=0 && Out.Lower>=0 && Out.Hand>=0 && Out.Hand<Bones;
        for (int32 I=0;I<Fingers;++I)
        {
            Out.Finger[I]=Bone(FingerNames[I]);
            bAll&=Out.Finger[I]>=0 && Out.Finger[I]<Bones;
        }
        return bAll;
    }
}

const FGesture* PryorsPull::Of(int32 Design)
{
    for (const FGesture& Gesture:Gestures) if (Gesture.Design==Design) return &Gesture;
    return nullptr;
}

double PryorsPull::Body(const FGesture& G,double Phase)
{
    const double T=Phase*G.Length;
    if (G.Wait<=0. || T<=G.Wait) return Phase;
    return FMath::Lerp(G.Wait/G.Length,1.,FMath::SmoothStep(G.Let,G.Let+.3,T));
}

double PryorsPull::Handle(const FGesture& G,double Seconds)
{
    // The spring takes it forward at once when the hand lets go.
    return G.Pull*FMath::Max(0.,FMath::SmoothStep(G.Back,G.Stop,Seconds)-FMath::Pow(FMath::Clamp((Seconds-G.Let)/.035,0.,1.),1.5));
}

void PryorsPull::Update(FState& S,int32 Design,double Until,double Now,double Span,bool bRight,bool bFree,bool bArms,double Dt)
{
    const FGesture* Wanted=bFree && bArms ? Of(Design) : nullptr;
    if (Wanted && Until>Now)
    {
        if (S.Gesture!=Wanted || S.Until!=Until || S.bRight!=bRight)
        {
            S=FState();
            S.Gesture=Wanted;
            S.Until=Until;
            S.bRight=bRight;
        }
        S.Seconds=FMath::Clamp(1.-(Until-Now)/FMath::Max(Span,.1),0.,1.)*Wanted->Length;
        S.Share=S.Seconds>=Wanted->Take ? 1. : 0.;
        if (S.bStarted) S.Enter=FMath::Min(1.,S.Enter+Dt/.15);
        return;
    }
    S.bCarries=false;
    if (!S.Gesture) return;
    // The clock has run out: the hand is still on its way back to the weapon.
    if (Wanted==S.Gesture && S.bRight==bRight && S.Until>0. && Now>=S.Until && S.Seconds>S.Gesture->Let)
    {
        S.Seconds=S.Gesture->Length*(1.+(Now-S.Until)/FMath::Max(Span,.1));
        if (S.Seconds<S.Gesture->Home) return;
        S=FState();
        return;
    }
    // Cut short: it leaves from where it was.
    S.Until=0.;
    S.Share=bArms && S.bStarted ? S.Share-Dt/.18 : 0.;
    if (S.Share<=0.) S=FState();
}

bool PryorsPull::Apply(FState& S,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Weapon,bool bRaven)
{
    S.bCarries=false;
    FArm Arm;
    if (!S.Gesture || S.Share<=0. || !Find(Ref,Pose.Num(),S.bRight,Arm)) return false;
    const FGesture& G=*S.Gesture;
    const FHand* Shapes=G.Hands[bRaven ? 0 : 1];
    FTransform OnMagazine=Place(Shapes[0]), OnHandle=Place(Shapes[2]);
    if (G.Design==5)
    {
        OnMagazine.AddToTranslation(bRaven ? FVector(-0.00610686,-0.12435798,2.69999639) : FVector(-0.00241302,-0.18410885,2.49259978));
        OnHandle.AddToTranslation(FVector(-1.29731744,0.36639116,-2.17489185));
    }
    if (G.Design==8)
    {
        OnMagazine.AddToTranslation(bRaven ? FVector(-0.075684935,0.053556390,0.567529958) : FVector(-0.071750586,0.030893262,0.600486944));
        OnHandle.AddToTranslation(FVector(0.051583144,-0.180047502,-0.720000000));
    }
    if (G.Design==1)
    {
        OnMagazine.AddToTranslation(bRaven ? FVector(0,0,0) : FVector(-0.011357115917680285,-0.12574370570749355,0.9405129069798378));
        OnHandle.AddToTranslation(FVector(-0.020153813,-0.153262122,-0.762735121));
    }
    if (G.Design==7)
    {
        OnMagazine.AddToTranslation(bRaven ? FVector(0.24878377,0.12531151,2.0201112) : FVector(-0.49635879,0.15134343,2.03081644));
        OnHandle.AddToTranslation(FVector(-0.28747477,0.85630481,-2.69114218));
    }
    if (G.Design==0)
    {
        OnMagazine.AddToTranslation(bRaven ? FVector(.0932,1.6752,1.1265) : FVector(-.6386,-.7936,1.1672));
        OnHandle.AddToTranslation(FVector(-.1367,1.1287,-2.2713));
    }
    const double T=S.Seconds;
    const auto Ease=[T](double A,double B){ return FMath::SmoothStep(A,B,T); };

    // The hand of the pose underneath, as a left hand in the model's space.
    FTransform Live=Pose[Arm.Hand].GetRelativeTransform(Weapon);
    Live.SetScale3D(FVector::OneVector);
    if (S.bRight) Live=Mirrored(Live);
    FQuat LiveFingers[Fingers], Wanted[Fingers];
    for (int32 I=0;I<Fingers;++I)
        LiveFingers[I]=(Pose[Ref.GetParentIndex(Arm.Finger[I])].GetRotation().Inverse()*Pose[Arm.Finger[I]].GetRotation()).GetNormalized();
    if (!S.bStarted)
    {
        S.bStarted=true;
        S.Enter=T<G.Take+.08 ? 1. : 0.;
        S.From=Live;
        for (int32 I=0;I<Fingers;++I) S.FromFingers[I]=LiveFingers[I];
    }

    const bool bCut=S.Until<=0.;
    FTransform Hand;
    double Calm;
    if (bCut)
    {
        const double Share=FMath::SmoothStep(0.,1.,S.Share);
        Hand=Mix(Live,S.Last,Share);
        for (int32 I=0;I<Fingers;++I) Wanted[I]=FQuat::Slerp(LiveFingers[I],S.LastFingers[I],Share).GetNormalized();
        Calm=S.LastCalm*Share;
    }
    else
    {
        const auto Shape=[&](int32 Which,int32 I)
        {
            const double* V=Shapes[Which].Turn[I];
            return FQuat(V[0],V[1],V[2],V[3]);
        };
        Calm=Ease(G.Take,G.Take+.35)*(1.-Ease(G.Let+.02,G.Home));
        if (T<G.Off)
        {
            // From the pouch to under the well, and up into it with the magazine.
            const double Lift=1.-FMath::SmoothStep(G.Rise,G.Seat,FMath::Max(G.Shown,T/G.Length));
            const FRotator Tip(-5.*Lift,0.,2.*Lift);
            const FTransform Magazine(Tip,G.Centre+FVector(0.,-5.,-G.Below)*Lift-Tip.RotateVector(G.Centre));
            const FTransform Rising=OnMagazine*Magazine;
            const double Way=Ease(G.Take,G.Under);
            Hand=Way<1. ? Moved(Mix(S.From,Rising,Way),FVector(0.,-6.*FMath::Sin(PI*Way),0.)) : Rising;
            const double Close=Ease(G.Take-.02,G.Take+.12);
            for (int32 I=0;I<Fingers;++I) Wanted[I]=FQuat::Slerp(S.FromFingers[I],Shape(0,I),Close).GetNormalized();
        }
        else
        {
            const FTransform Back=Moved(OnHandle,FVector(-G.Pull,0.,0.));
            const auto InPose=[&](const FTransform& Left){ return (S.bRight ? Mirrored(Left) : Left)*Weapon; };
            if (T<=G.Back)
            {
                const FTransform Far=Moved(OnHandle,G.Before);
                const double Pace=FMath::Min(1.,(G.On-G.Off)/.23);
                const FPullHandKey Keys[]={{G.Off,OnMagazine},{G.Off+.055*Pace,Moved(OnMagazine,G.Leave)},{G.Off+.135*Pace,Moved(Mix(OnMagazine,Far,.5),G.Half)},
                    {G.On-.05*Pace,Far},{G.On,OnHandle},{G.Back,OnHandle}};
                Hand=Path(Keys,T);
            }
            else if (T<=G.Let) Hand=Moved(OnHandle,FVector(-Handle(G,T),0.,0.));
            else if (G.Wait>0.)
            {
                // The pistol rises again: the arm goes down to its place in the space of the body, clear of the weapon.
                if (!S.bReleased) { S.bReleased=true; S.Released=InPose(Back); }
                const double Way=Ease(G.Let,G.Home);
                FTransform Down=Mix(S.Released,InPose(Live),Way);
                Down.AddToTranslation(FVector(S.bRight ? -4. : 4.,8.,0.)*FMath::Pow(FMath::Max(0.,FMath::Sin(PI*Way)),1.2));
                Hand=Down.GetRelativeTransform(Weapon);
                Hand.SetScale3D(FVector::OneVector);
                if (S.bRight) Hand=Mirrored(Hand);
            }
            else
            {
                const FPullHandKey Keys[]={{G.Let,Back},{G.Let+.045,Moved(Back,G.Loose)},{G.Let+.16,Moved(Mix(Back,Live,.45),G.Return)},{G.Home,Live}};
                // The last stretch comes to rest on the weapon.
                const double Rest0=G.Let+.16, X=FMath::Clamp((T-Rest0)/(G.Home-Rest0),0.,1.);
                Hand=Path(Keys,X>0. ? Rest0+(G.Home-Rest0)*(X+X*X-X*X*X) : T);
            }
            const double Open=Ease(G.Off-.01,G.Off+.05), Hook=Ease(G.Off+.07,G.Off+.2), Rest=Ease(G.Let,G.Let+.2);
            const double Wide=G.Open*Ease(G.Let+.08,G.Let+.2)*(1.-Ease(G.Home-.09,G.Home));
            for (int32 I=0;I<Fingers;++I)
            {
                // The thumb stays with the hand and only opens once it reaches the weapon. The fingers come back open and close there.
                const bool bThumb=I>=16;
                const double Gone=bThumb && G.bCalmThumb ? Ease(G.Home-.2,G.Home) : Rest;
                Wanted[I]=FQuat::Slerp(FQuat::Slerp(FQuat::Slerp(Shape(0,I),Shape(1,I),Open),Shape(2,I),Hook),LiveFingers[I],Gone).GetNormalized();
                static constexpr double Joint[]={0.,.9,.45,.2};
                if (!bThumb && Wide>0.) Wanted[I]=(Wanted[I]*FQuat(FVector::UpVector,FMath::DegreesToRadians(Wide*Joint[I%4]))).GetNormalized();
            }
        }
    }

    if (!bCut && S.Enter<1.)
    {
        const double Share=FMath::SmoothStep(0.,1.,S.Enter);
        Hand=Mix(Live,Hand,Share);
        for (int32 I=0;I<Fingers;++I) Wanted[I]=FQuat::Slerp(LiveFingers[I],Wanted[I],Share).GetNormalized();
        Calm*=Share;
    }

    // Two bones to the wrist, with the elbow down and outside while the hand works.
    const FTransform Goal=(S.bRight ? Mirrored(Hand) : Hand)*Weapon;
    const double Side=S.bRight ? -1. : 1.;
    const FVector Shoulder=Pose[Arm.Upper].GetLocation(), Elbow=Pose[Arm.Lower].GetLocation(), Wrist=Pose[Arm.Hand].GetLocation();
    const double A=(Elbow-Shoulder).Size(), B=(Wrist-Elbow).Size();
    const FVector Pole=((Elbow-Shoulder).GetSafeNormal()*(1.-Calm)+FVector(.62*Side,-.1,-.78)*Calm).GetSafeNormal();
    const FVector Way=(Goal.GetLocation()-Shoulder).GetSafeNormal();
    const double Reach=FMath::Clamp((Goal.GetLocation()-Shoulder).Size(),FMath::Max(14.,FMath::Abs(A-B)+.1),(A+B)*.995);
    const double Along=(A*A-B*B+Reach*Reach)/(2.*Reach);
    const FVector Out=(Pole-Way*(Pole|Way)).GetSafeNormal();
    if (Way.IsNearlyZero() || Out.IsNearlyZero()) return false;
    const FVector NewElbow=Shoulder+Way*Along+Out*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along)), NewWrist=Shoulder+Way*Reach;
    const FVector U0=(Elbow-Shoulder)/A, V0=(Wrist-Elbow)/B, U=(NewElbow-Shoulder)/A, V=(NewWrist-NewElbow)/B;
    const FVector Hinge0=(U0^V0).GetSafeNormal(), Hinge=(U^V).GetSafeNormal();
    if (Hinge0.IsNearlyZero() || Hinge.IsNearlyZero()) return false;
    const auto Frame=[](const FVector& X,const FVector& Z){ return FRotationMatrix::MakeFromXZ(X,Z).ToQuat(); };
    // The roll of the bones about themselves eases from the one of the pose to the one of the joint.
    const double Sign=(Pose[Arm.Lower].GetUnitAxis(EAxis::Z)|Hinge0)>=0. ? 1. : -1.;
    const auto Bone=[&](int32 Index,const FVector& X0,const FVector& X,const FVector& Z0,const FVector& To)
    {
        const FQuat Now=Pose[Index].GetRotation(), Kept=(Frame(X,Hinge)*Frame(X0,Z0).Inverse()*Now).GetNormalized();
        const FQuat Straight=Frame(X*Side,Hinge*Sign);
        Branch(Pose,Ref,Index,(FQuat::Slerp(Kept,Straight,Calm)*Now.Inverse()).GetNormalized(),To);
    };
    Bone(Arm.Upper,U0,U,Hinge0,Shoulder);
    const FVector V1=(Pose[Arm.Hand].GetLocation()-Pose[Arm.Lower].GetLocation()).GetSafeNormal();
    const FVector Hinge1=(U^V1).GetSafeNormal();
    Bone(Arm.Lower,V1,V,Hinge1.IsNearlyZero() ? Hinge : Hinge1,NewElbow);
    Branch(Pose,Ref,Arm.Hand,(Goal.GetRotation()*Pose[Arm.Hand].GetRotation().Inverse()).GetNormalized(),NewWrist);
    for (int32 I=0;I<Fingers;++I)
    {
        const FQuat To=Pose[Ref.GetParentIndex(Arm.Finger[I])].GetRotation()*Wanted[I];
        Branch(Pose,Ref,Arm.Finger[I],(To*Pose[Arm.Finger[I]].GetRotation().Inverse()).GetNormalized(),Pose[Arm.Finger[I]].GetLocation());
    }
    PryorsSupportGrip::Forearm(Pose,Ref,1.,S.bRight);

    // The magazine goes where the hand really is, also when the arm does not quite reach.
    FTransform Held=FTransform(Goal.GetRotation(),NewWrist).GetRelativeTransform(Weapon);
    if (S.bRight) Held=Mirrored(Held);
    S.Last=bCut ? S.Last : Held;
    if (!bCut)
    {
        for (int32 I=0;I<Fingers;++I) S.LastFingers[I]=Wanted[I];
        S.LastCalm=Calm;
        S.bCarries=T>=G.Shown*G.Length && T<G.Seat*G.Length && S.Enter>=1.;
        if (S.bCarries)
        {
            const FTransform Part=OnMagazine.Inverse()*Held;
            S.Magazine=S.bRight ? MirroredPart(Part) : Part;
        }
    }
    return true;
}
