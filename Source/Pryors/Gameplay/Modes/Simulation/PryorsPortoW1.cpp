#include "PryorsPortoW1.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "PryorsText.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"

#if !UE_BUILD_SHIPPING
namespace PortoW1Test
{
    void Start(UWorld& World,const FTransform& Site);
    void Observe(UWorld& World,const FTransform& Site);
}
#endif

namespace PortoW1
{
    static UStaticMesh* LoadPart(const TCHAR* Part)
    {
        const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/PortoW1/SM_W1_%s.SM_W1_%s"),Part,Part);
        return LoadObject<UStaticMesh>(nullptr,*Path);
    }

    // Only the generated forms of building 210. Instance indices can change as other shops load.
    static bool Match(const FTransform& Site,const FTransform& T)
    {
        const FVector P=Site.InverseTransformPosition(T.GetLocation());
        if (FMath::Abs(P.X)>1051 || FMath::Abs(P.Y)>1004) return false;
        const FVector S=T.GetScale3D();
        if (P.Equals(FVector(0,0,587.2),1.) && S.Equals(FVector(21,20,16.156),.01)) return true;
        if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y)-500)<1 && FMath::Abs(P.Z-1460)<1 &&
            S.Equals(FVector(10.38415,21.35,.24),.01)) return true;
        if (!S.Equals(FVector(1.2,.12,1.85),.01) || FMath::Abs(FMath::Abs(P.Y)-1002)>1) return false;
        const int32 Row=FMath::RoundToInt((P.Z-185.)/335.);
        const int32 Column=FMath::RoundToInt((P.X+875.)/350.);
        return Row>=0 && Row<4 && Column>=0 && Column<6 &&
            FMath::Abs(P.Z-185.-335.*Row)<1 && FMath::Abs(P.X+875.-350.*Column)<1;
    }

    static int32 ReplaceFrontage(UWorld& World,const FTransform& Site)
    {
        TMap<UHierarchicalInstancedStaticMeshComponent*,TArray<int32>> Pending;
        int32 Count=0;
        for (TActorIterator<APryorsScenery> It(&World);It;++It)
        {
            auto* Group=It->Pieces.Get();
            if (!Group || !Group->GetStaticMesh() ||
                Group->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
            if (!Group->GetBounds().GetBox().ExpandBy(1700.).IsInsideOrOn(Site.GetLocation())) continue;
            TArray<int32> Found;
            for (int32 I=Group->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform T;
                if (Group->GetInstanceTransform(I,T,true) && Match(Site,T)) Found.Add(I);
            }
            Count+=Found.Num();
            if (!Found.IsEmpty()) Pending.Add(Group,MoveTemp(Found));
        }
        // A reserved plot is already clear. Reject partially matching scenery.
        if (Count!=0 && Count!=51) return -1;
        for (auto& Pair:Pending)
            if (!Pair.Key->RemoveInstances(Pair.Value,true)) return -1;
        return Count;
    }

    static int32 Dress(AActor& Hall)
    {
        auto Sign=[&](const TCHAR* Caption,FVector Position,float Size,FColor Colour)
        {
            auto* Label=NewObject<UTextRenderComponent>(&Hall);
            Label->SetupAttachment(Hall.GetRootComponent());
            Label->SetMobility(EComponentMobility::Movable);
            Label->SetRelativeLocationAndRotation(Position,FRotator(0,-90,0));
            Label->SetWorldSize(Size);
            Label->SetHorizontalAlignment(EHTA_Center);
            Label->SetVerticalAlignment(EVRTA_TextCenter);
            Label->SetTextRenderColor(Colour);
            Label->RegisterComponent();
            PryorsText::Sign(*Label,Caption);
        };
        Sign(TEXT("GUN SHOP"),FVector(0,-1002,362),53,FColor(226,220,208));
        const FColor Ink(15,13,12);
        Sign(TEXT("Pistol Ammo"),FVector(88,913,194),9,Ink);
        Sign(TEXT("Rifle Ammo"),FVector(201,913,194),9,Ink);
        Sign(TEXT("Shotgun Shells"),FVector(314,913,194),9,Ink);
        for (int32 X : {-700,-235,235,700})
            for (int32 Y : {-700,-250,160,660})
            {
                auto* Light=NewObject<UPointLightComponent>(&Hall);
                Light->SetupAttachment(Hall.GetRootComponent());
                Light->SetMobility(EComponentMobility::Movable);
                Light->SetRelativeLocation(FVector(X,Y,353));
                Light->SetCastShadows(false);
                Light->SetIntensityUnits(ELightUnits::Candelas);
                Light->SetLightColor(FLinearColor(1.f,.88f,.72f));
                Light->SetIntensity(78);
                Light->SetAttenuationRadius(530);
                Light->SetSpecularScale(.22f);
                Light->MaxDrawDistance=3400;
                Light->RegisterComponent();
            }
        int32 Total=0;
        auto AddStock=[&](const TCHAR* Part,const auto& Poses)
        {
            auto* Mesh=LoadPart(Part);
            if (!Mesh) return;
            auto* Batch=NewObject<UInstancedStaticMeshComponent>(&Hall);
            Batch->SetupAttachment(Hall.GetRootComponent());
            Batch->SetMobility(EComponentMobility::Movable);
            Batch->SetStaticMesh(Mesh);
            Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Batch->SetCanEverAffectNavigation(false);
            Batch->SetGenerateOverlapEvents(false);
            Batch->SetCullDistances(1800,2750);
            TArray<FTransform> Instances;
            for (const auto& P:Poses)
                Instances.Emplace(FQuat(P[0],P[1],P[2],P[3]).GetNormalized(),FVector(P[4],P[5],P[6]),FVector(P[7],P[8],P[9]));
            Batch->AddInstances(Instances,false,false,false);
            Batch->RegisterComponent();
            Total+=Batch->GetInstanceCount();
        };
#include "PryorsPortoW1Stock.inl"
        return Total;
    }
}

