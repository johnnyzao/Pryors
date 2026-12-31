#pragma once

#include "CoreMinimal.h"
#include "PryorsSceneryMesh.h"
#include "Subsystems/WorldSubsystem.h"
#include "PryorsSceneryDetail.generated.h"

class AActor;
class UInstancedStaticMeshComponent;

namespace PryorsSceneryDetail
{
    void RegisterGrowingBatch(UInstancedStaticMeshComponent& Part,float MinimumScale);
    void UpgradeTrees(AActor& Owner);
    // Call once after adding the last instance to the scenery actor.
    void Register(AActor& Owner);
    void Register(TConstArrayView<AActor*> Owners);
}

// Scene builders often add components after SpawnActor returns.
UCLASS()
class UPryorsSceneryDetail : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    void QueuePlain(UPryorsSceneryMesh& Part);
    static void QueueBatch(UInstancedStaticMeshComponent& Part);
    void OnWorldBeginPlay(UWorld& World) override;
    void Deinitialize() override;
private:
    void Queue(AActor* Owner);
    void Flush();
    void Added(ULevel* Level,UWorld* World);
    FDelegateHandle Spawned;
    TArray<TWeakObjectPtr<AActor>> Pending;
    TArray<TWeakObjectPtr<UPryorsSceneryMesh>> Plain;
    TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Late;
};
