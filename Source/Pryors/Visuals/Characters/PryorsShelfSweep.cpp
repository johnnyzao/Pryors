#include "PryorsShelfSweep.h"
#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "PryorsFieldCache.h"
#include "PryorsSfx.h"
#include "AnimationRuntime.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include <cmath>
#include "PryorsDragSolver.inl"

using namespace PryorsSweepMotion;

struct FPryorsShelfSweep
{
    struct FObject
    {
        TWeakObjectPtr<UStaticMeshComponent> Part;
        FTransform Home;
        // A pile only. What flies, and where the palm was as the object got there.
        TWeakObjectPtr<UStaticMesh> Mesh;
        TWeakObjectPtr<UStaticMeshComponent> Flying;
        TOptional<FVector> Met;
    };
    TWeakObjectPtr<APryorsFieldCache> Shelf;
    TArray<uint8> Places;
    TArray<FObject> Objects;
    FPlan Plan;
    // A pile instead of a shelf.
    bool bPile=false;
    FDragPlan Drag;
    FQuat Open[15];
    // Components that carry the loot that has none of its own. Each is used again once its object is in the backpack.
    TArray<TWeakObjectPtr<UStaticMeshComponent>> Spare;
    TWeakObjectPtr<UAudioComponent> Rustle;
    double Heard=0;
    // Objects already inside the sack.
    int32 Taken=0;
    float Crouch=0;
    bool bMirror=false;
};

namespace
{
    struct FBones { FRig Rig; int32 Foot=INDEX_NONE; };

    const FBones* BonesOf(const USkeletalMesh& Mesh)
    {
        static TMap<TWeakObjectPtr<const USkeletalMesh>,FBones> Known;
        const auto& Ref=Mesh.GetRefSkeleton();
        FBones* Bones=Known.Find(&Mesh);
        if (!Bones || Bones->Rig.Parent.Num()!=Ref.GetNum())
        {
            for (auto It=Known.CreateIterator();It;++It) if (!It.Key().IsValid()) It.RemoveCurrent();
            Bones=&Known.Add(&Mesh,FBones());
            auto& Rig=Bones->Rig;
            for (int32 Bone=0;Bone<Ref.GetNum();++Bone)
            {
                FString Name=Ref.GetBoneName(Bone).ToString();
                if (Name.EndsWith(TEXT("_l"),ESearchCase::CaseSensitive)) Name=Name.LeftChop(2)+TEXT("_r");
                else if (Name.EndsWith(TEXT("_r"),ESearchCase::CaseSensitive)) Name=Name.LeftChop(2)+TEXT("_l");
                const int32 Other=Ref.FindBoneIndex(FName(*Name));
                Rig.Parent.Add(Ref.GetParentIndex(Bone));
                Rig.Partner.Add(Other==INDEX_NONE ? Bone : Other);
                Rig.Ref.Add(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Bone).GetRotation());
            }
            Rig.Build([&Ref](const TCHAR* Name){ return Ref.FindBoneIndex(FName(Name)); });
            Bones->Foot=Ref.FindBoneIndex(TEXT("foot_l"));
            Rig.bValid=Rig.bValid && Bones->Foot!=INDEX_NONE && Rig.Partner[Rig.Thigh]!=Rig.Thigh && Rig.Partner[Rig.Calf]!=Rig.Calf &&
                Rig.Partner[Bones->Foot]!=Bones->Foot;
            if (!Rig.bValid) UE_LOG(LogTemp,Error,TEXT("ShelfSweep: %s misses bones of the gesture"),*Mesh.GetName());
        }
        return Bones->Rig.bValid ? Bones : nullptr;
    }

    // Between the component and the space of the solver, where the body looks ahead and the left hand is free.
    struct FView
    {
        const FBones* Bones=nullptr;
        const FGrip* Grip=nullptr;
        FQuat Facing=FQuat::Identity;
        bool bMirror=false;
        FPose Solved;

        FView(TArrayView<const FTransform> Pose,const APryorsCharacter& Runner,double Turned,bool bInMirror) :
            Facing(FVector::UpVector,FMath::DegreesToRadians(Turned)),bMirror(bInMirror)
        {
            const auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh());
            const auto* Mesh=Body ? Body->GetSkeletalMeshAsset() : nullptr;
            Bones=Mesh ? BonesOf(*Mesh) : nullptr;
            if (!Bones || Bones->Rig.Parent.Num()!=Pose.Num()) { Bones=nullptr; return; }
            Grip=&Grips[Body->Throw.bHush ? 1 : 0];
            const FQuat Ahead=Facing.Inverse();
            Solved.P.SetNum(Pose.Num());
            Solved.Q.SetNum(Pose.Num());
            for (int32 I=0;I<Pose.Num();++I)
            {
                Solved.P[I]=Ahead.RotateVector(Pose[I].GetLocation());
                Solved.Q[I]=(Ahead*Pose[I].GetRotation()).GetNormalized();
            }
            if (bMirror) Bones->Rig.Flip(Solved);
        }
        FVector In(const FVector& P) const
        {
            const FVector V=Facing.UnrotateVector(P);
            return FVector(bMirror ? -V.X : V.X,V.Y,V.Z);
        }
        FVector Out(const FVector& P) const { return Facing.RotateVector(FVector(bMirror ? -P.X : P.X,P.Y,P.Z)); }
        FQuat Out(const FQuat& Q) const { return (Facing*(bMirror ? FRig::Flat(Q) : Q)).GetNormalized(); }
    };
}

