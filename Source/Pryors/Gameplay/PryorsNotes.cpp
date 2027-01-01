#include "PryorsNotes.h"
#include "PryorsVault.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsOnline.h"
#include "PryorsProgress.h"
#include "Engine/World.h"
#include "PryorsHomeMode.h"
#include "PryorsGameMode.h"
#include "Plantation/PryorsPlantationStore.h"

namespace
{
    // Test insertion on a copy. Account for partial stacks and fragmented bags.
    int32 FitsNotes(const TArray<FPryorsFieldItem>& Bag,int32 Cells,int32 Wanted)
    {
        using namespace PryorsFieldGrid;
        int32 Low=0,High=FMath::Min(Wanted,Cells*CashStack);
        while (Low<High)
        {
            auto Trial=Bag;
            int32 Id=MAX_int32;
            const int32 Count=(Low+High+1)/2;
            if (AddUnits(Trial,Cash,Count,false,[&]{return Id--;},Cells)) Low=Count;
            else High=Count-1;
        }
        return Low;
    }
}

int32 APryorsPlayerController::GiveBanknotes(int32 Amount)
{
    if (APryorsHomeMode::Raiding(GetWorld())) return -2;
    if (!HasAuthority() || SavedAdminSession() || !AdminMode() || !bFieldReady || Amount<0 ||
        (IsLocalController() && PryorsOnline::On()) || !SyncLocalNotes()) return -1;
    const int32 Added=FitsNotes(FieldPack,FieldPackCells(),Amount ? Amount : MAX_int32);
    if (!Added) return 0;
    const auto Before=FieldPack;
    if (!GrantFieldCash(Added,false)) return 0;
    if (SyncLocalNotes()) return Added;
    FieldPack=Before;
    return -1;
}

bool APryorsPlayerController::SyncLocalNotes(bool bOpening)
{
    using namespace PryorsFieldGrid;
    using PryorsCity::FBase;
    if (!HasAuthority() || !bFieldReady || GetNetMode()!=NM_Standalone || PryorsOnline::On()) return true;
    auto* Home=GetWorld()->GetAuthGameMode<APryorsHomeMode>();
    if ((!Home && !APryorsGameState::Peaceful(GetWorld())) || APryorsHomeMode::Raiding(GetWorld())) return true;
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game) return false;
    const int32 Loose=Units(FieldPack,Cash),Secured=Units(FieldPouch,Cash);
    const bool Changed=!bOpening && MirroredPack>=0 && (Loose!=MirroredPack || Secured!=MirroredPouch);
    if (!Changed && !bOpening && MirroredPack>=0 && NotesRevision==FBase::NotesRevision) return true;
    FBase Saved;
    if (!Saved.Load()) return false;
    // The vault owns the stacks. Only inventory changes since the last snapshot
    // are written back. An intervening purchase must never be undone by a tick.
    if (Changed && NotesRevision==FBase::NotesRevision)
    {
        Saved.PackNotes+=Loose-MirroredPack;
        Saved.Pouch+=Secured-MirroredPouch;
        if (Saved.PackNotes<0 || Saved.Pouch<0 || Saved.Pouch>FBase::PouchMost ||
            !PryorsPlantation::WithVaultWrite([&]{return Saved.Save();})) return false;
    }
    else
    {
        if (!FieldPouchSpaces())
        {
            FieldEquipment.Add({Game->AllocateFieldItem(),PouchBase,PouchMount,false});
        }
        if (Loose>Saved.PackNotes) TakeUnits(FieldPack,Cash,Loose-Saved.PackNotes);
        if (Loose<Saved.PackNotes)
        {
            const int32 Count=FitsNotes(FieldPack,FieldPackCells(),Saved.PackNotes-Loose);
            if (Count) GrantFieldCash(Count,false);
        }
        if (Secured>Saved.Pouch) TakeUnits(FieldPouch,Cash,Secured-Saved.Pouch);
        for (int32 Left=Saved.Pouch-Secured;Left>0;)
        {
            FPryorsFieldItem Stack{Game->AllocateFieldItem(),Cash,0,false};
            Stack.Count=FMath::Min(Left,CashStack);
            if (!PlaceInPouch(FieldPouch,FieldPouchSpaces(),Stack,INDEX_NONE)) break;
            Left-=Stack.Count;
        }
        ForceNetUpdate();
    }
    MirroredPack=Units(FieldPack,Cash);
    MirroredPouch=Units(FieldPouch,Cash);
    NotesRevision=FBase::NotesRevision;
    if (Home) Home->HomeAccount=Saved;
    return true;
}

void APryorsPlayerController::TakeCityNotes()
{
    if (!UsesNotes() || !bHasBase || !Wallet.PackNotes || bVaultRejected ||
        APryorsGameState::Peaceful(GetWorld()) || UPryorsProgress::Of(GetWorld())) return;
    const int32 Count=FitsNotes(FieldPack,FieldPackCells(),Wallet.PackNotes);
    if (!Count) return;
    const auto Before=FieldPack;
    if (!GrantFieldCash(Count,false)) return;
    Wallet.PackNotes-=Count;
    Statement(Wallet.Encode(),PryorsVault::Withdraw,0);
    if (bVaultRejected) { FieldPack=Before; Wallet.PackNotes+=Count; }
    else CleanNotes+=Count;
}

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
    return UsesNotes() ? PryorsNotes::Total(FieldPack,FieldPouch,0) : Wallet.Credits;
}

void APryorsPlayerController::SpendNotes(int32 Amount)
{
    using namespace PryorsFieldGrid;
    if (!HasAuthority() || Amount<=0) return;
    if (!UsesNotes()) { Wallet.Credits-=Amount; return; }
    int32 Home=0;
    const int32 Before=Units(FieldPack,Cash);
    if (!PryorsNotes::Pay(Amount,FieldPack,FieldPouch,Home)) return;
    CleanNotes=FMath::Max(0,CleanNotes-(Before-Units(FieldPack,Cash)));
    Wallet.Pouch=Units(FieldPouch,Cash);
    ForceNetUpdate();
}

void APryorsPlayerController::EarnNotes(int32 Amount)
{
    if (!HasAuthority() || Amount<=0) return;
    if (UsesNotes() && GrantFieldCash(Amount,false)) CleanNotes+=Amount;
    else Wallet.Credits+=Amount;
    ClientPickup(PryorsFieldGrid::Cash,Amount);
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
