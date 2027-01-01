#include "PryorsReloadClip.h"
#include "ReferenceSkeleton.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace PryorsReloadClip
{
    constexpr int32 Mk4=0, Pump=2, Drum=6, Vx9=7;
    constexpr double Hz=60.;
    // Seconds: in from the pose, back to it when cut short or by a shot, and between two parts of the gesture.
    constexpr double Arrive=.12, LetGo=.18, Taken=.1, Between=.12;
    // The pump is at the belt after AtBelt seconds. From the sights or on the move the hand has further to go than in the clip:
    // that way is 34 to 37 cm. From Slack centimetres, and in full from Whole, it takes Travel seconds in one even movement.
    // From the belt of the clip to the front of the hip, level: out, ahead, up.
    constexpr double FrontHip[]={-7.,16.,-6.};
    constexpr double AtBelt=.2, Slack=42., Whole=50., Travel=.28;
    // The hand is home over this long at the end of a clip.
    constexpr double Settle=.25;
    // The elbows take longer on both sides: they may have further to go around the arm than the hand has to travel.
    constexpr double Bend=.24, Unbend=.4, After=.12;
    // One shell of the pump's clip, and where its way home starts.
    constexpr double ShellTime=.55, ShellsEnd=3.3;

    const TCHAR* const FingerNames[Fingers]={
        TEXT("index_metacarpal"),TEXT("index_01"),TEXT("index_02"),TEXT("index_03"),
        TEXT("middle_metacarpal"),TEXT("middle_01"),TEXT("middle_02"),TEXT("middle_03"),
        TEXT("ring_metacarpal"),TEXT("ring_01"),TEXT("ring_02"),TEXT("ring_03"),
        TEXT("pinky_metacarpal"),TEXT("pinky_01"),TEXT("pinky_02"),TEXT("pinky_03"),
        TEXT("thumb_01"),TEXT("thumb_02"),TEXT("thumb_03")};
    enum EBone { Upper, Lower, Hand, Collar, UpperTwist1, UpperTwist2, LowerTwist2, LowerTwist1, BoneCount };
    const TCHAR* const BoneNames[BoneCount]={TEXT("upperarm"),TEXT("lowerarm"),TEXT("hand"),TEXT("clavicle"),
        TEXT("upperarm_twist_01"),TEXT("upperarm_twist_02"),TEXT("lowerarm_twist_02"),TEXT("lowerarm_twist_01")};

    // One arm at rest: along the bones, across the elbow, and how each bone is turned.
    struct FRest { FVector U,F,Z; FQuat Bone[BoneCount]; };

    // Columns of a frame. After Shown come the parts: place in the weapon and in the hand, how much the hand has it, whether it is seen.
    enum EColumn { InWeapon=0, InPelvis=7, Near=14, CollarAt=15, Support=19, Firing=24, FingerAt=29, PartAt=105, PartWidth=16 };

    struct FClip
    {
        int32 Design=0, Variant=0, Body=0, Low=0, Frames=0, Parts=1, Width=0;
        // Seconds of the reload in the clip and until the hand is home.
        double Length=1., Home=1.;
        double Out=0., In=0.;
        FVector Speed, Spin;
        // Upper arm and forearm of the support and of the firing arm, where their twist bones are along them, and each finger
        // bone from the one before it.
        double Arm[2][2]={}, Twist[2][4]={};
        FVector Bone[Fingers];
        TArray<int16> Keys;

        double Read(int32 Frame,int32 Column) const { return Keys[Frame*Width+Column]; }
        int32 PartColumn(int32 Part,int32 Kind) const
        {
            // Kinds: 0 in the weapon, 1 in the hand, 2 held, 3 seen.
            return Kind==0 ? PartAt+7*Part : Kind==1 ? PartAt+7*Parts+7*Part : PartAt+14*Parts+(Kind-2)*Parts+Part;
        }
    };

    struct FTakes
    {
        TArray<FClip> Clips;
        // Raven and Hush, left and right.
        FRest Rest[2][2];
        bool bValid=false;

        bool Load()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Reload.bin")))) return false;
            FMemoryReader R(Bytes);
            ANSICHAR Magic[4]={};
            int32 Version=0, Count=0;
            R.Serialize(Magic,4);
            R.Serialize(&Version,4);
            R.Serialize(&Count,4);
            if (R.IsError() || FMemory::Memcmp(Magic,"RLD1",4) || Version!=1 || Count<1 || Count>256) return false;
            for (int32 Body=0;Body<2;++Body) for (int32 Side=0;Side<2;++Side)
            {
                float V[9+4*BoneCount]={};
                R.Serialize(V,sizeof(V));
                FRest& To=Rest[Body][Side];
                To.U=FVector(V[0],V[1],V[2]);
                To.F=FVector(V[3],V[4],V[5]);
                To.Z=FVector(V[6],V[7],V[8]);
                for (int32 I=0;I<BoneCount;++I) To.Bone[I]=FQuat(V[9+4*I],V[10+4*I],V[11+4*I],V[12+4*I]).GetNormalized();
            }
            for (int32 I=0;I<Count;++I)
            {
                int32 Head[6]={};
                float V[22+3*Fingers]={};
                R.Serialize(Head,sizeof(Head));
                R.Serialize(V,sizeof(V));
                if (R.IsError() || Head[4]<2 || Head[4]>2000 || Head[5]<1 || Head[5]>2) return false;
                FClip& Clip=Clips.AddDefaulted_GetRef();
                Clip.Design=Head[0];
                Clip.Variant=Head[1];
                Clip.Body=Head[2];
                Clip.Low=Head[3];
                Clip.Frames=Head[4];
                Clip.Parts=Head[5];
                Clip.Width=PartAt+PartWidth*Clip.Parts;
                Clip.Length=V[0];
                Clip.Home=V[1];
                Clip.Speed=FVector(V[4],V[5],V[6]);
                Clip.Spin=FVector(V[7],V[8],V[9]);
                for (int32 J=0;J<4;++J) Clip.Arm[J/2][J%2]=V[10+J];
                for (int32 J=0;J<8;++J) Clip.Twist[J/4][J%4]=V[14+J];
                for (int32 J=0;J<Fingers;++J) Clip.Bone[J]=FVector(V[22+3*J],V[23+3*J],V[24+3*J]);
                Clip.Keys.SetNum(Clip.Frames*Clip.Width);
                R.Serialize(Clip.Keys.GetData(),int64(Clip.Keys.Num())*sizeof(int16));
                if (R.IsError()) return false;
                const int32 Seen=Clip.PartColumn(0,3);
                for (int32 Frame=1;Frame<Clip.Frames;++Frame)
                {
                    const bool bBefore=Clip.Read(Frame-1,Seen)>.5, bNow=Clip.Read(Frame,Seen)>.5;
                    if (bBefore && !bNow && Clip.Out<=0.) Clip.Out=Frame/Hz/Clip.Length;
                    if (!bBefore && bNow && Clip.In<=0.) Clip.In=Frame/Hz/Clip.Length;
                }
            }
            return true;
        }
        const FClip* Find(int32 Design,int32 Variant,int32 Body,int32 Low) const
        {
            for (const FClip& Clip:Clips) if (Clip.Design==Design && Clip.Variant==Variant && Clip.Body==Body && Clip.Low==Low) return &Clip;
            return nullptr;
        }
    };

    const FTakes& Takes()
    {
        static const FTakes All=[]
        {
            FTakes Out;
            Out.bValid=Out.Load();
            if (!Out.bValid)
            {
                UE_LOG(LogTemp,Error,TEXT("Reload: Content/Pryors/Motion/Reload.bin is missing or damaged"));
                Out.Clips.Reset();
            }
            return Out;
        }();
        return All;
    }

    FTransform Mix(const FTransform& A,const FTransform& B,double Share)
    {
        return FTransform(FQuat::Slerp(A.GetRotation(),B.GetRotation(),Share).GetNormalized(),FMath::Lerp(A.GetLocation(),B.GetLocation(),Share));
    }

    FSample Mix(const FSample& A,const FSample& B,double Share)
    {
        FSample Out;
        Out.Hand=Mix(A.Hand,B.Hand,Share);
        Out.Held=FMath::Lerp(A.Held,B.Held,Share);
        for (int32 I=0;I<Fingers;++I) Out.Finger[I]=FQuat::Slerp(A.Finger[I],B.Finger[I],Share).GetNormalized();
        Out.Collar=FQuat::Slerp(A.Collar,B.Collar,Share).GetNormalized();
        for (int32 I=0;I<2;++I)
        {
            Out.Pole[I]=FMath::Lerp(A.Pole[I],B.Pole[I],Share).GetSafeNormal();
            Out.Turn[I]=FMath::Lerp(A.Turn[I],B.Turn[I],Share);
            Out.Extra[I]=FMath::Lerp(A.Extra[I],B.Extra[I],Share);
        }
        return Out;
    }

    // A hand seen in a mirror across one axis of its space becomes the other hand. A part only changes side.
    FTransform OtherHand(const FTransform& In,bool bAcrossX)
    {
        const FVector At=In.GetLocation();
        return FTransform((FQuat(bAcrossX ? 1. : 0.,bAcrossX ? 0. : 1.,0.,0.)*In.GetRotation()).GetNormalized(),
            bAcrossX ? FVector(-At.X,At.Y,At.Z) : FVector(At.X,-At.Y,At.Z));
    }
    FTransform OtherSide(const FTransform& In)
    {
        const FVector At=In.GetLocation();
        const FQuat Q=In.GetRotation();
        return FTransform(FQuat(-Q.X,Q.Y,-Q.Z,Q.W),FVector(At.X,-At.Y,At.Z));
    }

    struct FReader
    {
        const FClip& Clip;
        int32 Frame;
        double Share;

        FReader(const FClip& In,double Seconds) : Clip(In)
        {
            const double At=FMath::Clamp(Seconds*Hz,0.,Clip.Frames-1.);
            Frame=FMath::Min(Clip.Frames-2,FMath::FloorToInt(At));
            Share=At-Frame;
        }
        double Value(int32 Column) const { return FMath::Lerp(Clip.Read(Frame,Column),Clip.Read(Frame+1,Column),Share); }
        FVector Vector(int32 Column,double Scale) const { return FVector(Value(Column),Value(Column+1),Value(Column+2))*Scale; }
        FQuat Turn(int32 Column) const { return FQuat(Value(Column),Value(Column+1),Value(Column+2),Value(Column+3)).GetNormalized(); }
        FTransform Place(int32 Column) const { return FTransform(Turn(Column+3),Vector(Column,.02)); }
    };

    // The hand is told in the weapon and in the pelvis, and answers to the nearer one. Here it comes back in the pelvis.
    FSample Read(const FClip& Clip,double Seconds,const FTransform& Weapon,const FTransform& Pelvis)
    {
        const FReader R(Clip,Seconds);
        FSample Out;
        const FTransform OnWeapon=R.Place(InWeapon)*Weapon.GetRelativeTransform(Pelvis);
        Out.Held=FMath::Clamp(R.Value(Near)/32000.,0.,1.);
        Out.Hand=Mix(R.Place(InPelvis),OnWeapon,Out.Held);
        for (int32 I=0;I<Fingers;++I) Out.Finger[I]=R.Turn(FingerAt+4*I);
        Out.Collar=R.Turn(CollarAt);
        for (int32 I=0;I<2;++I)
        {
            const int32 At=I ? Firing : Support;
            Out.Pole[I]=R.Vector(At,1.).GetSafeNormal();
            Out.Turn[I]=R.Value(At+3)*.01;
            Out.Extra[I]=R.Value(At+4)*.01;
        }
        return Out;
    }

    void Branch(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,int32 Root,const FQuat& To)
    {
        const FVector At=Pose[Root].GetLocation();
        const FQuat Turn=(To*Pose[Root].GetRotation().Inverse()).GetNormalized();
        for (int32 Bone=Root;Bone<Pose.Num();++Bone)
        {
            if (Bone!=Root && !Ref.BoneIsChildOf(Bone,Root)) continue;
            Pose[Bone].SetLocation(At+Turn.RotateVector(Pose[Bone].GetLocation()-At));
            Pose[Bone].SetRotation((Turn*Pose[Bone].GetRotation()).GetNormalized());
        }
    }

    // Moves a bone and all it carries, without turning them.
    void Shift(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,int32 Root,const FVector& To)
    {
        const FVector By=To-Pose[Root].GetLocation();
        for (int32 Bone=Root;Bone<Pose.Num();++Bone) if (Bone==Root || Ref.BoneIsChildOf(Bone,Root)) Pose[Bone].SetLocation(Pose[Bone].GetLocation()+By);
    }

    FTransform Level(const FVector& Right,const FVector& Up,const FVector& At)
    {
        const FVector X=Right.GetSafeNormal(), Z=(Up-X*(Up|X)).GetSafeNormal();
        return FTransform(FRotationMatrix::MakeFromXZ(X,Z).ToQuat(),At);
    }

    // The turn of Q about an axis, in radians.
    double About(const FQuat& Q,const FVector& Axis)
    {
        return FMath::UnwindRadians(2.*FMath::Atan2(FVector(Q.X,Q.Y,Q.Z)|Axis,Q.W));
    }

    struct FSkeleton
    {
        int32 Arm[2][BoneCount], Finger[2][Fingers], Neck, Pelvis, Spine, Thigh[2];

        bool Find(const FReferenceSkeleton& Ref,int32 Bones)
        {
            bool bAll=true;
            const auto Bone=[&](const FString& Name)
            {
                const int32 At=Ref.FindBoneIndex(FName(*Name));
                bAll&=At>=0 && At<Bones;
                return At;
            };
            for (int32 S=0;S<2;++S)
            {
                const TCHAR* Side=S ? TEXT("_r") : TEXT("_l");
                for (int32 I=0;I<BoneCount;++I) Arm[S][I]=Bone(FString(BoneNames[I])+Side);
                for (int32 I=0;I<Fingers;++I) Finger[S][I]=Bone(FString(FingerNames[I])+Side);
                Thigh[S]=Bone(FString(TEXT("thigh"))+Side);
            }
            Neck=Bone(TEXT("neck_01"));
            Pelvis=Bone(TEXT("pelvis"));
            Spine=Bone(TEXT("spine_01"));
            return bAll;
        }
    };

    // Two bones to the wrist. The elbow only bends, and the turn of the hand is shared along the forearm.
    bool Solve(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const int32* Arm,const FRest& Rest,FTransform Goal,
        const FVector& Pole,double Turn,double Extra,const FVector2D& Length,const double* Twist,double Share,double* Rolls,double& Sway,bool bFresh,double Near=0.)
    {
        FQuat Was[BoneCount];
        for (int32 I=0;I<BoneCount;++I) Was[I]=Pose[Arm[I]].GetRotation();
        const FVector Shoulder=Pose[Arm[Upper]].GetLocation(), Elbow=Pose[Arm[Lower]].GetLocation(), Wrist=Pose[Arm[Hand]].GetLocation();
        const double A0=(Elbow-Shoulder).Size(), B0=(Wrist-Elbow).Size(), Far=(Goal.GetLocation()-Shoulder).Size();
        if (A0<1. || B0<1. || Far<1.) return false;
        // The poses are made on shorter arms than those of the model. Here it has its own, and gives a little before it lets go.
        double A=FMath::Lerp(A0,Length.X,Share), B=FMath::Lerp(B0,Length.Y,Share);
        const double Give=FMath::Clamp(Far/((A+B)*.9985),1.,1.04);
        A*=Give;
        B*=Give;
        const FVector Way=(Goal.GetLocation()-Shoulder)/Far;
        const double Reach=FMath::Clamp(Far,FMath::Abs(A-B)+.1,(A+B)*.9985);
        const auto Across=[&](const FVector& V){ return (V-Way*(V|Way)).GetSafeNormal(); };
        // Where the elbow of the pose points, carried along with the way to the hand.
        const FVector Way0=(Wrist-Shoulder).GetSafeNormal(), Bent=Elbow-Shoulder;
        const FVector Now=Across(FQuat::FindBetweenNormals(Way0,Way).RotateVector((Bent-Way0*(Bent|Way0)).GetSafeNormal())), Wanted=Across(Pole);
        if (Wanted.IsNearlyZero()) return false;
        // The clip starts and ends with the weapon at the hip. Told to an arm that aims, its elbow would point along the
        // arm and swing over the hand: there the arm keeps the one it has.
        const double Given=Share;
        Share*=FMath::SmoothStep(.25,.65,(Pole-Way*(Pole|Way)).Size());
        FVector Side=Wanted;
        if (!Now.IsNearlyZero())
        {
            // Followed as well: with the two on opposite sides the shorter way round could change from one frame to the next.
            double Apart=FMath::Atan2((Now^Wanted)|Way,Now|Wanted);
            if (!bFresh && Share<1.) Apart+=2.*UE_DOUBLE_PI*FMath::RoundToInt((Sway-Apart)/(2.*UE_DOUBLE_PI));
            Sway=Apart;
            // Crouched, an arm that aims can have its elbow right across from the one of the clip: on its way there it went over the
            // shoulder, and back again when the weapon was up. It follows only as far as it stays on its own side.
            Share*=1.-Near*FMath::SmoothStep(50.,100.,FMath::Abs(FMath::RadiansToDegrees(FMath::UnwindRadians(Apart))));
            if (Share<1.) Side=FQuat(Way,Apart*Share).RotateVector(Now);
        }
        const double Along=(A*A-B*B+Reach*Reach)/(2.*Reach);
        const FVector NewElbow=Shoulder+Way*Along+Side*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along)), NewWrist=Shoulder+Way*Reach;
        const FVector U=(NewElbow-Shoulder).GetSafeNormal(), F=(NewWrist-NewElbow).GetSafeNormal(), Hinge=(Side^Way).GetSafeNormal();
        const auto Frame=[](const FVector& X,const FVector& Y){ return FRotationMatrix::MakeFromXZ(X,X^Y).ToQuat(); };
        const FQuat High=(Frame(U,Hinge)*Frame(Rest.U,Rest.Z).Inverse()).GetNormalized(), Low=(Frame(F,Hinge)*Frame(Rest.F,Rest.Z).Inverse()).GetNormalized();
        const FQuat HandTurn=(Goal.GetRotation()*Rest.Bone[Hand].Inverse()).GetNormalized();
        double Roll=About(Low.Inverse()*HandTurn,Rest.F);
        Roll+=2.*UE_DOUBLE_PI*FMath::RoundToInt((FMath::DegreesToRadians(Turn)-Roll)/(2.*UE_DOUBLE_PI));
        const FQuat SwingU=FQuat::FindBetweenNormals((Elbow-Shoulder)/A0,U), SwingF=FQuat::FindBetweenNormals((Wrist-Elbow)/B0,F);
        const double Loose=FMath::DegreesToRadians(Extra);
        // From the turn each bone had, carried along with its arm, to the one of the gesture.
        const auto Set=[&](int32 Bone,const FQuat& Swing,const FVector& Axis,const FQuat& Straight,double Angle,int32 Beside=INDEX_NONE)
        {
            const FQuat To=(FQuat(Axis,Angle)*Straight*Rest.Bone[Bone]).GetNormalized();
            const FQuat Kept=(Swing*Was[Bone]).GetNormalized();
            // They lie along the same line and only differ about it. The angle is followed, or it could change sides half way.
            double Apart=About(To*Kept.Inverse(),Axis);
            // The bones further along the same limb turn the same way as the one before: on opposite sides the skin between them
            // would close like a wrung cloth.
            if (Beside!=INDEX_NONE) Apart+=2.*UE_DOUBLE_PI*FMath::RoundToInt((Rolls[Beside]-Apart)/(2.*UE_DOUBLE_PI));
            else if (!bFresh && Share<1.) Apart+=2.*UE_DOUBLE_PI*FMath::RoundToInt((Rolls[Bone]-Apart)/(2.*UE_DOUBLE_PI));
            Rolls[Bone]=Apart;
            Branch(Pose,Ref,Arm[Bone],Share>=1. ? To : (FQuat(Axis,(Share-1.)*Apart)*FQuat::Slerp((FQuat(Axis,Apart)*Kept).GetNormalized(),To,Share)).GetNormalized());
        };
        // Whatever the bones do about themselves, the joints stay on their line.
        const auto Put=[&](int32 Bone,const FVector& To){ Shift(Pose,Ref,Arm[Bone],To); };
        const auto Was0=[&](int32 Bone,const FVector& From,const FVector& Along0){ return ((Pose[Arm[Bone]].GetLocation()-From)|Along0)/Along0.SizeSquared(); };
        const double At1=FMath::Lerp(Was0(UpperTwist1,Shoulder,Elbow-Shoulder),Twist[0],Share), At2=FMath::Lerp(Was0(UpperTwist2,Shoulder,Elbow-Shoulder),Twist[1],Share);
        const double At3=FMath::Lerp(Was0(LowerTwist2,Elbow,Wrist-Elbow),Twist[2],Share), At4=FMath::Lerp(Was0(LowerTwist1,Elbow,Wrist-Elbow),Twist[3],Share);
        Set(Upper,SwingU,U,High,-.6*Loose);
        Set(UpperTwist1,SwingU,U,High,-.3*Loose,Upper);
        Put(UpperTwist1,Shoulder+U*(A*At1));
        Set(UpperTwist2,SwingU,U,High,0.,UpperTwist1);
        Put(UpperTwist2,Shoulder+U*(A*At2));
        // Both halves of the arm turn with the elbow, so they go round the same way.
        Set(Lower,SwingF,F,Low,0.,Upper);
        const double Joined=Share>=1. ? 0. : FMath::SmoothStep(0.,.08,Given);
        // The elbow is a hinge. What the two halves would turn against each other half way goes on to the forearm.
        if (Joined>0.)
        {
            const FQuat Top=Pose[Arm[Upper]].GetRotation()*Rest.Bone[Upper].Inverse(), Under=Pose[Arm[Lower]].GetRotation()*Rest.Bone[Lower].Inverse();
            const double Off=About((Top.Inverse()*Under).GetNormalized(),Rest.F), Most=FMath::DegreesToRadians(35.);
            if (FMath::Abs(Off)>Most)
                Branch(Pose,Ref,Arm[Lower],(FQuat(F,-FMath::Sign(Off)*(FMath::Abs(Off)-Most)*Joined)*Pose[Arm[Lower]].GetRotation()).GetNormalized());
        }
        // Half way in or out, the hand and the forearm could turn towards the gesture by opposite sides and the whole
        // difference fell on the wrist. The forearm always shares the turn the hand really has.
        double Held=About(((Pose[Arm[Lower]].GetRotation()*Rest.Bone[Lower].Inverse()).Inverse()*HandTurn).GetNormalized(),Rest.F);
        if (Share>=1.) Held=Roll;
        else if (!bFresh)
        {
            Held+=2.*UE_DOUBLE_PI*FMath::RoundToInt((Rolls[Hand]-Held)/(2.*UE_DOUBLE_PI));
            if (FMath::Abs(Held)>FMath::DegreesToRadians(186.)) Held-=FMath::Sign(Held)*2.*UE_DOUBLE_PI;
        }
        Rolls[Hand]=Held;
        const auto Follow=[&](int32 Bone,double Part)
        {
            if (Joined<=0.) return;
            const FQuat Even=(FQuat(F,Held*Part)*Pose[Arm[Lower]].GetRotation()*Rest.Bone[Lower].Inverse()*Rest.Bone[Bone]).GetNormalized();
            Branch(Pose,Ref,Arm[Bone],FQuat::Slerp(Pose[Arm[Bone]].GetRotation(),Even,Joined).GetNormalized());
        };
        Put(Lower,NewElbow);
        Set(LowerTwist2,SwingF,F,Low,Roll/3.,Lower);
        Follow(LowerTwist2,1./3.);
        Put(LowerTwist2,NewElbow+F*(B*At3));
        Set(LowerTwist1,SwingF,F,Low,Roll*2./3.,LowerTwist2);
        Follow(LowerTwist1,2./3.);
        Put(LowerTwist1,NewElbow+F*(B*At4));
        Branch(Pose,Ref,Arm[Hand],Goal.GetRotation());
        Put(Hand,NewWrist);
        return true;
    }
}

