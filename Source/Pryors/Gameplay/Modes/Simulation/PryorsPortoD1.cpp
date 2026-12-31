#include "PryorsPortoD1.h"
#include "PryorsSceneryMesh.h"
#include "PryorsSceneryDetail.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "PryorsText.h"
#include "Components/BoxComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Components/InstancedStaticMeshComponent.h"
#if !UE_BUILD_SHIPPING
namespace PortoD1Test
{
    void Start(UWorld& World,const FTransform& Site);
    void Observe(UWorld& World,const FTransform& Site);
}
#endif

namespace PortoD1
{
    struct FPlacement
    {
        const TCHAR* Model;
        double X,Y,Z,Yaw;
        bool Furniture;
    };
    #include "PryorsPortoD1Layout.inl"

    // River layout 492 has one body, two roof panels and both rows of windows.
    // Accept a pre-cleared site when the shared map already reserves this building.
    static bool Replaceable(const FTransform& Local)
    {
        const FVector P=Local.GetTranslation();
        const FVector Scale=Local.GetScale3D();
        if (P.Equals(FVector(0,0,801.591),1.) && Scale.Equals(FVector(12,11,18.518),.01)) return true;
        if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y)-275)<1 && FMath::Abs(P.Z-1792.491)<1 &&
            FMath::Abs(Scale.Y-12.35)<.01 && FMath::Abs(Scale.Z-.24)<.01) return true;
        if (!Scale.Equals(FVector(1.2,.12,1.85),.01) || FMath::Abs(FMath::Abs(P.Y)-551.1)>1) return false;
        const int32 Column=FMath::RoundToInt(P.X/400.);
        const int32 Storey=FMath::RoundToInt((P.Z-182.491)/335.);
        return FMath::Abs(Column)<=1 && Storey>=0 && Storey<5 &&
            FMath::Abs(P.X-Column*400.)<1 && FMath::Abs(P.Z-182.491-Storey*335.)<1;
    }

    static int32 Clear(UWorld& World,const FTransform& Site)
    {
        TMap<UHierarchicalInstancedStaticMeshComponent*,TArray<int32>> Groups;
        int32 Count=0;
        for (TActorIterator<APryorsScenery> It(&World);It;++It)
        {
            auto* Parts=It->Pieces.Get();
            if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
            for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform T;
                if (!Parts->GetInstanceTransform(I,T,true) || FVector::DistSquared2D(T.GetLocation(),Site.GetLocation())>800.*800.) continue;
                if (!Replaceable(T.GetRelativeTransform(Site))) continue;
                Groups.FindOrAdd(Parts).Add(I);
                ++Count;
            }
        }
        if (Count!=0 && Count!=33) return -Count;
        for (auto& Group:Groups)
            if (!Group.Key->RemoveInstances(Group.Value)) return -1;
        return Count;
    }

    static void Dress(AStaticMeshActor& Hall)
    {
        auto* Label=NewObject<UTextRenderComponent>(&Hall);
        Label->SetupAttachment(Hall.GetRootComponent());
        Label->SetRelativeLocationAndRotation(FVector(0,550,345.5),FRotator(0,90,0));
        Label->SetHorizontalAlignment(EHTA_Center);
        Label->SetVerticalAlignment(EVRTA_TextCenter);
        Label->SetTextRenderColor(FColor(226,220,208));
        Label->SetWorldSize(53);
        Label->RegisterComponent();
        PryorsText::Sign(*Label,TEXT("EQUIPMENT"));
        for (int32 X : {-300,0,300}) for (int32 Y : {-170,200})
        {
            auto* Lamp=NewObject<UPointLightComponent>(&Hall);
            Lamp->SetupAttachment(Hall.GetRootComponent());
            Lamp->SetRelativeLocation(FVector(X,Y,345));
            Lamp->SetCastShadows(false);
            Lamp->SetIntensityUnits(ELightUnits::Candelas);
            Lamp->SetIntensity(85);
            Lamp->SetLightColor(FLinearColor(1.f,.92f,.82f));
            Lamp->SetAttenuationRadius(600);
            Lamp->MaxDrawDistance=3000;
            Lamp->RegisterComponent();
        }
    }

    static void Furnish(AStaticMeshActor& Hall,const TMap<FName,UStaticMesh*>& Models,bool ServerOnly)
    {
        TMap<FName,UInstancedStaticMeshComponent*> Stock;
        int32 FixtureIndex=0;
        for (const auto& Item:Layout)
        {
            if (!Item.Furniture && ServerOnly) continue;
            UStaticMesh* Mesh=Models.FindChecked(FName(Item.Model));
            const FRotator Rotation(0,Item.Yaw,0);
            const FVector Offset(Item.X,Item.Y,Item.Z);
            if (Item.Furniture)
            {
                const FBox Bounds=Mesh->GetBoundingBox();
                const FVector Pivot(Bounds.GetCenter().X,Bounds.GetCenter().Y,Bounds.Min.Z);
                if (!ServerOnly)
                {
                    auto* Part=NewObject<UPryorsSceneryMesh>(&Hall);
                    Part->SetupAttachment(Hall.GetRootComponent());
                    Part->SetStaticMesh(Mesh);
                    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Part->SetRelativeLocationAndRotation(Offset-Rotation.RotateVector(Pivot),Rotation);
                    Part->SetCullDistance(6000);
                    Part->RegisterComponent();
                }
                const FName FixtureName(*FString::Printf(TEXT("D1Fixture_%02d"),FixtureIndex++));
                auto* Block=NewObject<UBoxComponent>(&Hall,FixtureName);
                Block->SetNetAddressable();
                Block->SetMobility(EComponentMobility::Static);
                Block->SetupAttachment(Hall.GetRootComponent());
                Block->InitBoxExtent(Bounds.GetExtent());
                Block->SetRelativeLocationAndRotation(Offset+FVector(0,0,Bounds.GetExtent().Z),Rotation);
                Block->SetCollisionProfileName(TEXT("BlockAll"));
                Block->RegisterComponent();
            }
            else
            {
                auto*& Batch=Stock.FindOrAdd(FName(Item.Model));
                if (!Batch)
                {
                    Batch=NewObject<UInstancedStaticMeshComponent>(&Hall);
                    Batch->SetupAttachment(Hall.GetRootComponent());
                    Batch->SetStaticMesh(Mesh);
                    Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Batch->SetCullDistances(2000,3000);
                    Batch->SetCastShadow(false);
                    Batch->RegisterComponent();
                    UPryorsSceneryDetail::QueueBatch(*Batch);
                }
                Batch->AddInstance(FTransform(Rotation,Offset));
            }
        }
    }
}

