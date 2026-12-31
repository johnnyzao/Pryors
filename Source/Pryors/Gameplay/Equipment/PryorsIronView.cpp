#include "PryorsIronView.h"
#include "PryorsCharacter.h"
#include "PryorsBodyMesh.h"
#include "PryorsWeaponLevels.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "StaticMeshResources.h"
#include "Components/DynamicMeshComponent.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"

// Build an isolated, non-colliding LOD0 instance. Never write into a shared asset.
static UDynamicMeshComponent* MakeMX7Iron(UStaticMeshComponent& Held)
{
    using namespace UE::Geometry;
    const auto* Data=Held.GetStaticMesh()->GetRenderData();
    if (!Data || !Data->LODResources.Num()) return nullptr;
    const auto& L=Data->LODResources[0];
    const auto& Positions=L.VertexBuffers.PositionVertexBuffer;
    const auto& Surface=L.VertexBuffers.StaticMeshVertexBuffer;
    if (!Positions.GetAllowCPUAccess() || !Surface.GetAllowCPUAccess() || !L.IndexBuffer.GetAllowCPUAccess() ||
        !Surface.GetNumTexCoords() || !Positions.GetNumVertices()) return nullptr;
    const auto Indices=L.IndexBuffer.GetArrayView();
    if (!Positions.GetVertexData() || !Indices.Num()) return nullptr;
    TMap<FIntVector,int32> Weld;
    TArray<int32> Parent;
    auto Find=[&](int32 A)
    {
        while(Parent[A]!=A){Parent[A]=Parent[Parent[A]];A=Parent[A];}
        return A;
    };
    for(int32 I=0;I<int32(Positions.GetNumVertices());++I)
    {
        const auto P=Positions.VertexPosition(I)*1000.f;
        const FIntVector Key(FMath::RoundToInt(P.X),FMath::RoundToInt(P.Y),FMath::RoundToInt(P.Z));
        Parent.Add(Weld.FindOrAdd(Key,I));
    }
    for(int32 I=0;I<Indices.Num();I+=3)
    {
        const int32 A=Find(Indices[I]);
        for(int32 J=1;J<3;++J) Parent[Find(Indices[I+J])]=A;
    }
    TMap<int32,FBox> Islands;
    for(int32 I=0;I<Parent.Num();++I)
        Islands.FindOrAdd(Find(I),FBox(ForceInit))+=FVector(Positions.VertexPosition(I));
    // The level models carry a second material for their own parts.
    TArray<int32> Material;
    Material.Init(0,Indices.Num()/3);
    for(const auto& Section:L.Sections)
        for(uint32 N=0;N<Section.NumTriangles;++N) Material[Section.FirstIndex/3+N]=Section.MaterialIndex;
    FDynamicMesh3 Mesh;
    Mesh.EnableAttributes();
    Mesh.Attributes()->EnableMaterialID();
    auto* Slots=Mesh.Attributes()->GetMaterialID();
    auto* Normals=Mesh.Attributes()->PrimaryNormals();
    // The second map is the one the finishes of the level parts are drawn on.
    const int32 Maps=FMath::Min<int32>(Surface.GetNumTexCoords(),2);
    Mesh.Attributes()->SetNumUVLayers(Maps);
    int32 Removed=0,Rear=0,Post=0,Wings=0;
    for(int32 I=0;I<Indices.Num();I+=3)
    {
        const auto& Box=Islands.FindChecked(Find(Indices[I]));
        const FVector A=Box.Min,B=Box.Max;
        if(A.X> -6.25 && B.X<2.6 && A.Z>10.75 && B.Z>12.)
        {++Removed;continue;}
        const bool Peep=A.X> -9.2 && B.X< -8.3 && A.Z>12.3 && B.Z>13.;
        const bool Blade=A.X>16.45 && B.X<16.85 && A.Z>11.8 && B.Z>12.38 && B.Y<.15;
        const bool Guard=A.X>15.35 && B.X<17.45 && A.Z>10.95 && B.Z>12.6;
        Rear+=int32(Peep);Post+=int32(Blade);Wings+=int32(Guard);
        const int32 Start=Mesh.VertexCount();
        for(int32 K=0;K<3;++K)
        {
            const int32 J=Indices[I+K];
            FVector P(Positions.VertexPosition(J));
            const FVector4f Z=Surface.VertexTangentZ(J);
            FVector3f N(Z.X,Z.Y,Z.Z);
            if(Peep){P.Z=12.4+(P.Z-12.4)*1.6;P.Y*=1.6;N.Z/=1.6f;N.Y/=1.6f;}
            if(Blade){P.Z=11.85+(P.Z-11.85)*2.12;N.Z/=2.12f;}
            if(Guard){P.Z=11.+(P.Z-11.)*1.54;P.Y=FMath::Sign(P.Y)*(.48+.72*(FMath::Abs(P.Y)-.2));N.Z/=1.54f;N.Y/=.72f;}
            Mesh.AppendVertex(P);
            Normals->AppendElement(N.GetSafeNormal());
            for(int32 Map=0;Map<Maps;++Map) Mesh.Attributes()->GetUVLayer(Map)->AppendElement(Surface.GetVertexUV(J,Map));
        }
        const FIndex3i Corners(Start,Start+1,Start+2);
        const int32 Face=Mesh.AppendTriangle(Corners);
        Normals->SetTriangle(Face,Corners);
        for(int32 Map=0;Map<Maps;++Map) Mesh.Attributes()->GetUVLayer(Map)->SetTriangle(Face,Corners);
        Slots->SetValue(Face,Material[I/3]);
    }
    if (!Removed || !Rear || !Post || !Wings || !Mesh.TriangleCount()) return nullptr;
    auto* Part=NewObject<UDynamicMeshComponent>(Held.GetOwner());
    Part->SetupAttachment(Held.GetOwner()->GetRootComponent());
    Part->SetOnlyOwnerSee(true);
    Part->SetCastShadow(false);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Part->SetGenerateOverlapEvents(false);
    Part->SetCanEverAffectNavigation(false);
    Part->SetTangentsType(EDynamicMeshComponentTangentsMode::AutoCalculated);
    Part->SetMesh(MoveTemp(Mesh));
    TArray<UMaterialInterface*> Materials;
    for(int32 Slot=0;Slot<Held.GetNumMaterials();++Slot) Materials.Add(Held.GetMaterial(Slot));
    Part->ConfigureMaterialSet(Materials);
    Part->ComponentTags={Held.GetStaticMesh()->GetFName()};
    Part->RegisterComponent();
    return Part;
}


