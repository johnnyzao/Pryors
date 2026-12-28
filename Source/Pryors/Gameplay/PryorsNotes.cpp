#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsOnline.h"
#include "PryorsProgress.h"
#include "Engine/World.h"

// All money is notes. Practice only: the online profile still keeps a balance.
bool APryorsPlayerController::UsesNotes() const
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || !State->bCity || (State->Block && !State->bPeaceful) || State->bAlpha) return false;
    return HasAuthority() ? !UPryorsProgress::Of(GetWorld()) : !PryorsOnline::On();
}

int32 APryorsPlayerController::Purse() const
{
    using namespace PryorsFieldGrid;
    return UsesNotes() ? Units(FieldPack,Cash)+Units(FieldPouch,Cash) : Wallet.Credits;
}

void APryorsPlayerController::SpendNotes(int32 Amount)
{
    using namespace PryorsFieldGrid;
    if (!HasAuthority() || Amount<=0) return;
    if (!UsesNotes()) { Wallet.Credits-=Amount; return; }
    const int32 Taken=TakeUnits(FieldPack,Cash,Amount);
    TakeUnits(FieldPouch,Cash,Amount-Taken);
    CleanNotes=FMath::Max(0,CleanNotes-Taken);
    Wallet.Pouch=Units(FieldPouch,Cash);
    ForceNetUpdate();
}

void APryorsPlayerController::EarnNotes(int32 Amount)
{
    if (!HasAuthority() || Amount<=0) return;
    if (UsesNotes() && GrantFieldCash(Amount)) CleanNotes+=Amount;
    else Wallet.Credits+=Amount;
}

void APryorsPlayerController::KeepPouch()
{
    using namespace PryorsFieldGrid;
    // Not between a question to the profile and its answer.
    if (!HasAuthority() || !bHasBase || !bFieldReady || bVaultRejected || VaultSale || VaultPicks || !UsesNotes()) return;
    const int32 Inside=Units(FieldPouch,Cash);
    if (Inside==Wallet.Pouch) return;
    Wallet.Pouch=Inside;
    Statement(Wallet.Encode(),-2,0);
}
