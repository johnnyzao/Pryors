#pragma once
#include "PryorsStreet.h"

namespace StreetFitting
{
    // The Wardrobe offers Mask and Wave. The jacket only dresses the sales receiver.
    constexpr int32 Jacket=1, Mask=2, Wave=4;
    bool HasWave();
    constexpr int32 Normalize(int32 Pieces)
    {
        return (Pieces&Wave) ? Wave : (Pieces&Mask);
    }
    bool Installed();
    int32 Read();
    bool Save(const PryorsStreet::FLook& Look,int32 Pieces);
    void Dress(USkeletalMeshComponent& Rig,const PryorsStreet::FLook& Look,int32 Pieces);
}
