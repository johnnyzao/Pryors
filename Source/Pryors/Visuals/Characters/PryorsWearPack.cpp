#include "PryorsWearPack.h"
#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "PryorsLootGesture.h"
#include "PryorsCharacter.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsCar.h"
#include "PryorsStreet.h"
#include "PryorsTradeRules.h"
#include "Animation/MorphTarget.h"

void PryorsWearPack::Apply(APryorsCharacter* Runner,uint8 Id)
{
    if (!IsValid(Runner) || Runner->GetNetMode()==NM_DedicatedServer) return;
    auto* Body=Runner->GetMesh();
    const auto Children=Body->GetAttachChildren();
    for (USceneComponent* Child : Children)
        if (IsValid(Child) && Child->ComponentHasTag(TEXT("PryorsWearPack"))) Child->DestroyComponent();
    // The five levels share the bag. Only the rarity of their card changes.
    if (!Id || Id>PryorsTrade::Duffel5 || !Body->GetSkeletalMeshAsset()) return;
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Duffel/SM_Duffel"));
    const FName Bone(UPryorsDuffelPart::Mount);
    if (!Mesh || Body->GetBoneIndex(Bone)==INDEX_NONE) return;
    auto* Part=NewObject<UPryorsDuffelPart>(Runner);
    Part->ComponentTags.Add(TEXT("PryorsWearPack"));
    Part->SetMobility(EComponentMobility::Movable);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Part->SetGenerateOverlapEvents(false);
    Part->SetCanEverAffectNavigation(false);
    Part->SetOwnerNoSee(Body->bOwnerNoSee);
    Part->SetOnlyOwnerSee(Body->bOnlyOwnerSee);
    Part->SetVisibility(Body->IsVisible());
    Part->SetStaticMesh(Mesh);
    Part->SetupAttachment(Body,Bone);
    Part->RegisterComponent();
    Part->Dress(*Body);
}

UPryorsDuffelPart::UPryorsDuffelPart()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.bStartWithTickEnabled=true;
    PrimaryComponentTick.TickGroup=TG_PostUpdateWork;
}

namespace
{
    // Duffel.json, written by Tools/Atelier/Duffel.py: distance to the back of Hush (cm).
    constexpr float ManBack=19.858f;
    constexpr float ManHeight=95.125f, RavenHeight=91.033f;
    // At full size the arms go through the corners while running and reloading.
    constexpr float ManSize=0.9f, RavenSize=0.795f;

    // While a hand collects, the bag hangs from the shoulder and swings away from the elbow: degrees about the vertical and across
    // the back, then centimetres. The strap has the same swing as a shape. High and Low are the shares standing and crouched.
    // [side of the bag][body], each against both arms and the back with rifle, pistol and empty hands.
    struct FHang { double Turn,Roll; FVector Move; double High,Low; };
    constexpr double PivotX=8.,PivotZ=148.;
    const FHang Hangs[2][2]={
        {{0.,13.5,{1.8,0.,0.},.45,.20},{-14.3,12.4,{0.,0.,-.8},.75,.40}},
        {{0.,-15.5,{0.,-4.,0.},.70,.25},{0.,-17.,{0.,0.,-4.4},.85,.12}}};

    // An outfit whose jacket stands higher than the default clothes has its own copy of the strap, <strap>_<outfit>.
    USkeletalMesh* OutfitStrap(const TCHAR* Name,const USkeletalMesh& Shown)
    {
        const FString Path=FString(TEXT("/Game/Pryors/Equipment/Duffel/"))+Name;
        const FString Worn=Shown.GetName();
        for (int32 Set=1;Set<int32(UE_ARRAY_COUNT(PryorsStreet::Outfits));++Set)
            if (Worn.StartsWith(FString::Printf(TEXT("SK_%s_"),PryorsStreet::Outfits[Set].Id)))
                if (auto* Own=LoadObject<USkeletalMesh>(nullptr,*(Path+TEXT("_")+PryorsStreet::Outfits[Set].Id),nullptr,LOAD_NoWarn)) return Own;
        return LoadObject<USkeletalMesh>(nullptr,*Path,nullptr,LOAD_NoWarn);
    }
}

void UPryorsDuffelPart::Dress(USkeletalMeshComponent& InBody)
{
    Body=&InBody;
    AddTickPrerequisiteComponent(&InBody);
    auto* Part=NewObject<USkeletalMeshComponent>(GetOwner());
    Part->ComponentTags.Add(TEXT("PryorsWearPack"));
    Part->SetMobility(EComponentMobility::Movable);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Part->SetGenerateOverlapEvents(false);
    Part->SetCanEverAffectNavigation(false);
    Part->SetOwnerNoSee(InBody.bOwnerNoSee);
    Part->SetOnlyOwnerSee(InBody.bOnlyOwnerSee);
    Part->SetVisibility(InBody.IsVisible());
    Part->SetupAttachment(&InBody);
    Part->bUseBoundsFromLeaderPoseComponent=true;
    Part->RegisterComponent();
    Strap=Part;
    Fit(InBody);
}

