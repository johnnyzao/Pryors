#pragma once

#include "CoreMinimal.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "PryorsMaps.h"
#if !UE_BUILD_SHIPPING
#include "Misc/CommandLine.h"
namespace PortoH1Test { void Start(UWorld& World,const FTransform& Site); }
#endif

struct FHouseLayout
{
    // Fallback floor for worlds without a city site transform.
    static FVector Floor() { return FVector(-500,77500,403); }

    // One local static shell per world. Only the server spawns the replicated caches.
    static void BuildSmallHouse(UWorld* World, TArray<FVector>& OutPoints)
    {
        OutPoints.Reset();
        if (!World) return;
        const FTransform At=PryorsMaps::Site(World,0,Floor());

        const FName Tag(TEXT("PryorsSmallHouseH1"));
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (It->ActorHasTag(Tag))
            {
                CacheCenters(At,OutPoints);
                return;
            }
        }

        if (PryorsMaps::IsTwin(World) && BuildPortoHouse(World,At,Tag))
        {
            CacheCenters(At,OutPoints);
            return;
        }

        auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
        if (!Cube) return;
        FActorSpawnParameters Params;
        Params.ObjectFlags |= RF_Transient;
        auto* Shell=World->SpawnActor<AActor>(FVector::ZeroVector,FRotator::ZeroRotator,Params);
        if (!Shell) return;

        // A movable base would replicate movement relative to a client-only actor.
        auto* Blocks=NewObject<UInstancedStaticMeshComponent>(Shell);
        Shell->SetRootComponent(Blocks);
        Blocks->SetMobility(EComponentMobility::Static);
        Blocks->SetRelativeTransform(At);
        Blocks->SetStaticMesh(Cube);
        if (auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Palette/M_floor.M_floor")))
            Blocks->SetMaterial(0,Material);
        Blocks->SetCollisionProfileName(TEXT("BlockAll"));
        Blocks->SetGenerateOverlapEvents(false);
        Blocks->SetCanEverAffectNavigation(false);

        auto Block=[Blocks](FVector Center, FVector Size)
        {
            Blocks->AddInstance(FTransform(FQuat::Identity,Center,Size/100.));
        };
        Block({0,0,-10},{800,700,20});  // slab
        Block({0,0,310},{800,700,20});  // roof
        Block({-390,0,150},{20,660,300});
        // East wall, including the sill and header of a 140 x 90 cm lookout.
        Block({390,-290,150},{20,80,300});
        Block({390,110,150},{20,440,300});
        Block({390,-180,60},{20,140,120});
        Block({390,-180,255},{20,140,90});

        // Opposite 120 x 240 cm openings. Leaves held open outside the escape path.
        for (double Side : {-1.,1.})
        {
            Block({-230,340*Side,150},{340,20,300});
            Block({230,340*Side,150},{340,20,300});
            Block({0,340*Side,270},{120,20,60});
            Block({70*Side,410*Side,120},{10,120,240});
            Block({0,380*Side,-15},{160,60,10});
        }
        Blocks->RegisterComponent();
        Shell->Tags.Add(Tag);
        CacheCenters(At,OutPoints);
    }

private:
    static bool BuildPortoHouse(UWorld* World,const FTransform& At,const FName& Tag)
    {
        auto* House=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/H1/SM_H1.SM_H1"));
        if (!House)
        {
            UE_LOG(LogTemp,Warning,TEXT("H1 missing Porto mesh, using fallback shell"));
            return false;
        }
        FActorSpawnParameters Params;
        Params.ObjectFlags |= RF_Transient;
        // Both peers build this floor locally. Movement corrections identify it by this path.
        Params.Name=TEXT("PryorsPortoH1Floor");
        Params.bDeferConstruction=true;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Actor=World->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),At,Params);
        if (!Actor) return false;
        Actor->SetNetAddressable();
        auto* Shell=Actor->GetStaticMeshComponent();
        Shell->SetNetAddressable();
        Shell->SetMobility(EComponentMobility::Movable);
        Shell->SetStaticMesh(House);
        Shell->SetCollisionProfileName(TEXT("BlockAll"));
        Shell->SetGenerateOverlapEvents(false);
        Shell->SetCanEverAffectNavigation(false);
        Actor->Tags.Add(Tag);
        Actor->FinishSpawning(At);
        Shell->SetMobility(EComponentMobility::Static);
        if (World->GetNetMode()!=NM_DedicatedServer)
        {
            for (double X : {-600.,0.,600.})
            {
                auto* Light=NewObject<UPointLightComponent>(Actor);
                Light->SetupAttachment(Shell);
                Light->SetRelativeLocation(FVector(X,0,275));
                Light->SetCastShadows(false);
                Light->SetAttenuationRadius(575.f);
                Light->SetIntensity(750.f);
                Light->SetLightColor(FLinearColor(1.f,.88f,.76f));
                Light->RegisterComponent();
            }
        }
        UE_LOG(LogTemp,Display,TEXT("H1 Porto house loaded at %s base=%s stable=%d"),*At.ToString(),*Shell->GetPathName(),
            int32(Actor->IsNameStableForNetworking() && Shell->IsNameStableForNetworking() && Shell->GetMobility()==EComponentMobility::Static));
#if !UE_BUILD_SHIPPING
        if ((World->GetNetMode()==NM_ListenServer || World->GetNetMode()==NM_Client) &&
            FParse::Param(FCommandLine::Get(),TEXT("unattended")) && FParse::Param(FCommandLine::Get(),TEXT("PryorsH1Check")))
            PortoH1Test::Start(*World,At);
#endif
        return true;
    }

    static void CacheCenters(const FTransform& At,TArray<FVector>& OutPoints)
    {
        // FieldCache centers, in HouseRules::Furniture order. Local cm.
        const FVector Offsets[]={
            {-300,-180,22}, // drawers
            {300,0,54},     // wardrobe
            {-300,180,22}   // small safe
        };
        for (const FVector& Offset : Offsets) OutPoints.Add(At.TransformPosition(Offset));
    }
};
