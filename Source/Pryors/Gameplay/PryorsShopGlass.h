#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsShopGlass.generated.h"

class APryorsCharacter;
class UMaterialInstanceDynamic;
class UPrimitiveComponent;
class UStaticMeshComponent;

UENUM()
enum class EPryorsShopGlassPreset : uint8
{
    Pharmacy = 0,
    Electronics = 1,
    MarketHall = 2,
    K1Hall = 3,
    CornerMarket = 4,
    PortoF2 = 5,
    G1 = 6,
    PurpleJeweller = 7,
    LegendaryJeweller = 8,
};

USTRUCT()
struct FPryorsBrokenPane
{
    GENERATED_BODY()
    UPROPERTY() uint8 Index=0;
    UPROPERTY() FVector2f LocalHit=FVector2f::ZeroVector;
    UPROPERTY() float BrokeAt=0.f;
};

// Replicated breakable shopfront panes for lootable stores.
// One actor per shop owns all intact glass panels; smashing any pane disables its collision
// immediately (allowing players to climb/walk through), renders Voronoi shatter + frame teeth
// via M_BrokenGlass, plays 3D large-pane glass break audio, and triggers shop security if active.
UCLASS()
class APryorsShopGlass : public AActor
{
    GENERATED_BODY()
public:
    APryorsShopGlass();
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    static APryorsShopGlass* Install(UWorld& World,EPryorsShopGlassPreset InPreset,const FTransform& ShopTransform,int32 InSiteId=INDEX_NONE);

    bool BreakAt(const UPrimitiveComponent* Component,const FVector& WorldPoint,APryorsCharacter* Runner);
    int32 BreakRadius(const FVector& WorldOrigin,double RadiusCm,APryorsCharacter* Runner);
    void ResetAll();

    bool IsPaneBroken(int32 Index) const;
    int32 PaneCount() const { return IntactPanes.Num(); }

private:
    UPROPERTY(Replicated) uint8 Preset=0;
    UPROPERTY(Replicated) int32 SiteId=INDEX_NONE;
    UPROPERTY(ReplicatedUsing=OnRep_Broken) TArray<FPryorsBrokenPane> Broken;

    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> IntactPanes;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ShardPanes;
    TArray<bool> Applied;

    UFUNCTION() void OnRep_Broken();
    void BuildPanes();
    void ApplyBroken();
    bool BreakIndex(int32 Index,const FVector& WorldPoint,APryorsCharacter* Runner);
    void TriggerAlarm(APryorsCharacter* Runner) const;
};
