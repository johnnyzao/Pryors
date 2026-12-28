#pragma once
#if WITH_EDITOR
#include "Components/InstancedStaticMeshComponent.h"
#include "GameFramework/Actor.h"

namespace PipasTreeReview
{
    inline FName Group(int32 Version)
    {
        return FName(*FString::Printf(TEXT("PipasTrees%d"),Version));
    }

    inline void Show(AActor& Owner,int32 Version)
    {
        TInlineComponentArray<UInstancedStaticMeshComponent*> Parts(&Owner);
        int32 Trees=0,Shrubs=0;
        for (auto* Part : Parts)
        {
            if (!Part->ComponentHasTag(TEXT("PipasTreeReview"))) continue;
            const bool Active=Part->ComponentHasTag(Group(Version));
            const bool Trunk=Part->ComponentHasTag(TEXT("PipasTrunk"));
            Part->SetVisibility(Active);
            Part->SetCollisionEnabled(Active && Trunk ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
            if (Active) (Trunk ? Trees : Shrubs)+=Part->GetInstanceCount();
        }
        UE_LOG(LogTemp,Display,TEXT("PIPAS_VERSION %d trees=%d shrubs=%d"),Version,Trees,Shrubs);
    }
}
#endif
