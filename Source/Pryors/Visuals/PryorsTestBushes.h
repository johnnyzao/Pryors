#pragma once

#include "PryorsCharacter.h"
#include "PryorsBushCover.h"
#include "PryorsCar.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"
#include "UObject/StrongObjectPtr.h"

namespace PryorsTestBushes
{
    struct FPlant
    {
        PryorsBushCover::FVolume Volume;
        TWeakObjectPtr<UInstancedStaticMeshComponent> Component;
        TArray<TStrongObjectPtr<UMaterialInstanceDynamic>> Layers;
        bool bInner=false;
        float Coverage=1.f;
    };

    inline void Build(AActor& Owner)
    {
        UWorld* World=Owner.GetWorld();
        if (World->GetNetMode()==NM_DedicatedServer) return;
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Plants/SM_LotShrub.SM_LotShrub"));
        auto* Leaves=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Plants/M_TestBush.M_TestBush"));
        auto* Wood=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Plants/M_TestBushSolid.M_TestBushSolid"));
        if (!Mesh || !Leaves || !Wood) return;

        const FBox Box=Mesh->GetBoundingBox();
        TArray<FPlant> Plants;
        // West of the gun shop, clear of the doorway and the bench.
        const auto Plant=[&](const PryorsBushCover::FVolume& Volume,bool bInner)
        {
            const FVector Size=Volume.Size;
            auto* Part=NewObject<UInstancedStaticMeshComponent>(&Owner);
            Part->SetMobility(EComponentMobility::Static);
            Part->SetupAttachment(Owner.GetRootComponent());
            Part->SetStaticMesh(Mesh);
            // Six small crowns. Keep the same silhouette across both shoulder FOVs.
            Part->SetForcedLodModel(1);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            const FVector LocalSize=bInner ? FVector(Size.Y,Size.X,Size.Z)*.96 : Size;
            const FVector Scale=LocalSize/Box.GetSize();
            const FVector Middle=Volume.Centre();
            FPlant& Bush=Plants.AddDefaulted_GetRef();
            Bush.Component=Part;
            Bush.bInner=bInner;
            Bush.Volume=Volume;
            Bush.Volume.Base+=Owner.GetActorLocation();
            for (int32 Slot=0;Slot<Mesh->GetStaticMaterials().Num();++Slot)
            {
                const bool bSolid=Mesh->GetMaterial(Slot)->GetName()==TEXT("M_FoliageSolid");
                Bush.Layers.Emplace(UMaterialInstanceDynamic::Create(bSolid ? Wood : Leaves,GetTransientPackage()));
            }
            // Opposite gaps line up across the crown. Cross them without enlarging the footprint.
            const FQuat Rotation=bInner ? FRotator(0,90,0).Quaternion() : FQuat::Identity;
            Part->AddInstance(FTransform(Rotation,Middle-Rotation.RotateVector(Box.GetCenter()*Scale),Scale));
            Part->RegisterComponent();
        };
        for (bool bInner : {false,true})
            for (const auto& Volume : PryorsBushCover::Layout)
                Plant(Volume,bInner);

        FTimerHandle Handle;
        World->GetTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(&Owner,
            [World,Plants=MoveTemp(Plants)]() mutable
        {
            const auto* PC=World->GetFirstPlayerController();
            const auto* Player=PC && PC->IsLocalController() ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            for (FPlant& Bush : Plants)
            {
                float Target=1.f;
                if (Player)
                {
                    const FVector Position=Player->Ride ? Player->Ride->GetActorLocation() : Player->GetActorLocation();
                    Target=FMath::Lerp(Bush.bInner ? 0.f : .32f,1.f,Bush.Volume.Exposure(Position));
                }
                if (Bush.Coverage==Target || !Bush.Component.IsValid()) continue;
                const bool bWasOpaque=Bush.Coverage==1.f;
                const float FadeSpeed=Bush.bInner ? 5.f/(1.f-.32f) : 5.f;
                Bush.Coverage=FMath::FInterpConstantTo(Bush.Coverage,Target,1.f/60.f,FadeSpeed);
                if (Bush.bInner) Bush.Component->SetVisibility(Bush.Coverage>0.f);
                // Keep the original depth-writing foliage for observers and restore it on exit.
                for (int32 Slot=0;Slot<Bush.Layers.Num();++Slot)
                {
                    auto* Layer=Bush.Layers[Slot].Get();
                    Layer->SetScalarParameterValue(TEXT("BushCoverage"),Bush.Coverage);
                    if (bWasOpaque || Bush.Coverage==1.f)
                        Bush.Component->SetMaterial(Slot,Bush.Coverage==1.f ? nullptr : Layer);
                }
            }
        }),1.f/60.f,true);
    }
}
