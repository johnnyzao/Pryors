#include "PryorsFightDesk.h"
#include "PryorsBout.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsAlpha.h"
#include "PryorsGameMode.h"
#include "PryorsPlayerState.h"
#include "PryorsLobbyMode.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "HAL/PlatformFileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Crc.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#else
#include <cstdio>
#endif

APryorsFightDesk::APryorsFightDesk()
{
    bReplicates=true;
    bOnlyRelevantToOwner=true;
    bNetUseOwnerRelevancy=true;
    SetNetUpdateFrequency(2);
}

APryorsFightDesk* APryorsFightDesk::For(const APryorsPlayerController& PC)
{
    for (TActorIterator<APryorsFightDesk> It(PC.GetWorld());It;++It)
        if (It->GetOwner()==&PC) return *It;
    return nullptr;
}

void APryorsFightDesk::ServerSign_Implementation()
{
    if (auto* PC=Cast<APryorsPlayerController>(GetOwner()))
        if (auto* Ring=APryorsBout::Find(GetWorld())) Ring->Sign(*PC);
}

// Zero-funded guest practice accounts use a random return ticket, never the display name.
// A signed social identity, where available, takes precedence.
void APryorsFightDesk::Visit()
{
    if (GetNetMode()==NM_Standalone) return;
    const auto& URL=GetWorld()->URL;
    const FString File=FPaths::ProjectSavedDir()/FString::Printf(TEXT("SaveGames/Stand-%08x-%d.ticket"),FCrc::StrCrc32(*URL.Host),URL.Port);
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(File),true);
    FGuid Key;
    FString Text;
    if (FFileHelper::LoadFileToString(Text,*File)) FGuid::Parse(Text,Key);
    else if (!IFileManager::Get().FileExists(*File))
    {
        Key=FGuid::NewGuid();
        if (!FFileHelper::SaveStringToFile(Key.ToString(),*File)) Key.Invalidate();
    }
    ServerVisit(Key);
}

namespace
{
    bool AccountName(const FString& Key)
    {
        if (Key.StartsWith(TEXT("S"),ESearchCase::CaseSensitive))
        {
            if (Key.Len()<2 || Key.Len()>129) return false;
            for (TCHAR C : Key) if (!(FChar::IsAlnum(C) || C=='-' || C=='_') || C>127) return false;
            return true;
        }
        FGuid Guest;
        return FGuid::ParseExact(Key,EGuidFormats::Digits,Guest) && Guest.IsValid() && Guest.ToString()==Key;
    }

    bool CurrentProof(const APryorsPlayerState& PS)
    {
        return PS.SocialPlayerId.IsEmpty() ? PS.ProofUntil==0 && PS.ExpectedPlayer.IsEmpty() :
            PS.ProofUntil>FPlatformTime::Seconds();
    }

    bool ReadBank(const FString& File,FString& Data)
    {
        FString Raw,Sum;
        return FFileHelper::LoadFileToString(Raw,*File) && Raw.Split(TEXT("|"),&Sum,&Data) &&
            Sum==LexToString(FCrc::StrCrc32(*Data));
    }

    bool ReplaceBank(const FString& Temp,const FString& Path)
    {
#if PLATFORM_WINDOWS
        return !!::MoveFileExW(*Temp,*Path,MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH);
#else
        return std::rename(TCHAR_TO_UTF8(*Temp),TCHAR_TO_UTF8(*Path))==0;
#endif
    }
}

