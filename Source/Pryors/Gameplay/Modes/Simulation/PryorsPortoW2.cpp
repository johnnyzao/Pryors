#include "PryorsPortoW2.h"
#include "PryorsSceneryDetail.h"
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
namespace PortoW2Test { void Start(UWorld& World,const FTransform& Frame); }
#endif

namespace PortoW2
{
    // Local +X runs east along the frontage. +Y goes into the building.
    static FTransform Frame()
    {
        return FTransform(FRotator(0,.556184394,0),FVector(-23000.65,44001.1,4450));
    }

    static bool IsOriginal(const FTransform& T,const FTransform& Shop)
    {
        const FVector P=Shop.InverseTransformPosition(T.GetLocation());
        const FVector S=T.GetScale3D();
        if (P.Equals(FVector(0,1350,570.2),1.) && S.Equals(FVector(41,27,16.418),.02)) return true;
        if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y-1350)-675)<1 && FMath::Abs(P.Z-1456.1)<1 &&
            FMath::Abs(S.Y-41.35)<.02 && FMath::Abs(S.Z-.24)<.01) return true;
        if (!S.Equals(FVector(1.2,.12,1.85),.01) || FMath::Abs(FMath::Abs(P.Y-1350)-1352.7)>1) return false;
        const int32 Row=FMath::RoundToInt((P.Z-181.1)/335.);
        const int32 Col=FMath::RoundToInt(P.X*11./4100.);
        return Row>=0 && Row<4 && FMath::Abs(Col)<=5 && FMath::Abs(P.Z-181.1-Row*335.)<1 && FMath::Abs(P.X-Col*4100./11.)<1;
    }

    struct FBatch
    {
        UHierarchicalInstancedStaticMeshComponent* Parts;
        TArray<int32> Indices;
    };

    static int32 FindOriginal(UWorld& World,const FTransform& Shop,TArray<FBatch>& Batches)
    {
        int32 Total=0;
        for (TActorIterator<APryorsScenery> It(&World);It;++It)
        {
            auto* Parts=It->Pieces.Get();
            if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
            if (!Parts->Bounds.GetBox().ExpandBy(3600.).IsInsideOrOn(Shop.GetLocation())) continue;
            FBatch Batch{Parts,{}};
            for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform T;
                if (Parts->GetInstanceTransform(I,T,true) && IsOriginal(T,Shop)) Batch.Indices.Add(I);
            }
            Total+=Batch.Indices.Num();
            if (!Batch.Indices.IsEmpty()) Batches.Add(MoveTemp(Batch));
        }
        return Total;
    }

    static int32 PlaceFixtures(AActor& Hall)
    {
        TMap<FString,UInstancedStaticMeshComponent*> Groups;
        int32 Count=0;
        auto Put=[&](const TCHAR* Name,double X,double Y,double Z=0.,double Yaw=-90.)
        {
            const bool Gun=FCString::Strcmp(Name,TEXT("KA47"))==0;
            auto*& Group=Groups.FindOrAdd(FString(Name));
            if (!Group)
            {
                const FString Path=Gun ? FString(TEXT("/Game/Pryors/Equipment/Weapons/KA47/SM_KA47.SM_KA47")) :
                    FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/SM_%s.SM_%s"),Name,Name);
                auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
                if (!Mesh) { UE_LOG(LogTemp,Error,TEXT("W2 missing %s"),*Path); return; }
                const FName ComponentName(*FString::Printf(TEXT("W2_%s"),Name));
                Group=NewObject<UInstancedStaticMeshComponent>(&Hall,ComponentName);
                Group->SetNetAddressable();
                Group->SetupAttachment(Hall.GetRootComponent());
                Group->SetMobility(EComponentMobility::Static);
                Group->SetStaticMesh(Mesh);
                Group->SetGenerateOverlapEvents(false);
                Group->SetCanEverAffectNavigation(false);
                Group->SetCollisionProfileName(Gun || FCString::Strcmp(Name,TEXT("GlassCase_Glass"))==0 ? TEXT("NoCollision") : TEXT("BlockAll"));
                Group->SetCullDistances(3500,5500);
            }
            FTransform Pose(FRotator(0,Yaw,Gun ? 90 : 0),FVector(X,Y,Z));
            if (Gun)
            {
                const FBox Bounds=Group->GetStaticMesh()->GetBoundingBox().TransformBy(Pose);
                Pose.AddToTranslation(FVector(X-Bounds.GetCenter().X,Y-Bounds.GetCenter().Y,Z-Bounds.Min.Z));
            }
            if (Group->AddInstance(Pose)!=INDEX_NONE) ++Count;
        };
        for (int32 Side : {-1,1})
        {
            for (int32 I=0;I<8;++I) Put(TEXT("GunCabinet"),Side*1976,265+185*I,0,Side>0 ? 180 : 0);
            for (int32 Y : {480,1100}) for (int32 I=0;I<3;++I)
            {
                const double X=Side*(500+185*I), CaseX=Side*(1300+125*I);
                Put(TEXT("Counter"),X,Y);
                Put(TEXT("KA47"),X,Y,105,0);
                Put(TEXT("GlassCase_Body"),CaseX,Y);
                Put(TEXT("GlassCase_Glass"),CaseX,Y-25.6,73);
            }
            for (int32 I=0;I<6;++I) Put(TEXT("GunCabinet"),Side*(310+127*I),1752);
            for (int32 I=0;I<4;++I)
            {
                const double X=Side*(325+182*I);
                Put(TEXT("Counter"),X,1470);
                Put(I ? TEXT("EvidenceBox") : TEXT("CashRegister"),X,1470,105);
                Put(TEXT("FilingCabinet"),Side*(300+58*I),2620);
            }
            for (int32 I=0;I<3;++I)
            {
                Put(TEXT("Sofa"),Side*(1200+215*I),100,0,90);
                Put(TEXT("LargeSafe"),Side*(1600+129*I),2600);
                Put(TEXT("LargeLocker"),Side*(810+112*I),2600);
                Put(TEXT("WoodCrate"),Side*1920,2000+165*I);
                Put(TEXT("Table"),Side*(1000+137*I),2200);
                Put(TEXT("EvidenceBox"),Side*(1000+137*I),2200,76);
            }
            Put(TEXT("Desk"),Side*390,2240);
            Put(TEXT("SmallSafe"),Side*390,2240,76);
            Put(TEXT("Sofa"),Side*622,2300,0,Side>0 ? 180 : 0);
        }
        for (auto& Pair:Groups)
        {
            if (!Pair.Value) continue;
            Pair.Value->RegisterComponent();
            UPryorsSceneryDetail::QueueBatch(*Pair.Value);
        }
        return Count;
    }

    static void Dress(AActor& Hall)
    {
        auto* Text=NewObject<UTextRenderComponent>(&Hall);
        Text->SetupAttachment(Hall.GetRootComponent());
        Text->SetMobility(EComponentMobility::Movable);
        Text->SetRelativeLocationAndRotation(FVector(0,-17,369),FRotator(0,-90,0));
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetTextRenderColor(FColor(226,220,208));
        Text->SetWorldSize(64);
        Text->RegisterComponent();
        PryorsText::Sign(*Text,TEXT("GUN SHOP"));
        for (int32 X=-1600;X<=1600;X+=800) for (int32 Y=400;Y<=2200;Y+=600)
        {
            auto* Light=NewObject<UPointLightComponent>(&Hall);
            Light->SetupAttachment(Hall.GetRootComponent());
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetRelativeLocation(FVector(X,Y,375));
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetIntensity(96);
            Light->SetAttenuationRadius(600);
            Light->SetLightColor(FLinearColor(1.f,.88f,.72f));
            Light->SetSourceRadius(15);
            Light->MaxDrawDistance=3900;
            Light->RegisterComponent();
        }
    }
}

