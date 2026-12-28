#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PryorsRecordRules.h"
#include "PryorsCaseWatch.generated.h"

class APryorsCar;
class APryorsCharacter;
class APryorsFieldCache;
class APryorsHouse;
class APryorsPlayerController;

// What the police learn about one player during a visit. On the owning PlayerController: the server collects the facts
// and sends the player only what they prove. The rules are Core/PryorsRecordRules.h, the file Core/PryorsRecord.h.
UCLASS()
class UPryorsCaseWatch final : public UActorComponent
{
    GENERATED_BODY()
public:
    UPryorsCaseWatch();
    virtual void BeginPlay() override;
    virtual void TickComponent(float Delta,ELevelTick Type,FActorComponentTickFunction* Tick) override;

    // Server. Null for bots, for who is not a thief and where nothing counts: the TestZone and the Alpha-Tester rooms.
    static UPryorsCaseWatch* Of(const AController* Player);
    static UPryorsCaseWatch* Of(const APryorsCharacter& Runner);
    // The police were told about this place: it goes to whoever set the alarm off. Their squad near it is chased with them.
    static void Raised(APryorsHouse& Home);

    // Facts without more to look at go straight to the rules.
    PryorsRecord::FNight Night;
    void Took(APryorsHouse& Home,APryorsFieldCache& Box,uint8 Kind);
    void Sold(int32 Credits);
    // Sends what is waiting for the next tick, before the player leaves.
    void Flush();
    void Digest();
    void Stowed(const APryorsCar& Car);

private:
    UFUNCTION(Client,Reliable) void ClientNotes(const TArray<FIntPoint>& Notes);
    APryorsPlayerController* Controller() const;
    int32 Gold() const;
    void Look(APryorsCharacter& Runner);
    void Follow(APryorsCar& Car,const APryorsCharacter& Runner);
    void Run(const APryorsCharacter& Runner);
    static bool Full(const APryorsCar& Car);

    // The item leaves its container after the note is taken, so the container is looked at on the next tick.
    struct FTaken
    {
        PryorsRecord::FTake What;
        TWeakObjectPtr<APryorsHouse> Home;
        TWeakObjectPtr<APryorsFieldCache> Box;
    };
    TArray<FTaken> Taken;
    TMap<int32,TWeakObjectPtr<APryorsHouse>> Places;     // where the loot of tonight came from
    TWeakObjectPtr<APryorsHouse> Alarm;      // last place that rang because of this player
    TWeakObjectPtr<APryorsHouse> Flight;     // robbery this player is still leaving with the police warned
    TWeakObjectPtr<APryorsCharacter> Body;
    int32 Bank=0;                               // bank of the river: 1 Porto, 2 Gaia, 0 not known
    bool bHadArmour=false;
};
