#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HAL/PlatformFile.h"
#include "PryorsCasinoRules.h"
#include "PryorsFightDesk.generated.h"

class APryorsBout;
class APryorsPlayerController;

// Private replies and requests travel on a player-owned actor. Public odds live on the ring.
UCLASS()
class APryorsFightDesk : public AActor
{
    GENERATED_BODY()
public:
    APryorsFightDesk();
    static APryorsFightDesk* For(const APryorsPlayerController& PC);
    void Visit();
    UFUNCTION(Server,Reliable) void ServerVisit(FGuid Ticket);
    UFUNCTION(Server,Reliable) void ServerSign();
    UFUNCTION(Server,Reliable) void ServerOrder(int32 Serial,int32 Pick,int32 Amount);
    UFUNCTION(Client,Reliable) void ClientBalance(int32 Notes,int32 Chips,int32 Pick,int32 Stake,int32 Version,const FString& Message,bool Refused);
    static void Depart(APryorsPlayerController& PC);
    int32 Revision=0;
    FString Identity;
    int32 Account=INDEX_NONE;
    int32 OwnPick=-1,OwnStake=0,Available=0,Purse=0;
    double NextOrder=0;
};

struct FPryorsFightBank
{
    using FWallet=PryorsCasino::FFightWallet;
    struct FRow
    {
        FString Key;
        FWallet Wallet;
        TWeakObjectPtr<APryorsPlayerController> Carrier;
    };
    TArray<FRow> Rows;
    TUniquePtr<IFileHandle> Lock;
    FString Path;
    PryorsCasino::FFightBook Book;
    int32 Due=-2;
    bool Open();
    bool Commit(TArray<FRow> Next,int32 ResultId=0,int32 Staged=INDEX_NONE);
#if !UE_BUILD_SHIPPING
    bool bFailPayment=false;
#endif
    void Reply(APryorsFightDesk& Desk,const FString& Word={},bool Refused=false) const;
    void Close(APryorsBout& Ring,int32 Winner);
};
