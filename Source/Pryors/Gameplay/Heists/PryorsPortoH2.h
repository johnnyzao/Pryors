#pragma once

#include "CoreMinimal.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PryorsMaps.h"

#if !UE_BUILD_SHIPPING
namespace PortoH2Test { void Start(UWorld& World,const FTransform& Site); }
#endif

namespace PryorsPortoH2
{
    inline FTransform Pose(UWorld* World)
    {
        FTransform At=PryorsMaps::Site(World,2,FVector::ZeroVector);
        At.AddToTranslation(FVector(0,0,2));
        return At;
    }

    inline bool Build(UWorld* World,TArray<FVector>& Points)
    {
        if (!World || !PryorsMaps::IsTwin(World)) return false;
        const FTransform At=Pose(World);
        const FName Tag(TEXT("PryorsPortoH2"));
        bool Found=false;
        for (TActorIterator<AActor> It(World);It;++It)
            if (It->ActorHasTag(Tag)) { Found=true; break; }
        if (!Found)
        {
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/PortoH2/SM_PortoH2.SM_PortoH2"));
            if (!Mesh || !Mesh->GetBodySetup())
            {
                UE_LOG(LogTemp,Error,TEXT("Porto H2 missing shell or collision, using standard site"));
                return false;
            }
            FActorSpawnParameters Params;
            Params.ObjectFlags|=RF_Transient;
            Params.Name=TEXT("PryorsPortoH2Floor");
            auto* Actor=World->SpawnActor<AActor>(FVector::ZeroVector,FRotator::ZeroRotator,Params);
            if (!Actor) return false;
            // Both peers must resolve the same base when a player crosses the threshold.
            Actor->SetNetAddressable();
            auto* Shell=NewObject<UStaticMeshComponent>(Actor,TEXT("H2Shell"));
            Shell->SetNetAddressable();
            Actor->SetRootComponent(Shell);
            Shell->SetMobility(EComponentMobility::Static);
            Shell->SetStaticMesh(Mesh);
            Shell->SetCollisionProfileName(TEXT("BlockAll"));
            Shell->SetWorldTransform(At);
            Shell->RegisterComponent();
            Actor->Tags.Add(Tag);
            if (World->GetNetMode()!=NM_DedicatedServer)
                for (double X : {-510.,0.,510.})
                    for (double Y : {-325.,325.})
                    {
                        auto* Lamp=NewObject<UPointLightComponent>(Actor);
                        Lamp->SetupAttachment(Shell);
                        Lamp->SetRelativeLocation(FVector(X,Y,260));
                        Lamp->SetCastShadows(false);
                        Lamp->SetAttenuationRadius(X==0 ? 365.f : 475.f);
                        Lamp->SetIntensity(X==0 ? 350.f : 750.f);
                        Lamp->SetLightColor(FLinearColor(1.f,.94f,.85f));
                        Lamp->RegisterComponent();
                    }
#if !UE_BUILD_SHIPPING
            if ((World->GetNetMode()==NM_ListenServer || World->GetNetMode()==NM_Client) && FParse::Param(FCommandLine::Get(),TEXT("unattended")) &&
                FParse::Param(FCommandLine::Get(),TEXT("PryorsH2Check")))
                PortoH2Test::Start(*World,At);
#endif
            UE_LOG(LogTemp,Display,TEXT("PORTO_H2 site=2 shell=%s floor=%s"),*Mesh->GetName(),*At.GetLocation().ToString());
        }
        // FieldCache subtracts 22, 54 and 22 cm from the server pivots respectively.
        Points.Add(At.TransformPosition(FVector(-300,-40,22)));
        Points.Add(At.TransformPosition(FVector(300,48,54)));
        Points.Add(At.TransformPosition(FVector(-300,38,22)));
        return true;
    }

    inline FRotator Facing(UWorld* World,int32 Index)
    {
        // The second cache already rotates its wardrobe another half turn.
        return Pose(World).Rotator()+FRotator(0,Index==2 ? 90. : -90.,0);
    }
}
