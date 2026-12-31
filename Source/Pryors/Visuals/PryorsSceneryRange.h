#pragma once

namespace PryorsSceneryRange
{
    // Camera metres. Include the shoulder offset and the far side of the object.
    constexpr float Fight=200.f;
    constexpr float Visibility=600.f;
    constexpr bool Cheap(int Triangles,int Nearby) { return Nearby>0 && Triangles<=2000/Nearby; }
    constexpr bool Elevated(float Bottom,float Floor) { return Bottom-Floor>2.5f; }
    constexpr float Vegetation=75.f;
    constexpr float Parked=100.f;

    constexpr float Reach(float Width,float Height,bool Assembly=false)
    {
        return Assembly || (Width>=.4f && Height>=.9f) || (Width>=2.f && Height>=.3f) ||
            (Width>=.12f && Height>=2.5f) ? Visibility : Fight;
    }

    constexpr float Guard(float Radius,float Distance=Visibility)
    {
        return Distance==Parked ? Parked : Distance+10.f+Radius;
    }
    constexpr bool Cover(float Width,float Height,float Bottom,int Triangles,bool Blocking,bool Assembly)
    {
        if (Assembly) return true;
        // A non-blocking scatter card is not a wall. Many real walls use separate colliders.
        if (!Blocking && Triangles<=6 && Height<.75f && Width<1.f) return false;
        if (!Blocking && Bottom>2.5f) return false;
        return (Height>=.30f && Width>=.38f) || (Height>=.75f && Width>=.04f) ||
            (Width>=.75f && Height>=.035f) || (Blocking && Height>=.20f && Width>=.20f);
    }

    constexpr float Cull(float Original,float Radius,float View,float Distance=Visibility)
    {
        const float Minimum=Guard(Radius,Distance)*100.f/(View>.01f ? View : .01f);
        return Original>0 && Original<Minimum ? Minimum : Original;
    }

    // Horizontal 94 degree projection at 1920x1080. HISM has no static FOV bias.
    constexpr float CombatScale(float Original,float Radius,float Largest,float Screen,float Quality,float Safe,bool Hierarchical=false)
    {
        if (Radius<=0 || Screen<=0) return Original;
        const float Distance=Safe+10.f+Largest;
        const float Required=Distance*Screen*Quality*(Hierarchical ? 1.f : 94.f/90.f)/(1.657804f*Radius);
        return Required>Original ? Required : Original;
    }

    // UE packs the GPU instance thresholds in 3.10 fixed point. Zero as
    // an upper bound means unlimited, so never submit a collapsed LOD range.
    constexpr bool PinBatch(float LastScreen,float WorstScale)
    {
        return LastScreen*1024.f<WorstScale;
    }

    // Camera metres. The smallest band includes the two-metre shoulder boom.
    constexpr float First(int Triangles,int View,float RadiusMetres=1,bool Assembly=false)
    {
        // A parked assembly uses one budget for all its parts. Thousands of
        // small shelf items must not all stay at full detail across a hall.
        if (Assembly) return First(5001,View);
        constexpr float Small[]={4,4.5f,5,6};
        if (RadiusMetres<=.16f) return Small[View];
        constexpr float Metres[][4]={{14,17,21,26},{12,14,17,20},{10,12,14,17},{10,11,13,15}};
        return Metres[Triangles<=200 ? 0 : Triangles<=1000 ? 1 : Triangles<=5000 ? 2 : 3][View];
    }

    constexpr float Scale(float Original,float RadiusMetres,float Screen1,float Screen2,
        int Triangles,int View,float StaticDistance,float FoliageDistance,bool Hierarchical,bool Assembly=false)
    {
        if (RadiusMetres<=0 || Screen1<=0 || Triangles<=0 || View<0 || View>3) return Original;
        // Projected diameter for a horizontal 94 degree view at 16:9.
        constexpr float Projection=1.657804f;
        const float Quality=Hierarchical ? (FoliageDistance>0 ? 1/FoliageDistance : 0) : StaticDistance*(94.f/90.f);
        // Both thresholds move together. LOD2 must start at least twice as far out.
        const float Screen=Screen1>2*Screen2 ? Screen1 : 2*Screen2;
        const float Required=First(Triangles,View,RadiusMetres,Assembly)*Screen*Quality/(RadiusMetres*Projection);
        return Required>Original ? Required : Original;
    }
}
