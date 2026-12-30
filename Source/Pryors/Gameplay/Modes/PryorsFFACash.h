#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsFFACash.generated.h"

class APryorsCharacter;
class APryorsPlayerController;
class UInstancedStaticMeshComponent;

// One public payment per buyer. Only the exact balance travels over the network.
UCLASS()
class APryorsFFACash : public AActor
{
    GENERATED_BODY()
public:
    APryorsFFACash();
    void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    void SetBalance(int32 Amount);
    int32 Balance() const { return Payment; }
    UFUNCTION(NetMulticast,Reliable) void Seller(uint8 Cue);
    uint8 NextReply[3]={3,6,9};
    double NextSellerLine=0.;
    UFUNCTION(NetMulticast,Unreliable) void Collect(APryorsCharacter* Runner);
private:
    UPROPERTY(ReplicatedUsing=OnRep_Payment) int32 Payment=0;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Notes;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Bricks;
    UFUNCTION() void OnRep_Payment();
};

namespace PryorsFFACash
{
    FVector Window(int32 Buyer);
    APryorsFFACash* Desk(UWorld& World,int32 Buyer);
    // Centre of the tabletop. Stand 40–145 cm in front (+X), within 95 cm of its centre along Y.
    FVector Point(int32 Buyer);
    int32 Balance(const UWorld& World,int32 Buyer);
    bool Credit(UWorld& World,int32 Buyer,int32 Amount);
    int32 Nearby(const APryorsCharacter& Runner);
    // One press takes up to 10,000, limited by the free space in the backpack.
    bool Take(APryorsPlayerController& PC,APryorsCharacter& Runner);
}
