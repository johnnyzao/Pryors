#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsFunicular.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

// Placed with the lower landing at the origin. Both cars share one cable clock.
UCLASS()
class APryorsFunicular : public AActor
{
    GENERATED_BODY()
public:
    APryorsFunicular();
    void OnConstruction(const FTransform& Transform) override;
    void BeginPlay() override;
    void Tick(float DeltaSeconds) override;
    void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

    const FVector UpperLanding = FVector(2400,0,600);
    UPROPERTY(EditAnywhere, Category="Route") TObjectPtr<UStaticMesh> BodyMesh;
    UPROPERTY(EditAnywhere, Category="Route") TObjectPtr<UStaticMesh> BellowsMesh;
    UPROPERTY(EditAnywhere, Category="Route") TObjectPtr<UStaticMesh> ChassisMesh;
    UPROPERTY(EditAnywhere, Category="Route") TObjectPtr<UStaticMesh> DownMesh;
    UPROPERTY(EditAnywhere, Category="Route") TObjectPtr<UStaticMesh> UpMesh;
    UPROPERTY(EditAnywhere, Category="Route") TObjectPtr<UStaticMesh> LeftMesh;
    UPROPERTY(EditAnywhere, Category="Route") TObjectPtr<UStaticMesh> RightMesh;

private:
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Decks;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Bodies;
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Doors;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Panels;
    UPROPERTY(Replicated) double Epoch = -1.;
    bool Obstructed() const;
    void Pose(double Time);
};