TSharedPtr<FPryorsShelfSweep> PryorsShelfSweep::Make(APryorsCharacter& Runner,APryorsFieldCache& Shelf,const TArray<uint8>& Places,double Wait)
{
    if (Places.Num()<2) return nullptr;
    auto Sweep=MakeShared<FPryorsShelfSweep>();
    Sweep->Shelf=&Shelf;
    Sweep->Places=Places;
    // A little longer than the gesture, in case the runner disappears halfway.
    Shelf.Lend(Places,Wait+Clip+PryorsLootReveal::SweepGap(Places.Num())*(Places.Num()-1)+.5);
    return Sweep;
}

TSharedPtr<FPryorsShelfSweep> PryorsShelfSweep::MakePile(TArray<FPryorsPileItem> Items,APryorsFieldCache* Shelf,const TArray<uint8>& Places)
{
    if (Items.Num()<2) return nullptr;
    auto Sweep=MakeShared<FPryorsShelfSweep>();
    Sweep->bPile=true;
    Sweep->Shelf=Shelf;
    Sweep->Places=Places;
    for (const auto& Item:Items)
    {
        auto& Object=Sweep->Objects.AddDefaulted_GetRef();
        Object.Mesh=Item.Mesh;
        Object.Part=Item.Part;
        Object.Home=Item.Home;
    }
    if (Shelf) Shelf->Lend(Places,Clip+PryorsLootReveal::DragSpan(Items.Num())+.5);
    return Sweep;
}
bool PryorsShelfSweep::IsPile(const FPryorsShelfSweep& Sweep) { return Sweep.bPile; }
void PryorsShelfSweep::Open(FPryorsShelfSweep& Sweep,TFunctionRef<FQuat(FName)> Turn)
{
    for (int32 I=0;I<15;++I) Sweep.Open[I]=Turn(FName(PryorsDrinkMotion::Fingers[I]));
}

void PryorsShelfSweep::Begin(FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,bool bMirror)
{
    if (Sweep.bPile)
    {
        Sweep.bMirror=bMirror;
        Sweep.Crouch=Runner.bIsCrouched ? 1.f : 0.f;
        Sweep.Heard=0;
        const FTransform Body=Runner.GetMesh()->GetComponentTransform();
        TArray<FVector> Spots;
        for (const auto& Object:Sweep.Objects)
        {
            FVector Spot=Body.InverseTransformPosition(Object.Home.GetLocation());
            if (bMirror) Spot.X=-Spot.X;
            Spots.Add(Spot);
        }
        // Table and cart top, with the thickness of one layer of loot.
        Sweep.Drag.Bake(Spots,Sweep.Shelf.IsValid() ? 90. : 82.6);
        Sweep.Plan=Sweep.Drag.Pace;
        return;
    }
    Sweep.bMirror=bMirror;
    Sweep.Crouch=Runner.bIsCrouched ? 1.f : 0.f;
    Sweep.Taken=0;
    Sweep.Objects.Reset();
    TArray<FSpot> Spots;
    const auto* Shelf=Sweep.Shelf.Get();
    const FTransform Body=Runner.GetMesh()->GetComponentTransform();
    for (const uint8 Place:Sweep.Places)
    {
        FSpot& Spot=Spots.AddDefaulted_GetRef();
        auto& Object=Sweep.Objects.AddDefaulted_GetRef();
        if (!Shelf) continue;
        Spot.X=Shelf->ShelfSide(Place)*(bMirror ? -1. : 1.);
        Spot.Z=Body.InverseTransformPosition(Shelf->ShelfFoot(Place)).Z;
        Object.Part=Shelf->ShownPart(Place);
        if (const auto* Part=Object.Part.Get()) Object.Home=Part->GetComponentTransform();
    }
    Sweep.Plan.Bake(Spots);
}