int32 PryorsReloadClip::Variant(int32 Design,bool bOwn,bool bEmpty,bool bLeftShoulder)
{
    // Over the left shoulder the hand cannot reach the handle: it goes home as soon as the drum is in.
    if (Design==Drum && bEmpty && bLeftShoulder) return EmptyLeft+(bOwn ? 1 : 0);
    if (Design==Drum) return (bOwn ? Straight : Usual)+(bEmpty ? Empty : 0);
    if (Design==Mk4 && bOwn) return bLeftShoulder ? PairedLeft : Paired;
    return Design==Vx9 && bOwn ? Paired : Usual;
}

bool PryorsReloadClip::Has(int32 Design) { return Takes().Find(Design,0,0,0)!=nullptr; }

bool PryorsReloadClip::Window(int32 Design,int32 Variant,double& Out,double& In)
{
    const FClip* Clip=Takes().Find(Design,Variant,0,0);
    if (!Clip || Clip->Out<=0. || Clip->In<=Clip->Out) return false;
    Out=Clip->Out;
    In=Clip->In;
    return true;
}

void PryorsReloadClip::Update(FState& S,const FInput& In)
{
    const bool bShells=In.Design==Pump;
    const bool bOn=In.bFree && In.bArms && (bShells ? In.Until>In.Now || (In.Since>=0. && S.Running()) : In.Until>In.Now) && Has(In.Design);
    if (bOn)
    {
        // The server may correct the end by a few frames. That is the same reload.
        const bool bSame=S.Running() && S.Design==In.Design && S.bRight==In.bRight && (bShells || FMath::Abs(S.Until-In.Until)<.3);
        if (!bSame)
        {
            const FSample Was=S.Last;
            const bool bJoin=S.Active() && S.bShown && S.bRight==In.bRight;
            const double Entered=S.Enter, Bent=S.Elbow;
            S=FState();
            S.Design=In.Design;
            S.bRight=In.bRight;
            S.Share=1.;
            if (bJoin) { S.From=Was; S.Join=0.; S.Enter=Entered; S.Elbow=Bent; S.bShown=true; }
        }
        S.Until=In.Until;
        S.Span=FMath::Max(In.Span,.1);
        S.Variant=In.Variant;
        S.Leave=In.Leave;
        if (bShells)
        {
            // Two shells to a trip: the first take gets them ready, then the second of a pair and the next pair in turn.
            const int32 Take=In.Shell<2 ? FMath::Max(0,In.Shell) : In.Shell%2+2+2*((In.Shell/2+1)%2);
            const double Seconds=In.Since>=0. ? ShellsEnd+In.Since : (Take+FMath::Clamp(In.Cycle,0.,1.))*ShellTime;
            const FClip* Clip=Takes().Find(Pump,0,0,0);
            const double To=Seconds/Clip->Length;
            if (S.bShown && (To<S.Phase-.001 || To>S.Phase+.06) && S.Join>=1.) { S.From=S.Last; S.Join=0.; }
            S.Phase=To;
            if (In.Leave>0.) S.Leave=(ShellsEnd+In.Leave)/Clip->Length;
            // The hand only brings the second one when another shell follows.
            if (In.Shell%2==0 && In.Since<0. && In.Cycle<.5) S.bPair=In.bAnother;
            if (In.Since>=0. && In.bShot) { S.bCut=true; S.Span=Taken; }
        }
        else S.Phase=FMath::Clamp(1.-(In.Until-In.Now)/S.Span,0.,1.);
        S.Cross=In.Cross;
        S.Enter=FMath::Min(1.,S.Enter+In.Dt/Arrive);
        S.Age+=In.Dt;
        S.Elbow=FMath::Min(1.,S.Elbow+In.Dt/Bend);
        S.Join=FMath::Min(1.,S.Join+In.Dt/Between);
        return;
    }
    if (!S.Active()) return;
    if (In.bRight==S.bRight) S.Cross=In.Cross;
    // The clock has run out: the hand is still on its way back to the weapon.
    if (!S.bCut && In.bFree && In.bArms && In.Design==S.Design && In.bRight==S.bRight && !bShells && In.Now>=S.Until && S.Phase>.9 && !In.bShot)
    {
        S.Phase=1.+(In.Now-S.Until)/S.Span;
        S.Enter=FMath::Min(1.,S.Enter+In.Dt/Arrive);
        S.Age+=In.Dt;
        S.Elbow=FMath::Min(1.,S.Elbow+In.Dt/Bend);
        return;
    }
    // Cut short: it leaves from where it was.
    if (!S.bCut)
    {
        S.bCut=true;
        S.Span=In.bShot ? Taken : LetGo;
    }
    S.bPart[0]=S.bPart[1]=false;
    S.Share=In.bArms && S.bShown ? S.Share-In.Dt/S.Span : 0.;
    if (S.Share<=0.) S=FState();
}

