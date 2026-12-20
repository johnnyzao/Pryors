#pragma once

#include "CoreMinimal.h"
#include "PryorsFieldGrid.h"
#include "GameFramework/Actor.h"
#include "PryorsFieldCache.generated.h"

class APryorsCharacter;
class UStaticMeshComponent;

UCLASS()
class APryorsFieldCache : public AActor
{
    GENERATED_BODY()
public:
    enum EKind : uint8 { House, Locker, Crate, Safe, Person };

    APryorsFieldCache();
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual void BeginPlay() override;
    static APryorsFieldCache* Nearby(const APryorsCharacter& Runner);
    static APryorsFieldCache* Create(UWorld& World, EKind Kind, const FVector& Position,
        const FString& Name, TArray<FPryorsFieldItem> Contents, FRotator Rotation=FRotator::ZeroRotator);
    bool CanReach(const APryorsCharacter& Runner) const;
    static const TCHAR* Label(EKind Kind);

    UPROPERTY(Replicated)
    FString Title;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    int32 FurnitureIndex=INDEX_NONE;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    int32 HeistSite=INDEX_NONE;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    uint8 FurnitureState=0;
    UPROPERTY(Replicated)
    double OpeningUntil=0;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    bool bAlertLight=false;
    void SetAlertLight(bool Enabled);
    bool bDrilling=false;
    void SetFurnitureState(uint8 State);
    UPROPERTY(ReplicatedUsing=OnRep_Kind)
    uint8 Kind=House;
    TArray<FPryorsFieldItem> Stock;

private:
    UFUNCTION()
    void OnRep_Furniture();
    TArray<TWeakObjectPtr<UStaticMeshComponent>> FurnitureParts;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Mesh;
    UFUNCTION()
    void OnRep_Kind();
};