namespace
{
    // The bed starts as the hand arrives and dies away with the drag. The close is heard as the backpack takes the last one.
    constexpr double RustleAt=.33, RustleFade=.22;
    void Cue(FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,double T)
    {
        const double Was=Sweep.Heard;
        Sweep.Heard=T;
        if (!Runner.IsLocallyControlled() || Runner.IsBot() || !PryorsSfx::CanPlay(Runner.GetWorld())) return;
        const auto Crossed=[Was,T](double At) { return Was<At && T>=At; };
        const bool bGold=Sweep.Shelf.IsValid();
        const auto Play=[&](const TCHAR* Name,float Gain) -> UAudioComponent*
        {
            auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Audio/LootDrag/%s.%s"),Name,Name));
            if (!Wave) return nullptr;
            PryorsSfx::Route(Wave);
            return UGameplayStatics::SpawnSound2D(&Runner,Wave,Gain);
        };
        const double Finish=Sweep.Plan.Turnaround();
        // Between -30 and -23 dB for the bed and -21 dB for the close, under the inventory click.
        if (Crossed(RustleAt)) Sweep.Rustle=Play(bGold ? TEXT("LootDrag_Gold") : TEXT("LootDrag_Notes"),.13f);
        if (auto* Rustle=Sweep.Rustle.Get(); Rustle && Crossed(Finish+.35-RustleFade)) Rustle->FadeOut(float(RustleFade),0.f);
        // The peak is .12 s into the file.
        if (Crossed(Finish+Inside-Arrive-.12)) Play(bGold ? TEXT("LootDrag_Gold_Close") : TEXT("LootDrag_Notes_Close"),.14f);
    }

    // When object I is inside the backpack. The last one goes with the hand.
    double GoneAt(const FPryorsShelfSweep& Sweep,int32 I)
    {
        return I==Sweep.Objects.Num()-1 ? Sweep.Plan.Turnaround()+Inside-Arrive : Sweep.Plan.LeaveAt(I)+AirTime;
    }
    void TendPile(FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,double T)
    {
        Cue(Sweep,Runner,T);
        for (;Sweep.Objects.IsValidIndex(Sweep.Taken) && T>=GoneAt(Sweep,Sweep.Taken);++Sweep.Taken)
        {
            auto& Object=Sweep.Objects[Sweep.Taken];
            if (auto* Part=Object.Flying.Get()) Part->SetVisibility(false);
            else if (auto* Own=Object.Part.Get()) Own->SetVisibility(false);
            Object.Flying.Reset();
        }
    }
    // A component that flies. At most nine are alive, however large the pile.
    UStaticMeshComponent* Lift(FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,FPryorsShelfSweep::FObject& Object)
    {
        if (auto* Flying=Object.Flying.Get()) return Flying;
        auto* Mesh=Object.Mesh.Get();
        if (auto* Own=Object.Part.Get()) return Own;
        if (!Mesh) return nullptr;
        UStaticMeshComponent* Part=nullptr;
        for (const auto& Each:Sweep.Spare)
            if (auto* Free=Each.Get(); Free && !Free->GetVisibleFlag()) { Part=Free; break; }
        if (!Part)
        {
            Part=NewObject<UStaticMeshComponent>(const_cast<APryorsCharacter*>(&Runner));
            Part->SetMobility(EComponentMobility::Movable);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetUsingAbsoluteLocation(true);
            Part->SetUsingAbsoluteRotation(true);
            Part->SetUsingAbsoluteScale(true);
            Part->SetupAttachment(Runner.GetMesh());
            Part->SetStaticMesh(Mesh);
            Part->RegisterComponent();
            Sweep.Spare.Add(Part);
        }
        else if (Part->GetStaticMesh()!=Mesh) Part->SetStaticMesh(Mesh);
        Part->SetVisibility(true);
        Object.Flying=Part;
        return Part;
    }
}

