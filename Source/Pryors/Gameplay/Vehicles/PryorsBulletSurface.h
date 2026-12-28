#pragma once

#include "PryorsContact.h"
#include "Components/PrimitiveComponent.h"
#include "Materials/MaterialInterface.h"

// The impact multicast has a byte for contact detail. Reserve two visual-only aliases
// for previously unmapped town materials. Neither changes the sound or hole lookup.
namespace PryorsBulletSurface
{
    constexpr uint8 Render=PryorsContact::GlassDebris+1, Masonry=Render+1;

    inline uint8 Encode(uint8 Kind,const UPrimitiveComponent* Component)
    {
        if (Kind!=PryorsContact::Unmapped || !Component) return Kind;
        const auto* Material=Component->GetMaterial(0);
        if (!Material) return Kind;
        const FString Name=Material->GetName();
        if (Name.StartsWith(TEXT("MI_Town_Wall_")) || Name.StartsWith(TEXT("MI_Town_Brick_"))) return Render;
        if (Name.StartsWith(TEXT("MI_Town_Stone_")) || Name.StartsWith(TEXT("MI_Town_Paving_")) ||
            Name.StartsWith(TEXT("MI_Town_Asphalt_"))) return Masonry;
        return Kind;
    }

    inline uint8 Debris(uint8 Kind)
    {
        if (Kind==Render) return PryorsContact::Brick;
        if (Kind==Masonry) return PryorsContact::Stone;
        return Kind;
    }

    inline uint8 Original(uint8 Kind)
    {
        return Kind==Render || Kind==Masonry ? PryorsContact::Unmapped : Kind;
    }
}
