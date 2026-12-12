#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryScenery.generated.h"

// A single batch of decorative geometry, saved with the map by build_baia.py.
// Movement, queries and replication remain on the original level geometry.
UCLASS()
class APryScenery : public AActor
{
    GENERATED_BODY()
public:
    APryScenery();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Pry")
    TObjectPtr<class UHierarchicalInstancedStaticMeshComponent> Pieces;
};
