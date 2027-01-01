#include "PryorsDriftSurface.h"
#include "PryorsCoastContact.h"

#include "Components/PrimitiveComponent.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Actor.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "PryorsFootAudio.h"
#include "PryorsHomeMode.h"
#include "PryorsNeighbourhood.h"

namespace PryorsDrift
{
    namespace
    {
        bool HasTag(const UPrimitiveComponent* Component,const AActor* Actor,const FName Tag)
        {
            return (Component && Component->ComponentHasTag(Tag)) || (Actor && Actor->ActorHasTag(Tag));
        }

        bool HasName(const FString& Name,const TCHAR* Part)
        {
            return Name.Contains(Part,ESearchCase::IgnoreCase);
        }

        bool MaterialFloor(const UPrimitiveComponent* Component,EFloor& Floor)
        {
            if (!Component) return false;
            UMaterialInterface* Material=Component->GetMaterial(0);
            if (!Material) return false;

            FString Name=Material->GetName();
            if (const UMaterial* Base=Material->GetBaseMaterial()) Name+=TEXT(" ")+Base->GetName();

            // Pipas overrides M_Ground_Road with the earth textures at runtime.
            // Inspect the resolved dynamic texture so its inherited road name
            // does not turn the dirt apron into asphalt.
            if (auto* Instance=Cast<UMaterialInstanceDynamic>(Material))
            {
                const auto* Map=Instance->K2_GetTextureParameterValue(TEXT("Colour"));
                if (Map && HasName(Map->GetName(),TEXT("GroundEarth")))
                {
                    Floor=EFloor::Dirt;
                    return true;
                }
            }

            if (HasName(Name,TEXT("Ground_Road")) || HasName(Name,TEXT("Asphalt")) || HasName(Name,TEXT("shale")))
                Floor=EFloor::Asphalt;
            else if (HasName(Name,TEXT("Ground_Setts")) || HasName(Name,TEXT("Paving")) || HasName(Name,TEXT("setts")))
                Floor=EFloor::Cobbles;
            else if (HasName(Name,TEXT("Ground_Lane")) || HasName(Name,TEXT("Ground_Lot0")) ||
                     HasName(Name,TEXT("Ground_Lot1")) || HasName(Name,TEXT("Ground_Lot2")) ||
                     HasName(Name,TEXT("Earth")) || HasName(Name,TEXT("Dirt")))
                Floor=EFloor::Dirt;
            else if (HasName(Name,TEXT("Sand")))
                Floor=EFloor::Sand;
            else if (HasName(Name,TEXT("Ground_Pad")) || HasName(Name,TEXT("Ground_Land")) ||
                     HasName(Name,TEXT("Ground_Lot3")) || HasName(Name,TEXT("Turf")) || HasName(Name,TEXT("Grass")))
                Floor=EFloor::Grass;
            else if (HasName(Name,TEXT("Ground_Verge")))
                Floor=EFloor::Cobbles;
            else
                return false;
            return true;
        }
    }

    EFloor Resolve(const FHitResult& Hit)
    {
        const UPrimitiveComponent* Component=Hit.GetComponent();
        const AActor* Actor=Hit.GetActor();

        // Explicit fixture tags are the stable override for tests and future map pieces.
        if (HasTag(Component,Actor,TEXT("DriftAsphalt"))) return EFloor::Asphalt;
        if (HasTag(Component,Actor,TEXT("DriftCobbles"))) return EFloor::Cobbles;
        if (HasTag(Component,Actor,TEXT("DriftDirt"))) return EFloor::Dirt;
        if (HasTag(Component,Actor,TEXT("DriftSand"))) return EFloor::Sand;
        if (HasTag(Component,Actor,TEXT("DriftGrass"))) return EFloor::Grass;

        switch (PryorsCoastContact::Read(Hit))
        {
            case PryorsCoastContact::ESurface::Stone: return EFloor::Cobbles;
            case PryorsCoastContact::ESurface::Grass: return EFloor::Grass;
            case PryorsCoastContact::ESurface::Sand: return EFloor::Sand;
            default: break;
        }
        EFloor Floor=EFloor::Asphalt;
        const bool Known=MaterialFloor(Component,Floor);

        // My Base paths have no collision of their own. Reuse its point-based
        // floor plan so their surface follows the visible path over the collider.
        if (Actor && Actor->GetWorld() && Actor->GetWorld()->GetAuthGameMode<APryorsHomeMode>())
        {
            switch (PryorsNeighbourhood::StepFloor(Hit.ImpactPoint))
            {
                case EPryorsFloor::Sand: return EFloor::Sand;
                case EPryorsFloor::Stone: return EFloor::Cobbles;
                case EPryorsFloor::Gravel:
                case EPryorsFloor::Earth: return Floor==EFloor::Grass ? Floor : EFloor::Dirt;
                case EPryorsFloor::Hard: return Floor;
            }
        }

        if (Known) return Floor;

        // The TestZone floor is one collider with painted regions above it.
        // The attached meshes are non-colliding, so classify by the documented
        // floor component bounds and its local contact point.
        if (Actor && Actor->ActorHasTag(TEXT("PryorsBlockScene")) && Component && Hit.ImpactNormal.Z>.75f)
        {
            const FVector Local=Hit.ImpactPoint-Actor->GetActorLocation();
            if (Component->Bounds.BoxExtent.X>12000.)
                return FMath::Abs(Local.X)<=11900. && FMath::Abs(Local.Y)<=6700. ? EFloor::Sand : EFloor::Asphalt;
            if (FMath::Abs(Local.X)<=3020. && Local.Y>=860. && Local.Y<=1880.) return EFloor::Sand;
            if (FMath::Abs(Local.X)<=11000. && Local.Y>=-10600. && Local.Y<=3800.) return EFloor::Asphalt;
        }

        // Callers pass wheel-to-ground hits. Existing unlabelled hard road
        // colliders use the game's asphalt default.
        return EFloor::Asphalt;
    }
}
