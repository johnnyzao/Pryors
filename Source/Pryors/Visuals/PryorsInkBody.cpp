#include "PryorsInkBody.h"
#include "PryorsCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"

namespace
{
    // The ink already covers the whole body here, so the skin below it can come or go.
    constexpr float Covered=.38f;
    constexpr float DryFrom=1.3f,DryTime=.9f;
    constexpr int32 DropCount=110;

    // Bones as they are drawn, with every correction made after the animation.
    void CopyPose(const USkeletalMeshComponent& Main,UPoseableMeshComponent& To)
    {
        const USkinnedAsset* From=Main.GetSkinnedAsset();
        const USkinnedAsset* Asset=To.GetSkinnedAsset();
        const TArray<FTransform>& Bones=Main.GetComponentSpaceTransforms();
        if (!From || !Asset || Bones.IsEmpty()) return;
        const FReferenceSkeleton& Theirs=From->GetRefSkeleton();
        const FReferenceSkeleton& Ours=Asset->GetRefSkeleton();
        if (To.BoneSpaceTransforms.Num()!=Ours.GetNum()) return;
        TArray<FTransform> Body;
        Body.SetNum(Ours.GetNum());
        for (int32 I=0;I<Ours.GetNum();++I)
        {
            const int32 Parent=Ours.GetParentIndex(I);
            const int32 Same=From==Asset ? I : Theirs.FindBoneIndex(Ours.GetBoneName(I));
            Body[I]=Bones.IsValidIndex(Same) ? Bones[Same] :
                Parent==INDEX_NONE ? Ours.GetRefBonePose()[I] : Ours.GetRefBonePose()[I]*Body[Parent];
            To.BoneSpaceTransforms[I]=Parent==INDEX_NONE ? Body[I] : Body[I].GetRelativeTransform(Body[Parent]);
        }
        To.MarkRefreshTransformDirty();
        // The component already ticked in this frame.
        To.RefreshBoneTransforms();
        To.MarkRenderDynamicDataDirty();
    }
}

