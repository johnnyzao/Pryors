#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "PryorsGameState.generated.h"

class UAudioComponent;
class USoundBase;
class UStaticMeshComponent;
class APryorsCharacter;
class APryorsCar;

struct FPryorsKill
{
    FString Killer,Victim,Assist;
    // Guild tag (sigla) of each name, as on the nametag, or empty without a guild.
    FString KillerTag,VictimTag,AssistTag;
    // Packed guild emblem of each name (PryorsGuildEmblem::PackLook), or -1 without a guild.
    int32 KillerLook=-1,VictimLook=-1,AssistLook=-1;
    int32 KillerJob=0,VictimJob=0,AssistJob=0;
    bool Head=false,Smoke=false,Blind=false,FlashAssist=false;
    uint8 WeaponId=255;
    double At=0;
    uint32 VictimKey=0;
    double KnockTime=0;
    bool Knocked=false,Transition=false;
};

// Whose police file an item is, for the portrait on it. Everybody sees the same one, whoever carries it.
USTRUCT()
struct FPryorsPoliceFolder
{
    GENERATED_BODY()
    UPROPERTY() int32 Item=0;
    UPROPERTY() FString Name;
    // Packed look of the owner when the file left the station (PryorsStreet::Pack).
    UPROPERTY() TArray<uint8> Look;
};

struct FPryorsLightTrail
{
    FVector Start, End;
    float Life=0;
};

UCLASS()
class APryorsGameState : public AGameStateBase
{
    GENERATED_BODY()
public:
    static bool Peaceful(const UWorld* World);
    TSharedPtr<struct FPryorsBlock> Block;
    UPROPERTY(Replicated) bool bCity = false;
    // Alpha-Tester room in TestZone. Set once by the server.
    UPROPERTY(Replicated) bool bAlpha = false;
    // The lobby: nobody shoots, throws or gets hurt. Set once by the server.
    UPROPERTY(Replicated) FString ArenaWinner;
    UPROPERTY(Replicated) int32 ArenaWinningCash=0;
    bool bArenaLeaving=false;
    UPROPERTY(Replicated) bool bPeaceful = false;
    UPROPERTY(Replicated) bool bLobby = false;
    UPROPERTY(Replicated) bool bSealBroken = false;
    UPROPERTY(Replicated) int32 Carrier = -1;
    UPROPERTY(Replicated) int32 Revision = 0;
    UPROPERTY(Replicated) FVector Bag = FVector(1000,0,265);
    UPROPERTY(Replicated) FVector Pier = FVector(16700,0,100);
    UPROPERTY(Replicated) double StartSeconds = -1;
    UPROPERTY(Replicated) int32 HoldStart = -1;
    UPROPERTY(Replicated) TObjectPtr<APryorsCharacter> Courier;
    UPROPERTY(Replicated) TObjectPtr<APryorsCar> Cargo;
    UPROPERTY(Replicated) bool bLocked = true;
    UPROPERTY(Replicated) bool bFlying = false;
    UPROPERTY(Replicated) float BagYaw = 0;
    UPROPERTY(Replicated) int32 BotCount = 0;
    UPROPERTY(Replicated) FVector Beacon = FVector(1000,0,265);
    UPROPERTY(Replicated) double BeaconTime = 0;
    UPROPERTY(ReplicatedUsing=OnRep_Folders) TArray<FPryorsPoliceFolder> Folders;
    // Folders already on the ground wait for this list to show their portrait.
    UFUNCTION() void OnRep_Folders();
    const FPryorsPoliceFolder* FindFolder(int32 Item) const
    {
        return Folders.FindByPredicate([Item](const FPryorsPoliceFolder& Entry) { return Entry.Item==Item; });
    }
    int32 Elapsed() const;
    void ShowBloodMist(FVector Point,FVector Outward,bool bHead);
    void ShowTrail(FVector Start,FVector End,int32 Design);
    TArray<FPryorsKill> Kills;
    virtual void Tick(float Dt) override;
    APryorsGameState();
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
private:
    UPROPERTY() TObjectPtr<UStaticMeshComponent> CaseVisual;
    void PrepareEffects();
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Trails;
    UPROPERTY() TArray<TObjectPtr<class UMaterialInterface>> TrailPaint;
    FPryorsLightTrail TrailState[12];
    int32 NextTrail=0;
    TSharedPtr<struct FPryorsMistPool> MistPool;
    bool UpdateBloodMist(float Dt);
    FTimerHandle VisualTimer;
};
