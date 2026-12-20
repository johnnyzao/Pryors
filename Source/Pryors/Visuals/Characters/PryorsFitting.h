#pragma once
#include "PryorsStreet.h"

namespace StreetFitting
{
    constexpr int32 Jacket=1, Mask=2, Both=Jacket|Mask;
    bool Installed();
    int32 Read();
    bool Save(const PryorsStreet::FLook& Look,int32 Pieces);
    void Dress(USkeletalMeshComponent& Rig,const PryorsStreet::FLook& Look,int32 Pieces);
    void Update(USkeletalMeshComponent& Rig,int32 Sex);
}