bool PryorsReloadClip::Apply(FState& S,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Held,double Low,bool bRaven)
{
    S.bPart[0]=S.bPart[1]=false;
    FSkeleton B;
    if (!S.Active() || !B.Find(Ref,Pose.Num())) return false;
    const int32 Body=bRaven ? 0 : 1, Near=S.bRight ? 1 : 0;
    const FClip* Clips[2]={Takes().Find(S.Design,S.Variant,Body,0),Takes().Find(S.Design,S.Variant,Body,1)};
    if (!Clips[0] || !Clips[1]) return false;
    const FVector Size=Held.GetScale3D();
    const FTransform Weapon(Held.GetRotation(),Held.GetLocation());
    const auto At=[&](int32 Bone){ return Pose[Bone].GetLocation(); };
    const FTransform Pelvis=Level(At(B.Thigh[1])-At(B.Thigh[0]),At(B.Spine)-At(B.Pelvis),At(B.Pelvis));
    const FQuat Chest=Level(At(B.Arm[1][Collar])-At(B.Arm[0][Collar]),At(B.Neck)-(At(B.Arm[0][Collar])+At(B.Arm[1][Collar]))*.5,FVector::ZeroVector).GetRotation();
    // The clips lean the chest as far as crouched and still. Over a crouched walk it leans twice that, and an elbow told to
    // point down and back would rise behind the shoulder: from there on they keep the lean of the clip.
    constexpr double Leant=43.;
    FQuat Facing=Chest;
    double Bowed=0.;
    {
        const FVector X=Chest.GetAxisX(), Up=Chest.GetAxisZ(), Plain=(FVector::UpVector-X*(FVector::UpVector|X)).GetSafeNormal();
        const double Angle=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Up|Plain,-1.,1.)));
        Bowed=FMath::SmoothStep(50.,72.,Angle);
        const FVector Hinge=(Plain^Up).GetSafeNormal();
        if (Angle>Leant && !Hinge.IsNearlyZero())
            Facing=FRotationMatrix::MakeFromXZ(X,FQuat(Hinge,FMath::DegreesToRadians(Leant)).RotateVector(Plain)).ToQuat();
    }
    // Over the left shoulder everything is told in a mirror: the weapon as the clip had it, seen from the other side of the body.
    const FTransform WeaponIn=Weapon.GetRelativeTransform(Pelvis);
    const FQuat Q=WeaponIn.GetRotation();
    const FTransform Seen=S.bRight ? FTransform(FQuat(1.,0.,0.,0.)*Q*FQuat(0.,1.,0.,0.),FVector(-WeaponIn.GetLocation().X,WeaponIn.GetLocation().Y,WeaponIn.GetLocation().Z)) : WeaponIn;

    Low=FMath::Clamp(Low,0.,1.);
    const double Length=FMath::Lerp(Clips[0]->Length,Clips[1]->Length,Low), Seconds=S.Phase*Length;
    double Home=FMath::Lerp(Clips[0]->Home,Clips[1]->Home,Low);
    if (S.Leave>0.) Home=FMath::Min(Home,S.Leave*Length);
    if (!S.bCut && Seconds>=Home+After) { S=FState(); return false; }
    double Weight, Turn;
    FSample Now;
    if (S.bCut)
    {
        Now=S.Last;
        // Also when it was still coming in or already on its way home.
        Weight=FMath::SmoothStep(0.,1.,S.Share)*S.Weight;
        Turn=FMath::SmoothStep(0.,1.,S.Share)*S.Turn;
    }
    else
    {
        const auto Take=[&](int32 I){ return Read(*Clips[I],S.Phase*Clips[I]->Length,Seen,FTransform::Identity); };
        Now=Low<=0. ? Take(0) : Low>=1. ? Take(1) : Mix(Take(0),Take(1),Low);
        if (S.Join<1.) Now=Mix(S.From,Now,FMath::SmoothStep(0.,1.,S.Join));
        S.Last=Now;
        Weight=FMath::SmoothStep(0.,1.,S.Enter)*(1.-FMath::SmoothStep(Home-Settle,Home,Seconds));
        Turn=FMath::SmoothStep(0.,1.,S.Elbow)*(1.-FMath::SmoothStep(Home+After-Unbend,Home+After,Seconds));
        S.Weight=Weight;
        S.Turn=Turn;
    }
    Weight*=S.Cross;
    Turn*=S.Cross;
    const bool bFresh=!S.bRolled;
    S.bShown=S.bRolled=true;
    if (FMath::Max(Weight,Turn)<=0. && !bFresh) return false;

    const auto Side=[&](const FVector& V){ return Facing.RotateVector(FVector(S.bRight ? -V.X : V.X,V.Y,V.Z)); };
    const double Sign=S.bRight ? -1. : 1.;
    const int32* Arm=B.Arm[Near];
    const auto Bones=[&](int32 I){ return FVector2D(FMath::Lerp(Clips[0]->Arm[I][0],Clips[1]->Arm[I][0],Low),FMath::Lerp(Clips[0]->Arm[I][1],Clips[1]->Arm[I][1],Low)); };
    // The shoulder follows the hand a little.
    const FQuat Lean(Now.Collar.X,Sign*Now.Collar.Y,Sign*Now.Collar.Z,Now.Collar.W);
    Branch(Pose,Ref,Arm[Collar],(FQuat::Slerp(FQuat::Identity,Chest*Lean*Chest.Inverse(),Weight)*Pose[Arm[Collar]].GetRotation()).GetNormalized());
    FQuat Live[Fingers];
    for (int32 I=0;I<Fingers;++I)
        Live[I]=(Pose[Ref.GetParentIndex(B.Finger[Near][I])].GetRotation().Inverse()*Pose[B.Finger[Near][I]].GetRotation()).GetNormalized();
    const FTransform Told=(S.bRight ? OtherHand(Now.Hand,true) : Now.Hand)*Pelvis;
    FTransform Goal=Mix(FTransform(Pose[Arm[Hand]].GetRotation(),At(Arm[Hand])),Told,Weight);
    if (S.Design==Pump && !S.bCut)
    {
        if (bFresh && Seconds<.05)
        {
            const FTransform There=Read(*Clips[Low>.5 ? 1 : 0],AtBelt,Seen,FTransform::Identity).Hand;
            const FVector Belt=(S.bRight ? OtherHand(There,true) : There).GetLocation();
            S.Start=Pelvis.InverseTransformPositionNoScale(At(Arm[Hand]));
            S.Afar=FMath::SmoothStep(Slack,Whole,(S.Start-Belt).Size());
        }
        if (S.Afar>0. && S.Age<Travel)
            Goal.SetLocation(FMath::Lerp(Goal.GetLocation(),FMath::Lerp(Pelvis.TransformPositionNoScale(S.Start),Goal.GetLocation(),FMath::SmoothStep(0.,Travel,S.Age)),S.Afar));
    }
    // Walking crouched the shoulder is 22 cm further ahead of the hips than kneeling. On the same belt the arm stretched back and
    // out with the hand open in the air: here the hand goes to the front of the hip, under the shoulder.
    const double Stoops=Low*Bowed*(1.-Now.Held);
    if (Stoops>0.)
    {
        const FVector Left=FVector(-Pelvis.GetUnitAxis(EAxis::X).X,-Pelvis.GetUnitAxis(EAxis::X).Y,0.).GetSafeNormal(), Ahead=FVector::UpVector^Left;
        Goal.AddToTranslation((Left*(Sign*FrontHip[0])+Ahead*FrontHip[1]+FVector::UpVector*FrontHip[2])*(Stoops*Weight));
    }
    // There the shoulder is also over the belt, and the hand would pass so close to it that the arm folds shut. Away from the
    // weapon it goes round lower.
    if (Bowed>0. && Now.Held<1.)
    {
        const FVector2D Long=Bones(0);
        const FVector From=Goal.GetLocation()-At(Arm[Upper]);
        const double Least=FMath::Sqrt(FMath::Max(1.,Long.X*Long.X+Long.Y*Long.Y-2.*Long.X*Long.Y*FMath::Cos(FMath::DegreesToRadians(48.))));
        const double Ratio=From.Size()/Least;
        if (Ratio<1.2)
        {
            const double Wanted=Least*(1.+FMath::Square(FMath::Max(0.,Ratio-.8))/.8);
            const double Falls=-From.Z, Drop=FMath::Sqrt(FMath::Max(0.,Falls*Falls+Wanted*Wanted-From.SizeSquared()))-Falls;
            Goal.AddToTranslation(FVector(0.,0.,-Drop*Bowed*(1.-Now.Held)*Weight));
        }
    }
    // Kneeling, the belt is so near the shoulder that the elbow stood out at shoulder height. The hand goes a little
    // lower and the whole arm turns about the line from shoulder to hand, elbow behind the ribs: the wrist never feels it.
    const double Kneels=Low*(1.-Bowed)*(1.-Now.Held);
    if (Kneels>0.)
    {
        const double Close=1.-FMath::SmoothStep(.6,.85,(Goal.GetLocation()-At(Arm[Upper])).Size()/(Bones(0).X+Bones(0).Y));
        Goal.AddToTranslation(FVector(0.,0.,-3.*Close*Kneels*Weight));
    }
    // Over a crouched walk the belt is behind the shoulder: the elbow goes out instead of over it.
    // Told in the chest: X to the right, Y back, Z up.
    const FVector Bent=FMath::Lerp(FMath::Lerp(Now.Pole[0],FVector(-.35,.75,-.55).GetSafeNormal(),.65*Kneels),FVector(-.6,.5,-.25).GetSafeNormal(),.85*Stoops).GetSafeNormal();
    // The hand keeps turning the way it began, also when the two are nearly opposite.
    FQuat Way=(Told.GetRotation()*Pose[Arm[Hand]].GetRotation().Inverse()).GetNormalized();
    if (bFresh || Weight>=1. ? Way.W<0. : Way.X*S.Way.X+Way.Y*S.Way.Y+Way.Z*S.Way.Z+Way.W*S.Way.W<0.) Way=FQuat(-Way.X,-Way.Y,-Way.Z,-Way.W);
    S.Way=Way;
    const FVector Axis(Way.X,Way.Y,Way.Z);
    const double Sine=Axis.Size();
    if (Weight<1. && Sine>1.e-6) Goal.SetRotation((FQuat(Axis/Sine,2.*FMath::Atan2(Sine,Way.W)*Weight)*Pose[Arm[Hand]].GetRotation()).GetNormalized());
    if (Kneels>0. || Stoops>0.)
    {
        const FVector Line=(Goal.GetLocation()-At(Arm[Upper])).GetSafeNormal();
        const FVector From=FVector::VectorPlaneProject(Side(Now.Pole[0]),Line).GetSafeNormal(), To=FVector::VectorPlaneProject(Side(Bent),Line).GetSafeNormal();
        const double About=FMath::Atan2((From^To)|Line,From|To);
        Goal.SetRotation((FQuat(Line,About*Weight)*Goal.GetRotation()).GetNormalized());
    }
    if (!Solve(Pose,Ref,Arm,Takes().Rest[Body][Near],Goal,Side(Bent),Sign*Now.Turn[0],Sign*Now.Extra[0],Bones(0),Clips[0]->Twist[0],Turn,S.Rolls[0],S.Sway[0],bFresh)) return false;
    for (int32 I=0;I<Fingers;++I)
    {
        const int32 Bone=B.Finger[Near][I];
        const FTransform Parent=Pose[Ref.GetParentIndex(Bone)];
        // The bones of the right hand run the other way.
        const FVector Wanted=Parent.TransformPositionNoScale(FMath::Lerp(Clips[0]->Bone[I],Clips[1]->Bone[I],Low)*Sign);
        Shift(Pose,Ref,Bone,FMath::Lerp(At(Bone),Wanted,Weight));
        Branch(Pose,Ref,Bone,(Parent.GetRotation()*FQuat::Slerp(Live[I],Now.Finger[I],Weight)).GetNormalized());
    }
    // The hand on the grip stays, only its elbow comes to the side.
    const int32* Fire=B.Arm[1-Near];
    Solve(Pose,Ref,Fire,Takes().Rest[Body][1-Near],FTransform(Pose[Fire[Hand]].GetRotation(),At(Fire[Hand])),Side(Now.Pole[1]),Sign*Now.Turn[1],Sign*Now.Extra[1],Bones(1),Clips[0]->Twist[1],Turn,S.Rolls[1],S.Sway[1],bFresh,Low);
    if (S.bCut) return true;

    // What the hand carries goes where the hand really is, also when the arm does not quite reach.
    FTransform InWeaponNow=FTransform(Pose[Arm[Hand]].GetRotation(),At(Arm[Hand])).GetRelativeTransform(Weapon);
    if (S.bRight) InWeaponNow=OtherHand(InWeaponNow,false);
    const FClip& Main=*Clips[Low>.5 ? 1 : 0];
    const FReader R(Main,S.Phase*Main.Length);
    for (int32 I=0;I<Main.Parts;++I)
    {
        S.bPart[I]=Main.Read(R.Frame,Main.PartColumn(I,3))>.5 && (I==0 || S.bPair);
        if (!S.bPart[I]) continue;
        const FTransform Rests=R.Place(Main.PartColumn(I,0)), Carried=R.Place(Main.PartColumn(I,1))*InWeaponNow;
        FTransform Part=Mix(Rests,Carried,FMath::Clamp(R.Value(Main.PartColumn(I,2))/32000.,0.,1.));
        if (S.bRight) Part=OtherSide(Part);
        Part.SetLocation(Part.GetLocation()/FMath::Max(Size.X,.01));
        S.Part[I]=Part;
    }
    // Thrown along the body, whatever way the weapon points.
    const FVector X=(Pelvis.GetUnitAxis(EAxis::X)*FVector(1.,1.,0.)).GetSafeNormal(), Y=(FVector::UpVector^X).GetSafeNormal();
    const auto Flat=[&](const FVector& V){ return X*V.X+Y*V.Y+FVector::UpVector*V.Z; };
    const FVector Speed=FMath::Lerp(Clips[0]->Speed,Clips[1]->Speed,Low), Spin=FMath::Lerp(Clips[0]->Spin,Clips[1]->Spin,Low);
    S.Speed=Flat(FVector(Sign*Speed.X,Speed.Y,Speed.Z));
    S.Spin=Flat(FVector(Spin.X,Sign*Spin.Y,Sign*Spin.Z));
    return true;
}

