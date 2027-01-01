#pragma once

#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

namespace PryorsCoastContact
{
    enum class ESurface : uint8 { Other, Stone, Grass, Sand };

    // The bank is one collider. Each dune section carries the dominant
    // contact of its triangles even where the same shader crosses the seam.
    inline ESurface Read(const FHitResult& Hit)
    {
        const auto* Actor=Hit.GetActor();
        auto* Part=Hit.GetComponent();
        if (!Actor || !Part || !Actor->ActorHasTag(TEXT("PortoOuterBeaches"))) return ESurface::Other;
        int32 Face=Hit.FaceIndex;
        if (Face==INDEX_NONE)
        {
            FHitResult Detail;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(CoastWheel),true);
            Query.bReturnFaceIndex=true;
            const FVector Offset=Hit.ImpactNormal*5.;
            if (!Part->LineTraceComponent(Detail,Hit.ImpactPoint+Offset,Hit.ImpactPoint-Offset,Query))
                return ESurface::Other;
            Face=Detail.FaceIndex;
        }
        int32 Section=INDEX_NONE;
        if (Face==INDEX_NONE || !Part->GetMaterialFromCollisionFaceIndex(Face,Section)) return ESurface::Other;
        switch (Section)
        {
            case 3: case 4: case 7: return ESurface::Stone;
            case 5: return ESurface::Grass;
            case 2: case 6: return ESurface::Sand;
            default: return ESurface::Other;
        }
    }
}
