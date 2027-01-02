#pragma once
#include "CoreMinimal.h"
#include "HeistAudio.h"
#include "GameFramework/Actor.h"
#include "HeistCatalog.h"
#include "PryorsHouse.generated.h"

class APryorsFieldCache;
class APryorsCharacter;
class AHeistSecurity;
struct FHeistMissionReservation;

UCLASS()
class APryorsHouse : public AActor
{
    GENERATED_BODY()
    friend struct FHeistAudioTest;
public:
    APryorsHouse();
    UPROPERTY(Replicated)
    int32 SiteId=0;
    UPROPERTY(Replicated)
    FVector SitePoint=FVector::ZeroVector;
    UPROPERTY(Replicated)
    uint8 SiteStatus=0;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual void BeginPlay() override;
    BayHeists::HouseCycle Cycle;
    TWeakObjectPtr<APlayerController> Opening[20];
    double CamerasOffUntil=0;
    // Only stock generated during this cycle can advance a mission.
    uint64 LootCycle=0;
    uint64 ToldCycle=0;     // the last stock whose robbery reached the police
    bool Told() const { return ToldCycle && ToldCycle==LootCycle; }
    TMap<int32,int32> OriginalUnits;
    // At most one mission prop per house (wardrobe or warehouse pallet).
    TWeakPtr<FHeistMissionReservation> MissionProp;
    bool AdminCommand(int32 Action,APryorsCharacter& Runner);
    void DisableControl();
    // Nothing is left in any container.
    bool Emptied() const;
    bool AddEventLoot(int32 Index,uint8 Kind,int32 Count);
    void RefreshCode();
    bool GrantCode(APryorsCharacter& Runner);
    bool Permitted(APryorsCharacter& Runner) const;
    bool Resolve(APryorsCharacter& Officer);
    int32 DispatchCode=0;
    TMap<int32,int32> KnownCodes;
    double CloseAt=0;
    TWeakObjectPtr<AHeistSecurity> Security;
#if !UE_BUILD_SHIPPING
    void TestLockdown();
#endif
    void Crime(APryorsCharacter& Runner,bool bTaken=false);
    // Smashing a shopfront window triggers the active alarm immediately (skipped if security was disabled or during a blackout).
    void BreakWindowAlarm(APryorsCharacter& Runner);
private:
    TArray<TWeakObjectPtr<APryorsFieldCache>> Boxes;
    FTimerHandle Maintenance;
    UPROPERTY(ReplicatedUsing=OnRep_AlarmSound) bool bLoudAlarm=false;
    UFUNCTION() void OnRep_AlarmSound();
    HeistAudio::FVoice AlarmVoice;
    double AlertEnds=0;
    void Publish(uint8 Status);
    void Check();
    void Fill();
};