void UPryorsDuffelPart::Fit(USkeletalMeshComponent& Driver)
{
    USkeletalMeshComponent* Street=nullptr;
    for (USceneComponent* Child : Driver.GetAttachChildren())
        if (IsValid(Child) && Child->ComponentHasTag(TEXT("PryorsStreet"))) Street=Cast<USkeletalMeshComponent>(Child);
    const USkeletalMesh* Shown=Street ? Street->GetSkeletalMeshAsset() : nullptr;
    USkeletalMesh* FittedStrap=nullptr;
    const bool bRaven=Shown && Street->ComponentHasTag(TEXT("RavenBody"));
    if (bRaven) FittedStrap=OutfitStrap(TEXT("SK_Raven_Strap"),*Shown);
    // The body moves from its own joints with the driver's rest rotation (PryorsStreet::Align). So does the bag.
    const auto& Lead=Driver.GetSkeletalMeshAsset()->GetRefSkeleton();
    const int32 LeadBone=Lead.FindBoneIndex(Mount);
    if (LeadBone==INDEX_NONE) return;
    FTransform Rest=FAnimationRuntime::GetComponentSpaceTransformRefPose(Lead,LeadBone);
    if (Shown)
    {
        // The bag keeps the place it has beside her fitted strap.
        const auto& Own=(FittedStrap ? FittedStrap : Shown)->GetRefSkeleton();
        const int32 OwnBone=Own.FindRawBoneIndex(Mount);
        if (OwnBone!=INDEX_NONE) Rest.SetLocation(FAnimationRuntime::GetComponentSpaceTransformRefPose(Own,OwnBone).GetLocation());
    }
    // Duffel.py places the rigid bag against the fitted back in the same rest pose as its strap.
    const float Back=FittedStrap ? 12.664f : ManBack;
    // Keep the high corner clear of the swinging arm. Both strap clips use this same offset.
    const float Side=FittedStrap ? -2.35f : 0.f;
    const FTransform Worn(FQuat::Identity,FVector(Side,-Back,FittedStrap ? RavenHeight : ManHeight),FVector(FittedStrap ? RavenSize : ManSize));
    FTransform FitPose=Worn;
    bFittedRaven=FittedStrap!=nullptr;
    {
        const auto& Way=Hangs[bHangLeft][bFittedRaven ? 0 : 1];
        const FVector Pivot(PivotX,0.,PivotZ);
        const FQuat Roll(FVector::YAxisVector,FMath::DegreesToRadians(Way.Roll*Hang)),Turn(FVector::ZAxisVector,FMath::DegreesToRadians(Way.Turn*Hang));
        FitPose.SetLocation(Turn.RotateVector(Roll.RotateVector(Worn.GetLocation()-Pivot)+Pivot)+Way.Move*Hang);
        FitPose.SetRotation(Turn*Roll);
    }
    SetRelativeTransform(FitPose*Rest.Inverse());

    auto* Band=Strap.Get();
    if (!Band) return;
    auto* Mesh=FittedStrap ? FittedStrap : OutfitStrap(TEXT("SK_Duffel_Strap_M"),Shown ? *Shown : *Driver.GetSkeletalMeshAsset());
    if (!Mesh) return;
    if (Band->GetSkeletalMeshAsset()!=Mesh)
    {
        Band->SetSkeletalMesh(Mesh);
        if (bRaven) UE_LOG(LogTemp,Display,TEXT("RAVEN pack strap=%s back=%.3f"),*Mesh->GetName(),Back);
    }
    PryorsStreet::Follow(*Band,Driver);
    for (const UMorphTarget* Morph : Mesh->GetMorphTargets())
        if (Morph) Band->SetMorphTarget(Morph->GetFName(),bRaven ? Street->GetMorphTarget(Morph->GetFName()) : 0.f);
    Band->SetMorphTarget(TEXT("LootRight"),bHangLeft ? 0.f : float(Hang),false);
    Band->SetMorphTarget(TEXT("LootLeft"),bHangLeft ? float(Hang) : 0.f,false);
}

void UPryorsDuffelPart::Follow(const APryorsCharacter& Runner,float DeltaTime)
{
    const auto Bag=PryorsLootGesture::Bag(Runner);
    if (Bag.Swing<=0. && FMath::Abs(Swing)<.002 && FMath::Abs(SwingSpeed)<.02) { Swing=SwingSpeed=Hang=0.; return; }
    constexpr double Pull=11.,Loose=.55;
    const int32 Steps=FMath::Clamp(FMath::CeilToInt32(DeltaTime*480.),1,48);
    const double Step=FMath::Min(DeltaTime,.1f)/Steps;
    for (int32 I=0;I<Steps;++I)
    {
        SwingSpeed+=(Pull*Pull*(Bag.Swing-Swing)-2.*Loose*Pull*SwingSpeed)*Step;
        Swing+=SwingSpeed*Step;
    }
    if (Runner.Loot.Start>=0)
    {
        bHangLeft=Runner.Loot.bMirror;
        Low=Runner.Loot.Crouch;
    }
    const auto& Way=Hangs[bHangLeft][bFittedRaven ? 0 : 1];
    Hang=FMath::Lerp(Way.High,Way.Low,double(Low))*Swing+Bag.Give;
}

void UPryorsDuffelPart::TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime,TickType,ThisTickFunction);
    auto* Driver=Body.Get();
    if (!Driver || !Driver->GetSkeletalMeshAsset()) return;
    // Stow the bag while seated so it cannot protrude through the seat or cab. Checked in every frame:
    // whoever steps out has the bag on from the first picture, on every machine.
    const auto* Runner=Cast<APryorsCharacter>(GetOwner());
    const bool bStowed=Runner && Runner->Ride;
    if (bHiddenInGame!=bStowed)
    {
        SetHiddenInGame(bStowed);
        if (auto* Band=Strap.Get()) Band->SetHiddenInGame(bStowed);
    }
    if (bStowed) { NextFit=0.f; return; }
    // The bag rides on its bone, so it is fitted again only while it swings with a loot gesture.
    // Otherwise a look twice a second is enough to notice a change of body.
    NextFit-=DeltaTime;
    const bool bSwinging=Runner && (Hang!=0. || PryorsLootGesture::Phase(*Runner)>=0.);
    if (!bSwinging && NextFit>0.f) return;
    NextFit=.5f;
    if (Runner) Follow(*Runner,DeltaTime);
    Fit(*Driver);
}
