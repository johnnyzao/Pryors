#include "PryorsE1.h"
#include "PryorsSceneryMesh.h"
#include "PryorsElectronics.h"
#include "PryorsFieldCache.h"
#include "PryorsGameMode.h"
#include "PryorsText.h"
#include "PryorsTownLoot.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#if !UE_BUILD_SHIPPING
namespace PryorsE1Test { void Start(UWorld& World); }
#endif

namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); }

namespace PryorsE1
{
    static void Dress(AActor& Hall)
    {
        auto* Text=NewObject<UTextRenderComponent>(&Hall);
        Text->SetupAttachment(Hall.GetRootComponent());
        Text->SetRelativeLocationAndRotation(FVector(0,1023,355),FRotator(0,90,0));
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
        for (int32 X=-1200;X<=1200;X+=600)
            for (int32 Y=700;Y>=-700;Y-=700)
                Lamp(FVector(X,Y,335),745,91);
        Lamp(FVector(-589,-165,145),214,5);
        Lamp(FVector(-604,-946,116),204,5);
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
                Shop.TransformPosition(Fit(Local)),PryorsHeistAdmin::PieceName(Piece.Model),{},Rotation);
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
        OpenDisplays(GM);
    }

    bool Build(UWorld& World,TArray<FVector>& Points)
    {
        const FTransform Shop=Floor(&World);
        static const FName Tag(TEXT("PortoE1"));
        // Keep the site inventory and camera control separate from the retail displays.
        auto AddPoints=[&]()
        {
            Points.Add(Shop.TransformPosition(FVector(-1445,-740,50)));
            Points.Add(Shop.TransformPosition(FVector(1430,380,50)));
            Points.Add(Shop.TransformPosition(FVector(-1430,-940,50)));
        };
        for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
            if (It->ActorHasTag(Tag)) { AddPoints(); return true; }
        auto* Building=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Electronics/SM_E1Hall.SM_E1Hall"));
        auto* Ground=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Electronics/SM_E1Ground.SM_E1Ground"));
        if (!Building || !Ground)
        {
            UE_LOG(LogTemp,Error,TEXT("E1 missing hall or ground at site 29"));
            return false;
        }
        FActorSpawnParameters Spawn;
        Spawn.Name=TEXT("PryorsPortoE1Floor");
        Spawn.ObjectFlags|=RF_Transient;
        Spawn.bDeferConstruction=true;
        Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Shop,Spawn);
        if (!Hall) return false;
        Hall->SetNetAddressable();
        auto* Mesh=Hall->GetStaticMeshComponent();
        Mesh->SetNetAddressable();
        Mesh->SetMobility(EComponentMobility::Movable);
        Mesh->SetStaticMesh(Building);
        Mesh->SetCollisionProfileName(TEXT("BlockAll"));
        Hall->Tags.Add(Tag);
        Hall->FinishSpawning(Shop);
        // Every peer builds its own floor. It must not become a replicated moving base.
        Mesh->SetMobility(EComponentMobility::Static);
        auto* Walk=NewObject<UPryorsSceneryMesh>(Hall,TEXT("E1Approach"));
        Walk->SetNetAddressable();
        Walk->SetupAttachment(Mesh);
        Walk->SetMobility(EComponentMobility::Static);
        Walk->SetStaticMesh(Ground);
        Walk->SetCollisionProfileName(TEXT("BlockAll"));
        Walk->RegisterComponent();
        if (World.GetNetMode()!=NM_DedicatedServer) Dress(*Hall);
        if (auto* GM=World.GetAuthGameMode<APryorsGameMode>()) Furnish(*GM,Shop);
        AddPoints();
        UE_LOG(LogTemp,Display,TEXT("E1 site 29 hall and ground at %s"),*Shop.GetLocation().ToString());
#if !UE_BUILD_SHIPPING
        if ((World.GetNetMode()==NM_ListenServer || World.GetNetMode()==NM_Client) &&
            FParse::Param(FCommandLine::Get(),TEXT("PryorsE1Check")))
            PryorsE1Test::Start(World);
#endif
        return true;
    }
}
