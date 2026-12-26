#include "Campaign.h"
#include "HeistMissions.h"
#include "PryorsConnection.h"
#include "PryorsPlayerState.h"
#include "PryorsText.h"
#include "Misc/FileHelper.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "Misc/CommandLine.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#else
#include <cstdio>
#endif

namespace
{
    using FCaseRecord=BayHeists::Campaign::Record;

    FString CasePath(const FString& Key)
    {
#if !UE_BUILD_SHIPPING
        FString Probe;
        if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),Probe) && !Probe.IsEmpty())
            return Probe+TEXT(".campaign-")+Key;
#endif
        return FPaths::ProjectSavedDir()/TEXT("Campaign")/(Key+TEXT(".txt"));
    }

    bool ReadCase(const FString& Path,FCaseRecord& State)
    {
        FString Line;
        if (!FPaths::FileExists(Path)) return true;
        if (!FFileHelper::LoadFileToString(Line,*Path)) return false;
        TArray<FString> Parts;
        Line.ParseIntoArray(Parts,TEXT(","),false);
        if (Parts.Num()!=5) return false;
        int* Values[]={&State.Done,&State.Route,&State.Standing[0],&State.Standing[1],&State.Standing[2]};
        for (int I=0;I<5;++I)
            if (!LexTryParseString(*Values[I],*Parts[I])) return false;
        for (int Rep:State.Standing) if (Rep< -5 || Rep>10) return false;
        return State.Route>=0 && State.Route<=2 && State.Done>=0 && State.Done<(1<<26);
    }

    bool SaveCase(const FString& Path,const FCaseRecord& State)
    {
        if (Path.IsEmpty()) return true; // Anonymous network guest, session only.
        auto& Files=IFileManager::Get();
        Files.MakeDirectory(*FPaths::GetPath(Path),true);
        const FString Line=FString::Printf(TEXT("%d,%d,%d,%d,%d"),State.Done,State.Route,
            State.Standing[0],State.Standing[1],State.Standing[2]);
        const FString Temp=Path+TEXT(".tmp");
        if (!FFileHelper::SaveStringToFile(Line,*Temp)) return false;
#if PLATFORM_WINDOWS
        return ::MoveFileExW(*Temp,*Path,MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)!=0;
#else
        return std::rename(TCHAR_TO_UTF8(*Temp),TCHAR_TO_UTF8(*Path))==0;
#endif
    }
}

void UHeistMissions::LoadCampaign()
{
    const auto* PC=Controller();
    if (!PC || !PC->HasAuthority() || !RecordPath.IsEmpty()) return;
    const auto* PS=PC->GetPlayerState<APryorsPlayerState>();
    FString Key;
    if (GetNetMode()==NM_Standalone || (GetNetMode()==NM_ListenServer && PC->IsLocalController() && PS && PS->SocialPlayerId.IsEmpty())) Key=TEXT("local");
    else if (PS && !PS->SocialPlayerId.IsEmpty())
    {
        Key=TEXT("player-");
        for (int I=0;I<PS->SocialPlayerId.Len();++I)
            Key+=FString::Printf(TEXT("%04x"),uint32(PS->SocialPlayerId[I]));
    }
    else return;
    GetWorld()->GetTimerManager().ClearTimer(IdentityTimer);
    FCaseRecord State;
    const FString Path=CasePath(Key);
    if (!ReadCase(Path,State))
    {
        UE_LOG(LogTemp,Error,TEXT("Campaign record unreadable. Preserving the original."));
        return;
    }
    RecordPath=Path;
    Completed=State.Done;
    Branch=State.Route;
    TrustScores=FIntVector(State.Standing[0],State.Standing[1],State.Standing[2]);
}

void UHeistMissions::ResolveCampaign(int32 Id,bool Success)
{
    LoadCampaign();
    FCaseRecord State{Completed,Branch,{TrustScores.X,TrustScores.Y,TrustScores.Z}};
    State.Resolve(Id,Success);
    Completed=State.Done;
    Branch=State.Route;
    TrustScores=FIntVector(State.Standing[0],State.Standing[1],State.Standing[2]);
    if (!SaveCase(RecordPath,State)) Controller()->CityNotice(TEXT("Campaign save failed"),true);
}

int32 UHeistMissions::NextPrivateMission()
{
    FCaseRecord State;
    return ReadCase(CasePath(TEXT("local")),State) && State.Has(22) && (!State.Has(23) || State.Has(25)) ? 23 : 22;
}