bool PryorsReloadClip::Relieve(FRelief& S,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,bool bRaven,bool bHolding,double Dt,FVector2D Under)
{
    FSkeleton B;
    if (!Takes().bValid || !B.Find(Ref,Pose.Num())) return false;
    bool bMoved=false;
    for (int32 I=0;I<2;++I)
    {
        const int32* Arm=B.Arm[I];
        const FRest& Rest=Takes().Rest[bRaven ? 0 : 1][I];
        const FVector Shoulder=Pose[Arm[Upper]].GetLocation(), Elbow=Pose[Arm[Lower]].GetLocation(), Wrist=Pose[Arm[Hand]].GetLocation();
        const double A=(Elbow-Shoulder).Size(), F=(Wrist-Elbow).Size(), Far=(Wrist-Shoulder).Size();
        const FVector Way=(Wrist-Shoulder)/FMath::Max(1.,Far);
        const FVector Out=((Elbow-Shoulder)-Way*((Elbow-Shoulder)|Way)).GetSafeNormal();
        if (A<1. || F<1. || Far<1. || Out.IsNearlyZero()) { S.Share[I]=0.; continue; }
        const auto Turned=[&](int32 Bone){ return (Pose[Arm[Bone]].GetRotation()*Rest.Bone[Bone].Inverse()).GetNormalized(); };
        const FQuat Trunk=Turned(Collar), Palm=Turned(Hand);
        const auto Frame=[](const FVector& X,const FVector& Y){ return FRotationMatrix::MakeFromXZ(X,X^Y).ToQuat(); };
        const FQuat StillU=Frame(Rest.U,Rest.Z).Inverse(), StillF=Frame(Rest.F,Rest.Z).Inverse();
        const double Along=(A*A-F*F+Far*Far)/(2.*Far), Bow=FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
        const double Sign=I ? -1. : 1.;
        // The turns, in degrees and told for the left arm, with the elbow Round from where it is.
        const auto Turns=[&](double Round,double& High,double& Low)
        {
            const FVector Side=FQuat(Way,Round).RotateVector(Out), At=Way*Along+Side*Bow, Hinge=(Side^Way).GetSafeNormal();
            High=Sign*FMath::RadiansToDegrees(About(Trunk.Inverse()*(Frame(At.GetSafeNormal(),Hinge)*StillU),Rest.U));
            Low=Sign*FMath::RadiansToDegrees(About((Frame((Way*Far-At).GetSafeNormal(),Hinge)*StillF).Inverse()*Palm,Rest.F));
        };
        const auto Over=[](double V,double Limit,double Step){ return FMath::Square(FMath::Max(0.,FMath::Abs(V)-Limit)/Step); };
        double High=0., Low=0.;
        Turns(0.,High,Low);
        const double Twist=FMath::Abs(FMath::RadiansToDegrees(About(Turned(Upper).Inverse()*Turned(Lower),Rest.F)));
        // The approved holds stay below all three.
        const double Wrong=FMath::Max3(FMath::SmoothStep(40.,65.,Twist),FMath::SmoothStep(105.,135.,FMath::Abs(High-5.)),FMath::SmoothStep(135.,165.,FMath::Abs(Low)));
        const double Wanted=bHolding ? Wrong : 0.;
        const bool bFresh=S.Share[I]<=0.;
        if (bFresh && Wanted<=0.) continue;
        constexpr int32 Steps=36;
        double Cost[Steps];
        int32 Best=0;
        for (int32 K=0;K<Steps;++K)
        {
            const double Round=FMath::UnwindRadians(2.*UE_DOUBLE_PI*K/Steps);
            Turns(Round,High,Low);
            // An elbow lifted over the shoulder and the hand is no relief, unless the pose had it there.
            const double Lift=(FQuat(Way,Round).RotateVector(Out)*Bow+Way*Along).Z-FMath::Max3(0.,Wrist.Z-Shoulder.Z,Elbow.Z-Shoulder.Z)+Under[I];
            Cost[K]=Over(FMath::Max(0.,Lift),2.,1.5)+Over(Low,70.,12.)+Over(High-10.,48.,14.)+FMath::Square(2.*Bow*FMath::Sin(.5*Round)/3.5);
            // Two sides may be as good: it keeps the one it has.
            if (!bFresh) Cost[K]+=2.*FMath::Square(FMath::UnwindRadians(Round-S.Around[I]));
            if (Cost[K]<Cost[Best]) Best=K;
        }
        const double Before=Cost[(Best+Steps-1)%Steps], Next=Cost[(Best+1)%Steps], Deep=Before-2.*Cost[Best]+Next;
        const double Goal=FMath::UnwindRadians(2.*UE_DOUBLE_PI*(Best+(Deep>1.e-6 ? .5*(Before-Next)/Deep : 0.))/Steps);
        const double Follow=1.-FMath::Exp(-FMath::Max(0.,Dt)/.07);
        S.Around[I]=bFresh ? Goal : FMath::UnwindRadians(S.Around[I]+FMath::UnwindRadians(Goal-S.Around[I])*Follow);
        S.Share[I]=bFresh && Dt<=0. ? Wanted : S.Share[I]+(Wanted-S.Share[I])*Follow;
        if (S.Share[I]<.002) { S.Share[I]=0.; continue; }
        Turns(S.Around[I],High,Low);
        const auto Where=[&](int32 Bone,const FVector& From,const FVector& Line){ return ((Pose[Arm[Bone]].GetLocation()-From)|Line)/Line.SizeSquared(); };
        const double Places[4]={Where(UpperTwist1,Shoulder,Elbow-Shoulder),Where(UpperTwist2,Shoulder,Elbow-Shoulder),
            Where(LowerTwist2,Elbow,Wrist-Elbow),Where(LowerTwist1,Elbow,Wrist-Elbow)};
        bMoved|=Solve(Pose,Ref,Arm,Rest,FTransform(Pose[Arm[Hand]].GetRotation(),Wrist),FQuat(Way,S.Around[I]).RotateVector(Out),Sign*Low,
            Sign*(High-FMath::Clamp(High,-35.,45.)),FVector2D(A,F),Places,S.Share[I],S.Rolls[I],S.Sway[I],bFresh);
    }
    return bMoved;
}

