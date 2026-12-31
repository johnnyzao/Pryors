#include "PryorsCylinderReload.h"
#include "PryorsWeaponBank.h"
#include "PryorsCharacter.h"
#include "PryorsFpsRules.h"
#include "PryorsSupportGrip.h"
#include "PryorsTrialFit.h"
#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "PryorsCylinderHands.inl"
#include "PryorsCylinderMotion.inl"

namespace PryorsCylinderReload
{
    // Seconds: a cut gesture, one cut by a shot, and one seen late.
    constexpr float LetGo=.14f, Taken=.08f, Enter=.1f;
    constexpr double Life=3.5, Fade=.3, Near=3000.;

    // The bones of the gesture in one skeleton. Both bodies are kept, a match shows them together.
    struct FRig
    {
        TWeakObjectPtr<const USkeletalMesh> Mesh;
        PryorsCylinderMotion::FBones Bones;
        TArray<bool> Upper;
        int32 Num=0;
        bool bValid=false;
    };
    TSharedPtr<FRig> Build(const FReferenceSkeleton& Ref)
    {
        auto Rig=MakeShared<FRig>();
        auto& B=Rig->Bones;
        Rig->Num=Ref.GetNum();
        bool bAll=true;
        const auto Find=[&](const FString& Name)
        {
            const int32 At=Ref.FindBoneIndex(FName(*Name));
            bAll=bAll && At!=INDEX_NONE;
            return At;
        };
        B.Parent.SetNum(Rig->Num);
        for (int32 I=0;I<Rig->Num;++I) B.Parent[I]=Ref.GetParentIndex(I);
        B.Pelvis=Find(TEXT("pelvis"));
        for (int32 I=0;I<3;++I) B.Spine[I]=Find(FString::Printf(TEXT("spine_%02d"),I+2));
        for (int32 I=0;I<2;++I) B.Neck[I]=Find(FString::Printf(TEXT("neck_%02d"),I+1));
        B.Head=Find(TEXT("head"));
        for (int32 S=0;S<2;++S)
        {
            const TCHAR* Side=S ? TEXT("_r") : TEXT("_l");
            B.Upper[S]=Find(FString(TEXT("upperarm"))+Side);
            B.Lower[S]=Find(FString(TEXT("lowerarm"))+Side);
            B.Hand[S]=Find(FString(TEXT("hand"))+Side);
            for (int32 I=0;I<PryorsCylinderHands::Joints;++I) B.Finger[S][I]=Find(FString(PryorsCylinderHands::Names[I])+Side);
        }
        if (!bAll)
        {
            UE_LOG(LogTemp,Error,TEXT("Cylinder reload: the skeleton misses bones of the gesture"));
            return Rig;
        }
        for (int32 S=0;S<2;++S)
        {
            const FQuat Rest=Ref.GetRefBonePose()[B.Hand[S]].GetRotation();
            B.Rest[S]=FMath::RadiansToDegrees(2.*FMath::Atan2(Rest.X,Rest.W));
        }
        B.PelvisRest=FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,B.Pelvis).GetRotation();
        Rig->Upper.Init(false,Rig->Num);
        for (int32 I=B.Spine[0];I<Rig->Num;++I) Rig->Upper[I]=I==B.Spine[0] || (B.Parent[I]>=0 && Rig->Upper[B.Parent[I]]);
        Rig->bValid=true;
        return Rig;
    }
    const FRig& RigOf(const USkeletalMesh* Mesh,const FReferenceSkeleton& Ref)
    {
        static TArray<TSharedPtr<FRig>> Known;
        Known.RemoveAll([](const TSharedPtr<FRig>& Rig){ return !Rig->Mesh.IsValid(); });
        for (const auto& Rig:Known) if (Rig->Mesh.Get()==Mesh && Rig->Num==Ref.GetNum()) return *Rig;
        Known.Add(Build(Ref));
        Known.Last()->Mesh=Mesh;
        return *Known.Last();
    }
    FTransform Of(const PryorsCylinderMotion::FPlace& In) { return FTransform(In.Q,In.P); }
}

