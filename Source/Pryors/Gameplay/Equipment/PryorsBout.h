#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsBoutRules.h"
#include "PryorsBout.generated.h"

class APryorsCharacter;
class UStaticMeshComponent;

// A ring for fist fights. Two people with free hands who stay inside start a fight, best of three rounds.
// The look, tyres and chain, was approved on 30 December 2026. The ways in are on both sides along X.
// Only the two of them can hurt each other, only with their fists, and nobody loses health or equipment for it.
// The server owns the fight. Clients only read what the body and the screen need.
UCLASS()
class APryorsBout : public AActor
{
    GENERATED_BODY()
public:
    APryorsBout();
    // Server. A flat, empty place near a point, so the ring never lands inside a wall. Null when there is none.
    static APryorsBout* Place(UWorld& World,const FVector& Near);
    // The fight this person is in, from the count to the last bell.
    static APryorsBout* Of(const APryorsCharacter& Runner);

    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float Dt) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

    int32 Side(const APryorsCharacter& Runner) const;
    bool Fighting() const { return Phase==uint8(PryorsBoutRules::EPhase::Fight); }
    bool Tired(const APryorsCharacter& Runner) const;
    // Server. A punch leaves, and a punch arrives. Land returns the health taken.
    void Throw(const APryorsCharacter& Runner,bool bCross);
    int32 Land(APryorsCharacter& From,APryorsCharacter& To,int32 Damage);

    UPROPERTY(Replicated) TObjectPtr<APryorsCharacter> Fighters[2];
    UPROPERTY(Replicated) uint8 Phase=0;
    UPROPERTY(Replicated) uint8 Wins[2]={};
    UPROPERTY(Replicated) uint8 Air[2]={100,100};
    UPROPERTY(Replicated) uint8 Seconds=0;

private:
    // Tyres, chain and drums, then the lamps and the raked floor. Named parts, so a player can stand on a tyre over the network.
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Parts[3];
    PryorsBoutRules::FBout Rules;
    int32 KeptHP[2]={},KeptArmor[2]={};
    void Start();
    void Corners();
    void Finish();
    void Publish();
    void Tell(const TCHAR* First,const TCHAR* Second,const TCHAR* Others=nullptr) const;
#if !UE_BUILD_SHIPPING
    void Probe();
    // What the test saw: guarded and open punches and the health they took.
    int32 SeenGuarded=0,SeenSpent=0,SeenOpen=0;
    bool bSeenWrong=false;
#endif
};