FVector PryorsIron::Lens(UWorld& World,const AActor* Owner,const FVector& Eye,const FRotator& Look,
    const FVector& Shoulder,float Offset,float Side,float Alpha)
{
    const double T=FMath::SmoothStep(0.,1.,double(Alpha));
    const FVector Right=FRotator(0,Look.Yaw,0).RotateVector(FVector::RightVector);
    const FVector End=Eye+Right*(14.*Side)+FVector(0,0,Offset-7.);
    const FVector Target=FMath::Lerp(Shoulder,End,T)+Right*(14.*Side*FMath::Sin(PI*T));
    FHitResult Hit;
    if (World.SweepSingleByChannel(Hit,Eye,Target,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(8.f),
        FCollisionQueryParams(SCENE_QUERY_STAT(IronCamera),false,Owner)))
        return Hit.bStartPenetrating ? Eye : Hit.Location;
    return Target;
}

// Eye relief and sight height in each model's grip space, in cm.
static FVector IronEye(int32 Design)
{
    switch (Design)
    {
        case 0: return {-16,.05,17.918};
        case 2: return {-16,0,8.444308466};
        case 3: return {-3.82,-.02,13.345};
        case 4: return {-15,-.09,11.3};
        case 5: return {-21.5,0,11.22};
        case 6: return {-16,0,17.119};
        case 11: return {-16,0,17.50021};
        case 7: return {-18,-0.07,14.824};
        default: return FVector::ZeroVector;
    }
}

void APryorsCharacter::ResetIronView()
{
    if (auto* PC=IronViewer.Get())
        for (const auto& Part:IronHidden) PC->HiddenPrimitiveComponents.Remove(Part);
    IronHidden.Reset();
    IronViewer.Reset();
    if (IronModel) IronModel->SetVisibility(false);
    if (IronWeapon) IronWeapon->SetVisibility(false);
}

