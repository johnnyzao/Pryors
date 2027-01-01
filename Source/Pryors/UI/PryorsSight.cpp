#include "PryorsSight.h"
#include "PryorsBlock.h"
#include "PryorsBushCover.h"
#include "PryorsCaldera.h"
#include "PryorsCharacter.h"
#include "PryorsShot.h"
#include "Engine/World.h"

namespace
{
    struct FLayer
    {
        TWeakObjectPtr<UWorld> World;
        FVector Center;
        double Radius,Opacity;
        uint64 Frame;
    };
    TArray<FLayer> Layers;

    bool Covered(UWorld* World,FVector Eye,FVector Point)
    {
        double Transmission=1.;
        for (const FLayer& Layer:Layers)
        {
            if (Layer.Frame+1<GFrameCounter || Layer.World.Get()!=World) continue;
            const FVector Offset=Layer.Center-FMath::ClosestPointOnSegment(Layer.Center,Eye,Point);
            const double R2=Offset.SizeSquared()/FMath::Square(Layer.Radius);
            if (R2>=1.) continue;
            Transmission*=1.-Layer.Opacity*FMath::Square(1.-R2);
            if (Transmission<.25) return true;
        }
        return false;
    }
}

void PryorsSight::Puff(UWorld* World,FVector Center,double Radius,double Opacity)
{
    if (Opacity<.01 || Radius<=0) return;
    if (!Layers.IsEmpty() && Layers.Last().Frame!=GFrameCounter) Layers.Reset();
    Layers.Add({World,Center,Radius,FMath::Min(1.,Opacity),GFrameCounter});
}

bool PryorsSight::Clear(const APryorsCharacter& Observer,const APryorsCharacter& Target,FVector Eye,FVector Point)
{
    UWorld* World=Observer.GetWorld();
    if (!Target.Present() || Target.IsHidden() || Observer.BlindUntil>Observer.Clock()) return false;
    if (World->GetMapName().EndsWith(TEXT("TestZone")) &&
        PryorsBushCover::Concealed(Target.GetActorLocation()-FPryorsBlock::Origin)) return false;
    FCollisionQueryParams Sight(SCENE_QUERY_STAT(PryorsTagSight),true,&Observer);
    Sight.AddIgnoredActor(&Target);
    return !World->LineTraceTestByChannel(Eye,Point,ECC_Visibility,Sight) &&
        !Caldera::Obscured(World,Eye,Point,true) && !Covered(World,Eye,Point);
}

bool PryorsSight::Body(const APryorsCharacter& Observer,const APryorsCharacter& Target,FVector Eye)
{
    const auto Pose=PryorsShot::SightPoints(Target);
    for (int32 I=0;I<3;++I)
        if (Clear(Observer,Target,Eye,Pose.Points[I]) && OnScreen(Target,Eye,Pose.Points[I],I)) return true;
    return false;
}

bool PryorsSight::Aimed(const APryorsCharacter& Observer,const APryorsCharacter& Target,FVector Eye,FVector Hit,bool bLocal)
{
    return Clear(Observer,Target,Eye,Hit) && (!bLocal || OnScreen(Target,Eye,Hit,3));
}
