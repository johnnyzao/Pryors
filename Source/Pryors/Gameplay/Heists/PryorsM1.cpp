#include "PryorsM1.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#if !UE_BUILD_SHIPPING
#include "Misc/CommandLine.h"
namespace PortoM1Test { void Start(UWorld& World, const FTransform& Site); }
#endif

bool PryorsM1::Build(UWorld& World, const FTransform& Site, const FName& Tag, TArray<FVector>& Points)
{
    // Match the replicated drawers, wardrobe and safe in the existing house order.
    const auto AddCaches = [&]()
    {
        for (const FVector& Offset : {FVector(-605,-420,24), FVector(1770,555,416), FVector(-1780,700,24)})
            Points.Add(Site.TransformPosition(Offset));
    };
    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        if (!It->ActorHasTag(Tag)) continue;
        AddCaches();
        return true;
    }
    auto* Mesh = LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/M1/SM_M1.SM_M1"));
    if (!Mesh) return false;
    FActorSpawnParameters Params;
    Params.ObjectFlags |= RF_Transient;
    Params.Name = TEXT("PryorsPortoM1Floor");
    auto* Building = World.SpawnActor<AActor>(FVector::ZeroVector,FRotator::ZeroRotator,Params);
    if (!Building) return false;
    Building->SetNetAddressable();
    auto* Shell = NewObject<UStaticMeshComponent>(Building,TEXT("M1Shell"));
    Shell->SetNetAddressable();
    Building->SetRootComponent(Shell);
    Shell->SetMobility(EComponentMobility::Static);
    Shell->SetStaticMesh(Mesh);
    Shell->SetWorldTransform(Site);
    Shell->SetCollisionProfileName(TEXT("BlockAll"));
    Shell->SetGenerateOverlapEvents(false);
    Shell->SetCanEverAffectNavigation(false);
    Shell->RegisterComponent();
    Building->Tags.Add(Tag);
    AddCaches();
    if (World.GetNetMode()!=NM_DedicatedServer)
    {
        for (double Z : {282.,642.})
        for (double X : {-1280.,-380.,490.,1350.})
        for (double Y : {-430.,430.})
        {
            if (X==490. && Y<0. && Z<400.) continue;
            auto* Light = NewObject<UPointLightComponent>(Building);
            Light->SetupAttachment(Shell);
            Light->SetRelativeLocation(FVector(X,Y,Z));
            Light->SetCastShadows(false);
            Light->SetAttenuationRadius(650.f);
            Light->SetIntensity(850.f);
            Light->SetLightColor(FLinearColor(1.f,.92f,.82f));
            Light->RegisterComponent();
        }
    }
    UE_LOG(LogTemp,Display,TEXT("M1 Porto site 4 loaded at %s"),*Site.ToString());
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsM1Test")))
        PortoM1Test::Start(World,Site);
#endif
    return true;
}

