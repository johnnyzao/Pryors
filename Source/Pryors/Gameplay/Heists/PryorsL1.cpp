#include "PryorsL1.h"
#include "PryorsMaps.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"

#if !UE_BUILD_SHIPPING
namespace PryorsL1Test { void Start(UWorld& World,const FTransform& Floor); }
#endif

bool PryorsL1::Build(UWorld& World,TArray<FVector>& Points)
{
    FTransform Floor=PryorsMaps::Site(&World,25,FVector::ZeroVector);
    // Both thresholds and the court are level. The last 50 cm slope down to the road datum.
    Floor.AddToTranslation(FVector(0,0,2));
    const FName Tag(TEXT("PortoL1"));
    bool bPresent=false;
    for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
        if (It->ActorHasTag(Tag)) { bPresent=true; break; }
    if (!bPresent)
    {
        UStaticMesh* Residence=LoadObject<UStaticMesh>(nullptr,
            TEXT("/Game/Pryors/Environments/PortoL1/SM_PortoL1.SM_PortoL1"));
        if (!Residence)
        {
            UE_LOG(LogTemp,Error,TEXT("L1 missing residence, keeping the original site"));
            return false;
        }
        AStaticMeshActor* House=World.SpawnActorDeferred<AStaticMeshActor>(AStaticMeshActor::StaticClass(),
            Floor,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!House) return false;
        UStaticMeshComponent* Shell=House->GetStaticMeshComponent();
        Shell->SetMobility(EComponentMobility::Movable);
        Shell->SetStaticMesh(Residence);
        Shell->SetCollisionProfileName(TEXT("BlockAll"));
        House->Tags.Add(Tag);
        House->FinishSpawning(Floor);
        // Each peer owns its local shell. Movement corrections must use world positions.
        Shell->SetMobility(EComponentMobility::Static);
        if (World.GetNetMode()!=NM_DedicatedServer)
        {
            const FVector Lamps[]={{-583,-318,250},{545,-300,250},{-580,458,250},
                                   {582,458,250},{0,-260,250},{0,468,250}};
            for (const FVector& Position:Lamps)
            {
                auto* Light=NewObject<UPointLightComponent>(House);
                Light->SetupAttachment(Shell);
                Light->SetMobility(EComponentMobility::Movable);
                Light->SetRelativeLocation(Position);
                Light->SetCastShadows(false);
                Light->SetAttenuationRadius(465.f);
                Light->SetLightColor(FLinearColor(1.f,.82f,.62f));
                Light->SetIntensity(850.f);
                Light->SetMaxDrawDistance(3500.f);
                Light->RegisterComponent();
            }
        }
        UE_LOG(LogTemp,Display,TEXT("L1_RESIDENCE floor=%s yaw=%.3f"),*Floor.GetLocation().ToString(),Floor.Rotator().Yaw);
#if !UE_BUILD_SHIPPING
        if ((World.GetNetMode()==NM_ListenServer || World.GetNetMode()==NM_Client) &&
            FParse::Param(FCommandLine::Get(),TEXT("PryorsL1Check")))
            PryorsL1Test::Start(World,Floor);
#endif
    }
    // Native TierTwo caches own these four meshes. Pivots sit 50 cm above each base.
    // Only the wall safe opens towards local -X. Keep the wardrobe on the west wall.
    for (const FVector& P : {FVector(708,458,50),FVector(962,749,158),
                             FVector(-938,724,50),FVector(-201,260,173)})
        Points.Add(Floor.TransformPosition(P));
    return true;
}