APryorsInkBody::APryorsInkBody()
{
    PrimaryActorTick.bCanEverTick=true;
    // After the pose of the frame.
    PrimaryActorTick.TickGroup=TG_PostUpdateWork;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void APryorsInkBody::Play(APryorsCharacter& Who,bool bLeave,float Speed)
{
    UWorld* World=Who.GetWorld();
    if (!World || !World->IsGameWorld() || World->bIsTearingDown || World->GetNetMode()==NM_DedicatedServer) return;
    for (TActorIterator<APryorsInkBody> It(World);It;++It)
        if (It->Runner.Get()==&Who) { It->Runner.Reset(); It->Destroy(); }
    const bool bAway=Who.Ride || Who.Out() || Who.bInLocker;
    auto* Look=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Effects/Ink/M_BodyInk.M_BodyInk"),nullptr,LOAD_NoWarn|LOAD_Quiet);
    // Already gone, or on the way to somewhere that hides the body itself. On a guest the hidden flag of the host can
    // arrive before the movement mode, and the ink still has to run.
    if ((bLeave && Who.IsHidden() && Who.HasAuthority()) || Who.bInLocker) return;
    if (!Look || bAway || !FApp::CanEverRender())
    {
        Who.SetActorHiddenInGame(bLeave);
        return;
    }
    FActorSpawnParameters Spawn;
    Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Ink=World->SpawnActor<APryorsInkBody>(Who.GetActorLocation(),FRotator::ZeroRotator,Spawn);
    if (!Ink) { Who.SetActorHiddenInGame(bLeave); return; }
    Ink->Runner=&Who;
    Ink->bOut=bLeave;
    Ink->Rate=FMath::Max(.1f,Speed);
    Ink->Gather(Who,*Look);
    if (bLeave) Who.SetActorHiddenInGame(true);
    else
    {
        // Hidden bodies stop animating. This one has to be in its pose when the ink leaves it.
        Ink->KeptTick=uint8(Who.GetMesh()->VisibilityBasedAnimTickOption);
        Who.GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Who.SetActorHiddenInGame(true);
        Ink->bShown=false;
    }
    Ink->Tick(0);
}

void APryorsInkBody::Gather(APryorsCharacter& Who,UMaterialInterface& Look)
{
    const float Half=Who.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    Feet=Who.GetActorLocation()-FVector(0,0,Half);
    FHitResult Hit;
    bFloor=GetWorld()->LineTraceSingleByChannel(Hit,Feet+FVector(0,0,40),Feet-FVector(0,0,45),ECC_WorldStatic,
        FCollisionQueryParams(SCENE_QUERY_STAT(InkFloor),false,&Who));
    if (bFloor) Feet.Z=Hit.ImpactPoint.Z;
    Floor=Feet.Z;
    const float Tall=Half*2*.98f;
    Paint=UMaterialInstanceDynamic::Create(&Look,this);
    Paint->SetScalarParameterValue(TEXT("Tall"),Tall/100);

    const auto Add=[&](UMeshComponent* Part,const UMeshComponent& Like,bool bInk)
    {
        Part->SetupAttachment(GetRootComponent());
        Part->SetUsingAbsoluteLocation(true);
        Part->SetUsingAbsoluteRotation(true);
        Part->SetUsingAbsoluteScale(true);
        Part->SetWorldTransform(Like.GetComponentTransform());
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(!bInk);
        for (int32 I=0;I<Like.GetNumMaterials();++I) Part->SetMaterial(I,bInk ? static_cast<UMaterialInterface*>(Paint) : Like.GetMaterial(I));
        Part->RegisterComponent();
    };
    for (auto* Mesh : TInlineComponentArray<UMeshComponent*>(&Who))
    {
        // For the body that is still hidden only its own switch counts.
        if (!Mesh->IsRegistered() || !Mesh->GetVisibleFlag() || Mesh->bHiddenInGame) continue;
        FPart Part;
        Part.Source=Mesh;
        for (const bool bInk : {true,false})
        {
            // Coming back, the skin is the player.
            if (!bInk && !bOut) continue;
            UMeshComponent* Copy=nullptr;
            if (const auto* Skel=Cast<USkeletalMeshComponent>(Mesh); Skel && Skel->GetSkinnedAsset())
            {
                auto* Pose=NewObject<UPoseableMeshComponent>(this);
                Pose->SetSkinnedAssetAndUpdate(Skel->GetSkinnedAsset());
                Add(Pose,*Mesh,bInk);
                Pose->ActiveMorphTargets=Skel->ActiveMorphTargets;
                Pose->MorphTargetWeights=Skel->MorphTargetWeights;
                Copy=Pose;
            }
            else if (const auto* Solid=ExactCast<UStaticMeshComponent>(Mesh); Solid && Solid->GetStaticMesh())
            {
                auto* Still=NewObject<UStaticMeshComponent>(this);
                Still->SetStaticMesh(Solid->GetStaticMesh());
                Add(Still,*Mesh,bInk);
                Copy=Still;
            }
            (bInk ? Part.Ink : Part.Skin)=Copy;
        }
        if (Part.Ink.IsValid()) Parts.Add(Part);
    }
    Follow();

    if (bFloor)
        if (auto* Wet=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Effects/Ink/M_InkPuddle.M_InkPuddle"),nullptr,LOAD_NoWarn|LOAD_Quiet))
        {
            Pool=UMaterialInstanceDynamic::Create(Wet,this);
            Pool->SetScalarParameterValue(TEXT("Seed"),FMath::FRandRange(1.f,60.f));
            Puddle=NewObject<UStaticMeshComponent>(this);
            Puddle->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane")));
            Puddle->SetupAttachment(GetRootComponent());
            Puddle->SetUsingAbsoluteLocation(true);
            Puddle->SetUsingAbsoluteRotation(true);
            Puddle->SetWorldTransform(FTransform(FQuat::FindBetweenNormals(FVector::UpVector,Hit.ImpactNormal)*
                FRotator(0,FMath::FRandRange(0.f,360.f),0).Quaternion(),Feet+Hit.ImpactNormal*.7,FVector(3.2,3.2,1)));
            Puddle->SetMaterial(0,Pool);
            Puddle->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Puddle->SetCastShadow(false);
            Puddle->RegisterComponent();
        }
    if (!bOut) return;
    auto* Bead=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Effects/Ink/SM_InkDrop.SM_InkDrop"),nullptr,LOAD_NoWarn|LOAD_Quiet);
    if (!Bead) return;
    Beads=NewObject<UInstancedStaticMeshComponent>(this);
    Beads->SetStaticMesh(Bead);
    Beads->SetupAttachment(GetRootComponent());
    Beads->SetUsingAbsoluteLocation(true);
    Beads->SetWorldLocation(Feet);
    Beads->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Beads->SetCastShadow(false);
    Beads->RegisterComponent();
    TArray<FTransform> Start;
    for (int32 I=0;I<DropCount;++I)
    {
        const float Turn=FMath::FRand()*UE_TWO_PI,Up=FMath::FRand()*.8f;
        const FVector Way(FMath::Cos(Turn),FMath::Sin(Turn),0);
        FDrop& Drop=Drops.AddDefaulted_GetRef();
        Drop.At=Way*17+FVector(0,0,Up*Tall);
        Drop.Speed=Way*FMath::FRandRange(20.f,90.f)+FVector(0,0,20);
        Drop.Size=1.3f*(.35f+FMath::Cube(FMath::FRand())*1.6f);
        Drop.From=.25f+.5f*(1-Up)+FMath::FRand()*.1f;
        Start.Add(FTransform(FQuat::Identity,Drop.At,FVector::ZeroVector));
    }
    Beads->AddInstances(Start,false);
}

void APryorsInkBody::Follow()
{
    const auto* Who=Runner.Get();
    if (!Who) return;
    for (const FPart& Part : Parts)
        for (auto* Copy : {Part.Ink.Get(),Part.Skin.Get()})
        {
            const auto* Source=Part.Source.Get();
            if (!Copy || !Source) continue;
            Copy->SetWorldTransform(Source->GetComponentTransform());
            if (auto* Pose=Cast<UPoseableMeshComponent>(Copy))
            {
                // Clothes take their bones from the body.
                const auto* Own=Cast<USkeletalMeshComponent>(Source);
                const auto* Leader=Own ? Cast<USkeletalMeshComponent>(Own->LeaderPoseComponent.Get()) : nullptr;
                if (Own) CopyPose(Leader ? *Leader : *Own,*Pose);
            }
        }
}

void APryorsInkBody::Show(bool bBody)
{
    if (bBody==bShown) return;
    bShown=bBody;
    if (bOut) { for (const FPart& Part : Parts) if (Part.Skin.IsValid()) Part.Skin->SetVisibility(bBody); }
    else if (auto* Who=Runner.Get()) Who->SetActorHiddenInGame(!bBody);
}

void APryorsInkBody::MoveDrops(float Dt,float T)
{
    if (!Beads) return;
    TArray<FTransform> Now;
    Now.Reserve(Drops.Num());
    for (FDrop& Drop : Drops)
    {
        const bool bFalls=T>=Drop.From && !Drop.bGone;
        if (bFalls)
        {
            Drop.Speed.Z-=980*Dt;
            Drop.At+=Drop.Speed*Dt;
            if (Drop.At.Z<=1 && bFloor) Drop.bGone=true;
        }
        const float Long=1+FMath::Min(2.6f,float(FMath::Abs(Drop.Speed.Z))*.007f);
        Now.Add(FTransform(FQuat::Identity,Drop.At,bFalls && !Drop.bGone ? FVector(Drop.Size,Drop.Size,Drop.Size*Long) : FVector::ZeroVector));
    }
    Beads->BatchUpdateInstancesTransforms(0,Now,false,true,true);
}

void APryorsInkBody::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Age+=DeltaSeconds*Rate;
    const float Step=FMath::Min(1.f,Age/Length),T=bOut ? Step : 1-Step;
    if (!bOut)
    {
        const auto* Who=Runner.Get();
        // Off again, on the way to a car or gone: whoever took the body decides.
        if (!Who || Who->Ride || Who->Out()) { Destroy(); return; }
        if (Step<1)
        {
            Follow();
            Feet=Who->GetActorLocation()-FVector(0,0,Who->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
        }
    }
    Paint->SetVectorParameterValue(TEXT("Feet"),FLinearColor(Feet.X,Feet.Y,Feet.Z));
    Paint->SetScalarParameterValue(TEXT("T"),T);
    Show(T<Covered);
    if (Step>=1)
        for (const FPart& Part : Parts) if (Part.Ink.IsValid()) Part.Ink->SetVisibility(false);
    MoveDrops(DeltaSeconds*Rate,T);
    if (Pool)
    {
        const float Grow=FMath::Clamp((T-.28f)/.72f,0.f,1.f);
        Pool->SetScalarParameterValue(TEXT("Amount"),FMath::Min(1.f,Grow*Grow*(3-2*Grow)*1.05f));
        Pool->SetScalarParameterValue(TEXT("Dry"),bOut ? FMath::Clamp((Age-DryFrom)/DryTime,0.f,1.f) : 0.f);
    }
    if (Age>=(bOut ? DryFrom+DryTime : Length)) Destroy();
}

void APryorsInkBody::EndPlay(const EEndPlayReason::Type Reason)
{
    if (auto* Who=Runner.Get(); Who && !bOut)
    {
        Who->GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption(KeptTick);
        if (!Who->bInLocker) Who->SetActorHiddenInGame(false);
    }
    Super::EndPlay(Reason);
}