bool PryorsReloadClip::Calm(FCalm& S,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,bool bRaven,double Share,bool bLimited,double Dt)
{
    if (!bLimited && !S.Busy() && Share<=0.) return false;
    FSkeleton B;
    if (!Takes().bValid || !B.Find(Ref,Pose.Num())) return false;
    // Parts of the full reach, radians a second and centimetres.
    constexpr double Free=.93, Most=.98, Pace=5., Unwind=12., Straight=1., Bent=9., Done=.01, Wrung=3.9;
    constexpr double Full=2.*UE_DOUBLE_PI;
    constexpr int32 Bones[6]={Upper,UpperTwist1,UpperTwist2,Lower,LowerTwist2,LowerTwist1};
    const double Part[6]={0.,0.,0.,0.,1./3.,2./3.};
    bool bMoved=false;
    for (int32 I=0;I<2;++I)
    {
        const int32* Arm=B.Arm[I];
        const FRest& Rest=Takes().Rest[bRaven ? 0 : 1][I];
        if (!bLimited && !S.bOn[I] && Share<=0.) continue;
        const auto At=[&](int32 Bone){ return Pose[Arm[Bone]].GetLocation(); };
        const FVector Shoulder=At(Upper), Elbow=At(Lower), Wrist=At(Hand), U=Elbow-Shoulder, F=Wrist-Elbow;
        const double A=U.Size(), C=F.Size(), Far=(Wrist-Shoulder).Size();
        if (A<1. || C<1. || Far<1.) { S.bOn[I]=false; continue; }
        const FVector Way=(Wrist-Shoulder)/Far;
        const auto Across=[&](const FVector& V){ return (V-Way*(V|Way)).GetSafeNormal(1.e-4); };
        // The side of the last frame, carried along with the hand. Quite straight the pose has none of its own.
        const FVector Bow=U-Way*(U|Way), Was=S.bOn[I] ? Across(FQuat::FindBetweenNormals(S.Way[I],Way).RotateVector(S.Side[I])) : FVector::ZeroVector;
        const FVector Out=Bow.Size()>.05 || Was.IsNearlyZero() ? Bow.GetSafeNormal() : Was;
        if (Out.IsNearlyZero()) { S.bOn[I]=false; continue; }

        // The roll of each bone beside an arm that bends to that side, and what the wrist turns against the forearm.
        const auto Frame=[](const FVector& X,const FVector& Y){ return FRotationMatrix::MakeFromXZ(X,X^Y).ToQuat(); };
        const FQuat StillU=Frame(Rest.U,Rest.Z).Inverse(), StillF=Frame(Rest.F,Rest.Z).Inverse();
        const FVector AlongU=U/A, AlongF=F/C, Hinge=Out^Way;
        const FQuat High=Frame(AlongU,Hinge)*StillU, Low=Frame(AlongF,Hinge)*StillF;
        const FQuat Palm=Pose[Arm[Hand]].GetRotation(), PalmTurn=Palm*Rest.Bone[Hand].Inverse();
        double Roll[6];
        for (int32 K=0;K<6;++K)
            Roll[K]=About((Pose[Arm[Bones[K]]].GetRotation()*((K<3 ? High : Low)*Rest.Bone[Bones[K]]).Inverse()).GetNormalized(),K<3 ? AlongU : AlongF);
        const auto WristTurn=[&](const FQuat& Under,const FVector& Axis,double Lowest){ return About((PalmTurn*(FQuat(Axis,Lowest)*Under).Inverse()).GetNormalized(),Axis); };
        double Held=WristTurn(Low,AlongF,Roll[3]);
        // The two bones of the forearm tell which way round the wrist got there. Kept: what they differ from an even share.
        double Even[2]={}, Least=MAX_dbl, Turned=Held;
        for (const double Try:{Held,Held-Full,Held+Full})
        {
            const double One=FMath::UnwindRadians(Roll[4]-Roll[3]-Part[4]*Try), Two=FMath::UnwindRadians(Roll[5]-Roll[3]-Part[5]*Try);
            const double Sum=FMath::Abs(One)+FMath::Abs(Two)+.01*FMath::Abs(Try);
            if (Sum<Least) { Least=Sum; Turned=Try; Even[0]=One; Even[1]=Two; }
        }
        Held=Turned;
        const double Wanted[6]={Roll[0],Roll[1],Roll[2],Roll[3],Even[0],Even[1]};

        double Left=0.;
        bool bBusy=false;
        if (!S.bOn[I])
        {
            S.Slip[I]=0.;
            for (int32 K=0;K<6;++K) S.Roll[I][K]=Wanted[K];
        }
        else
        {
            // Almost straight the pose itself does not know its side, and the arm keeps the one it has.
            const double Trust=bLimited ? FMath::SmoothStep(Straight,Bent,Bow.Size()) : 1., Step=Pace*FMath::Max(0.,Dt)*Trust;
            Left=Was.IsNearlyZero() ? 0. : FMath::Atan2((Out^Was)|Way,Out|Was);
            // Of the two ways round it takes the one that does not lift the elbow over the shoulder, and keeps it.
            const auto Cost=[&](double Round)
            {
                double Top=-1.;
                for (int32 K=1;K<8;++K) Top=FMath::Max(Top,FQuat(Way,Round*K/8.).RotateVector(Out).Z);
                return FMath::Abs(Round)/UE_DOUBLE_PI+3.*FMath::Max(0.,Top-FMath::Max3(.2,Out.Z,Was.Z))-(S.Left[I]*Round>0. && FMath::Abs(S.Left[I])>.5 ? .4 : 0.);
            };
            const double Other=Left-(Left>0. ? Full : -Full);
            if (FMath::Abs(Left)>1. && Cost(Other)<Cost(Left)) Left=Other;
            Left=FMath::FInterpConstantTo(Left,0.,1.,Step);
            bBusy|=FMath::Abs(Left)>Done;
            for (int32 K=0;K<6;++K)
            {
                const double Apart=FMath::UnwindRadians(Wanted[K]-S.Roll[I][K]);
                S.Roll[I][K]+=FMath::Clamp(Apart,-Step,Step);
                bBusy|=FMath::Abs(Apart)>Step+Done;
            }
        }
        const FVector Side=Left!=0. ? FQuat(Way,Left).RotateVector(Out) : Out;

        const double Reach=Far/(A+C), Long=Reach<=Free || Share<=0. ? 1. : 1.+Share*(Reach/(Free+(Most-Free)*(1.-FMath::Exp(-(Reach-Free)/(Most-Free))))-1.);
        const double Along=(Long*Long*(A*A-C*C)+Far*Far)/(2.*Far);
        const FVector NewElbow=Shoulder+Way*Along+Side*FMath::Sqrt(FMath::Max(0.,Long*Long*A*A-Along*Along));
        const FVector NewU=(NewElbow-Shoulder).GetSafeNormal(), NewF=(Wrist-NewElbow).GetSafeNormal(), NewHinge=Side^Way;
        const FQuat NewHigh=Frame(NewU,NewHinge)*StillU, NewLow=Frame(NewF,NewHinge)*StillF;

        // The turn of the wrist goes on from the last frame, and back by the other side before the forearm is wrung.
        double Now=WristTurn(NewLow,NewF,S.Roll[I][3]);
        if (!S.bOn[I]) Now=Held;
        else
        {
            Now+=Full*FMath::RoundToInt((S.Held[I]-Now)/Full);
            double Goal=Now;
            if (!bLimited && !bBusy) Goal=Held+FMath::UnwindRadians(Now-Held);
            else if (FMath::Abs(Now)>FMath::DegreesToRadians(186.)) Goal=Now-(Now>0. ? Full : -Full);
            S.Slip[I]+=Now-Goal;
            Now=Goal;
            S.Slip[I]=FMath::FInterpConstantTo(S.Slip[I],0.,1.,Unwind*FMath::Max(0.,Dt));
            bBusy|=FMath::Abs(S.Slip[I])>Done;
        }
        S.Held[I]=Now;
        S.Way[I]=Way;
        S.Side[I]=Side;
        S.Left[I]=Left;
        const bool bWas=S.bOn[I];
        S.bOn[I]=bLimited || (bWas && bBusy);
        if (Long==1. && (!bWas || (!bLimited && !bBusy))) continue;

        const double Places[6]={0.,((At(UpperTwist1)-Shoulder)|U)/(A*A),((At(UpperTwist2)-Shoulder)|U)/(A*A),0.,
            ((At(LowerTwist2)-Elbow)|F)/(C*C),((At(LowerTwist1)-Elbow)|F)/(C*C)};
        // Never wrung so far that the next layer has to part the two bones.
        const double Shown=FMath::Clamp(Now+S.Slip[I],-Wrung,Wrung);
        FQuat To[6];
        for (int32 K=0;K<6;++K)
        {
            const double Angle=K<4 ? S.Roll[I][K] : S.Roll[I][3]+Part[K]*Shown+S.Roll[I][K];
            const FQuat& Old=K<3 ? High : Low;
            const FQuat& New=K<3 ? NewHigh : NewLow;
            To[K]=(FQuat(K<3 ? NewU : NewF,Angle)*New*(FQuat(K<3 ? AlongU : AlongF,Roll[K])*Old).Inverse()*Pose[Arm[Bones[K]]].GetRotation()).GetNormalized();
        }
        for (int32 K=0;K<6;++K)
        {
            Branch(Pose,Ref,Arm[Bones[K]],To[K]);
            if (K) Shift(Pose,Ref,Arm[Bones[K]],K<3 ? FMath::Lerp(Shoulder,NewElbow,Places[K]) : FMath::Lerp(NewElbow,Wrist,Places[K]));
        }
        Branch(Pose,Ref,Arm[Hand],Palm);
        Shift(Pose,Ref,Arm[Hand],Wrist);
        bMoved=true;
    }
    return bMoved;
}