bool FPryorsFightBank::Open()
{
    if (Lock) return true;
    if (Path.IsEmpty()) Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("SaveGames/FightBank-v1"));
    if (!IFileManager::Get().MakeDirectory(*FPaths::GetPath(Path),true)) return false;
    TUniquePtr<IFileHandle> Exclusive(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Path+TEXT(".lock")),false,false));
    if (!Exclusive) return false;
    FString Data;
    TArray<FRow> Next;
    TSet<FString> Keys;
    auto Reject=[&]()
    {
        UE_LOG(LogTemp,Error,TEXT("FIGHT_BANK invalid ledger, original preserved at %s"),*Path);
        IFileManager::Get().Copy(*(Path+TEXT(".rejected")),*Path,false);
        return false;
    };
    if (IFileManager::Get().FileExists(*Path) && !ReadBank(Path,Data)) return Reject();
    // Only a fully flushed result for this exact predecessor may supersede an unpaid snapshot.
    const FString Temp=Path+TEXT(".tmp");
    FString Decision;
    const FString Prefix=FString::Printf(TEXT("result,%u,"),FCrc::StrCrc32(*Data));
    const bool Replay=IFileManager::Get().FileExists(*Temp) && ReadBank(Temp,Decision) && Decision.StartsWith(Prefix);
    if (Replay) Data=Decision;
    TArray<FString> Lines;
    Data.ParseIntoArray(Lines,TEXT("\n"));
    for (int32 I=0;I<Lines.Num();++I)
    {
        TArray<FString> Fields;
        Lines[I].ParseIntoArray(Fields,TEXT(","),false);
        if (!I && Fields.Num()==4 && Fields[0]==TEXT("result") && Fields[1].IsNumeric() &&
            Fields[2].IsNumeric() && (Fields[3]==TEXT("0") || Fields[3]==TEXT("1") || Fields[3]==TEXT("-1"))) continue;
        if ((Fields.Num()!=4 && Fields.Num()!=6) || !AccountName(Fields[0]) || Keys.Contains(Fields[0])) return Reject();
        Keys.Add(Fields[0]);
        auto& Row=Next.AddDefaulted_GetRef();
        Row.Key=Fields[0];
        auto& W=Row.Wallet;
        auto Number=[&](int32 At,auto& Value)
        {
            return LexTryParseString(Value,*Fields[At]) && Value>=0 && LexToString(Value)==Fields[At];
        };
        if (!Number(1,W.Notes) || !Number(2,W.Chips) || !Number(3,W.Pending) ||
            (Fields.Num()==6 && (!Number(4,W.Delivered) || !Number(5,W.Revision))) ||
            W.Notes>W.Limit || W.Delivered>W.Limit-W.Notes || W.Chips>W.Limit ||
            W.Pending>2500 || W.Pending>W.Limit-W.Chips) return Reject();
        W.Recover(W.Delivered);
        if (W.Pending && !W.Pay(W.Pending)) return Reject();
    }
    if (Replay && !ReplaceBank(Temp,Path)) return false;
    if (!Commit(MoveTemp(Next))) return false;
    Lock=MoveTemp(Exclusive);
    return true;
}

bool FPryorsFightBank::Commit(TArray<FRow> Next,int32 ResultId,int32 Staged)
{
    FString Data;
    if (ResultId)
    {
        FString Prior;
        if (!ReadBank(Path,Prior)) return false;
        Data=FString::Printf(TEXT("result,%u,%d,%d\n"),FCrc::StrCrc32(*Prior),ResultId,Due);
    }
    for (int32 I=0;I<Next.Num();++I)
    {
        auto& Row=Next[I];
        auto& W=Row.Wallet;
        if (!W.Notes && !W.Chips && !W.Pending && !W.Delivered && !W.Revision) continue;
        if (I!=Staged && W.Delivered && Row.Carrier.IsValid())
            W.Delivered=FMath::Min<int64>(W.Delivered,Row.Carrier->PocketCash());
        Data+=FString::Printf(TEXT("%s,%lld,%lld,%lld,%lld,%d\n"),*Row.Key,W.Notes,W.Chips,W.Pending,W.Delivered,W.Revision);
    }
    const FString Raw=LexToString(FCrc::StrCrc32(*Data))+TEXT("|")+Data;
    const FString Temp=Path+TEXT(".tmp");
    // A replacement retry must never truncate the only flushed result.
    FString Saved;
    if (!ResultId || !IFileManager::Get().FileExists(*Temp) || !ReadBank(Temp,Saved) || Saved!=Data)
    {
        TUniquePtr<IFileHandle> File(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*Temp));
        FTCHARToUTF8 Bytes(*Raw);
        if (!File || !File->Write(reinterpret_cast<const uint8*>(Bytes.Get()),Bytes.Length()) || !File->Flush(true)) return false;
    }