using namespace PryorsCylinderReload;

bool FPryorsCylinder::Loads(int32 Design) { return Design==PryorsTrialFit::R38; }

FPryorsCylinder::~FPryorsCylinder()
{
    if (Ticker.IsValid()) FTSTicker::GetCoreTicker().RemoveTicker(Ticker);
}

void FPryorsCylinder::Show(UStaticMeshComponent& Weapon,UStaticMeshComponent& InDrum,UStaticMeshComponent& InRounds)
{
    if (bShown) return;
    bShown=true;
    Drum=&InDrum;
    Rounds=&InRounds;
    InDrum.SetRelativeTransform(FTransform::Identity);
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/R38/SM_R38_Case"));
    for (FSpent& Case:Spent)
    {
        auto* Part=Case.Part.Get();
        if (!Part)
        {
            Part=NewObject<UStaticMeshComponent>(Weapon.GetOwner());
            Part->SetupAttachment(&Weapon);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetHiddenInGame(true);
            Part->SetStaticMesh(Mesh);
            Part->RegisterComponent();
            Case.Part=Part;
        }
        if (Weapon.GetNumOverrideMaterials()>0) Part->SetMaterial(0,Weapon.GetMaterial(0));
        else Part->EmptyOverrideMaterials();
        Part->SetAbsolute(false,false,false);
        Part->SetRelativeScale3D(FVector::OneVector);
        Part->SetHiddenInGame(true);
        Case.Start=-1.;
        Case.bGone=false;
        Case.bHeard=false;
    }
}

void FPryorsCylinder::Hide()
{
    if (!bShown) return;
    bShown=false;
    // The ones already in the air finish their fall.
    for (FSpent& Case:Spent) if (Case.Start<0. && Case.Part.IsValid()) Case.Part->SetHiddenInGame(true);
}

void FPryorsCylinder::Carry(const FTransform& Six)
{
    auto* Part=Rounds.Get();
    if (!bShown || !Part) return;
    Part->SetRelativeTransform(Six);
    if (Part->bHiddenInGame) Part->SetHiddenInGame(false);
}

TConstArrayView<FTransform> FPryorsCylinder::Under(TConstArrayView<FTransform> Displayed) const
{
    return Covered && Covered+1==GFrameCounter && Below.Num()==Displayed.Num() ? TConstArrayView<FTransform>(Below) : Displayed;
}

