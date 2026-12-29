#include "PryorsPortoT2.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace PortoT2
{
    static const FName Tag(TEXT("PortoHotelT2"));
    static const FTransform Site(FRotator(0,137.323475641,0),FVector(47970,38477.4,3398));

    // Only the 45 cube instances emitted for River frontage 154.
    static int32 Match(const FTransform& Instance)
    {
        const FVector P=Site.InverseTransformPosition(Instance.GetLocation());
        const FVector S=Instance.GetScale3D();
        if (P.Equals(FVector(0,0,220.4),1.) && S.Equals(FVector(27,27,16.792),.015)) return 0;
        if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y)-675)<1 && FMath::Abs(P.Z-1125)<1
            && S.Equals(FVector(13.862,27.35,.24),.015)) return 1;
        const double Pitch=2700./7.;
        if (FMath::Abs(P.X)<1200 && FMath::Abs(P.X-Pitch*FMath::RoundToInt(P.X/Pitch))<1 &&
            FMath::Abs(FMath::Abs(P.Y)-1352.7)<1 && S.Equals(FVector(1.2,.12,1.85),.01) &&
            (FMath::Abs(P.Z-185)<1 || FMath::Abs(P.Z-520)<1 || FMath::Abs(P.Z-855)<1)) return 2;
        return INDEX_NONE;
    }

    static void Illuminate(AActor& Owner)
    {
        auto Add=[&](double X,double Y,double Z,float Radius)
        {
            auto* Light=NewObject<UPointLightComponent>(&Owner);
            Light->SetupAttachment(Owner.GetRootComponent());
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetWorldLocation(Site.TransformPosition(FVector(X,-Y,Z)));
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Lumens);
            Light->SetIntensity(1650);
            Light->SetLightColor(FLinearColor(1.f,.78f,.56f));
            Light->SetAttenuationRadius(Radius);
            Light->MaxDrawDistance=2600;
            Light->RegisterComponent();
        };
        Add(0,-1200,-213,420);
        for (int32 Floor=0;Floor<3;++Floor)
            for (double Side:{-1.,1.})
                for (double Y:{-880.,0.,880.})
                {
                    Add(Side*950,Y,Floor*335+275,630);
                    Add(Side*385,Y,Floor*335+275,540);
                }
    }
}

#if !UE_BUILD_SHIPPING
namespace PortoT2Test { void Check(UWorld& World); }
#endif

UPryorsPortoT2::UPryorsPortoT2()
{
    for (const TCHAR* Part:{TEXT("Approach"),TEXT("Structure0"),TEXT("Structure1"),TEXT("Structure2"),
        TEXT("Furniture0"),TEXT("Furniture1"),TEXT("Furniture2"),TEXT("Details0"),TEXT("Details1"),TEXT("Details2")})
    {
        const FString Name=FString(TEXT("SM_T2"))+Part;
        Sections.Emplace(FSoftObjectPath(FString::Printf(TEXT("/Game/Pryors/Environments/Porto/T2/%s.%s"),*Name,*Name)));
    }
}

void UPryorsPortoT2::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
        if (It->ActorHasTag(PortoT2::Tag)) return;
    TMap<UHierarchicalInstancedStaticMeshComponent*,TArray<int32>> Old;
    int32 Counts[3]={};
    for (TActorIterator<APryorsScenery> It(&World);It;++It)
    {
        auto* Parts=It->Pieces.Get();
        if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
        for (int32 Index=Parts->GetInstanceCount()-1;Index>=0;--Index)
        {
            FTransform Item;
            if (!Parts->GetInstanceTransform(Index,Item,true)) continue;
            const int32 Type=PortoT2::Match(Item);
            if (Type==INDEX_NONE) continue;
            ++Counts[Type];
            Old.FindOrAdd(Parts).Add(Index);
        }
    }
    if (Counts[0]!=1 || Counts[1]!=2 || Counts[2]!=42)
    {
        UE_LOG(LogTemp,Warning,TEXT("T2 unexpected frontage %d/%d/%d"),Counts[0],Counts[1],Counts[2]);
        return;
    }
    TArray<UStaticMesh*> Models;
    for (const auto& Ref:Sections)
    {
        UStaticMesh* Mesh=Ref.LoadSynchronous();
        if (!Mesh) { UE_LOG(LogTemp,Error,TEXT("T2 missing %s"),*Ref.ToString()); return; }
        Models.Add(Mesh);
    }
    // The asymmetric approach fixes the remaining quarter turn after FBX axis conversion.
    const FVector Centre=Models[0]->GetBoundingBox().GetCenter();
    const double Turn=90.*FMath::RoundToInt((90.-Centre.Rotation().Yaw)/90.);
    if (!FRotator(0,Turn,0).RotateVector(Centre).Equals(FVector(0,1260,-427),1.)) return;
    const FTransform Pose(FRotator(0,137.323475641+Turn,0),PortoT2::Site.GetLocation());
    TArray<AStaticMeshActor*> Created;
    for (UStaticMesh* Mesh:Models)
    {
        auto* Part=World.SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Pose,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Part)
        {
            for (auto* Other:Created) Other->Destroy();
            return;
        }
        Created.Add(Part);
        Part->Tags.Add(PortoT2::Tag);
        auto* Component=Part->GetStaticMeshComponent();
        Component->SetMobility(EComponentMobility::Movable);
        Component->SetStaticMesh(Mesh);
        Component->SetCollisionProfileName(Mesh->GetName().StartsWith(TEXT("SM_T2Details")) ? TEXT("NoCollision") : TEXT("BlockAll"));
        Part->FinishSpawning(Pose);
        // Fixed scenery is local to each world. Never replicate a relative movement base for it.
        Component->SetMobility(EComponentMobility::Static);
    }
    for (auto& Pair:Old)
        if (!Pair.Key->RemoveInstances(Pair.Value)) UE_LOG(LogTemp,Error,TEXT("T2 instance removal failed"));
    if (World.GetNetMode()!=NM_DedicatedServer) PortoT2::Illuminate(*Created[0]);
#if !UE_BUILD_SHIPPING
    PortoT2Test::Check(World);
#endif
    UE_LOG(LogTemp,Display,TEXT("T2 PortoGaia sections=%d replaced=45 turn=%.0f"),Created.Num(),Turn);
}

