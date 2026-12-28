#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsPurpleJeweller.generated.h"

class APryorsCharacter;
class APryorsFieldCache;
class APryorsPlayerController;
class UStaticMeshComponent;

struct FPryorsShownItem;

// One authority for both door leaves and every loose piece in the gallery.
UCLASS()
class APryorsPurpleJeweller : public AActor
{
    GENERATED_BODY()
public:
    APryorsPurpleJeweller();
    static FVector Centre();
    static bool Inside(FVector WorldPoint,double Border=0.);
    static void Build(AActor& Owner);
    static bool IsCounter(const APryorsFieldCache& Counter);
    static void DressCounter(APryorsFieldCache& Counter,const TArray<FPryorsShownItem>& Items);
    static APryorsPurpleJeweller* Find(UWorld* World);
    static int32 Nearby(const APryorsCharacter& Runner);
    static FVector Focus(int32 Slot);
    static const TCHAR* Prompt(int32 Slot,const APryorsPlayerController& Player,bool& bLocked);
    bool CanReach(const APryorsCharacter& Runner,int32 Slot) const;
    void Use(APryorsPlayerController& Player,int32 Slot);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
    UFUNCTION() void RefreshDoor();
    UFUNCTION() void RefreshStock();
    UPROPERTY(ReplicatedUsing=RefreshDoor) double UsedAt=0.;
    UPROPERTY(ReplicatedUsing=RefreshStock) TArray<uint8> Taken;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Leaves[2];
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Goods;
};
