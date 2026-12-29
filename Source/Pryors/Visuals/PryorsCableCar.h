#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "PryorsCableCar.generated.h"

UCLASS()
class UPryorsCableCar : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    void OnWorldBeginPlay(UWorld& World) override;
    bool IsTickable() const override { return Cars != nullptr; }
    TStatId GetStatId() const override;
    void Tick(float DeltaTime) override;
private:
    UPROPERTY(Transient) TObjectPtr<class UInstancedStaticMeshComponent> Cars;
    TArray<FTransform> Poses;
};