#if !UE_BUILD_SHIPPING
    if (ResultId && bFailPayment) return false;
#endif
    if (!ReplaceBank(Temp,Path)) return false;
    Rows=MoveTemp(Next);
    return true;
}

void APryorsFightDesk::Depart(APryorsPlayerController& PC)
{
    auto* Ring=APryorsBout::Find(PC.GetWorld());
    if (!Ring || !Ring->Bank.Lock) return;
    if (auto* Desk=For(PC)) Desk->Account=INDEX_NONE;
    auto* Row=Ring->Bank.Rows.FindByPredicate([&](const auto& Entry){return Entry.Carrier.Get()==&PC;});
    if (!Row || !Row->Wallet.Delivered) return;
    auto& W=Row->Wallet;
    const int32 Back=int32(FMath::Min<int64>(W.Delivered,PC.PocketCash()));
    W.Recover(PryorsFieldGrid::TakeUnits(PC.FieldPack,PryorsFieldGrid::Cash,Back));
    Row->Carrier.Reset();
    if (Ring->Bank.Due==-2 && !Ring->Bank.Commit(Ring->Bank.Rows))
        UE_LOG(LogTemp,Warning,TEXT("FIGHT_BANK departure retained in memory"));
}

static bool PracticeExchange(const APryorsPlayerController& PC)
{
    return PC.GetNetMode()!=NM_Standalone && PC.GetWorld()->GetMapName().EndsWith(TEXT("TestZone")) &&
        !PC.SavedAdminSession();
}

void FPryorsFightBank::Reply(APryorsFightDesk& Desk,const FString& Word,bool Refused) const
{
    auto* PC=Cast<APryorsPlayerController>(Desk.GetOwner());
    if (!PC) return;
    const auto* PS=PC->GetPlayerState<APryorsPlayerState>();
    const bool Bound=PS && CurrentProof(*PS) && Desk.Identity==PS->SocialPlayerId && Rows.IsValidIndex(Desk.Account);
    const auto W=Bound ? Rows[Desk.Account].Wallet : FWallet{};
    const int32 Funds=Bound && PracticeExchange(*PC) && Due==-2 ?
        int32(W.Exchangeable(int64(PC->SafeCash)+(PC->FieldReady() ? PC->PocketCash() : 0))) : 0;
    Desk.ClientBalance(Funds,int32(W.Chips),W.Pick,int32(W.Pending),W.Revision,Word,Refused);
}

void APryorsFightDesk::ServerVisit_Implementation(FGuid Ticket)
{
    auto* PC=Cast<APryorsPlayerController>(GetOwner());
    auto* Ring=APryorsBout::Find(GetWorld());
    if (!PC || !Ring || !Ring->AtPaper(*PC) || GetNetMode()==NM_Standalone) return;
    auto& Bank=Ring->Bank;
    const auto* PS=PC->GetPlayerState<APryorsPlayerState>();
    if (!Ticket.IsValid() || !PS || !CurrentProof(*PS) || !Bank.Open()) { Bank.Reply(*this,TEXT("Could not read your money"),true); return; }
    if (Account!=INDEX_NONE && Identity!=PS->SocialPlayerId)
        return Bank.Reply(*this,TEXT("Account changed / Reconnect"),true);
    if (Account==INDEX_NONE)
    {
        Identity=PS->SocialPlayerId;
        const FString Key=PS->SocialPlayerId.IsEmpty() ? Ticket.ToString() : TEXT("S")+PS->SocialPlayerId;
        if (!AccountName(Key)) return Bank.Reply(*this,TEXT("Could not read your money"),true);
        Account=Bank.Rows.IndexOfByPredicate([&](const auto& Row){ return Row.Key==Key; });
        if (Account==INDEX_NONE) Account=Bank.Rows.Add(FPryorsFightBank::FRow{Key,{},{}});
        for (TActorIterator<APryorsFightDesk> It(GetWorld());It;++It)
            if (*It!=this && It->Account==Account && IsValid(It->GetOwner()))
            {
                Account=INDEX_NONE;
                return Bank.Reply(*this,TEXT("Account in use"),true);
            }
        auto& Row=Bank.Rows[Account];
        if (!Row.Carrier.IsValid() && Row.Wallet.Delivered) Row.Wallet.Recover(Row.Wallet.Delivered);
    }
    Bank.Reply(*this);
}