void APryorsCharacter::UpdateIronView(float Dt,FMinimalViewInfo& View)
{
    auto* PC=Cast<APlayerController>(Controller);
    const int32 Model=DesignIndex();
    // The approved MX7 is always drawn without its sight. Of its levels, Standard has the raised irons in the model,
    // and the other two keep the sight in view until the eye is behind the irons.
    const int32 Level=Model==5 && OuterProp ? PryorsWeaponLevels::LevelOf(Model,OuterProp->GetStaticMesh()) : INDEX_NONE;
    const bool bMX7=Model==5 && Level==INDEX_NONE;
    if (!PC || !OuterProp || !OuterProp->IsVisible() || !SupportsIronSight() || Utility || bHolstered ||
        !Models.IsValidIndex(Model) || !Models[Model] || (OuterProp->GetStaticMesh()!=Models[Model] && !LevelModels.Contains(OuterProp->GetStaticMesh())) ||
        (!bMX7 && IronAlpha<=0.f))
    {
        ResetIronView();
        return;
    }
    const float T=FMath::SmoothStep(0.f,1.f,IronAlpha);
    const bool bClose=T>.76f;
    const bool bBuilt=bMX7 || (Level>0 && bClose);
    if (bBuilt && IronWeapon && !IronWeapon->ComponentHasTag(OuterProp->GetStaticMesh()->GetFName()))
    {
        IronWeapon->DestroyComponent();
        IronWeapon=nullptr;
    }
    if (bBuilt && !IronWeapon) IronWeapon=MakeMX7Iron(*OuterProp);
    if (bBuilt && !IronWeapon)
    {
        ResetIronView();
        return;
    }
    if (IronAlpha>0.f)
    {
        const float Offset=CastChecked<UPryorsBodyMesh>(GetMesh())->ShoulderHeight()-
            GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-LowEyeHeight();
        View.Location=PryorsIron::Lens(*GetWorld(),this,ShotOrigin(),View.Rotation,View.Location,Offset,Shoulder.Side(),IronAlpha);
        View.FOV=FMath::Lerp(View.FOV,58.f,T);
    }

    // Only the local player's view changes. Never change the visibility of the network pose.
    if (IronViewer.Get()!=PC || bClose!=IronHidden.Contains(GetMesh()) ||
        (IronWeapon && IronWeapon->IsVisible()!=bBuilt))
        ResetIronView();
    if (!bMX7 && !bClose) return;
    if (!IronViewer.IsValid())
    {
        IronViewer=PC;
        auto Hide=[&](UPrimitiveComponent* Part)
        {
            if (!PC->HiddenPrimitiveComponents.Contains(Part))
            {
                PC->HiddenPrimitiveComponents.Add(Part);
                IronHidden.Add(Part);
            }
        };
        Hide(OuterProp);
        if (bClose)
        {
            TInlineComponentArray<UPrimitiveComponent*> Parts(this);
            for (auto* Part:Parts)
                if (Part->IsAttachedTo(OuterProp) || Part->IsA<USkinnedMeshComponent>() ||
                    Part->GetAttachSocketName()==TEXT("head") || Part->GetName().Contains(TEXT("Hair")) ||
                    Part->GetName().Contains(TEXT("Beard"))) Hide(Part);
        }
    }
    if (!bBuilt && !IronModel)
    {
        IronModel=NewObject<UStaticMeshComponent>(this);
        IronModel->SetupAttachment(GetRootComponent());
        IronModel->SetOnlyOwnerSee(true);
        IronModel->SetCastShadow(false);
        IronModel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        IronModel->SetGenerateOverlapEvents(false);
        IronModel->SetCanEverAffectNavigation(false);
        IronModel->RegisterComponent();
    }
    if (!bBuilt && IronModel->GetStaticMesh()!=OuterProp->GetStaticMesh())
    {
        IronModel->EmptyOverrideMaterials();
        IronModel->SetStaticMesh(OuterProp->GetStaticMesh());
    }
    UMeshComponent* Gun=bBuilt ? static_cast<UMeshComponent*>(IronWeapon.Get()) : IronModel.Get();
    for (int32 Slot=0;Slot<Gun->GetNumMaterials();++Slot)
        if (Gun->GetMaterial(Slot)!=OuterProp->GetMaterial(Slot)) Gun->SetMaterial(Slot,OuterProp->GetMaterial(Slot));
    FTransform Pose=OuterProp->GetComponentTransform();
    if (bClose)
    {
        // Tilt the local gun around the lens so the rear aperture and front post share the view ray.
        const double Pitch=Model==2 ? 1.458020139 : Model==4 ? .865 : Model==7 ? -0.64601051 : 0.;
        const FQuat Rotation=View.Rotation.Quaternion()*FRotator(Pitch,0,0).Quaternion();
        const FTransform Aligned(Rotation,View.Location-Rotation.RotateVector(IronEye(Model)));
        Pose.BlendWith(Aligned,FMath::SmoothStep(.76f,1.f,T));
    }
    Gun->SetWorldTransform(Pose);
    Gun->SetVisibility(true);
}
