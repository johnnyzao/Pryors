#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsPracticeCargo.generated.h"

class APryorsCharacter;
class APryorsPlayerController;
class UStaticMeshComponent;
class UInstancedStaticMeshComponent;

// One load and one public payment per room. The server owns both transitions.
UCLASS()
class APryorsPracticeCargo : public AActor
{
    GENERATED_BODY()
public:
    APryorsPracticeCargo();
    void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    void BeginPlay() override;
    void Refill();
    void SetStock(bool bAvailable,int32 Credits);
    UFUNCTION(NetMulticast,Unreliable) void MulticastCollect(APryorsCharacter* Collector,int32 Amount,FVector From);
    UFUNCTION(NetMulticast,Unreliable) void MulticastSale(FVector At,uint8 Cue);
    uint8 NextSaleCue=3;

    UPROPERTY(ReplicatedUsing=OnRep_Stock) bool bCrateReady=true;
    UPROPERTY(ReplicatedUsing=OnRep_Stock) int32 Payment=0;
    UPROPERTY(Replicated) int32 TrunkCargo=0;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Crate;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Table;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> SecondTable;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Safe;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Notes;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Bricks;
    int32 BundleCount() const;
private:
    UFUNCTION() void OnRep_Stock();
    FTimerHandle RefillTimer;
    double NextSellerLine=0.;
};

namespace PryorsPracticeCargo
{
    void PlaySeller(AActor& Owner,FVector At,uint8 Cue,double& NextSellerLine);
    inline const FVector SourcePoint(-7390,2260,0);
    inline const FVector BuyerPoint(-2070,-2316,0);
    inline const FVector SecondPoint(-1962,-2424,0);
    inline const FVector SafePoint(-10420,1970,0);
    APryorsPracticeCargo* Find(const UWorld* World);
    void Tick(APryorsPlayerController& PC,APryorsCharacter& Runner);
    bool TryUse(APryorsPlayerController& PC,const APryorsCharacter& Runner,bool bRepeat=false,bool bFromKey=false);
    bool Prompt(const APryorsPlayerController& PC,const APryorsCharacter& Runner,FVector& At,FString& Label);
#if !UE_BUILD_SHIPPING
    bool TestRoom(APryorsPlayerController& PC,bool bHost,FString& Error);
#endif
}