void APryorsFightDesk::ServerOrder_Implementation(int32 Serial,int32 Pick,int32 Amount)
{
    auto* PC=Cast<APryorsPlayerController>(GetOwner());
    auto* Ring=APryorsBout::Find(GetWorld());
    if (!PC || !Ring) return;
    auto& Bank=Ring->Bank;
    auto Reject=[&](const TCHAR* Why){ Bank.Reply(*this,Why,true); };
    auto* Runner=Cast<APryorsCharacter>(PC->GetPawn());
    const auto* PS=PC->GetPlayerState<APryorsPlayerState>();
    if (!Runner || !PS || Ring->Side(*Runner)>=0) return Reject(TEXT("Fighters cannot bet"));
    if (!Ring->AtPaper(*PC)) return Reject(TEXT("Move to the paper"));
    if (!Bank.Rows.IsValidIndex(Account) || Bank.Due!=-2) return Reject(TEXT("Could not read your money"));
    if (!CurrentProof(*PS) || Identity!=PS->SocialPlayerId) return Reject(TEXT("Account changed / Reconnect"));
    if (GetWorld()->GetTimeSeconds()<NextOrder) return Reject(TEXT("Try again"));
    NextOrder=GetWorld()->GetTimeSeconds()+.08;
    auto W=Bank.Rows[Account].Wallet;
    if (Pick==-1)
    {
        auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
        if (!Game || !PracticeExchange(*PC) || Amount< -50000 || Amount>50000 || !Amount || Serial!=W.Revision || (Amount%50 && Amount!=-W.Chips))
            return Reject(TEXT("Check your balance"));

        // Stage both sides on the game thread. No inventory mutation or notification before durable payment.
        const int32 Loose=PC->FieldReady() ? PC->PocketCash() : 0;
        if ((Amount>0 && Amount>W.Exchangeable(int64(Loose)+PC->SafeCash)) || -Amount>W.Chips)
            return Reject(TEXT("Check your balance"));
        W.Delivered=FMath::Min<int64>(W.Delivered,Loose);
        auto Pack=PC->FieldPack;
        const bool ToPack=PC->FieldReady() && Amount<0 && W.Chips>=-Amount && PryorsFieldGrid::AddUnits(
            Pack,PryorsFieldGrid::Cash,-Amount,false,[Game]{ return Game->AllocateFieldItem(); },PC->FieldPackCells());
        PryorsCasino::Money Used=0;
        if (!W.Change(Amount,int64(Loose)+PC->SafeCash,Used,ToPack,Serial)) return Reject(TEXT("Check your balance"));
        const int32 FromPack=FMath::Min(Loose,int32(Used));
        if (PryorsFieldGrid::TakeUnits(Pack,PryorsFieldGrid::Cash,FromPack)!=FromPack ||
            PryorsFieldGrid::Units(Pack,PryorsFieldGrid::Cash)!=PC->PocketCash()-FromPack-(ToPack ? Amount : 0))
            return Reject(TEXT("Check your balance"));
        W.Delivered=FMath::Max<int64>(0,W.Delivered-FromPack);
        auto Next=Bank.Rows;
        Next[Account].Wallet=W;
        Next[Account].Carrier=W.Delivered ? PC : nullptr;
        if (!Bank.Commit(MoveTemp(Next),0,Account)) return Reject(TEXT("Could not save"));
        for (const auto& Old : PC->FieldPack)
            if (Old.Kind==PryorsFieldGrid::Cash && !Pack.ContainsByPredicate([&](const auto& Item){ return Item.Id==Old.Id; }))
                for (int32& Key : PC->FieldShortcuts) if (Key==Old.Id) Key=0;
        PC->FieldPack=MoveTemp(Pack);
        PC->SafeCash-=int32(Used)-FromPack;
        PC->ForceNetUpdate();
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBookNet")))
            UE_LOG(LogTemp,Display,TEXT("BOOK_NET exchange=%d pack=%d safe=%d"),Amount,PC->PocketCash(),PC->SafeCash);
#endif
        Bank.Reply(*this,Amount<0 && !ToPack ? TEXT("Backpack full / Notes in practice account") : TEXT(""));
        return;
    }
    if (Serial!=Ring->Serial || !Ring->Taking() || !Bank.Book.bOpen) return Reject(TEXT("Bets closed"));
    for (int I=0;I<2;++I)
    {
        auto& Fighter=Ring->Fighters[I];
        const auto* Other=Fighter ? Fighter->GetPlayerState<APryorsPlayerState>() : nullptr;
        if (!Other || !CurrentProof(*Other) || Other->SocialPlayerId!=Ring->FighterProof[I] || Other==PS ||
            (PryorsAlpha::Active(GetWorld()) && PryorsAlpha::SameTeam(*Runner,*Fighter)) ||
            (PS->Squad && PS->Squad==Other->Squad) ||
            (!PS->GuildTag.IsEmpty() && PS->GuildTag==Other->GuildTag)) return Reject(TEXT("Your side is fighting"));
    }
    if (W.Pending) return Reject(TEXT("Already bet"));
    if (Amount>W.Chips) return Reject(TEXT("Not enough chips"));
    auto Trial=Bank.Book;
    if (!Trial.Place(Account,Pick,Amount,W.Chips,false) || !W.Hold(Pick,Amount)) return Reject(TEXT("Table limit"));
    auto Next=Bank.Rows;
    Next[Account].Wallet=W;
    if (!Bank.Commit(MoveTemp(Next))) return Reject(TEXT("Could not save"));
    Bank.Book=MoveTemp(Trial);
    Ring->RefreshOdds();
    Bank.Reply(*this,TEXT("Bet accepted"));
}

