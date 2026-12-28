#pragma once

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace PryorsDriftSurfaceTest
{
    // TestZone only. The FX trace must find the road through collision, just as on a city street.
    inline bool Place(UWorld& World,const FVector& Start,const FString& Requested)
    {
        static const TCHAR* Names[]={TEXT("Asphalt"),TEXT("Cobbles"),TEXT("Dirt"),TEXT("Sand"),TEXT("Grass")};
        static const TCHAR* Materials[]={
            TEXT("/Game/Pryors/Environments/Ground/M_Ground_Road"),
            TEXT("/Game/Pryors/Environments/Ground/M_Ground_Setts"),
            TEXT("/Game/Pryors/Environments/Ground/M_Ground_Road"),
            TEXT("/Game/Pryors/Equipment/Weapons/Shared/MI_sand"),
            TEXT("/Game/Pryors/Environments/Ground/M_Ground_Pad")};
        const bool Mixed=Requested.Equals(TEXT("Mixed"),ESearchCase::IgnoreCase);
        FHitResult Floor;
        if (!World.LineTraceSingleByChannel(Floor,Start,Start-FVector(0,0,350),ECC_WorldStatic) ||
            Floor.ImpactNormal.Z<.99) return false;
        auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
        auto* Owner=World.SpawnActor<AActor>();
        if (!Cube || !Owner) return false;
        auto* Root=NewObject<USceneComponent>(Owner);
        Root->SetMobility(EComponentMobility::Static);
        Root->SetWorldLocation(Floor.ImpactPoint+FVector(0,0,-1.5));
        Owner->SetRootComponent(Root);
        Root->RegisterComponent();
        int32 Count=0;
        for (int32 Kind=0;Kind<5;++Kind)
        {
            if (!Mixed && !Requested.Equals(Names[Kind],ESearchCase::IgnoreCase)) continue;
            auto* Surface=LoadObject<UMaterialInterface>(nullptr,Materials[Kind]);
            if (!Surface) return false;
            if (Kind==2)
            {
                // Same world-space earth as the Pipas apron.
                auto* Earth=UMaterialInstanceDynamic::Create(Surface,Owner);
                const TCHAR* Inputs[]={TEXT("Colour"),TEXT("Normals"),TEXT("ORM")};
                const TCHAR* Channels[]={TEXT("BaseColor"),TEXT("Normal"),TEXT("ORM")};
                for (int32 Index=0;Index<3;++Index)
                {
                    const FString Path=FString(TEXT("/Game/Pryors/Environments/Ground/T_GroundEarth_"))+Channels[Index];
                    auto* Map=LoadObject<UTexture2D>(nullptr,*Path);
                    if (!Map) return false;
                    Earth->SetTextureParameterValue(Inputs[Index],Map);
                }
                Surface=Earth;
            }
            // The existing sand material only supports ordinary static meshes.
            const auto Configure=[&](UStaticMeshComponent* Strip)
            {
                Strip->SetupAttachment(Root);
                Strip->SetMobility(EComponentMobility::Static);
                Strip->SetStaticMesh(Cube);
                Strip->SetMaterial(0,Surface);
                Strip->SetCastShadow(false);
                if (!FParse::Param(FCommandLine::Get(),TEXT("DriftMaterialOnly")))
                    Strip->ComponentTags.Add(FName(*(FString(TEXT("Drift"))+Names[Kind])));
                Strip->SetCanEverAffectNavigation(false);
                Strip->SetGenerateOverlapEvents(false);
                Strip->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                Strip->SetCollisionObjectType(ECC_WorldStatic);
                Strip->SetCollisionResponseToAllChannels(ECR_Ignore);
                Strip->SetCollisionResponseToChannel(ECC_WorldStatic,ECR_Block);
                Strip->RegisterComponent();
            };
            auto* Strip=Kind==3 ? nullptr : NewObject<UInstancedStaticMeshComponent>(Owner);
            if (Strip)
            {
                Strip->SetNumCustomDataFloats(9);
                Configure(Strip);
            }
            // Cubes are 100 cm across. All tops are 5 mm above the original TestZone road.
            const auto Add=[&](double X,double Y,double Length,double Width)
            {
                const FTransform Pose(FQuat::Identity,FVector(X,Y,0),FVector(Length,Width,.04));
                if (!Strip)
                {
                    auto* Slab=NewObject<UStaticMeshComponent>(Owner);
                    Slab->SetRelativeTransform(Pose);
                    Configure(Slab);
                    ++Count;
                    return;
                }
                const int32 Instance=Strip->AddInstance(Pose);
                const float Data[]={float(X*.01),float(Y*.01),float(Length),float(Width),0,0,0,0,0};
                Strip->SetCustomData(Instance,MakeArrayView(Data));
                ++Count;
            };
            if (Mixed)
            {
                // Half a slab of stagger gives the rear contacts different surfaces even before yaw grows.
                // Repeat every 5.5 m, well inside the shortest powered slide.
                for (int32 I=Kind;I<95;I+=5)
                {
                    Add(I*110.-545.,-800.,1.1,16.);
                    Add(I*110.-600., 800.,1.1,16.);
                }
            }
            else Add(4600.,0.,105.,32.);
            if (Strip) Strip->MarkRenderStateDirty();
        }
        UE_LOG(LogTemp,Display,TEXT("DRIFT_FIXTURE surface=%s blocks=%d"),*Requested,Count);
        return Count==(Mixed ? 190 : 1);
    }
}
