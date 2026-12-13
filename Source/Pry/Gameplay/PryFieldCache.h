#pragma once

#include "CoreMinimal.h"
#include "PryFieldGrid.h"
#include "GameFramework/Actor.h"
#include "PryFieldCache.generated.h"

class APryCharacter;
class UStaticMeshComponent;

UCLASS()
class APryFieldCache : public AActor
{
    GENERATED_BODY()
public:
    enum EKind : uint8 { House, Locker, Crate, Safe, Person };

    APryFieldCache();
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual void BeginPlay() override;
    static APryFieldCache* Nearby(const APryCharacter& Runner);
    static APryFieldCache* Create(UWorld& World, EKind Kind, const FVector& Position,
        const FString& Name, TArray<FPryFieldItem> Contents);
    bool CanReach(const APryCharacter& Runner) const;
    static const TCHAR* Label(EKind Kind);

    UPROPERTY(Replicated)
    FString Title;
    UPROPERTY(ReplicatedUsing=OnRep_Kind)
    uint8 Kind=House;
    TArray<FPryFieldItem> Stock;

private:
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Mesh;
    UFUNCTION()
    void OnRep_Kind();
};
