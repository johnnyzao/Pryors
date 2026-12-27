#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsJewellerDisplay.generated.h"

class APryorsCharacter;
class APryorsPlayerController;
class UStaticMesh;
class UStaticMeshComponent;

// One loose item on an open display. Sealed glass cases remain regular town furniture.
UCLASS()
class APryorsJewellerDisplay : public AActor
{
    GENERATED_BODY()
public:
    APryorsJewellerDisplay();
    static APryorsJewellerDisplay* Spawn(UWorld& World,FVector Position,float Yaw,float Scale,
        uint8 Kind,const TCHAR* MeshPath,float Reach=180.f);
    static APryorsJewellerDisplay* Nearby(const APryorsCharacter& Runner);
    FVector Focus() const;
    bool IsTaken() const { return bTaken; }
    uint8 ItemKind() const { return StockKind; }
    bool CanReach(const APryorsCharacter& Runner) const;
    void Use(APryorsPlayerController& Player);

    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Piece;
    UPROPERTY(ReplicatedUsing=OnRep_Model) TObjectPtr<UStaticMesh> Model;
    UPROPERTY(Replicated) uint8 StockKind=0;
    UPROPERTY(Replicated) float UseDistance=180.f;
    UPROPERTY(ReplicatedUsing=OnRep_Taken) bool bTaken=false;
    UFUNCTION() void OnRep_Model();
    UFUNCTION() void OnRep_Taken();
    FTimerHandle Restock;
    void CheckVisitors();
    void SetTaken(bool bCollected);
};