double PryorsShelfSweep::Seconds(const FPryorsShelfSweep& Sweep) { return Sweep.Plan.Seconds(); }
double PryorsShelfSweep::ClipTime(const FPryorsShelfSweep& Sweep,double T) { return Sweep.Plan.ClipTime(T); }

void PryorsShelfSweep::Tend(FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,double T,float Dt)
{
    Sweep.Crouch=FMath::FInterpConstantTo(Sweep.Crouch,Runner.bIsCrouched ? 1.f : 0.f,Dt,5.f);
    if (Sweep.bPile)
    {
        TendPile(Sweep,Runner,T);
        return;
    }
    if (!Sweep.Shelf.IsValid()) return;
    for (;Sweep.Objects.IsValidIndex(Sweep.Taken) && T>=Sweep.Plan.LeaveAt(Sweep.Taken)+Fly;++Sweep.Taken)
        if (auto* Part=Sweep.Objects[Sweep.Taken].Part.Get()) Part->SetVisibility(false);
}

void PryorsShelfSweep::GiveBack(FPryorsShelfSweep& Sweep)
{
    for (const auto& Each:Sweep.Spare) if (auto* Part=Each.Get()) Part->DestroyComponent();
    Sweep.Spare.Reset();
    if (auto* Rustle=Sweep.Rustle.Get()) Rustle->FadeOut(.15f,0.f);
    Sweep.Rustle.Reset();
    if (auto* Shelf=Sweep.Shelf.Get()) Shelf->Return();
    Sweep.Shelf.Reset();
    Sweep.Objects.Reset();
}

void PryorsShelfSweep::Apply(TArrayView<FTransform> Pose,const FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,double T,double Turned,double Weight)
{
    FView View(Pose,Runner,Turned,Sweep.bMirror);
    if (!View.Bones || Weight<=0.) return;
    const FRig& Rig=View.Bones->Rig;
    if (Sweep.bPile) FDrag(Rig,View.Bones->Foot,*View.Grip,Sweep.Open,View.Solved,Sweep.Drag,T,Sweep.Crouch,Runner.Loot.Legs).Run(Weight);
    else FSweep(Rig,View.Bones->Foot,*View.Grip,View.Solved,Sweep.Plan,T,Sweep.Crouch,Runner.Loot.Legs).Run(Weight);
    if (Sweep.bMirror) Rig.Flip(View.Solved);
    for (int32 I=Rig.Pelvis;I<Pose.Num();++I)
    {
        Pose[I].SetLocation(View.Facing.RotateVector(View.Solved.P[I]));
        Pose[I].SetRotation((View.Facing*View.Solved.Q[I]).GetNormalized());
    }
}

