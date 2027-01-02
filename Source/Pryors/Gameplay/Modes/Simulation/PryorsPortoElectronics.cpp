#include "PryorsPortoElectronics.h"
#include "PryorsElectronics.h"
#include "PryorsFieldCache.h"
#include "PryorsShopGlass.h"
#include "PryorsGameMode.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "PryorsText.h"
#include "PryorsTownLoot.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#if !UE_BUILD_SHIPPING
namespace PortoElectronicsTest { void Start(UWorld& World); }
#endif

namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); }

namespace PortoElectronics
{
    // Match only the generated cube body, roof and windows of River building 50.
    static int32 ClearFrontage(UWorld& World,const FTransform& Shop)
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
                if (FMath::Abs(P.X)>3001 || FMath::Abs(P.Y)>1360) continue;
                const FVector S=T.GetScale3D();
                const bool Body=P.Equals(FVector(0,0,312.5),1.) && S.Equals(FVector(60,27,8.25),.02);
                const bool Roof=FMath::Abs(P.Z-790)<1 && FMath::Abs(FMath::Abs(P.Y)-675)<1 && FMath::Abs(S.Y-60.35)<.02;
                const bool Pane=FMath::Abs(FMath::Abs(P.Y)-1352.7)<1 && (FMath::Abs(P.Z-185)<1 || FMath::Abs(P.Z-520)<1) && S.Equals(FVector(1.2,.12,1.85),.01);
                if (Body || Roof || Pane) Indices.Add(I);
            }
            if (Indices.Num() && Parts->RemoveInstances(Indices)) Removed+=Indices.Num();
        }
        return Removed;
    }

    static void Dress(AActor& Hall)
    {
        auto* Text=NewObject<UTextRenderComponent>(&Hall);
        Text->SetupAttachment(Hall.GetRootComponent());
        Text->SetRelativeLocationAndRotation(FVector(0,1273,359),FRotator(0,90,0));
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetTextRenderColor(FColor(243,227,195));
        Text->SetWorldSize(77);
        Text->RegisterComponent();
        PryorsText::Sign(*Text,TEXT("Electronics"));
        auto Lamp=[&Hall](FVector Point,float Reach,float Power)
        {
            auto* Light=NewObject<UPointLightComponent>(&Hall);
            Light->SetupAttachment(Hall.GetRootComponent());
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetRelativeLocation(Point);
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetIntensity(Power);
            Light->SetLightColor(FLinearColor(1.f,.8f,.55f));
            Light->SetAttenuationRadius(Reach);
            Light->SetSourceRadius(12);
            Light->SetSpecularScale(.25f);
            Light->MaxDrawDistance=3500;
            Light->RegisterComponent();
        };
        for (int32 X=-960;X<=960;X+=480)
            for (int32 Y=600+(FMath::Abs(X)==480 ? 400 : 0);Y>=-1000;Y-=800)
                Lamp(FVector(X,Y,339),745,91);
        Lamp(FVector(-459,-165,149),214,5);
        Lamp(FVector(-604,-1196,120),204,5);
    }

    static void Furnish(APryorsGameMode& GM,const FTransform& Shop)
    {
        const auto Pieces=PryorsTestTown::Pieces();
        for (int32 I=0;I<Pieces.Num();++I)
        {
            const auto& Piece=Pieces[I];
            const FVector Local=Piece.At-PryorsElectronics::Centre;
            if (FMath::Abs(Local.X)>1200 || FMath::Abs(Local.Y)>1250) continue;
            if (Piece.Model!=9 && Piece.Model!=11) continue;
            const FRotator Rotation=Shop.Rotator()+FRotator(0,Piece.Yaw,0);
            auto* Box=APryorsFieldCache::Create(*GM.GetWorld(),APryorsFieldCache::Crate,
                Shop.TransformPosition(Local),PryorsHeistAdmin::PieceName(Piece.Model),{},Rotation);
            if (!Box) continue;
            Box->HeistSite=-2-Piece.Model;
            if (Piece.Stock==PryorsTestTown::EStock::Computers) Box->ElectronicsDisplay=PryorsElectronics::Computers;
            if (Piece.Stock==PryorsTestTown::EStock::Phones) Box->ElectronicsDisplay=PryorsElectronics::Phones;
            if (Box->ElectronicsDisplay) PryorsElectronics::Stock(GM,*Box);
            else Box->Stock=PryorsTownLoot::Fill(GM,I,Piece.Model);
            Box->SetBare(false);
            Box->SetFurnitureState(0);
            Box->Dress();
        }
        PryorsElectronics::Build(GM);
    }
}

void UPryorsPortoElectronics::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    const FTransform Shop=PryorsElectronics::ShopTransform(&World);
    auto* Model=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Electronics/SM_ElectronicsHall.SM_ElectronicsHall"));
    if (!Model) { UE_LOG(LogTemp,Error,TEXT("E2 missing shop mesh")); return; }
    FActorSpawnParameters Params;
    Params.Name=TEXT("PortoE2Hall");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Shop,Params);
    if (!Hall) return;
    // Both peers build this floor locally. Resolve movement corrections by the same stable path.
    Hall->SetNetAddressable();
    auto* Mesh=Hall->GetStaticMeshComponent();
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetStaticMesh(Model);
    Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoE2"));
    Hall->FinishSpawning(Shop);
    Mesh->SetMobility(EComponentMobility::Static);
    const int32 Removed=PortoElectronics::ClearFrontage(World,Shop);
    if (World.GetNetMode()!=NM_DedicatedServer) PortoElectronics::Dress(*Hall);
    if (auto* GM=World.GetAuthGameMode<APryorsGameMode>())
    {
        PortoElectronics::Furnish(*GM,Shop);
        APryorsShopGlass::Install(World,EPryorsShopGlassPreset::Electronics,Shop);
    }
    UE_LOG(LogTemp,Display,TEXT("E2 hall at %s removed=%d expected=71"),*Hall->GetActorLocation().ToString(),Removed);
#if !UE_BUILD_SHIPPING
    if ((World.GetNetMode()==NM_ListenServer || World.GetNetMode()==NM_Client) &&
        FParse::Param(FCommandLine::Get(),TEXT("PryorsE2Check")))
        PortoElectronicsTest::Start(World);
#endif
}