bool UHeistMissions::CompletePrivate(int32 Id)
{
    if (Id!=22 && Id!=23) return false;
    FCaseRecord State;
    const FString Path=CasePath(TEXT("local"));
    if (!ReadCase(Path,State)) return false;
    State.Resolve(Id,true);
    if (Id==22) State.Done|=1<<25;
    else State.Done&=~(1<<25);
    return SaveCase(Path,State);
}

int32 UHeistMissions::TradePrice(int32 Kind,int32 Normal) const
{
    return FCaseRecord{Completed,Branch,{TrustScores.X,TrustScores.Y,TrustScores.Z}}.Price(Kind,Normal);
}

FString UHeistMissions::CancelHint() const
{
    return FCaseRecord{Completed,Branch}.FastCalls() ? TEXT("Cancelling starts a 1 min wait.") : TEXT("Cancelling starts a 2 min wait.");
}

bool UHeistMissions::Journal() const
{
    return PageForProfile()==BayHeists::Missions::Pages(Profile());
}

FString UHeistMissions::JournalDetail(int32 Slot) const
{
    const FCaseRecord State{Completed,Branch};
    if (Slot==0)
    {
        switch (State.Chapter())
        {
        case 0: return TEXT("Ksum wants a ledger stolen from the hospital. Trace its first buyer in First Night as a thief.");
        case 1: return TEXT("A receipt links the dock to two patients. Run Pharmacy Run as a civilian to find their addresses.");
        case 2: return TEXT("Both addresses are on a forged police report. Complete Patrol as police to trace the leak.");
        case 3: return TEXT("Choose once. Inside Job hides the ledger for Ksum. Recovered Goods gives it to Vera. Your rival stops selling passes.");
        case 4: return Branch==1 ? TEXT("Ksum has the original. Steal the police copy in Lost Evidence.") :
            TEXT("Vera has the original. Protect the witness by completing Good Witness.");
        default: return Branch==1 ? TEXT("The file is empty. Ksum owns the docks and Vera has cut you off.") :
            TEXT("The witness testified. Vera kept the docks open. Ksum has cut you off.");
        }
    }
    if (Slot==1) return FString::Printf(TEXT("Ksum %d / Vera %d / Rui %d. At 2 trust, buy police passes, bank passes or cheaper tools respectively at the market."),TrustScores.X,TrustScores.Y,TrustScores.Z);
    if (State.Wholesale()) return TEXT("Fast calls and wholesale active. Cancel in 60 s and save an extra 5% on tools.");
    if (State.FastCalls()) return TEXT("Fast calls active. Cancel in 60 s. Finish the ledger story for 5% off tools.");
    return TEXT("Complete First Night and Pharmacy Run for a 60 s cancellation wait. Finish the ledger story for 5% off tools.");
}

// Completion is the entitlement. Resolving on read also covers a later catalogue edit.
FString UHeistMissions::CosmeticFor(int32 Id) const
{
    static const TCHAR* Keys[]={
        TEXT("FirstNight"),
        TEXT("ShoppingList"),
        TEXT("QuietHands"),
        TEXT("Patrol"),
        TEXT("AlarmResponse"),
        TEXT("PharmacyRun"),
        TEXT("SmashAndRun"),
        TEXT("NightShift"),
        TEXT("WrongPainting"),
        TEXT("SpecialDelivery"),
        TEXT("LostEvidence"),
        TEXT("InsideJob"),
        TEXT("CaptainsSafe"),
        TEXT("RecoveredGoods"),
        TEXT("Stakeout"),
        TEXT("BankParcel"),
        TEXT("ShopRestock"),
        TEXT("GoodWitness"),
        TEXT("CleanWork"),
        TEXT("SmokeAndSilence"),
        TEXT("FightInTheFog"),
        TEXT("HardcoreLedger"),
        TEXT("HardcoreShipment")
    };
    FString Value;
    if (Id<1 || Id>int32(UE_ARRAY_COUNT(Keys)) || !(Completed & (1<<Id)) ||
        !GConfig->GetString(TEXT("Pryors.QuestCosmetics"),Keys[Id-1],Value,GGameIni) ||
        !Value.StartsWith(TEXT("cosmetic.")) || Value.Len()<=9) return {};
    return Value;
}
