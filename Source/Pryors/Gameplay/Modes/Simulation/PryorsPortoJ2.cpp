#include "PryorsPortoJ2.h"
#include "PryorsSceneryDetail.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "PryorsText.h"
#include "Components/BoxComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "TimerManager.h"

#if !UE_BUILD_SHIPPING
namespace PortoJ2Test { void Observe(UWorld& World,const FTransform& Shop); void Start(UWorld& World,const FTransform& Shop); }
#endif

namespace PortoJ2
{
    static FTransform Site()
    {
        return FTransform(FRotator(0,-126.430208,0),FVector(19754.698055,46523.861374,4484));
    }

    // Only the 31 x 27 m block and its own roof and window instances at River index 365.
    static int32 ClearBlock(UWorld& World)
    {
        const FTransform Old(FRotator(0,-126.430008,0),FVector(19798.95,46491.2,4482.4));
        int32 Removed=0;
        for (TActorIterator<APryorsScenery> It(&World);It;++It)
        {
            auto* Batch=It->Pieces.Get();
            if (!Batch || !Batch->GetStaticMesh() || Batch->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
            TArray<int32> Indices;
            for (int32 I=Batch->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform At;
                if (!Batch->GetInstanceTransform(I,At,true)) continue;
                const FVector P=Old.InverseTransformPosition(At.GetLocation());
                if (FMath::Abs(P.X)>1551 || FMath::Abs(P.Y)>1354) continue;
                const FVector S=At.GetScale3D();
                const bool Body=P.Equals(FVector(0,0,291.3),1.) && S.Equals(FVector(31,27,8.674),.01);
                const bool Roof=FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y)-675)<1 &&
                    FMath::Abs(P.Z-790)<1 && S.Equals(FVector(13.86245,31.35,.24),.01);
                const bool Pane=FMath::Abs(FMath::Abs(P.Y)-1352.7)<1 && (FMath::Abs(P.Z-185)<1 ||
                    FMath::Abs(P.Z-520)<1) && S.Equals(FVector(1.2,.12,1.85),.01);
                if (Body || Roof || Pane) Indices.Add(I);
            }
            if (Indices.Num() && Batch->RemoveInstances(Indices)) Removed+=Indices.Num();
        }
        return Removed;
    }

    struct FPlacement { int32 Kind; double X,Y,Z,Yaw; };
    static constexpr FPlacement Stock[]={
#include "PryorsPortoJ2Stock.inl"
    };

    static void Dress(AStaticMeshActor& Hall)
    {
        const TCHAR* Paths[]={
            TEXT("/Game/Pryors/Environments/Interiors/SM_JewelryCounter_Body.SM_JewelryCounter_Body"),
            TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerRing.SM_JewellerRing"),
            TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerWatch.SM_JewellerWatch"),
            TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerNecklace.SM_JewellerNecklace"),
            TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerDiamonds.SM_JewellerDiamonds"),
            TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerWindowBust.SM_JewellerWindowBust"),
            TEXT("/Game/Pryors/Environments/Interiors/SM_JewelryCounter_Glass.SM_JewelryCounter_Glass"),
            TEXT("/Game/Pryors/Environments/Interiors/SM_JewelryCounter_Slider.SM_JewelryCounter_Slider")
        };
        for (int32 Index=0;Index<8;++Index)
        {
            auto* Model=LoadObject<UStaticMesh>(nullptr,Paths[Index]);
            if (!Model) { UE_LOG(LogTemp,Error,TEXT("J2 missing %s"),Paths[Index]); continue; }
            auto* Parts=NewObject<UHierarchicalInstancedStaticMeshComponent>(&Hall);
            Parts->SetupAttachment(Hall.GetRootComponent());
            Parts->SetMobility(EComponentMobility::Movable);
            Parts->SetStaticMesh(Model);
            Parts->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Parts->SetGenerateOverlapEvents(false);
            Parts->SetCanEverAffectNavigation(false);
            Parts->SetCastShadow(false);
            const int32 Kind=Index>=6 ? 0 : Index;
            if (Kind) Parts->SetCullDistances(2600,3400);
            TArray<FTransform> Local;
            for (const auto& Row:Stock)
                if (Row.Kind==Kind) Local.Emplace(FRotator(0,Row.Yaw,0),FVector(Row.X,Row.Y,Row.Z));
            Parts->RegisterComponent();
            UPryorsSceneryDetail::QueueBatch(*Parts);
            Parts->AddInstances(Local,false,false,false);
        }
        auto* Sign=NewObject<UTextRenderComponent>(&Hall);
        Sign->SetupAttachment(Hall.GetRootComponent());
        Sign->SetRelativeLocationAndRotation(FVector(0,1271,413),FRotator(0,90,0));
        Sign->SetHorizontalAlignment(EHTA_Center);
        Sign->SetVerticalAlignment(EVRTA_TextCenter);
        Sign->SetWorldSize(47);
        Sign->SetTextRenderColor(FColor(226,220,208));
        Sign->RegisterComponent();
        PryorsText::Sign(*Sign,TEXT("Jewelry Store"));
        for (int32 X:{-1050,0,1050}) for (int32 Y:{-870,-80,710})
        {
            auto* Lamp=NewObject<UPointLightComponent>(&Hall);
            Lamp->SetupAttachment(Hall.GetRootComponent());
            Lamp->SetMobility(EComponentMobility::Movable);
            Lamp->SetRelativeLocation(FVector(X,Y,325));
            Lamp->SetCastShadows(false);
            Lamp->SetIntensityUnits(ELightUnits::Candelas);
            Lamp->SetIntensity(91);
            Lamp->SetLightColor(FLinearColor(1.f,.84f,.67f));
            Lamp->SetAttenuationRadius(745);
            Lamp->SetSourceRadius(18);
            Lamp->MaxDrawDistance=3900;
            Lamp->RegisterComponent();
        }
    }
}

