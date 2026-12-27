#pragma once

#include "CoreMinimal.h"
#include "HeistAudio.h"
#include "GameFramework/Actor.h"
#include "BankVault.h"
#include "HeistSecurity.generated.h"

class APryorsCharacter;
class APryorsHouse;
class APryorsFieldCache;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class AHeistSecurity : public AActor
{
    GENERATED_BODY()
    friend struct FHeistAudioTest;
public:
    AHeistSecurity();
    static AHeistSecurity* Install(APryorsHouse* Home);
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    void Observe(APryorsCharacter& Runner);
    void Shot(APryorsCharacter& Shooter,const FHitResult& Hit);
    void Lockdown();
    void ResetSecurity();
    bool Permitted(APryorsCharacter& Runner) const;
    // Runners inside right now, at the places with a guarded door.
    int32 Entered() const { return Admitted.Num(); }
    bool DoorOpen(int32 Side) const;
    bool CameraIntact(int32 Index) const;
    bool UseVault(APryorsCharacter& Runner,APryorsFieldCache* Panel);
    bool GateReady() const;
    bool GoldReady() const;
    bool DrillJammed() const;
    double DrillProgress() const;
#if !UE_BUILD_SHIPPING
    int32 TestVaultSymbol(int32 Step) const;
#endif

private:
    UPROPERTY(Replicated) int32 SiteId=0;
    // Bits 0..3 are open doors, 4..5 are destroyed cameras.
    UPROPERTY(ReplicatedUsing=ApplyState) uint8 StateBits=0;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Doors;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GateBars;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Cameras;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Lenses;
    UFUNCTION() void ApplyState();
    void Publish(uint8 Next);

    HeistAudio::FDrill DrillAudio;
    uint8 OpenLeaves=0;
    bool bDoorsInitialized=false;
    BayHeists::BankVault Vault;
    UPROPERTY(ReplicatedUsing=ApplyVault) uint8 VaultPhase=0;
    UPROPERTY(Replicated) double DrillClock=0;
    UPROPERTY() TObjectPtr<UPointLightComponent> DrillLight;
    TWeakObjectPtr<APryorsFieldCache> DrillPanel;
    UFUNCTION() void ApplyVault(uint8 OldPhase);
    void PublishVault();
    void NotifyCrew(const FString& Message,bool bDanger=false) const;

    FTimerHandle DoorTimer;
    bool bLocked=false;
    TMap<TWeakObjectPtr<APryorsCharacter>,FVector> Previous;
    TSet<TWeakObjectPtr<APryorsCharacter>> Admitted;
    void CheckDoors();
    bool CanEnter(APryorsCharacter& Runner,int32 Side) const;
    bool Enter(APryorsCharacter& Runner,int32 Side);
};