void FPryorsCylinder::Apply(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,APryorsCharacter& Runner,const FHold& Hold)
{
    using namespace PryorsCylinderMotion;
    const double Now=Runner.Clock(), Until=Runner.ReloadUntil, Seconds=PryorsFps::ReloadSeconds(PryorsTrialFit::R38,Runner.WeaponLevel());
    const bool bOn=Hold.bHeld && Hold.Weapon && Loads(Runner.DesignIndex()) && Until>Now;
    if (!bOn && Phase<0.) return;
    const FRig& Rig=RigOf(Runner.GetMesh()->GetSkeletalMeshAsset(),Ref);
    if (!Rig.bValid || Pose.Num()!=Rig.Num) return;
    const FBones& B=Rig.Bones;
    if (bOn)
    {
        const double U=FMath::Clamp(1.-(Until-Now)/Seconds,0.,1.);
        // The server may correct the end by a few frames. That is the same reload.
        if (Phase<0. || FMath::Abs(Until-Seen)>.3)
        {
            Share=U<.03 ? 1.f : 0.f;
            Pull=0.;
        }
        Seen=Until;
        Phase=U;
        Share=FMath::Min(1.f,Share+Hold.Dt/Enter);
    }
    else
    {
        const bool bShot=Now-Runner.ShownShotAt()<.3;
        Share-=Hold.Dt/(bShot ? Taken : LetGo);
        if (Phase>.97 || Share<=0.f || Last.Num()!=Rig.Num)
        {
            Phase=-1.;
            Share=0.f;
            return;
        }
    }
    // The firing hand, and where the weapon is in it. After the gesture the hands may already be on something else.
    const bool bPlaced=Hold.Weapon && Hold.Weapon->GetAttachParent()==Runner.GetMesh() && Hold.Weapon->GetAttachSocketName()==NAME_None;
    if (bOn) bLeft=Hold.Mirror>.5;
    const int32 Fire=B.Hand[bLeft ? 0 : 1];
    const FTransform Live=bPlaced ? Hold.Weapon->GetRelativeTransform() : FTransform::Identity;
    const FTransform InHand=FTransform(Live.GetRotation(),Live.GetLocation()).GetRelativeTransform(FTransform(Pose[Fire].GetRotation(),Pose[Fire].GetLocation()));
    FShown Shown;
    if (bOn)
    {
        if (!bPlaced) return;
        // The motion is told along the facing of the body.
        const FQuat Facing(FVector::UpVector,FMath::DegreesToRadians(Hold.Turned)), Back=Facing.Inverse();
        FBody Body{B};
        Body.P.SetNum(Rig.Num);
        Body.Q.SetNum(Rig.Num);
        for (int32 I=0;I<Rig.Num;++I)
        {
            Body.P[I]=Back.RotateVector(Pose[I].GetLocation());
            Body.Q[I]=(Back*Pose[I].GetRotation()).GetNormalized();
        }
        const FPlace Gun{Back.RotateVector(Live.GetLocation()),(Back*Live.GetRotation()).GetNormalized()};
        Shown=PryorsCylinderMotion::Pose(Body,Gun,{Phase,FMath::Clamp(Hold.Aim,0.,1.),FMath::Clamp(Hold.Low,0.,1.),bLeft,Hold.bRaven});
        Last.SetNum(Rig.Num);
        for (int32 I=0;I<Rig.Num;++I) Last[I]=Rig.Upper[I] ? Body.Local(I) : FQuat::Identity;
    }
    // Joint by joint, so nothing changes length while it comes or goes.
    const double Whole=FMath::SmoothStep(0.,1.,double(Share))*(bOn ? FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*Hold.Mirror)) : 1.);
    Below=Pose;
    Covered=GFrameCounter;
    const TArray<FTransform>& Was=Below;
    for (int32 I=B.Spine[0];I<Rig.Num;++I)
    {
        if (!Rig.Upper[I]) continue;
        const int32 P=B.Parent[I];
        const FQuat Then=(Was[P].GetRotation().Inverse()*Was[I].GetRotation()).GetNormalized();
        Pose[I].SetLocation(Pose[P].GetLocation()+Pose[P].GetRotation().RotateVector(Was[P].GetRotation().UnrotateVector(Was[I].GetLocation()-Was[P].GetLocation())));
        Pose[I].SetRotation((Pose[P].GetRotation()*FQuat::Slerp(Then,Last[I],Whole)).GetNormalized());
    }
    // The forearm shares the turn of the new wrists.
    for (const bool bRight:{false,true}) PryorsSupportGrip::Forearm(Pose,Ref,Whole,bRight);
    if (bPlaced)
    {
        const FTransform Moved=InHand*FTransform(Pose[Fire].GetRotation(),Pose[Fire].GetLocation());
        Hold.Weapon->SetRelativeLocationAndRotation(Moved.GetLocation(),Moved.GetRotation());
    }
    const bool bParts=bOn && bShown && Drum.IsValid() && Rounds.IsValid() && Drum->GetAttachParent()==Hold.Weapon;
    if (bParts)
    {
        Drum->SetRelativeTransform(Of(Swing(Shown.Degrees)));
        Rounds->SetHiddenInGame(!Shown.bRounds);
        if (Shown.bRounds) Rounds->SetRelativeTransform(Of(Shown.Weapon.Inverse()*Shown.Rounds));
        Cases(Runner,*Hold.Weapon,Phase,Seconds,Shown.Degrees);
    }
