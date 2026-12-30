#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PryorsProgress.generated.h"

class APryorsPlayerController;
class FJsonObject;
class FJsonValue;

// Online progress on our match servers, kept by the service (Services/Guilds/src/progress.js, Docs/Progress-Server.md).
// It exists only in a dedicated server started with -PryorsMatchKey=<file>. Everywhere else the vault of each
// computer goes on as before and nothing here runs.
UCLASS()
class UPryorsProgress final : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

    // Null when this match keeps nothing online: practice, the TestZone and the Alpha-Tester rooms.
    static UPryorsProgress* Of(const UWorld* World);

    // The player proved who they are. Opens the visit and hands over the profile.
    void Enter(APryorsPlayerController& Player,const FString& Id,const FString& Ticket,const FString& Challenge);
    // Adds a sale to the wallet, without the share of the wharf. Returns what the player got.
    int32 Sell(APryorsPlayerController& Player,int32 Sale);
    // The wallet changed. Everybody with changes goes in the same message.
    void Save();
    // With whatever else happens until the next tick.
    void SaveDeparture(APryorsPlayerController& Player);
    void SaveSoon() { NextSave=0; }
    void Note(APryorsPlayerController& Player,const TArray<FIntPoint>& Notes);
    void Trust(APryorsPlayerController& Player,bool bDone);
    void Leave(APryorsPlayerController& Player);

    // The police file (Docs/Wipe.md). It is an item of the backpack like any other, and the service knows who has it.
    // False when it is not there or does not fit. Number is that of the stolen file.
    bool TakeFile(APryorsPlayerController& Player,int32& Number);
    void Arrested(APryorsPlayerController& Player);
    // Leaving: one's own file goes back to the station and somebody else's leaves with the player.
    void KeepFiles(APryorsPlayerController& Player);

private:
    struct FVisit
    {
        FString Player,Id,Kit,Weapons,Cargo;
        // Other service items and cargo which did not fit stay outside the active inventory.
        TMap<int32,int32> Unpacked;
        TArray<uint8> LastStreet;
        int32 ExitSequence=0;
        int32 Seq=0;
        int32 Credits=0;        // what the service has once the queue is empty
        int64 Sold=0;
        int32 Sale=0,Net=0;     // sold since the last message, and what the player got from it
        TArray<TSharedPtr<FJsonValue>> Events;
        double SavedAt=0;
        bool bFile=false;       // complete, with something chosen to keep, and still at the station
        int32 Number=1;         // of the current file
    };
    struct FFile
    {
        FString Owner;
        int32 Item=0;
        TWeakObjectPtr<APryorsPlayerController> Holder;
        double Ground=0;        // since when nobody has it
    };
    struct FArrival { TWeakObjectPtr<APryorsPlayerController> Who; FString Id,Ticket,Challenge; };
    // Kept on disk until the service answers. The same number again changes nothing there.
    struct FMessage { FString File; TSharedPtr<FJsonObject> Body; bool bStored=false; };

    TMap<TWeakObjectPtr<APryorsPlayerController>,FVisit> Visits;
    TSet<TWeakObjectPtr<APryorsPlayerController>> Opening;
    TArray<FMessage> Queue;
    TArray<FFile> Files;
    TArray<FArrival> Arrivals;
    FString Key,Folder;
    FString Address;        // where the players reach this server. Without it the city is not announced
    int32 Order=0,CitySaid=-1;
    double NextSave=0,NextSend=0,Wait=0,NextKey=0,NextCity=0;
    bool bSending=false;
    FTSTicker::FDelegateHandle Ticker;

    bool Tick(float Delta);
    void Announce();
    void Send();
    void Open(const FArrival& Next);
    bool Inside(const FString& Id) const;
    bool Unsent(const FString& Id) const;
    bool Exists(int32 Item) const;
    void Answer(int32 Code,const TSharedPtr<FJsonObject>& Json);
    void Push(const TArray<TSharedPtr<FJsonValue>>& Players);
    bool PersistPending();
    TSharedPtr<FJsonValue> Entry(APryorsPlayerController& Player,FVisit& Visit,bool bClose);
    void Begin(APryorsPlayerController& Player,const FString& Id,const TSharedPtr<FJsonObject>& Json);
    void Reject(const FString& Id);
    void FollowFiles();
    void FileEvent(APryorsPlayerController& Player,const TCHAR* Type,const FString& Owner,bool bArrested=false);
    void ForgetFile(const FString& Owner,bool bStation);
    void Post(const FString& Path,const TSharedPtr<FJsonObject>& Body,TFunction<void(int32,const TSharedPtr<FJsonObject>&)> Done) const;
    static void Event(FVisit& Visit,const TCHAR* Type,TFunctionRef<void(FJsonObject&)> Fill);
};