void UPryorsPortoW2::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld() || !PryorsMaps::IsTwin(&World)) return;
    const FTransform Shop=PortoW2::Frame();
    TArray<PortoW2::FBatch> Batches;
    const int32 Found=PortoW2::FindOriginal(World,Shop,Batches);
    if (Found!=91) { UE_LOG(LogTemp,Error,TEXT("W2 expected 91 original instances, found %d"),Found); return; }
    auto* Model=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoW2/SM_W2_Shell.SM_W2_Shell"));
    if (!Model) { UE_LOG(LogTemp,Error,TEXT("W2 missing shell")); return; }
    // Both peers build the shop locally. Give the walking surface one stable network path.
    FActorSpawnParameters Params;
    Params.Name=TEXT("PortoW2Hall");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Shop,Params);
    if (!Hall) return;
    Hall->SetNetAddressable();
    auto* Mesh=Hall->GetStaticMeshComponent();
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetStaticMesh(Model);
    Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoW2"));
    Hall->FinishSpawning(Shop);
    Mesh->SetMobility(EComponentMobility::Static);
    const int32 Count=PortoW2::PlaceFixtures(*Hall);
    if (Count!=142) { Hall->Destroy(); UE_LOG(LogTemp,Error,TEXT("W2 incomplete fixtures %d"),Count); return; }
    for (auto& Batch:Batches)
        if (!Batch.Parts->RemoveInstances(Batch.Indices,true)) { UE_LOG(LogTemp,Error,TEXT("W2 failed to clear frontage")); return; }
    if (World.GetNetMode()!=NM_DedicatedServer) PortoW2::Dress(*Hall);
    UE_LOG(LogTemp,Display,TEXT("W2 installed originals=%d fixtures=%d centre=%s base=%s static=%d stable=%d"),
        Found,Count,*Hall->GetActorLocation().ToString(),*Mesh->GetPathName(),int32(Mesh->Mobility==EComponentMobility::Static),
        int32(Hall->IsNameStableForNetworking() && Mesh->IsNameStableForNetworking()));
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsW2Check"))) PortoW2Test::Start(World,Shop);
#endif
}

