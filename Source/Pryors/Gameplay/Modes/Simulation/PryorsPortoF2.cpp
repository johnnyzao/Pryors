#include "PryorsPortoF2.h"
#include "PryorsShopGlass.h"
#include "PryorsDispensary.h"
#include "PryorsFieldCache.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameMode.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "PryorsText.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#if !UE_BUILD_SHIPPING
namespace PortoF2Test { void Start(UWorld& World,const FTransform& Shop); void Observe(UWorld& World,const FTransform& Shop); }
#endif

namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); }

namespace PryorsPortoF2
{
    struct FPlacement { int32 Model; double X,Y,Z,Yaw; };
#include "PryorsPortoF2.inl"
    static_assert(UE_ARRAY_COUNT(Fixtures)==88 && UE_ARRAY_COUNT(Lamps)==25);

    // Saved levels predating the reservation of building 431 still contain 51 cube instances.
    static int32 RemoveOldShell(UWorld& World,const FTransform& Shop)
    {
        int32 Removed=0;
        for (TActorIterator<APryorsScenery> It(&World);It;++It)
        {
            auto* Parts=It->Pieces.Get();
            if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
            TArray<int32> Indices;
            for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform T;
                if (!Parts->GetInstanceTransform(I,T,true)) continue;
                const FVector P=Shop.InverseTransformPosition(T.GetLocation());
                if (FMath::Abs(P.X)>1551 || FMath::Abs(P.Y)>1356) continue;
                const FVector S=T.GetScale3D();
                const bool Body=P.Equals(FVector(0,0,480),1.) && S.Equals(FVector(31,27,11.6),.01);
                const bool Roof=FMath::Abs(P.X)<1 && FMath::Abs(P.Z-1125)<1 && FMath::Abs(FMath::Abs(P.Y)-675)<1 &&
                    S.Equals(FVector(13.8625,31.35,.24),.01);
                const bool Pane=FMath::Abs(FMath::Abs(P.Y)-1352.7)<1 && S.Equals(FVector(1.2,.12,1.85),.01) &&
                    (FMath::Abs(P.Z-185)<1 || FMath::Abs(P.Z-520)<1 || FMath::Abs(P.Z-855)<1);
                if (Body || Roof || Pane) Indices.Add(I);
            }
            if (!Indices.IsEmpty() && Parts->RemoveInstances(Indices)) Removed+=Indices.Num();
        }
        return Removed;
    }

    static void FixturesForServer(APryorsGameMode& GM,const FTransform& Shop)
    {
        int32 Sequence[37]={};
        int32 Created=0,Entries=0;
        for (const FPlacement& P:Fixtures)
        {
            const auto* Set=PryorsDispensary::Goods(P.Model,Sequence[P.Model]++);
            if (!Set) continue;
            const FVector At=Shop.TransformPosition(FVector(P.X,P.Y,P.Z));
            auto* Box=APryorsFieldCache::Create(*GM.GetWorld(),APryorsFieldCache::Crate,At,
                PryorsHeistAdmin::PieceName(P.Model),{},FRotator(0,Shop.Rotator().Yaw+P.Yaw,0));
            if (!Box) continue;
            Box->HeistSite=-2-P.Model;
            for (const auto& Pick:Set->Picks)
            {
                if (!Pick.Kind) break;
                FPryorsFieldItem Item{GM.AllocateFieldItem(),uint8(Pick.Kind),0,false};
                Item.Count=FMath::RandRange(Pick.Low,Pick.High);
                Item.Rarity=uint8(Pick.Rarity);
                if (!PryorsFieldGrid::Insert(Box->Stock,Item))
                    UE_LOG(LogTemp,Error,TEXT("Porto F2 stock overflow at %s"),*At.ToString());
            }
            Box->SetBare(false);
            Box->SetFurnitureState(0);
            Box->Dress();
            Box->ForceNetUpdate();
            ++Created;
            Entries+=Box->Stock.Num();
        }
        UE_LOG(LogTemp,Display,TEXT("PORTO_F2 fixtures=%d entries=%d"),Created,Entries);
    }

    static void Display(AActor& Hall)
    {
        auto* Text=NewObject<UTextRenderComponent>(&Hall);
        Text->SetupAttachment(Hall.GetRootComponent());
        Text->SetRelativeLocationAndRotation(FVector(0,-1167,366),FRotator(0,-90,0));
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetWorldSize(64);
        Text->SetTextRenderColor(FColor(243,227,195));
        Text->RegisterComponent();
        PryorsText::Sign(*Text,TEXT("PHARMACY"));
        for (const FVector& At:Lamps)
        {
            auto* Light=NewObject<UPointLightComponent>(&Hall);
            Light->SetupAttachment(Hall.GetRootComponent());
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetRelativeLocation(At);
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetIntensity(22);
            Light->SetLightColor(FLinearColor(1.f,.8f,.55f));
            Light->SetSourceRadius(12);
            Light->SetSpecularScale(.25f);
            Light->MaxDistanceFadeRange=800;
            Light->SetAttenuationRadius(582);
            Light->MaxDrawDistance=3500;
            Light->RegisterComponent();
        }
    }
}

void UPryorsPortoF2::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld() || !PryorsMaps::IsTwin(&World)) return;
    const FTransform Shop=PryorsPortoF2::Placement();
    AStaticMeshActor* Hall=nullptr;
    for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
    {
        if (It->ActorHasTag(TEXT("PortoF2"))) { Hall=*It; break; }
    }
    if (!Hall)
    {
        auto* Model=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Pharmacy/SM_PortoF2.SM_PortoF2"));
        if (!Model) { UE_LOG(LogTemp,Error,TEXT("PORTO_F2 missing hall")); return; }
        // The movement base must have the same object path on both peers before a level rebuild.
        FActorSpawnParameters Params;
        Params.Name=TEXT("PortoF2Hall");
        Params.bDeferConstruction=true;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Shop,Params);
        if (!Hall) return;
        Hall->SetNetAddressable();
        auto* Mesh=Hall->GetStaticMeshComponent();
        Mesh->SetMobility(EComponentMobility::Movable);
        Mesh->SetStaticMesh(Model);
        Mesh->SetCollisionProfileName(TEXT("BlockAll"));
        Hall->Tags.Add(TEXT("PortoF2"));
        Hall->FinishSpawning(Shop);
        Mesh->SetMobility(EComponentMobility::Static);
    }
    const int32 Removed=PryorsPortoF2::RemoveOldShell(World,Shop);
    if (World.GetNetMode()!=NM_DedicatedServer) PryorsPortoF2::Display(*Hall);
    if (auto* GM=World.GetAuthGameMode<APryorsGameMode>())
    {
        PryorsPortoF2::FixturesForServer(*GM,Shop);
        APryorsShopGlass::Install(World,EPryorsShopGlassPreset::PortoF2,Shop);
    }
    UE_LOG(LogTemp,Display,TEXT("PORTO_F2 hall=%s removed=%d"),*Hall->GetActorLocation().ToString(),Removed);
#if !UE_BUILD_SHIPPING
    if (World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsF2Check")))
        PortoF2Test::Start(World,Shop);
    if (World.GetNetMode()==NM_Client && FParse::Param(FCommandLine::Get(),TEXT("PryorsF2Check")))
        PortoF2Test::Observe(World,Shop);
#endif
}
