#include "PryorsPortoGallery.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"

#if !UE_BUILD_SHIPPING
namespace PortoGalleryTest
{
    void Start(UWorld& World,const FTransform& Frame);
    void Observe(UWorld& World,const FTransform& Frame);
}
#endif

namespace PortoGallery
{
    // River layout 340. Local X points towards Rua do Cativo.
    static FTransform Site()
    {
        return FTransform(FRotator(0,2.621565627,0),FVector(30099.05,-42311.95,4187.));
    }

    static bool OriginalShell(const FTransform& Instance,const FTransform& Frame)
    {
        const FVector P=Frame.InverseTransformPosition(Instance.GetLocation());
        const FVector S=Instance.GetScale3D();
        if (P.Equals(FVector(0,0,408.85),1.) && S.Equals(FVector(23,20,12.941),.01)) return true;
        if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y)-500)<1 &&
            FMath::Abs(P.Z-1120.9)<1 && S.Equals(FVector(10.384,23.35,.24),.01)) return true;
        if (!S.Equals(FVector(1.2,.12,1.85),.01) || FMath::Abs(FMath::Abs(P.Y)-1002)>1) return false;
        const double Column=(P.X+1150.)*6./2300.-.5;
        const double Row=(P.Z-180.9)/335.;
        return Column>-.01 && Column<5.01 && Row>-.01 && Row<2.01 &&
            FMath::Abs(Column-FMath::RoundToInt(Column))<.003 && FMath::Abs(Row-FMath::RoundToInt(Row))<.003;
    }

    static void Illuminate(AActor& Hall)
    {
        for (int32 X : {700,200,-330,-850})
        for (int32 Y : {-600,0,600})
        {
            auto* Lamp=NewObject<UPointLightComponent>(&Hall);
            Lamp->SetupAttachment(Hall.GetRootComponent());
            Lamp->SetMobility(EComponentMobility::Movable);
            Lamp->SetRelativeLocation(FVector(X,Y,366));
            Lamp->SetCastShadows(false);
            Lamp->SetIntensityUnits(ELightUnits::Lumens);
            Lamp->SetIntensity(1650);
            Lamp->SetLightColor(FLinearColor(1.f,.82f,.62f));
            Lamp->SetAttenuationRadius(600);
            Lamp->SetSourceRadius(24);
            Lamp->MaxDrawDistance=3400;
            Lamp->RegisterComponent();
        }
    }

#if !UE_BUILD_SHIPPING
    static void Check(UWorld& World,const FTransform& Frame)
    {
        int32 Failures=0,Checks=0;
        for (int32 Side : {-1,1})
        {
            FVector Last=FVector::ZeroVector;
            for (int32 X=1300;X>=-550;X-=10)
            {
                const FVector Base=Frame.TransformPosition(FVector(X,Side*55,0));
                FHitResult Floor;
                if (!World.LineTraceSingleByChannel(Floor,Base+FVector(0,0,70),Base-FVector(0,0,160),ECC_Visibility))
                {
                    ++Failures;
                    continue;
                }
                const FVector At=Floor.ImpactPoint+FVector(0,0,98);
                if (X!=1300)
                {
                    if (FMath::Abs(At.Z-Last.Z)>3.) ++Failures;
                    for (int32 Reverse : {0,1})
                    {
                        FHitResult Hit;
                        if (World.SweepSingleByChannel(Hit,Reverse?At:Last,Reverse?Last:At,FQuat::Identity,
                            ECC_Pawn,FCollisionShape::MakeCapsule(40,92))) ++Failures;
                        ++Checks;
                    }
                }
                Last=At;
            }
        }
        UE_LOG(LogTemp,Display,TEXT("A1_CHECK sweeps=%d failures=%d"),Checks,Failures);
    }
#endif
}

void UPryorsPortoGallery::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    const FTransform Frame=PortoGallery::Site();
    auto* Building=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoA1/SM_A1Hall.SM_A1Hall"));
    auto* Slope=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoA1/SM_A1Ramp.SM_A1Ramp"));
    if (!Building || !Slope)
    {
        UE_LOG(LogTemp,Error,TEXT("A1 missing gallery assets"));
        return;
    }
    TMap<UHierarchicalInstancedStaticMeshComponent*,TArray<int32>> Removals;
    int32 Count=0;
    for (TActorIterator<APryorsScenery> It(&World);It;++It)
    {
        auto* Parts=It->Pieces.Get();
        if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
        for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
        {
            FTransform Item;
            if (Parts->GetInstanceTransform(I,Item,true) && PortoGallery::OriginalShell(Item,Frame))
            {
                Removals.FindOrAdd(Parts).Add(I);
                ++Count;
            }
        }
    }
    if (Count!=39 && Count!=0)
    {
        UE_LOG(LogTemp,Error,TEXT("A1 unexpected original shell count %d"),Count);
        return;
    }
    FActorSpawnParameters Params;
    Params.Name=TEXT("PortoA1Gallery");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Frame,Params);
    if (!Hall) return;
    // Both peers construct the same stationary movement bases at world startup.
    Hall->SetNetAddressable();
    auto* Body=Hall->GetStaticMeshComponent();
    Body->SetMobility(EComponentMobility::Movable);
    Body->SetStaticMesh(Building);
    Body->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoA1"));
    Hall->FinishSpawning(Frame);
    Body->SetMobility(EComponentMobility::Static);
    auto* Ramp=NewObject<UStaticMeshComponent>(Hall,TEXT("A1StreetRamp"));
    Ramp->SetNetAddressable();
    Ramp->SetupAttachment(Body);
    Ramp->SetMobility(EComponentMobility::Static);
    Ramp->SetStaticMesh(Slope);
    Ramp->SetCollisionProfileName(TEXT("BlockAll"));
    Ramp->RegisterComponent();
    for (auto& Pair : Removals)
    {
        if (!Pair.Key->RemoveInstances(Pair.Value))
            UE_LOG(LogTemp,Error,TEXT("A1 shell removal failed"));
    }
    if (World.GetNetMode()!=NM_DedicatedServer) PortoGallery::Illuminate(*Hall);
    UE_LOG(LogTemp,Display,TEXT("A1 gallery lot=340 removed=%d at=%s"),Count,*Hall->GetActorLocation().ToString());
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsA1Check")))
    {
        PortoGallery::Check(World,Frame);
        if (World.GetNetMode()==NM_ListenServer) PortoGalleryTest::Start(World,Frame);
        if (World.GetNetMode()==NM_Client) PortoGalleryTest::Observe(World,Frame);
    }
#endif
}
