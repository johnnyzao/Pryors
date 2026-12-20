#pragma once

#include "CoreMinimal.h"
#include "Farm/PryorsFarmApi.h"

class AHUD;
class APawn;
class APryorsPlayerController;
class UCanvas;

// Owned by the local basement stations. The store is the sole source of inventory and progress.
struct FPryorsFarmPanel
{
    enum class EPage : uint8 { Processing, Weapons, Upgrades, Shelf, Locker, Cargo };

    bool IsOpen() const { return bOpen; }
    void Open(APryorsPlayerController& PC,EPage Page);
    void Close(APryorsPlayerController& PC);
    void Returned(const PryorsFarm::Report& Report);
    void Tick(APryorsPlayerController& PC,PryorsFarm::Store& Farm,PryorsFarm::Wallet& Account,PryorsFarm::Time Now);
    void Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC,const PryorsFarm::State& State) const;

private:
    EPage Station=EPage::Processing;
    TWeakObjectPtr<APawn> Suspended;
    bool bOpen=false,bAwaitRelease=false,bError=false;
    int32 Tab=0,Row=0,Credits=INDEX_NONE;
    uint64 OpenFrame=0;
    PryorsFarm::Time BalanceAt=-1,HeldBag=0;
    double HoldStart=0,FeedbackUntil=0,ReturnUntil=0,ChangedAt=0;
    PryorsFarm::Report Summary{};
    FString Feedback;
};