void UPryorsPortoD1::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    const bool ServerOnly=World.GetNetMode()==NM_DedicatedServer;
    const FTransform Site(FRotator(0,33.30470244,0),FVector(-15571.05,-47996.25,4413.709));
    const FString Root=TEXT("/Game/Pryors/Environments/Interiors/");
    const FString Prefix=Root+TEXT("PortoD1/SM_D1_");
    auto* Building=LoadObject<UStaticMesh>(nullptr,*(Prefix+TEXT("Hall.SM_D1_Hall")));
    if (!Building) { UE_LOG(LogTemp,Error,TEXT("D1 missing building")); return; }
    TMap<FName,UStaticMesh*> Models;
    for (const auto& Item:PortoD1::Layout)
    {
        const FName Key(Item.Model);
        if ((!Item.Furniture && ServerOnly) || Models.Contains(Key)) continue;
        const FString Path=(Item.Furniture ? Root+TEXT("SM_") : Prefix)+Item.Model;
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".")+FPackageName::GetShortName(Path)));
        if (!Mesh) { UE_LOG(LogTemp,Error,TEXT("D1 missing %s"),*Path); return; }
        Models.Add(Key,Mesh);
    }
    // Both peers build the shop locally. Give every walkable base the same path.
    FActorSpawnParameters Params;
    Params.Name=TEXT("PortoD1Hall");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Site,Params);
    if (!Hall) return;
    Hall->SetNetAddressable();
    const int32 Removed=PortoD1::Clear(World,Site);
    if (Removed<0)
    {
        UE_LOG(LogTemp,Error,TEXT("D1 unexpected frontage match %d"),Removed);
        Hall->Destroy();
        return;
    }
    auto* Component=Hall->GetStaticMeshComponent();
    Component->SetNetAddressable();
    Component->SetMobility(EComponentMobility::Movable);
    Component->SetStaticMesh(Building);
    Component->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoD1"));
    Hall->FinishSpawning(Site);
    Component->SetMobility(EComponentMobility::Static);
    PortoD1::Furnish(*Hall,Models,ServerOnly);
    if (!ServerOnly) PortoD1::Dress(*Hall);
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsD1Check")))
    {
        UE_LOG(LogTemp,Display,TEXT("D1_BASE path=%s static=%d stable=%d"),*Component->GetPathName(),
            int32(Component->GetMobility()==EComponentMobility::Static),int32(Component->IsNameStableForNetworking() && Hall->IsNameStableForNetworking()));
        if (World.GetNetMode()==NM_ListenServer) PortoD1Test::Start(World,Site);
        if (World.GetNetMode()==NM_Client) PortoD1Test::Observe(World,Site);
    }
#endif
    UE_LOG(LogTemp,Display,TEXT("D1 placed at %s removed=%d models=%d"),*Hall->GetActorLocation().ToString(),Removed,Models.Num());
}

