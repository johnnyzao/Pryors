#include "PryorsPortoPharmacy.h"
#include "PryorsFieldCache.h"
#include "PryorsShopGlass.h"
#include "PryorsMaps.h"
#include "PryorsText.h"
#include "PryorsTownLoot.h"
#include "Components/PointLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"

namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); }
#if !UE_BUILD_SHIPPING
namespace PortoPharmacyTest
{
    void Start(UWorld& World,const FTransform& Shop);
    void Observe(UWorld& World,const FTransform& Shop);
}
#endif

namespace PortoPharmacy
{
    static void Dress(AActor& Hall)
    {
        auto* Text=NewObject<UTextRenderComponent>(&Hall);
        Text->SetupAttachment(Hall.GetRootComponent());
        Text->SetRelativeLocationAndRotation(FVector(0,-1263,366),FRotator(0,-90,0));
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetTextRenderColor(FColor(243,227,195));
        Text->SetWorldSize(64);
        Text->RegisterComponent();
        PryorsText::Sign(*Text,TEXT("PHARMACY"));
        for (int32 X=-1200;X<=1200;X+=600)
            for (int32 Y=-1000;Y<=1000;Y+=500)
            {
                auto* Light=NewObject<UPointLightComponent>(&Hall);
                Light->SetMobility(EComponentMobility::Movable);
                Light->SetupAttachment(Hall.GetRootComponent());
                Light->SetRelativeLocation(FVector(X,Y,305));
                Light->SetCastShadows(false);
                Light->SetIntensityUnits(ELightUnits::Candelas);
                Light->SetIntensity(22);
                Light->SetLightColor(FLinearColor(1.f,.8f,.55f));
                Light->SetAttenuationRadius(582);
                Light->SetSourceRadius(12);
                Light->SetSpecularScale(.25f);
                Light->MaxDrawDistance=3500;
                Light->MaxDistanceFadeRange=800;
                Light->RegisterComponent();
            }
    }

    static void Furnish(APryorsGameMode& GM,const FTransform& Shop)
    {
        const auto Pieces=PryorsTestTown::Pieces();
        int32 Count=0,Entries=0;
        for (int32 I=0;I<Pieces.Num();++I)
        {
            const auto& Piece=Pieces[I];
            if (Piece.Stock!=PryorsTestTown::EStock::Dispensary || !PryorsDispensary::Inside(Piece.At)) continue;
            const FVector At=Shop.TransformPosition(Piece.At-PryorsDispensary::Centre);
            auto* Box=APryorsFieldCache::Create(*GM.GetWorld(),APryorsFieldCache::Crate,At,
                PryorsHeistAdmin::PieceName(Piece.Model),{},Shop.Rotator()+FRotator(0,Piece.Yaw,0));
            if (!Box) continue;
            Box->HeistSite=-2-Piece.Model;
            Box->Stock=PryorsTownLoot::Fill(GM,I,Piece.Model);
            Box->SetBare(false);
            Box->SetFurnitureState(0);
            Box->Dress();
            Box->ForceNetUpdate();
            ++Count;
            Entries+=Box->Stock.Num();
        }
        UE_LOG(LogTemp,Display,TEXT("PORTO_F1 fixtures=%d entries=%d"),Count,Entries);
    }
}

void UPryorsPortoPharmacy::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
    {
        if (!It->ActorHasTag(TEXT("PortoF1"))) continue;
        const FTransform Shop=It->GetActorTransform();
        if (World.GetNetMode()!=NM_DedicatedServer) PortoPharmacy::Dress(**It);
        if (auto* GM=World.GetAuthGameMode<APryorsGameMode>())
        {
            PortoPharmacy::Furnish(*GM,Shop);
            APryorsShopGlass::Install(World,EPryorsShopGlassPreset::Pharmacy,Shop);
        }
#if !UE_BUILD_SHIPPING
        if (World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsF1Check")))
            PortoPharmacyTest::Start(World,Shop);
        if (World.GetNetMode()==NM_Client && FParse::Param(FCommandLine::Get(),TEXT("PryorsF1Check")))
            PortoPharmacyTest::Observe(World,Shop);
#endif
        return;
    }
}
