#pragma once

#include "CoreMinimal.h"
#include "Plantation/PryorsPlantationApi.h"

class AHUD;
class APawn;
class APryorsPlayerController;
class UCanvas;

// Owned by the local basement stations. The store is the sole source of inventory and progress.
struct FPryorsPlantationPanel
{
    enum class EPage : uint8 { Processing, Weapons, Upgrades, Shelf, Locker, Cargo };

    bool IsOpen() const { return bOpen; }
    void Open(APryorsPlayerController& PC,EPage Page);
    void Close(APryorsPlayerController& PC);
    void Returned(const PryorsPlantation::Report& Report);
    void Tick(APryorsPlayerController& PC,PryorsPlantation::Store& Plantation,PryorsPlantation::Wallet& Account,PryorsPlantation::Time Now,FVector StationPoint);
    void Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC,const PryorsPlantation::State& State) const;

private:
    EPage Station=EPage::Processing;
    TWeakObjectPtr<APawn> Suspended;
    bool bOpen=false,bAwaitRelease=false,bError=false;
    int32 Tab=0,Row=0,Credits=INDEX_NONE;
    uint64 OpenFrame=0;
    PryorsPlantation::Time BalanceAt=-1,HeldBag=0;
    double HoldStart=0,FeedbackUntil=0,ReturnUntil=0,ChangedAt=0;
    PryorsPlantation::Report Summary{};
    FString Feedback;
};