void UPryorsPortoJ2::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    auto* Building=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoJ2/SM_J2Hall.SM_J2Hall"));
    auto* Ramp=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoJ2/SM_J2Approach.SM_J2Approach"));
    if (!Building || !Ramp) { UE_LOG(LogTemp,Error,TEXT("J2 missing hall or approach")); return; }
    const FTransform At=PortoJ2::Site();
    FActorSpawnParameters Params;
    Params.Name=TEXT("PortoJ2Hall");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),At,Params);
    if (!Hall) return;
    // Every peer builds the same immobile floor and collision components locally.
    Hall->SetNetAddressable();
    auto* Mesh=Hall->GetStaticMeshComponent();
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetStaticMesh(Building);
    Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoJ2"));
    Hall->FinishSpawning(At);
    Mesh->SetMobility(EComponentMobility::Static);
    auto* Approach=NewObject<UStaticMeshComponent>(Hall,TEXT("J2StreetRamp"));
    Approach->SetNetAddressable();
    Approach->SetupAttachment(Mesh);
    Approach->SetMobility(EComponentMobility::Static);
    Approach->SetStaticMesh(Ramp);
    Approach->SetVisibility(false);
    Approach->SetCastShadow(false);
    Approach->SetCollisionProfileName(TEXT("BlockAll"));
    Approach->RegisterComponent();
    int32 CounterIndex=0;
    for (const auto& Row:PortoJ2::Stock)
    {
        if (Row.Kind) continue;
        const FName CounterName(*FString::Printf(TEXT("J2Counter%d"),CounterIndex++));
        auto* Case=NewObject<UBoxComponent>(Hall,CounterName);
        Case->SetNetAddressable();
        Case->SetMobility(EComponentMobility::Static);
        Case->SetupAttachment(Mesh);
        Case->SetRelativeLocation(FVector(Row.X,Row.Y,Row.Z+47.5));
        Case->InitBoxExtent(FVector(31,75,47.5));
        Case->SetCollisionProfileName(TEXT("BlockAll"));
        Case->SetGenerateOverlapEvents(false);
        Case->RegisterComponent();
    }
    const int32 Removed=PortoJ2::ClearBlock(World);
    if (World.GetNetMode()!=NM_DedicatedServer) PortoJ2::Dress(*Hall);
    UE_LOG(LogTemp,Display,TEXT("PORTO_J2 hall=%s replaced=%d placements=%d"),*Hall->GetActorLocation().ToString(),Removed,int32(UE_ARRAY_COUNT(PortoJ2::Stock)));
#if !UE_BUILD_SHIPPING
    if (World.GetNetMode()==NM_Client && FParse::Param(FCommandLine::Get(),TEXT("PryorsJ2Check")) &&
        FParse::Param(FCommandLine::Get(),TEXT("unattended"))) PortoJ2Test::Observe(World,At);
    if (World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsJ2Check")) &&
        FParse::Param(FCommandLine::Get(),TEXT("unattended"))) PortoJ2Test::Start(World,At);
#endif
}
