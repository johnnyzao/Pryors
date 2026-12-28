#pragma once

#include "CoreMinimal.h"

namespace PryorsBushCover
{
    struct FVolume
    {
        FVector Base, Size;
        FVector Centre() const { return Base+FVector(0,0,Size.Z*.5); }
        float Exposure(const FVector& LocalPosition) const
        {
            const FVector Offset=(LocalPosition-Centre())/(Size*.5);
            return FMath::Abs(Offset.Z)<1.15
                ? FMath::SmoothStep(.52f,.91f,float(Offset.Size2D())) : 1.f;
        }
    };

    inline const FVolume Layout[]={
        {{-4810,1410,-5},{240,230,155}},
        {{-4940,980,-5},{330,320,245}},
        {{-5540,1110,-8},{760,580,315}}
    };

    inline bool Concealed(const FVector& LocalPosition)
    {
        for (const FVolume& Volume : Layout)
            if (Volume.Exposure(LocalPosition)<.5f) return true;
        return false;
    }
}
