#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "PryorsRules.h"
#include "PryorsPatrol.h"
#include "PryorsGameMode.generated.h"

class APryorsCharacter;
class APryorsCar;

UCLASS()
class APryorsGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    void RecoverInventoryCase(APryorsCharacter* Player)
    {
        if (Holder.Get()==Player) DropCase(true);
    }
    APryorsGameMode();
    virtual void InitGameState() override;
    // Every rename (login, setname) keeps the 3 to 14 character rule of the nametags.
    virtual void ChangeName(AController* Controller,const FString& NewName,bool bNameChange) override;
    FPryorsPatrol Patrol;
    void CityAction(APryorsCharacter* Player,int32 Choice,APryorsCharacter* PatrolTarget=nullptr);
    void CompleteArrest(APryorsCharacter* Suspect,class APryorsPlayerController* Officer);
    void CityTick(float Dt);
    bool TradeAction(APryorsCharacter* Player,bool Drop,AActor* Target);
    int32 AllocateFieldItem() { return NextFieldItem++; }
    void SpawnFieldCaches();
    void NoteBayConflict(FVector From,FVector To);
    bool IsBayClear(FVector At,const APawn* Ignore) const;
    TMap<int32,double> BayQuietUntil;
    int32 NextFieldItem=1;
    void TradeStep();
    double RefillAt[2]{};
    void ResetBank();
    void ClearJob(APryorsCharacter* Player,bool bArrest=false,bool bSold=false);
    double BankTimeout=0;
    virtual FString InitNewPlayer(APlayerController* PC,const FUniqueNetIdRepl& UniqueId,const FString& Options,const FString& Portal) override;
    void LeavePlay(AController* Exiting);
    virtual void PostLogin(APlayerController* NewPlayer) override;
    void ResolveGarageVisit(class APryorsPlayerController& PC);
    virtual void RestartPlayer(AController* NewPlayer) override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void Logout(AController* Exiting) override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
    void Interact(APryorsCharacter* Player, int32 ExpectedRevision, bool bDrop,AActor* Target=nullptr);
    // Back to an entrance. A runner who is still alive keeps health, plates, knock and supplies:
    // only a death or an explicit practice restart (bNewLife) begins a new life.
    virtual void ResetRunner(APryorsCharacter* Player,bool bNewLife=false);
    virtual void Eliminate(APryorsCharacter* Victim,bool bArrest=false);
    // Lethal damage knocks every standing runner.
    virtual void Fall(APryorsCharacter* Victim);
    bool SquadInteract(APryorsCharacter* Player);
    void LeaveSquad(class APryorsPlayerState* PS);
    int32 NextSquad=1;
    // Guild squads (PryorsGuildTicket) by service id, mapped to room squad ids.
    TMap<FString,int32> GuildSquads;
    void JoinGuildSquad(class APryorsPlayerState& PS,const FString& GuildSquad,const FString& Tag,const FString& Emblem);
    void Throw(APryorsCharacter* Player,int32 ExpectedRevision);
#if !UE_BUILD_SHIPPING
    bool bBalcony=false;
    int32 Trial=0;
    int32 MetalHits=0;
    void PrepareTrial(int32 Mode);
    void StartTrial(bool Early=false);
#endif
    void AdvanceBag(float Dt);
    void Store(APryorsCar* Car);
    void ReleaseCargo(APryorsCar* Car);
    void AssignCargo(APryorsCharacter* Player);
private:
    PryorsRules::CaseState Rules;
    TWeakObjectPtr<APryorsCharacter> Holder;
    FVector CaseStart = FVector(1000,0,265);
    FVector Flight = FVector::ZeroVector;
    double FlightEnd = 0;
    int32 FlightRevision=-1;
    FVector SafeBag = FVector(1000,0,265);
    bool AssignGarageVehicle(class APryorsPlayerController& PC,int32 Variant,bool bEast,int32 Coat=0,int32 Skin=0);
    void DropCase(bool bRecover);
    void Publish();
};