void PryorsShelfSweep::Place(TArrayView<const FTransform> Pose,const FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,
    double T,double Turned,const FVector& Flight,UStaticMeshComponent& Sack)
{
    FView View(Pose,Runner,Turned,Sweep.bMirror);
    if (!View.Bones) return;
    const FSweep Solver(View.Bones->Rig,View.Bones->Foot,*View.Grip,View.Solved,Sweep.Plan,T,Sweep.Crouch,Runner.Loot.Legs);
    const FSack Held=Solver.Sack(View.In(Flight));
    // The mesh starts at the mouth, so growing never moves it in the hand.
    Sack.SetRelativeTransform(FTransform(View.Out(Held.At.Q),View.Out(Held.At.P),Held.Scale.ComponentMax(FVector(.01))));

    const FTransform World=Runner.GetMesh()->GetComponentTransform();
    const FVector Mouth=Solver.Mouth();
    for (int32 I=Sweep.Taken;I<Sweep.Objects.Num();++I)
    {
        const double U=(T-Sweep.Plan.LeaveAt(I))/Fly;
        if (U<=0.) break;
        auto* Part=Sweep.Objects[I].Part.Get();
        const UStaticMesh* Mesh=Part ? Part->GetStaticMesh().Get() : nullptr;
        if (!Mesh || U>=1.) continue;
        const FTransform& Home=Sweep.Objects[I].Home;
        const FVector Middle=Mesh->GetBoundingBox().GetCenter();
        const FVector From=View.In(World.InverseTransformPosition(Home.TransformPosition(Middle)));
        const FVector Centre=World.TransformPosition(View.Out(Hop(From,Mouth,U)));
        // Everything ends smaller than the mouth of the sack. A whole row of decoration goes straight in, without turning.
        const double Long=(Mesh->GetBoundingBox().GetSize()*Home.GetScale3D()).GetMax();
        const double Spin=Long>45. ? 0. : Sweep.bMirror ? -70. : 70.;
        const FQuat Turn=FQuat(FVector::UpVector,FMath::DegreesToRadians(Spin*U))*Home.GetRotation();
        const FVector Size=Home.GetScale3D()*FMath::Lerp(1.,FMath::Min(.32,12./FMath::Max(1.,Long)),Ease(0.,1.,U));
        Part->SetWorldTransform(FTransform(Turn,Centre-Turn.RotateVector(Middle*Size),Size));
    }
}

void PryorsShelfSweep::PlacePile(TArrayView<const FTransform> Pose,FPryorsShelfSweep& Sweep,const APryorsCharacter& Runner,
    double T,double Turned,const FVector& Carried,const FVector& Mouth)
{
    FView View(Pose,Runner,Turned,Sweep.bMirror);
    if (!View.Bones) return;
    const FDrag Solver(View.Bones->Rig,View.Bones->Foot,*View.Grip,Sweep.Open,View.Solved,Sweep.Drag,T,Sweep.Crouch,Runner.Loot.Legs);
    const FTransform World=Runner.GetMesh()->GetComponentTransform();
    const FVector Bag=View.In(Mouth), Hand=View.In(Carried);
    const bool bUnder=Sweep.Shelf.IsValid();
    for (int32 I=Sweep.Taken;I<Sweep.Objects.Num();++I)
    {
        const double Since=T-Sweep.Plan.LeaveAt(I);
        if (Since<0.) break;
        auto& Object=Sweep.Objects[I];
        auto* Part=Lift(Sweep,Runner,Object);
        const UStaticMesh* Mesh=Part ? Part->GetStaticMesh().Get() : nullptr;
        if (!Mesh) continue;
        if (Since>=HopTime && !Object.Met) Object.Met=Hand;
        const FVector From=View.In(World.InverseTransformPosition(Object.Home.GetLocation()));
        FFlown At=Solver.Last(From,Hand,Since,bUnder);
        if (I!=Sweep.Objects.Num()-1)
        {
            // Short transfer from the palm to the opening, clear of the head.
            const double U=Smooth(HopTime,AirTime,Since);
            const FVector Pickup=Object.Met.Get(Hand);
            const FVector Via=Runner.Loot.bFront ? (Pickup+Bag)*.5+FVector(0,0,14) :
                FVector(52.,Pickup.Y*.35,FMath::Max(Pickup.Z,Bag.Z)+9.);
            At.At=Since<HopTime ? Lerp(From,Hand,Smooth(0.,HopTime,Since)) :
                Lerp(Lerp(Pickup,Via,U),Lerp(Via,Bag,U),U);
            At.Size=Lerp(1.,.6,Smooth(0.,HopTime,Since))*(1.-.6*U);
            At.Spin=25.*U;
        }
        const FQuat Turn=FQuat(FVector::UpVector,FMath::DegreesToRadians(Sweep.bMirror ? -At.Spin : At.Spin))*Object.Home.GetRotation();
        const FVector Size=Object.Home.GetScale3D()*At.Size;
        Part->SetWorldTransform(FTransform(Turn,World.TransformPosition(View.Out(At.At))-Turn.RotateVector(Mesh->GetBoundingBox().GetCenter()*Size),Size));
    }
}
