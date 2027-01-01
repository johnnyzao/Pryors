#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsBoutRules.h"
#include "PryorsFightDesk.h"
#include "PryorsBetTables.h"
#include "PryorsBout.generated.h"

class APryorsCharacter;
class APryorsPlayerController;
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
    // Server. Use only the planned TestZone site. Return null if its footprint is blocked.
    static APryorsBout* Place(UWorld& World,const FVector& Plot);
    // The fight this person is in, from gathering to the last bell.
    static APryorsBout* Of(const APryorsCharacter& Runner);

    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float Dt) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

    UPROPERTY() TObjectPtr<UStaticMeshComponent> Stand;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Boards[3];
    static APryorsBout* Find(const UWorld* World);
    int32 PlaceFor(const APryorsCharacter& Runner) const;
    FVector PromptPoint(int32 PlaceIndex) const;
    void Sign(APryorsPlayerController& PC);
    FPryorsBetTables Panel;
    FPryorsFightBank Bank;
    FString FighterProof[2];
    bool AtPaper(const APryorsPlayerController& PC) const;
    bool Taking() const { return bWindow && Phase==uint8(PryorsBoutRules::EPhase::Gather) && Seconds>0; }
    void RefreshOdds();
    UPROPERTY(Replicated) int32 Serial=0;
    UPROPERTY(Replicated) bool bWindow=false;
    UPROPERTY(Replicated) int64 Pool[2]={500,500};
    UPROPERTY(Replicated) FString NamesOnPaper[2];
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
    UPROPERTY() TObjectPtr<class UCapsuleComponent> Gate;
    TWeakObjectPtr<APryorsCharacter> Admitted[2];
    PryorsBoutRules::FLine Line;
    double NextDesks=0,RetryAt=0;
    TArray<TWeakObjectPtr<APryorsCharacter>> Passing;
    void ClearPassage(bool bEnding=false);
    bool GuardRing();
    void Gather(double Dt);
    PryorsBoutRules::FBout Rules;
    int32 KeptHP[2]={},KeptArmor[2]={};
    void Start();
    void Corners();
    void Finish();
    void Publish();
    void Tell(const TCHAR* First,const TCHAR* Second,const TCHAR* Others=nullptr) const;
#if !UE_BUILD_SHIPPING
    void Probe();
    void ProbeBook();
    // What the test saw: guarded and open punches and the health they took.
    int32 SeenGuarded=0,SeenSpent=0,SeenOpen=0;
    bool bSeenWrong=false;
#endif
};