#if !UE_BUILD_SHIPPING
    static const bool bProbe=FParse::Param(FCommandLine::Get(),TEXT("PryorsCylinderProbe"));
    if (bProbe && bOn)
    {
        const FVector Rims=bParts ? Drum->GetComponentTransform().TransformPosition(FVector(Rear,0,AxisZ)) : FVector::ZeroVector;
        const FVector Six=bParts ? Rounds->GetComponentLocation() : FVector::ZeroVector;
        const FTransform Grip=Hold.Weapon->GetRelativeTransform().GetRelativeTransform(FTransform(Pose[Fire].GetRotation(),Pose[Fire].GetLocation()));
        int32 Air=0;
        for (const FSpent& Case:Spent) Air+=Case.Start>=0.;
        UE_LOG(LogTemp,Display,TEXT("CYLINDER who=%s local=%d role=%d now=%.4f u=%.4f share=%.3f left=%d raven=%d aim=%.2f low=%.2f mirror=%.2f deg=%.2f rounds=%d seat=%.3f air=%d parts=%d ammo=%d miss=%.3f/%.3f grip=%.4f gun=%.2f,%.2f,%.2f"),
            *Runner.GetName(),int32(Runner.IsLocallyControlled()),int32(Runner.GetLocalRole()),Now,Phase,Share,int32(bLeft),int32(Hold.bRaven),Hold.Aim,Hold.Low,Hold.Mirror,
            Shown.Degrees,int32(Shown.bRounds),(Six-Rims).Size(),Air,int32(bParts),Runner.Ammo(),Shown.Miss[0],Shown.Miss[1],
            (Grip.GetLocation()-InHand.GetLocation()).Size()+Grip.GetRotation().AngularDistance(InHand.GetRotation()),
            Hold.Weapon->GetRelativeLocation().X,Hold.Weapon->GetRelativeLocation().Y,Hold.Weapon->GetRelativeLocation().Z);
    }
#endif
}

void FPryorsCylinder::Cases(APryorsCharacter& Runner,UStaticMeshComponent& Weapon,double U,double Seconds,double Degrees)
{
    using namespace PryorsCylinderMotion;
    const UWorld* World=Runner.GetWorld();
    const auto* Viewer=World->GetFirstPlayerController();
    FVector Eye=Weapon.GetComponentLocation();
    FRotator Gaze;
    if (Viewer) Viewer->GetPlayerViewPoint(Eye,Gaze);
    const bool bNear=FVector::DistSquared(Eye,Weapon.GetComponentLocation())<FMath::Square(Near);
    const FTransform Gun=Weapon.GetComponentTransform(), Out=Of(Swing(Degrees));
    const FVector Ahead=Gun.GetRotation().GetAxisX();
    // How steep the chambers are when the first one lets go.
    if (Pull<=0. && U>=EmptyFrom) Pull=FMath::Max(150.,981.*FMath::Max(0.,Ahead.Z));
    for (int32 I=0;I<UE_ARRAY_COUNT(Spent);++I)
    {
        FSpent& Case=Spent[I];
        auto* Part=Case.Part.Get();
        if (!Part || Case.bGone || Case.Start>=0.) continue;
        const double Since=(U-Leaves(I))*Seconds, Way=Pull>0. ? FMath::Sqrt(6./Pull) : 1.;
        const double Slid=Since>0. ? FMath::Min(3.,.5*Pull*Since*Since) : 0.;
        const FTransform At=FTransform(FQuat::Identity,CaseAt(I)-FVector(Slid,0,0))*Out;
        if (Since<Way)
        {
            Part->SetRelativeTransform(At);
            Part->SetHiddenInGame(!bNear);
            continue;
        }
        // Far away, or seen so late that it is already on the ground.
        if (!bNear || Since>Way+.35)
        {
            Case.bGone=true;
            Part->SetHiddenInGame(true);
            continue;
        }
        const FTransform Loose=At*FTransform(Gun.GetRotation(),Gun.GetLocation());
        const FQuat Level(FVector::UpVector,FMath::DegreesToRadians(Runner.GetActorRotation().Yaw));
        // Clear of the thigh and of the hand, one by one: ahead of the body and to the side of the free hand, in cm/s.
        static constexpr double Onward[]={-10.,10.,10.,20.,60.,50.}, Aside[]={20.,-10.,0.,0.,0.,30.};
        Case.Runner=&Runner;
        Case.At=Loose.GetLocation();
        Case.Turn=Loose.GetRotation();
        Case.Speed=Loose.GetRotation().GetAxisX()*(-Pull*Way)+Runner.GetVelocity()+
            Level.RotateVector(FVector(Onward[I],bLeft ? Aside[I] : -Aside[I],0.));
        Case.Axis=Level.RotateVector(FVector(.4*(I-2),1.,0.)).GetSafeNormal();
        Case.Spin=(I%2 ? 1. : -1.)*(260.+I*70.);
        Case.Start=World->GetTimeSeconds()-(Since-Way);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(CylinderCase),false,&Runner);
        FHitResult Hit;
        const bool bFloor=World->LineTraceSingleByChannel(Hit,Case.At,Case.At-FVector(0,0,400),ECC_Visibility,Query);
        Case.Floor=bFloor ? Hit.ImpactPoint.Z+.5 : Case.At.Z-400.;
        Part->SetAbsolute(true,true,true);
        Part->SetHiddenInGame(false);
        Place(Case,I,Since-Way);
        if (!Ticker.IsValid()) Ticker=FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateRaw(this,&FPryorsCylinder::Fall));
    }
}

