#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsScenery.generated.h"

// A single batch of decorative geometry, saved with the map by build_porto_gaia.py.
// Movement, queries and replication remain on the original level geometry.
UCLASS()
class APryorsScenery : public AActor
{
    GENERATED_BODY()
public:
    APryorsScenery();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Pryors")
    TObjectPtr<class UHierarchicalInstancedStaticMeshComponent> Pieces;
};
