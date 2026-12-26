#include "PryorsNpcPose.h"
#include "PryorsBodyMesh.h"
#include "PryorsFitting.h"
#include "PryorsStreet.h"
#include "AnimationRuntime.h"
#include "Animation/AnimSequence.h"
#include "Components/DynamicMeshComponent.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"

namespace
{
    void DressReceiver(UPryorsBodyMesh& Body,const PryorsStreet::FLook& Look)
    {
        // The man's torso belongs to the skin. Use the actual fitted garment on his pose.
        StreetFitting::Dress(Body,Look,StreetFitting::Jacket);
        for (USceneComponent* Child:Body.GetAttachChildren())
        {
            auto* Coat=Cast<USkeletalMeshComponent>(Child);
            if (!Coat || !Coat->ComponentHasTag(TEXT("StreetJacket"))) continue;
            Coat->SetCanEverAffectNavigation(false);
            Coat->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
            for (int32 Slot=0;Slot<Coat->GetNumMaterials();++Slot)
                if (auto* Fabric=Cast<UMaterialInstanceDynamic>(Coat->GetMaterial(Slot)))
                    Fabric->SetVectorParameterValue(TEXT("Color"),FLinearColor(.018f,.019f,.024f));
            return;
        }
        UE_LOG(LogTemp,Warning,TEXT("Receiver missing the fitted men's jacket"));
    }

    // One rigid pair, in the unmodified Hush head's reference space (cm).
    // Eye centres are 6.5 cm apart, at Z 171.3. The brow projects to Y 13.5.
    void FitReceiverGlasses(UPryorsBodyMesh& Body)
    {
        using namespace UE::Geometry;
        auto* Metal=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/MI_Equip_brass.MI_Equip_brass"));
        auto* Glass=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Arrival/MI_glass_dark.MI_glass_dark"));
        const int32 Head=Body.GetBoneIndex(TEXT("head"));
        if (!Metal || !Glass || Head==INDEX_NONE) return;
        FDynamicMesh3 Mesh;
        Mesh.EnableAttributes();
        Mesh.Attributes()->EnableMaterialID();
        auto* Normals=Mesh.Attributes()->PrimaryNormals();
        auto* UV=Mesh.Attributes()->PrimaryUV();
        const auto Vertex=[&](FVector Point,FVector Normal)
        {
            Normals->AppendElement(FVector3f(Normal));
            UV->AppendElement(FVector2f(float(Point.X*.1),float(Point.Z*.1)));
            return Mesh.AppendVertex(Point);
        };
        const auto Triangle=[&](int32 A,int32 B,int32 C,int32 Material=0)
        {
            const FIndex3i Face(A,B,C);
            const int32 T=Mesh.AppendTriangle(Face);
            if (T<0) return;
            Normals->SetTriangle(T,Face);
            UV->SetTriangle(T,Face);
            Mesh.Attributes()->GetMaterialID()->SetValue(T,Material);
        };
        const auto Wire=[&](FVector A,FVector B,double Radius)
        {
            const FVector Along=(B-A).GetSafeNormal();
            FVector U,V;
            Along.FindBestAxisVectors(U,V);
            V=FVector::CrossProduct(Along,U);
            constexpr int32 Steps=6;
            const int32 First=Mesh.VertexCount();
            for (int32 N=0;N<Steps;++N)
            {
                const double Angle=N*2.*PI/Steps;
                const FVector Out=U*FMath::Cos(Angle)+V*FMath::Sin(Angle);
                Vertex(A+Out*Radius-Along*.045,Out);
                Vertex(B+Out*Radius+Along*.045,Out);
            }
            for (int32 N=0;N<Steps;++N)
            {
                const int32 I=First+N*2,J=First+((N+1)%Steps)*2;
                Triangle(I,I+1,J);
                Triangle(J,I+1,J+1);
            }
        };
        for (double Side:{-1.,1.})
        {
            constexpr int32 Steps=24;
            const auto Rim=[&](int32 N)
            {
                const double T=2.*PI*N/Steps;
                const double Z=FMath::Sin(T);
                const double X=3.78+3.03*FMath::Cos(T)*(1.+.10*Z);
                return FVector(Side*X,14.55-.18*X,171.14+2.35*Z-.28*Z*Z);
            };
            const FVector Normal=FVector(Side*.18,1.,0.).GetSafeNormal();
            const int32 Centre=Vertex({Side*3.78,13.87,171.14},Normal);
            for (int32 N=0;N<Steps;++N) Vertex(Rim(N),Normal);
            for (int32 N=0;N<Steps;++N)
            {
                const int32 I=Centre+1+N,J=Centre+1+(N+1)%Steps;
                Triangle(Centre,Side>0 ? I : J,Side>0 ? J : I,1);
                Wire(Rim(N),Rim(N+1),.115);
            }
            const FVector Hinge(Side*7.68,11.8,171.85),Ear(Side*8.15,1.4,171.3);
            Wire(Rim(1),Hinge,.17);
            Wire(Hinge,Ear,.15);
            Wire(Ear,{Side*8.08,-1.7,169.6},.17);
            Wire(Rim(11),{0,14.48,172.05},.135);
        }
        Wire({-2.7,14.08,173.08},{2.7,14.08,173.08},.11);
        auto* Frames=NewObject<UDynamicMeshComponent>(Body.GetOwner());
        Frames->SetupAttachment(&Body,TEXT("head"));
        const auto Rest=FAnimationRuntime::GetComponentSpaceTransformRefPose(Body.GetSkeletalMeshAsset()->GetRefSkeleton(),Head);
        Frames->SetRelativeTransform(Rest.Inverse());
        Frames->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Frames->SetGenerateOverlapEvents(false);
        Frames->SetCanEverAffectNavigation(false);
        Frames->ComponentTags.Add(TEXT("TradeTruckReceiverGlasses"));
        Frames->SetCastShadow(false);
        Frames->SetCullDistance(2000.f);
        Frames->SetMesh(MoveTemp(Mesh));
        Frames->ConfigureMaterialSet({Metal,Glass});
        Frames->RegisterComponent();
    }
}

void PryorsNpcPose::SpawnReceiver(AActor& Owner,const FVector& CounterTop)
{
    if (Owner.GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender() || !PryorsStreet::HushAvailable()) return;
    auto* Body=NewObject<UPryorsBodyMesh>(&Owner);
    Body->SetupAttachment(Owner.GetRootComponent());
    Body->SetRelativeTransform(FTransform(FRotator(0,-90,0),CounterTop+FVector(-77,0,-84)));
    Body->SetCollisionProfileName(TEXT("NoCollision"));
    Body->SetGenerateOverlapEvents(false);
    Body->SetCanEverAffectNavigation(false);
    Body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
    Body->RegisterComponent();
    auto Look=PryorsStreet::Hero(0);
    Look[PryorsStreet::Cut]=2;
    Look[PryorsStreet::Beard]=3;
    Look[PryorsStreet::Skin]=2;
    // Drive the visible body directly. A hidden leader would keep ticking outside the camera.
    PryorsStreet::Apply(*Body,Look);
    if (!Body->GetSkeletalMeshAsset()) return;
    Body->SetForcedLOD(0);
    Body->NpcPose.VanBody=Body;
    Body->NpcPose.bActive=true;
    Body->NpcPose.CounterHeight=84.f;
    Body->NpcPose.CounterNearY=25.f;
    DressReceiver(*Body,Look);
    FitReceiverGlasses(*Body);
    if (auto* Idle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")))
        Body->PlayAnimation(Idle,true);
}