void FPryorsCylinder::Place(FSpent& Case,int32 Index,double Age)
{
    auto* Part=Case.Part.Get();
    if (!Part) return;
    constexpr double G=981.;
    const double Hit=(Case.Speed.Z+FMath::Sqrt(FMath::Max(0.,Case.Speed.Z*Case.Speed.Z+2.*G*(Case.At.Z-Case.Floor))))/G;
    const double Air=FMath::Min(Age,Hit), After=FMath::Max(0.,Age-Hit), Along=Air+.12*(1.-FMath::Exp(-After*6.));
    if (!Case.bHeard && Age>=Hit)
    {
        Case.bHeard=true;
        PryorsWeaponBank::Land(Case.Runner.Get(),PryorsTrialFit::R38,FVector(Case.At.X,Case.At.Y,Case.Floor));
    }
    FVector At=Case.At+Case.Speed*Along;
    At.Z=After>0. ? Case.Floor+7.*FMath::Abs(FMath::Sin(After*13.))*FMath::Exp(-After*8.) : Case.At.Z+Case.Speed.Z*Age-.5*G*Age*Age;
    // It tumbles in the air and settles on its side.
    const FQuat Tumble=(FQuat(Case.Axis,FMath::DegreesToRadians(Case.Spin*Air))*Case.Turn).GetNormalized();
    const FQuat Lies(FVector::UpVector,FMath::DegreesToRadians(Index*67.));
    const double Size=FMath::Clamp((Life-Age)/Fade,.01,1.);
    Part->SetWorldTransform(FTransform(FQuat::Slerp(Tumble,Lies,PryorsCylinderMotion::Ease(0.,.18,After)).GetNormalized(),At,FVector(Size)));
}

bool FPryorsCylinder::Fall(float)
{
    bool bLive=false;
    for (int32 I=0;I<UE_ARRAY_COUNT(Spent);++I)
    {
        FSpent& Case=Spent[I];
        auto* Part=Case.Part.Get();
        if (Case.Start<0. || Case.bGone) continue;
        const UWorld* World=Part ? Part->GetWorld() : nullptr;
        const double Age=World ? World->GetTimeSeconds()-Case.Start : Life;
        if (Age>=Life)
        {
            Case.bGone=true;
            if (Part) Part->SetHiddenInGame(true);
            continue;
        }
        bLive=true;
        Place(Case,I,Age);
    }
    if (!bLive) Ticker.Reset();
    return bLive;
}