void UPryorsPortoW1::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    const FTransform Site(FRotator(0,-5.16083507,0),FVector(47421.9,-46106.7,4185.2));
    auto* Building=PortoW1::LoadPart(TEXT("Building"));
    auto* Entry=PortoW1::LoadPart(TEXT("Entry"));
    if (!Building || !Entry) { UE_LOG(LogTemp,Error,TEXT("W1 missing structure or entry")); return; }
    // Both peers build the same stationary movement bases independently of spawn order.
    FActorSpawnParameters Params;
    Params.Name=TEXT("PortoW1Hall");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Site,Params);
    if (!Hall) return;
    Hall->SetNetAddressable();
    auto* Root=Hall->GetStaticMeshComponent();
    Root->SetNetAddressable();
    Root->SetMobility(EComponentMobility::Movable);
    Root->SetStaticMesh(Building);
    Root->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoW1"));
    Hall->FinishSpawning(Site);
    Root->SetMobility(EComponentMobility::Static);
    auto* Sill=NewObject<UStaticMeshComponent>(Hall,TEXT("PortoW1Sill"));
    Sill->SetNetAddressable();
    Sill->SetupAttachment(Root);
    Sill->SetMobility(EComponentMobility::Static);
    Sill->SetStaticMesh(Entry);
    Sill->SetCollisionProfileName(TEXT("BlockAll"));
    Sill->RegisterComponent();
    const bool bRender=World.GetNetMode()!=NM_DedicatedServer;
    const int32 Stock=bRender ? PortoW1::Dress(*Hall) : 0;
    if (bRender && Stock!=304)
    {
        Hall->Destroy();
        UE_LOG(LogTemp,Error,TEXT("W1 incomplete stock count=%d"),Stock);
        return;
    }
    const int32 Removed=PortoW1::ReplaceFrontage(World,Site);
    if (Removed<0)
    {
        Hall->Destroy();
        UE_LOG(LogTemp,Error,TEXT("W1 unexpected scenery at lot 210"));
        return;
    }
    UE_LOG(LogTemp,Display,TEXT("W1 PortoGaia lot=210 removed=%d stock=%d origin=%s"),Removed,Stock,*Hall->GetActorLocation().ToString());
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsW1Check")))
    {
        const bool bStable=Hall->IsNameStableForNetworking() && Root->IsNameStableForNetworking() &&
            Sill->IsNameStableForNetworking() && Root->GetMobility()==EComponentMobility::Static &&
            Sill->GetMobility()==EComponentMobility::Static;
        UE_LOG(LogTemp,Display,TEXT("W1_BASE stable=%d floor=%s sill=%s"),int32(bStable),*Root->GetPathName(),*Sill->GetPathName());
        if (World.GetNetMode()==NM_ListenServer) PortoW1Test::Start(World,Site);
        if (World.GetNetMode()==NM_Client) PortoW1Test::Observe(World,Site);
    }
#endif
}
