#include "PryorsInteraction.h"
#include "PryorsCharacter.h"
#include "GameFramework/PlayerController.h"

#include "PryorsFieldCache.h"
#include "PryorsGameState.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"

FPryorsInteractionRay::FPryorsInteractionRay(const APryorsCharacter& Runner)
{
    Origin=Runner.GetPawnViewLocation();
    FRotator View=Runner.GetControlRotation();
    if (const auto* PC=Cast<APlayerController>(Runner.GetController()); PC && PC->IsLocalController())
        PC->GetPlayerViewPoint(Origin,View);
    Direction=View.Vector();
}

double FPryorsInteractionRay::Score(const FVector& Centre,const FVector& Extent,const FQuat& Rotation) const
{
    // Intersect in local space so a rotated cabinet never steals the empty corners of its world bounds.
    const FVector Start=Rotation.UnrotateVector(Origin-Centre);
    const FVector Forward=Rotation.UnrotateVector(Direction);
    for (double Pad : {0.,Margin})
    {
        double Near=0.,Far=Depth;
        for (int32 Axis=0;Axis<3;++Axis)
        {
            const double Half=Extent[Axis]+Pad;
            if (FMath::Abs(Forward[Axis])<1.e-8)
            {
                if (FMath::Abs(Start[Axis])>Half) { Far=-1.; break; }
                continue;
            }
            const double A=(-Half-Start[Axis])/Forward[Axis], B=(Half-Start[Axis])/Forward[Axis];
            Near=FMath::Max(Near,FMath::Min(A,B));
            Far=FMath::Min(Far,FMath::Max(A,B));
        }
        if (Near<=Far) return Near+(Pad>0. ? Depth : 0.);
    }
    return DBL_MAX;
}

namespace
{
    struct FUseBox
    {
        FVector Centre, Extent;
        FQuat Rotation;

        FUseBox(FVector At,FVector Half,FQuat Facing) : Centre(At),Extent(Half),Rotation(Facing) {}

        explicit FUseBox(const UStaticMeshComponent& Piece)
        {
            const FTransform& World=Piece.GetComponentTransform();
            const FBox Local=Piece.GetStaticMesh()->GetBoundingBox();
            Centre=World.TransformPosition(Local.GetCenter());
            Extent=World.GetScale3D().GetAbs()*Local.GetExtent();
            Rotation=World.GetRotation();
        }

        FVector Closest(FVector Point) const
        {
            return Centre+Rotation.RotateVector(FBox(-Extent,Extent).GetClosestPointTo(Rotation.UnrotateVector(Point-Centre)));
        }
    };

    bool Clear(const APryorsCharacter& Runner,const AActor& Target,FVector From,FVector To)
    {
        FCollisionQueryParams Params(SCENE_QUERY_STAT(UseSurface),false,&Runner);
        Params.AddIgnoredActor(&Target);
        UWorld* World=Runner.GetWorld();
        if (World->LineTraceTestByChannel(From,To,ECC_Visibility,Params)) return false;
        // Furniture blocks pawns only. Do not change the channels used by bullets.
        FHitResult Hit;
        return !World->LineTraceSingleByChannel(Hit,From,To,ECC_Pawn,Params) ||
            !Cast<APryorsFieldCache>(Hit.GetActor());
    }
}

bool APryorsFieldCache::CanReach(const APryorsCharacter& Runner) const
{
    if (bBare || HeistSite==-26 || ((HeistSite>=-43 && HeistSite<=-28) && !IsShelf()) || !Runner.OnFootNow()) return false;
    if (IsProductDisplay()) return ReachProduct(Runner,0);
    if (Kind==Safe)
    {
        const auto* State=GetWorld()->GetGameState<APryorsGameState>();
        if (!State || State->bLocked) return false;
    }
    const FVector Here=Runner.GetActorLocation(), Eye=Runner.GetPawnViewLocation();
    const auto Reaches=[&](const UStaticMeshComponent* Piece)
    {
        if (!Piece || !Piece->IsVisible() || !Piece->GetStaticMesh()) return false;
        const FUseBox Box(*Piece);
        if (FVector::DistSquared(Here,Box.Closest(Here))>FMath::Square(180.)) return false;
        if (Clear(Runner,*this,Eye,Box.Closest(Eye))) return true;
        // A neighbouring fridge can hide the closest corner but leave the front face accessible.
        // Test the centre of each face facing the player, still enforcing the same surface reach.
        const FVector Local=Box.Rotation.UnrotateVector(Eye-Box.Centre);
        for (int32 Axis=0;Axis<3;++Axis)
        {
            if (FMath::Abs(Local[Axis])<=Box.Extent[Axis]) continue;
            FVector Face=FVector::ZeroVector;
            Face[Axis]=FMath::Sign(Local[Axis])*Box.Extent[Axis];
            const FVector Point=Box.Centre+Box.Rotation.RotateVector(Face);
            if (FVector::DistSquared(Here,Point)<=FMath::Square(180.) && Clear(Runner,*this,Eye,Point)) return true;
        }
        return false;
    };
    for (const auto& Piece:FurnitureParts) if (Reaches(Piece.Get())) return true;
    if (FurnitureParts.Num()) return false;
    if (Mesh->IsVisible()) return Reaches(Mesh);
    // Controls built into the scenery have an invisible interaction anchor.
    const bool OnStand=HeistSite==36 && (FurnitureIndex==0 || FurnitureIndex==13 ||
        FurnitureIndex==14 || FurnitureIndex>=16);
    const FVector Target=Handle()+FVector(0,0,OnStand ? 20. : 0.);
    return FVector::DistSquared(Here,Target)<=FMath::Square(180.) && Clear(Runner,*this,Eye,Target);
}