bool PryorsReloadClip::Steady(FSteady& S,TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,bool bRaven,bool bReloading,double Dt)
{
    FSkeleton B;
    if (!Takes().bValid || !B.Find(Ref,Pose.Num())) return false;
    bool bMoved=false;
    for (int32 I=0;I<2;++I)
    {
        const int32* Arm=B.Arm[I];
        const FRest& Rest=Takes().Rest[bRaven ? 0 : 1][I];
        const FVector Shoulder=Pose[Arm[Upper]].GetLocation(), Elbow=Pose[Arm[Lower]].GetLocation(), Wrist=Pose[Arm[Hand]].GetLocation();
        const FVector Way=(Wrist-Shoulder).GetSafeNormal();
        const auto Across=[&](const FVector& V){ return (V-Way*(V|Way)).GetSafeNormal(1.e-4); };
        const FVector Out=Across(Elbow-Shoulder);
        if (Way.IsNearlyZero() || Out.IsNearlyZero()) { S.Side[I]=FVector::ZeroVector; S.Left[I]=0.; continue; }
        double Left=0.;
        if (Dt>0. && !S.Side[I].IsNearlyZero() && (bReloading || S.Left[I]!=0.))
        {
            // Where the elbow was, carried along with the hand, told from where the pose wants it.
            const FVector Was=Across(FQuat::FindBetweenNormals(S.Way[I],Way).RotateVector(S.Side[I]));
            Left=Was.IsNearlyZero() ? 0. : FMath::Atan2((Out^Was)|Way,Out|Was);
            // Of the two ways round it takes the one that does not lift the elbow over the shoulder, and keeps it.
            const auto Cost=[&](double Round)
            {
                double Top=-1.;
                for (int32 K=1;K<8;++K) Top=FMath::Max(Top,FQuat(Way,Round*K/8.).RotateVector(Out).Z);
                return FMath::Abs(Round)/UE_DOUBLE_PI+3.*FMath::Max(0.,Top-FMath::Max3(.2,Out.Z,Was.Z))-(S.Left[I]*Round>0. && FMath::Abs(S.Left[I])>.5 ? .4 : 0.);
            };
            const double Other=Left-FMath::Sign(Left)*2.*UE_DOUBLE_PI;
            if (FMath::Abs(Left)>1. && Cost(Other)<Cost(Left)) Left=Other;
            Left=FMath::Sign(Left)*FMath::Max(0.,FMath::Abs(Left)-12.*Dt);
            if (FMath::Abs(Left)<.01) Left=0.;
        }
        if (Left!=0.)
        {
            const FQuat Turn(Way,Left), Palm=Pose[Arm[Hand]].GetRotation();
            Branch(Pose,Ref,Arm[Upper],(Turn*Pose[Arm[Upper]].GetRotation()).GetNormalized());
            Branch(Pose,Ref,Arm[Hand],Palm);
            // The hand kept its turn, so the forearm shares the difference.
            const FQuat Under=(Pose[Arm[Lower]].GetRotation()*Rest.Bone[Lower].Inverse()).GetNormalized();
            const FVector F=(Pose[Arm[Hand]].GetLocation()-Pose[Arm[Lower]].GetLocation()).GetSafeNormal();
            double Held=About((Under.Inverse()*Palm*Rest.Bone[Hand].Inverse()).GetNormalized(),Rest.F);
            if (S.Left[I]!=0.) Held+=2.*UE_DOUBLE_PI*FMath::RoundToInt((S.Held[I]-Held)/(2.*UE_DOUBLE_PI));
            if (FMath::Abs(Held)>FMath::DegreesToRadians(186.)) Held-=FMath::Sign(Held)*2.*UE_DOUBLE_PI;
            S.Held[I]=Held;
            const double Share=FMath::SmoothStep(0.,.35,FMath::Abs(Left));
            const auto Give=[&](int32 Bone,double Part)
            {
                const FQuat Even=(FQuat(F,Held*Part)*Under*Rest.Bone[Bone]).GetNormalized();
                Branch(Pose,Ref,Arm[Bone],FQuat::Slerp(Pose[Arm[Bone]].GetRotation(),Even,Share).GetNormalized());
            };
            Give(LowerTwist2,1./3.);
            Give(LowerTwist1,2./3.);
            S.Side[I]=Turn.RotateVector(Out);
            bMoved=true;
        }
        else S.Side[I]=Out;
        S.Way[I]=Way;
        S.Left[I]=Left;
    }
    return bMoved;
}
