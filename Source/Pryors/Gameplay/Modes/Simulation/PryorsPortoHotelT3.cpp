#include "PryorsPortoHotelT3.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#if !UE_BUILD_SHIPPING
#include "Misc/CommandLine.h"
namespace PortoHotelT3Test
{
    void Start(UWorld& World,const FTransform& Site);
    void Observe(UWorld& World,const FTransform& Site);
}
#endif

namespace PortoHotelT3
{
    // Local X follows the street, local Y runs into the lot. Units are centimetres.
    static const FTransform Site(FRotator(0,-7.17724585,0),FVector(-42146.95,44546.8,4267.8845));
    using FGroups=TMap<UHierarchicalInstancedStaticMeshComponent*,TArray<int32>>;

    static bool FindShell(UWorld& World,FGroups& Matches)
    {
        int32 Walls=0,Roofs=0,Panes=0;
        for (TActorIterator<APryorsScenery> It(&World);It;++It)
        {
            auto* Parts=It->Pieces.Get();
            if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
            if (!Parts->Bounds.GetBox().Intersect(FBox::BuildAABB(Site.TransformPosition(FVector(0,1350,500)),FVector(1800,1700,1300)))) continue;
            for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform T;
                if (!Parts->GetInstanceTransform(I,T,true)) continue;
                const FVector P=Site.InverseTransformPosition(T.GetLocation());
                if (FMath::Abs(P.X)>1501 || FMath::Abs(P.Y-1350)>1354) continue;
                const FVector S=T.GetScale3D();
                if (P.Equals(FVector(0,1350,561.7655),1.) && S.Equals(FVector(30,27,16.619),.01)) ++Walls;
                else if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y-1350)-675)<1 &&
                    FMath::Abs(P.Z-1457.7155)<1 && S.Equals(FVector(13.86245,30.35,.24),.02)) ++Roofs;
                else if (FMath::Abs(FMath::Abs(P.Y-1350)-1352.7)<1 && S.Equals(FVector(1.2,.12,1.85),.01)) ++Panes;
                else continue;
                Matches.FindOrAdd(Parts).Add(I);
            }
        }
        if (Walls==1 && Roofs==2 && Panes==64) return true;
        UE_LOG(LogTemp,Warning,TEXT("T3 kept existing frontage: body=%d roofs=%d panes=%d"),Walls,Roofs,Panes);
        return false;
    }

    static void Illuminate(AActor& Hotel)
    {
        auto Lamp=[&Hotel](double X,double Y,double Z)
        {
            auto* Light=NewObject<UPointLightComponent>(&Hotel);
            Light->SetupAttachment(Hotel.GetRootComponent());
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetRelativeLocation(Hotel.GetActorTransform().InverseTransformPosition(Site.TransformPosition(FVector(X,Y,Z))));
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetIntensity(85.f);
            Light->SetLightColor(FLinearColor(1.f,.86f,.69f));
            Light->SetAttenuationRadius(510.f);
            Light->SetCastShadows(false);
            Light->MaxDrawDistance=2600.f;
            Light->RegisterComponent();
        };
        for (int32 X : {-1000,0,1000})
        {
            for (int32 Y : {500,1100,2400}) Lamp(X,Y,282);
            for (int32 F=1;F<4;++F) Lamp(X,1250,282+335*F);
        }
        Lamp(0,1700,282);
        for (int32 F=1;F<4;++F)
        {
            for (int32 X : {-1125,-375,375,1125}) Lamp(X,600,280+335*F);
            for (int32 X : {-350,350}) Lamp(X,1900,280+335*F);
        }
    }
}

void UPryorsPortoHotelT3::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    auto* Model=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/T3/SM_T3.SM_T3"));
    if (!Model) { UE_LOG(LogTemp,Error,TEXT("T3 hotel mesh missing")); return; }
    PortoHotelT3::FGroups Matches;
    if (!PortoHotelT3::FindShell(World,Matches)) return;
    const FBox Bounds=Model->GetBoundingBox();
    const FVector Size=Bounds.GetSize();
    const bool DepthY=FMath::IsNearlyEqual(Size.Y,2700.,2.);
    if (!FMath::IsNearlyEqual(DepthY ? Size.X : Size.Y,3000.,2.) ||
        !FMath::IsNearlyEqual(DepthY ? Size.Y : Size.X,2700.,2.)) return;
    // Keep the asymmetrical east and west threshold slopes on their surveyed sides.
    const double Turn=DepthY ? (Bounds.Min.Y<-2600 ? 0. : 180.) : (Bounds.Max.X>2600 ? 90. : -90.);
    const FTransform At(FRotator(0,PortoHotelT3::Site.Rotator().Yaw+Turn,0),PortoHotelT3::Site.GetLocation(),FVector(1,-1,1));
    FActorSpawnParameters Params;
    Params.Name=TEXT("PryorsPortoHotelT3Floor");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hotel=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),At,Params);
    if (!Hotel) return;
    Hotel->SetNetAddressable();
    auto* Mesh=Hotel->GetStaticMeshComponent();
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetStaticMesh(Model);
    Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    Hotel->Tags.Add(TEXT("PortoT3"));
    Hotel->FinishSpawning(At);
    Mesh->SetMobility(EComponentMobility::Static);
    bool bRemoved=true;
    for (auto& Pair : Matches)
        if (!Pair.Key->RemoveInstances(Pair.Value,true))
        {
            bRemoved=false;
            UE_LOG(LogTemp,Error,TEXT("T3 failed to remove %d frontage instances"),Pair.Value.Num());
        }
    if (World.GetNetMode()!=NM_DedicatedServer) PortoHotelT3::Illuminate(*Hotel);
    if (bRemoved) UE_LOG(LogTemp,Display,TEXT("T3 hotel installed at %s, replaced 67 instances"),*At.GetLocation().ToString());
#if !UE_BUILD_SHIPPING
    if (bRemoved && World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsT3Check")))
        PortoHotelT3Test::Start(World,PortoHotelT3::Site);
    if (bRemoved && World.GetNetMode()==NM_Client && FParse::Param(FCommandLine::Get(),TEXT("PryorsT3Check")))
        PortoHotelT3Test::Observe(World,PortoHotelT3::Site);
#endif
}