APryorsFieldCache* APryorsFieldCache::Nearby(const APryorsCharacter& Runner,int32* ProductId)
{
    if (ProductId) *ProductId=0;
    if (!Runner.OnFootNow()) return nullptr;
    const FPryorsInteractionRay Ray(Runner);
    APryorsFieldCache* Result=nullptr;
    double Best=DBL_MAX;
    for (TActorIterator<APryorsFieldCache> It(Runner.GetWorld());It;++It)
    {
        if (FVector::DistSquared(Runner.GetActorLocation(),It->GetActorLocation())>FMath::Square(600.)) continue;
        double Score=DBL_MAX;
        FVector Target=FVector::ZeroVector;
        const auto Offer=[&](const FUseBox& Box)
        {
            // Keep the true intersection first. For an upright piece, measure the height
            // error at the front of its footprint, even when the reticle is in empty space.
            const double Direct=Ray.Score(Box.Centre,Box.Extent,Box.Rotation);
            if (Direct<Ray.Depth)
            {
                if (Direct<Score)
                {
                    Score=Direct;
                    Target=Ray.Origin+Ray.Direction*Direct;
                }
                return;
            }
            if (Score<Ray.Depth) return;
            double Rank=Direct;
            double Distance=Direct-Ray.Depth;
            if (It->FurnitureParts.Num() && FMath::Abs(Box.Rotation.GetAxisZ().Z)>.9999)
            {
                constexpr double EdgeTolerance=65.;
                constexpr double MaxAbove=150.;
                constexpr double LevelViewAbovePawn=110.;
                const FVector Column(Box.Extent.X,Box.Extent.Y,Ray.Depth*2.);
                const double Horizontal=Ray.Score(Box.Centre,Column,Box.Rotation);
                if (Horizontal==DBL_MAX) return;
                const bool Side=Horizontal>=Ray.Depth;
                Distance=Horizontal-(Side ? Ray.Depth : 0.);
                const double Height=Ray.Origin.Z+Distance*Ray.Direction.Z;
                const double Gap=FMath::Max(0.,FMath::Abs(Height-Box.Centre.Z)-Box.Extent.Z);
                // Let a level shoulder camera select low furniture up to head height.
                // Keep the normal margin below suspended cabinets and above tall pieces.
                const double Top=Box.Centre.Z+Box.Extent.Z;
                const double Head=Runner.GetActorLocation().Z+LevelViewAbovePawn;
                const double Above=FMath::Clamp(Head-Top,EdgeTolerance,MaxAbove);
                if (Gap>(Height>Top ? Above : EdgeTolerance)) return;
                // A lateral near miss must not steal an aligned cabinet. Within the
                // same column the closest vertical edge wins, then the frontmost face.
                Rank=Ray.Depth*(1.+(Side ? MaxAbove+1. : 0.)+Gap)+Distance;
            }
            if (Rank<Score)
            {
                Score=Rank;
                Target=Box.Closest(Ray.Origin+Ray.Direction*Distance);
            }
        };
        const auto Test=[&](const UStaticMeshComponent* Piece)
        {
            if (Piece && Piece->IsVisible() && Piece->GetStaticMesh()) Offer(FUseBox(*Piece));
        };
        if (It->IsProductDisplay())
        {
            // Score the real product bounds with the standard interaction ray.
            for (int32 I=0; I<It->ShownParts.Num(); ++I)
            {
                const auto* Part=It->ShownParts[I].Get();
                if (!Part || !Part->IsVisible() || !Part->GetStaticMesh()) continue;
                const FUseBox Box(*Part);
                const double Direct=Ray.Score(Box.Centre,Box.Extent,Box.Rotation);
                if (Direct==DBL_MAX) continue;
                const double Rank=Direct>=Ray.Depth ? Direct+FVector::CrossProduct(Box.Centre-Ray.Origin,Ray.Direction).Size() : Direct;
                if (Rank>=Best) continue;
                const int32 Id=It->OnBoards.IsValidIndex(I) ? It->OnBoards[I].Id : 0;
                if (!Id || !It->ReachProduct(Runner,Id)) continue;
                Best=Rank;
                Result=*It;
                if (ProductId) *ProductId=Id;
            }
            continue;
        }
        if (It->HeistSite==-38 && It->IsShelf())
        {
            // One sweep takes this row. Give every occupied slot its share of the worktop,
            // including the gaps between narrow bottles. The register sits outside the row.
            for (int32 Slot=0;Slot<It->OnBoards.Num();++Slot)
            {
                if (!It->OnBoards[Slot].Id) continue;
                Offer(FUseBox(It->ShownCentre(Slot),FVector(20,11,10),It->GetActorQuat()));
            }
        }
        else if (It->FurnitureParts.Num())
        {
            for (const auto& Piece:It->FurnitureParts) Test(Piece.Get());
        }
        else if (It->Mesh->IsVisible()) Test(It->Mesh);
        else Offer(FUseBox(It->Handle(),FVector(18,26,32),It->GetActorQuat()));
        if (Score>=Best || !It->CanReach(Runner)) continue;
        if (!Clear(Runner,**It,Ray.Origin,Target)) continue;
        Best=Score;
        Result=*It;
        if (ProductId) *ProductId=0;
    }
    return Result;
}