void FPryorsFightBank::Close(APryorsBout& Ring,int32 Winner)
{
    Book.bOpen=false;
    if (Book.Bets.empty()) return;
    const bool First=Due==-2;
    auto Next=Rows;
    for (const auto& Bet : Book.Bets)
        if (!ensure(Next[Bet.Who].Wallet.Pay(Book.Return(Bet,Winner)))) return;
    Due=Winner;
    if (!Commit(MoveTemp(Next),Ring.Serial))
    {
        if (First) for (TActorIterator<APryorsFightDesk> It(Ring.GetWorld());It;++It)
            if (Rows.IsValidIndex(It->Account) && Rows[It->Account].Wallet.Pending)
                Reply(**It,TEXT("Payment pending"),true);
        UE_LOG(LogTemp,Warning,TEXT("FIGHT_BANK settlement pending"));
        return;
    }
    Due=-2;
    for (TActorIterator<APryorsFightDesk> It(Ring.GetWorld());It;++It)
        for (const auto& Bet : Book.Bets) if (It->Account==Bet.Who)
            Reply(**It,Winner<0 ? TEXT("Stake returned") : Winner==Bet.Side ? TEXT("Bet won") : TEXT("Bet lost"));
    Book.Bets.clear();
}

void APryorsFightDesk::ClientBalance_Implementation(int32 Notes,int32 Chips,int32 Pick,int32 Stake,int32 Version,const FString& Message,bool Refused)
{
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBookNet")))
        UE_LOG(LogTemp,Display,TEXT("BOOK_REPLY %s refused=%d chips=%d stake=%d"),*Message,int32(Refused),Chips,Stake);
#endif
    Revision=Version;
    OwnPick=Pick;
    OwnStake=Stake;
    Available=Chips;
    Purse=Notes;
    auto* PC=Cast<APryorsPlayerController>(GetOwner());
    if (auto* Ring=APryorsBout::Find(GetWorld()); Ring && Ring->Panel.Seated())
        Ring->Panel.Balance(*this,Message);
    else if (auto* Lobby=GetWorld()->GetAuthGameMode<APryorsLobbyMode>(); Lobby && Lobby->Tables.AtFightPaper())
        Lobby->Tables.Balance(*this,Message);
    else if (PC && !Message.IsEmpty()) PC->CityNotice(Message,Refused);
}
