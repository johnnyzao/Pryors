#include "PryorsProgress.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsGuild.h"
#include "PryorsHeatRules.h"
#include "PryorsOnline.h"
#include "PryorsRecordRules.h"
#include "PryorsAlpha.h"
#include "PryorsCharacter.h"
#include "PryorsCar.h"
#include "PryorsMaps.h"
#include "PryorsFieldCache.h"
#include "PryorsHomeStore.h"
#include "Heists/TierTwo.h"
#include "PryorsPlayerState.h"
#include "PryorsPort.h"
#include "PryorsRoles.h"
#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameSession.h"
#include "HAL/FileManager.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/NetworkVersion.h"
#include "Misc/Parse.h"
#include "Misc/SecureHash.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#if WITH_EDITOR
#include "../Tests/ProgressTransfer.inl"
#endif

namespace
{
    // Money goes at once. The rest waits a little, and a quiet player is saved often enough to keep the visit open.
    constexpr double SaveEvery=5,KeepAlive=60,CityEvery=15;
    constexpr int32 MostEvents=190;
    // A little less than GROUND_SECONDS of the service, so nobody picks up a file that is already back.
    constexpr double GroundSeconds=1700;

    FString Text(const TSharedRef<FJsonObject>& Json)
    {
        FString Out;
        FJsonSerializer::Serialize(Json,TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out));
        return Out;
    }
    TSharedPtr<FJsonObject> Parse(const FString& Data)
    {
        TSharedPtr<FJsonObject> Json;
        FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Data),Json);
        return Json;
    }
    // Everything of the wallet except the credits, which the service counts by itself.
    FString KitOf(const PryorsCity::FBase& Wallet)
    {
        auto Kit=Wallet;
        Kit.Credits=0;
        // The numeric kit ends at mission picks. Weapons have their own validated records.
        TArray<FString> Fields;
        Kit.Encode().ParseIntoArray(Fields,TEXT(","),false);
        if (Fields.Num()>11) Fields.SetNum(11);
        return FString::Join(Fields,TEXT(","));
    }

    // Only the backpack set aside at home survives a bridge crossing. Ordinary field loot is still at risk.
    bool ReadCargo(const FJsonObject& Profile,PryorsCity::FBase& Wallet,TMap<int32,int32>& Unpacked)
    {
        using namespace PryorsFieldGrid;
        if (!Profile.HasField(TEXT("carried"))) return true;
        const TArray<TSharedPtr<FJsonValue>>* CargoRows=nullptr;
        if (!Profile.TryGetArrayField(TEXT("carried"),CargoRows) || CargoRows->Num()>200) return false;
        TSet<int32> Seen;
        for (const auto& Value:*CargoRows)
        {
            const TSharedPtr<FJsonObject>* Row=nullptr;
            int32 Kind,Left;
            if (!Value || !Value->TryGetObject(Row) || !Row || !(*Row)->TryGetNumberField(TEXT("k"),Kind) ||
                Kind<0 || Kind>65535 || Seen.Contains(Kind) || !(*Row)->TryGetNumberField(TEXT("n"),Left) ||
                Left<=0 || Left>200000000) return false;
            Seen.Add(Kind);
            if (Kind<=255 && PryorsHomeStore::IsCargo(uint8(Kind)))
            {
                FPryorsFieldItem Item;
                Item.Kind=uint8(Kind);
                while (Left>0)
                {
                    Item.Count=FMath::Min(Left,StackLimit(Item.Kind));
                    if (!PryorsHomeStore::StoreCargo(Wallet,Item)) break;
                    Left-=Item.Count;
                }
            }
            if (Left) Unpacked.Add(Kind,Left);
        }
        return true;
    }

    FString CargoSnapshot(const PryorsCity::FBase& Wallet,const TMap<int32,int32>& Unpacked,FJsonObject* Message=nullptr)
    {
        TMap<int32,int32> Counts=Unpacked;
        for (const auto& Item:Wallet.Rooms[PryorsCity::FBase::Backpack])
            if (!Item.bPersonal && PryorsHomeStore::IsCargo(Item.Kind)) Counts.FindOrAdd(Item.Kind)+=Item.Count;
        Counts.KeySort([](int32 A,int32 B){return A<B;});
        FString Key;
        TArray<TSharedPtr<FJsonValue>> Rows;
        for (const auto& Pair:Counts)
        {
            Key+=FString::Printf(TEXT("%d/%d,"),Pair.Key,Pair.Value);
            if (!Message) continue;
            for (int32 Left=Pair.Value;Left>0;Left-=1000000)
            {
                auto Row=MakeShared<FJsonObject>();
                Row->SetNumberField(TEXT("k"),Pair.Key);
                Row->SetNumberField(TEXT("n"),FMath::Min(Left,1000000));
                Rows.Add(MakeShared<FJsonValueObject>(Row));
            }
        }
        if (Message) Message->SetArrayField(TEXT("carried"),Rows);
        return Key;
    }

    FString WeaponSnapshot(APryorsPlayerController& Player,FJsonObject* Message=nullptr)
    {
        FString Key;
        TArray<TSharedPtr<FJsonValue>> Rows;
        for (const auto& Item : Player.OnlineWeapons())
        {
            const int32 Design=Item.Kind-PryorsFieldGrid::WeaponBase;
            Key+=FString::Printf(TEXT("%d/%d/%d,"),Design,Item.Level,Item.Loaded);
            if (!Message) continue;
            auto Row=MakeShared<FJsonObject>();
            Row->SetNumberField(TEXT("design"),Design);
            Row->SetNumberField(TEXT("level"),Item.Level);
            Row->SetNumberField(TEXT("loaded"),Item.Loaded);
            Rows.Add(MakeShared<FJsonValueObject>(Row));
        }
        if (Message) Message->SetArrayField(TEXT("weapons"),Rows);
        return Key;
    }
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsCredentialCargoTest,"Pryors.City.CredentialCargo",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter)

bool FPryorsCredentialCargoTest::RunTest(const FString&)
{
    using namespace PryorsFieldGrid;
    PryorsCity::FBase Departing,Returning;
    constexpr uint8 Credentials[]={102,103,104,105,181,182,183,184,185,186};
    for (const uint8 Kind:Credentials)
    {
        FPryorsFieldItem Item;
        Item.Kind=Kind;
        TestTrue(TEXT("Both copies extracted"),PryorsHomeStore::StoreCargo(Departing,Item) &&
            PryorsHomeStore::StoreCargo(Departing,Item));
    }
    FJsonObject Snapshot;
    TMap<int32,int32> Overflow;
    const FString Original=CargoSnapshot(Departing,Overflow,&Snapshot);
    TestTrue(TEXT("Restore carried copies"),ReadCargo(Snapshot,Returning,Overflow) && Overflow.IsEmpty());
    TestEqual(TEXT("No new units"),CargoSnapshot(Returning,Overflow),Original);
    auto& Items=Returning.Rooms[PryorsCity::FBase::Backpack];
    for (const uint8 Kind:Credentials)
        TestTrue(TEXT("Spend only one copy"),Units(Items,Kind)==2 && TakeUnits(Items,Kind,1)==1 && Units(Items,Kind)==1);
    FJsonObject AfterUse;
    CargoSnapshot(Returning,Overflow,&AfterUse);
    PryorsCity::FBase NextVisit;
    TestTrue(TEXT("Restore after use"),ReadCargo(AfterUse,NextVisit,Overflow) && Overflow.IsEmpty());
    for (const uint8 Kind:Credentials)
        TestEqual(TEXT("A spent key stays spent"),Units(NextVisit.Rooms[PryorsCity::FBase::Backpack],Kind),1);
    return true;
}
#endif

bool UPryorsProgress::ShouldCreateSubsystem(UObject* Outer) const
{
    FString File;
    return Super::ShouldCreateSubsystem(Outer) && IsRunningDedicatedServer() && FParse::Value(FCommandLine::Get(),TEXT("PryorsMatchKey="),File);
}

void UPryorsProgress::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    Collection.InitializeDependency<UPryorsGuild>();
    FString File;
    FParse::Value(FCommandLine::Get(),TEXT("PryorsMatchKey="),File);
    FFileHelper::LoadFileToString(Key,*File);
    Key.TrimStartAndEndInline();
    if (Key.Len()!=43)
    {
        // Without a key nobody gets a wallet: better than a match that looks online and saves nothing.
        UE_LOG(LogTemp,Error,TEXT("PRYORS_PROGRESS key unreadable"));
        Key.Reset();
    }
    FParse::Value(FCommandLine::Get(),TEXT("PryorsAddress="),Address);
    // What an earlier run could not deliver goes first, in the same order.
    // Each server has its own folder: with another key these messages would be refused.
    if (Key.IsEmpty()) return;
    Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("MatchQueue")/FMD5::HashAnsiString(*Key).Left(16));
    IFileManager::Get().MakeDirectory(*Folder,true);
    TArray<FString> Unsent;
    IFileManager::Get().FindFiles(Unsent,*(Folder/TEXT("*.json")),true,false);
    Unsent.Sort();
    for (const FString& Name : Unsent)
    {
        FString Data;
        const FString Path=Folder/Name;
        const auto Body=FFileHelper::LoadFileToString(Data,*Path) ? Parse(Data) : nullptr;
        const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
        FString SaveId;
        if (!Body || !Body->TryGetStringField(TEXT("id"),SaveId) || SaveId.IsEmpty() ||
            !Body->TryGetArrayField(TEXT("players"),Rows) || Rows->IsEmpty() ||
            Rows->ContainsByPredicate([](const auto& Row)
            {
                FString Id;
                return !Row || Row->Type!=EJson::Object || !Row->AsObject() ||
                    !Row->AsObject()->TryGetStringField(TEXT("player"),Id) || Id.IsEmpty();
            }))
        {
            UE_LOG(LogTemp,Error,TEXT("PRYORS_PROGRESS journal unreadable, admission paused"));
            Key.Reset();
            return;
        }
        Queue.Add({Path,Body,true});
        Order=FMath::Max(Order,FCString::Atoi(*Name.Left(8)));
    }
    Ticker=FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this,&UPryorsProgress::Tick),.25f);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_PROGRESS on=%d waiting=%d"),int32(!Key.IsEmpty()),Queue.Num());
}

void UPryorsProgress::Deinitialize()
{
    // Unsent messages stay on disk for the next run. The visits end by themselves.
    FTSTicker::RemoveTicker(Ticker);
    Super::Deinitialize();
}

UPryorsProgress* UPryorsProgress::Of(const UWorld* World)
{
    if (!World || World->GetNetMode()!=NM_DedicatedServer || !World->GetGameInstance()) return nullptr;
    const auto* GS=World->GetGameState<APryorsGameState>();
    if (!GS || !GS->bCity || GS->Block || !PryorsMaps::IsCity(World) || PryorsAlpha::Equips(World)) return nullptr;
    return World->GetGameInstance()->GetSubsystem<UPryorsProgress>();
}

void UPryorsProgress::Post(const FString& Path,const TSharedPtr<FJsonObject>& Body,TFunction<void(int32,const TSharedPtr<FJsonObject>&)> Done) const
{
    const auto Request=FHttpModule::Get().CreateRequest();
    Request->SetURL(GetGameInstance()->GetSubsystem<UPryorsGuild>()->Url+Path);
    Request->SetVerb(Body ? TEXT("POST") : TEXT("GET"));
    Request->SetTimeout(10.f);
    if (Body)
    {
        Request->SetHeader(TEXT("Authorization"),TEXT("Match ")+Key);
        Request->SetHeader(TEXT("Content-Type"),TEXT("application/json"));
        Request->SetContentAsString(Text(Body.ToSharedRef()));
    }
    Request->OnProcessRequestComplete().BindLambda([Self=TWeakObjectPtr<const UPryorsProgress>(this),Done](FHttpRequestPtr,FHttpResponsePtr Response,bool bOk)
    {
        if (!Self.IsValid()) return;
        const int32 Code=bOk && Response ? Response->GetResponseCode() : 0;
        Done(Code,Code ? Parse(Response->GetContentAsString()) : nullptr);
    });
    Request->ProcessRequest();
}

bool UPryorsProgress::Inside(const FString& Id) const
{
    for (const auto& [Who,Visit] : Visits) if (Visit.Player==Id && Who.IsValid()) return true;
    return false;
}

bool UPryorsProgress::Unsent(const FString& Id) const
{
    for (const FMessage& Message : Queue)
        for (const auto& Value : Message.Body->GetArrayField(TEXT("players")))
            if (Value->AsObject()->GetStringField(TEXT("player"))==Id) return true;
    return false;
}

void UPryorsProgress::Enter(APryorsPlayerController& Player,const FString& Id,const FString& Ticket,const FString& Challenge)
{
    if (Key.IsEmpty() || Player.bHasBase || Player.bVaultRejected || Visits.Contains(&Player) || Opening.Contains(&Player)) return;
    // The newest proof counts. An older one may have ended.
    Arrivals.RemoveAll([&Player](const FArrival& Entry) { return !Entry.Who.IsValid() || Entry.Who==&Player; });
    Arrivals.Add({&Player,Id,Ticket,Challenge});
}

void UPryorsProgress::Open(const FArrival& Next)
{
    const auto Who=Next.Who;
    const FString Id=Next.Id;
    const auto Body=MakeShared<FJsonObject>();
    Body->SetStringField(TEXT("ticket"),Next.Ticket);
    Body->SetStringField(TEXT("challenge"),Next.Challenge);
    Opening.Add(Who);
    Post(TEXT("/v1/match/visits"),Body,[this,Who,Id](int32 Code,const TSharedPtr<FJsonObject>& Json)
    {
        Opening.Remove(Who);
        if (!Who.IsValid()) return;     // the visit that was opened ends by itself
        FString Reason;
        if (Json) Json->TryGetStringField(TEXT("code"),Reason);
        if (Code==200 && Json) { Begin(*Who,Id,Json); return; }
        UE_LOG(LogTemp,Warning,TEXT("PRYORS_PROGRESS enter http=%d"),Code);
        Who->CityNotice(Reason==TEXT("in_match") ? TEXT("Still in another match / Trying again") :
            TEXT("Online progress not answering / Trying again"),false,true);
    });
}

void UPryorsProgress::Begin(APryorsPlayerController& Player,const FString& Id,const TSharedPtr<FJsonObject>& Json)
{
    const TSharedPtr<FJsonObject>* Profile=nullptr;
    FString Who,Kit;
    FVisit Visit;
    PryorsCity::FBase Wallet;
    // One identity, one wallet: two copies of it would both spend the same money.
    if (Inside(Id)) return;
    if (!Json->TryGetStringField(TEXT("player"),Who) || Who!=Id || !Json->TryGetStringField(TEXT("visit"),Visit.Id) ||
        !Json->TryGetNumberField(TEXT("seq"),Visit.Seq) || !Json->TryGetObjectField(TEXT("profile"),Profile) ||
        !(*Profile)->TryGetNumberField(TEXT("credits"),Visit.Credits) || !(*Profile)->TryGetNumberField(TEXT("sold"),Visit.Sold) ||
        !(*Profile)->TryGetStringField(TEXT("kit"),Kit) || (!Kit.IsEmpty() && !Wallet.Decode(Kit)) ||
        !PryorsOnline::ReadWeapons(**Profile,Wallet,true) || !ReadCargo(**Profile,Wallet,Visit.Unpacked))
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_PROGRESS profile unreadable"));
        Player.CityNotice(TEXT("Online progress not answering / Trying again"),false,true);
        return;
    }
    const TSharedPtr<FJsonObject> *File=nullptr,*Charges=nullptr,*Plan=nullptr;
    FString State;
    Visit.bFile=(*Profile)->TryGetObjectField(TEXT("file"),File) && (*File)->TryGetStringField(TEXT("state"),State) && State==TEXT("station") &&
        (*Profile)->TryGetObjectField(TEXT("charges"),Charges) && (*Charges)->Values.Num()==PryorsRecord::ChargeCount &&
        (*Profile)->TryGetObjectField(TEXT("plan"),Plan);
    (*Profile)->TryGetNumberField(TEXT("number"),Visit.Number);
    if (auto* PS=Player.GetPlayerState<APryorsPlayerState>())
    {
        PS->Burned=uint8(PryorsOnline::Burned(**Profile));
        PS->ForceNetUpdate();
    }
    const bool bFile=Visit.bFile;
    Player.bFileWaiting=bFile;
    Visit.Player=Id;
    Visit.Kit=KitOf(Wallet);
    Visit.Cargo=CargoSnapshot(Wallet,Visit.Unpacked);
    Visit.SavedAt=FPlatformTime::Seconds();
    Wallet.Credits=Visit.Credits;
    Visits.Add(&Player,MoveTemp(Visit));
    Player.EnterOnline(Wallet);
    if (bFile) Player.CityNotice(TEXT("Your file is waiting at the Police Station"));
    UE_LOG(LogTemp,Display,TEXT("PRYORS_PROGRESS visit open players=%d"),Visits.Num());
}

void UPryorsProgress::Event(FVisit& Visit,const TCHAR* Type,TFunctionRef<void(FJsonObject&)> Fill)
{
    const auto Json=MakeShared<FJsonObject>();
    Json->SetStringField(TEXT("t"),Type);
    Fill(*Json);
    Visit.Events.Add(MakeShared<FJsonValueObject>(Json));
}

int32 UPryorsProgress::Sell(APryorsPlayerController& Player,int32 Sale)
{
    FVisit* Visit=Visits.Find(&Player);
    if (!Visit || Sale<=0) return 0;
    const int32 Kept=int32(PryorsHeat::Kept(Visit->Sold,Sale));
    const int32 Paid=FMath::Min(Sale-Kept,PryorsTrade::Limit-Player.Wallet.Credits);
    Visit->Sold+=Sale;
    Visit->Sale+=Sale;
    Visit->Net+=Paid;
    Player.Wallet.Credits+=Paid;
    if (Kept) Player.CityNotice(FString::Printf(TEXT("Dock share   -%d"),Kept));
    return Paid;
}

void UPryorsProgress::Note(APryorsPlayerController& Player,const TArray<FIntPoint>& Notes)
{
    using namespace PryorsRecord;
    FVisit* Visit=Visits.Find(&Player);
    if (!Visit) return;
    for (const FIntPoint& Note : Notes)
    {
        const auto Count=[Visit](const TCHAR* What,int32 Times)
        {
            Event(*Visit,TEXT("count"),[What,Times](FJsonObject& E) { E.SetStringField(TEXT("what"),What); E.SetNumberField(TEXT("n"),Times); });
        };
        switch (Note.X)
        {
        case Proven: Event(*Visit,TEXT("charge"),[&Note](FJsonObject& E) { E.SetNumberField(TEXT("charge"),Note.Y); }); break;
        case Rare: Event(*Visit,TEXT("trophy"),[&Note](FJsonObject& E) { E.SetNumberField(TEXT("trophy"),Note.Y); }); break;
        case Getaway: Event(*Visit,TEXT("getaway"),[&Note](FJsonObject& E) { E.SetNumberField(TEXT("car"),Note.Y); }); break;
        case Seen: Event(*Visit,TEXT("seen"),[&Note](FJsonObject& E) { E.SetNumberField(TEXT("car"),Note.Y); }); break;
        case House: Count(TEXT("houses"),1); break;
        case Alarms: Count(TEXT("alarms"),Note.Y); break;
        case Job: Count(TEXT("jobs"),1); break;
        case Heist: Count(TEXT("heists"),1); break;
        case Caught: Count(TEXT("caught"),1); break;
        default: break;     // sales are counted by the service
        }
    }
}

void UPryorsProgress::Trust(APryorsPlayerController& Player,bool bDone)
{
    if (FVisit* Visit=Visits.Find(&Player))
        Event(*Visit,TEXT("trust"),[bDone](FJsonObject& E) { E.SetStringField(TEXT("who"),TEXT("ksum")); E.SetBoolField(TEXT("done"),bDone); });
}

TSharedPtr<FJsonValue> UPryorsProgress::Entry(APryorsPlayerController& Player,FVisit& Visit,bool bClose)
{
    TArray<TSharedPtr<FJsonValue>> Events;
    const auto Money=[&Events](const TCHAR* Type,int32 Amount,const TCHAR* Reason)
    {
        const auto Json=MakeShared<FJsonObject>();
        Json->SetStringField(TEXT("t"),Type);
        Json->SetNumberField(TEXT("amount"),Amount);
        if (Reason) Json->SetStringField(TEXT("reason"),Reason);
        Events.Add(MakeShared<FJsonValueObject>(Json));
    };
    const int32 Other=Player.Wallet.Credits-Visit.Credits-Visit.Net;
    if (Visit.Sale) Money(TEXT("sale"),Visit.Sale,nullptr);
    if (Other>0) Money(TEXT("reward"),Other,TEXT("city"));
    else if (Other<0) Money(TEXT("spend"),-Other,TEXT("city"));
    const int32 Sent=FMath::Min(MostEvents,Visit.Events.Num());
    for (int32 I=0;I<Sent;++I) Events.Add(Visit.Events[I]);
    Visit.Events.RemoveAt(0,Sent);

    Visit.Credits=Player.Wallet.Credits;
    Visit.Sale=Visit.Net=0;
    Visit.Kit=KitOf(Player.Wallet);
    Visit.SavedAt=FPlatformTime::Seconds();
    const auto Json=MakeShared<FJsonObject>();
    Json->SetStringField(TEXT("player"),Visit.Player);
    Json->SetStringField(TEXT("visit"),Visit.Id);
    Json->SetNumberField(TEXT("seq"),++Visit.Seq);
    Json->SetStringField(TEXT("kit"),Visit.Kit);
    Visit.Weapons=WeaponSnapshot(Player,&Json.Get());
    if (CargoSnapshot(Player.Wallet,Visit.Unpacked)!=Visit.Cargo)
        Visit.Cargo=CargoSnapshot(Player.Wallet,Visit.Unpacked,&Json.Get());
    if (const auto* PS=Player.GetPlayerState<APryorsPlayerState>(); PS && !PS->Street.IsEmpty() && PS->Street!=Visit.LastStreet)
    {
        TArray<TSharedPtr<FJsonValue>> Street;
        for (uint8 Field : PS->Street) Street.Add(MakeShared<FJsonValueNumber>(Field));
        Json->SetArrayField(TEXT("street"),Street);
        Visit.LastStreet=PS->Street;
    }
    Json->SetArrayField(TEXT("events"),Events);
    if (bClose) Json->SetBoolField(TEXT("close"),true);
    return MakeShared<FJsonValueObject>(Json);
}

void UPryorsProgress::Save()
{
    const double Now=FPlatformTime::Seconds();
    TArray<TSharedPtr<FJsonValue>> Players;
    for (auto& [Who,Visit] : Visits)
    {
        auto* Player=Who.Get();
        if (!Player || Player->bVaultRejected) continue;
        const auto* PS=Player->GetPlayerState<APryorsPlayerState>();
        const bool bNewLook=PS && !PS->Street.IsEmpty() && PS->Street!=Visit.LastStreet;
        if (!bNewLook && !Visit.Sale && Player->Wallet.Credits==Visit.Credits && Visit.Events.IsEmpty() && Now-Visit.SavedAt<KeepAlive &&
            KitOf(Player->Wallet)==Visit.Kit && WeaponSnapshot(*Player)==Visit.Weapons &&
            CargoSnapshot(Player->Wallet,Visit.Unpacked)==Visit.Cargo) continue;
        Players.Add(Entry(*Player,Visit,false));
    }
    NextSave=Now+SaveEvery;
    if (!Players.IsEmpty()) Push(Players);
}

void UPryorsProgress::SaveDeparture(APryorsPlayerController& Player)
{
    if (auto* Visit=Visits.Find(&Player))
    {
        if (Visit->ExitSequence) return;
        // Flush any linked transfers before the individual exit checkpoint.
        Save();
        Visit->ExitSequence=Visit->Seq+1;
        Push({Entry(Player,*Visit,false)});
    }
}

void UPryorsProgress::Leave(APryorsPlayerController& Player)
{
    FVisit* Visit=Visits.Find(&Player);
    if (!Visit) return;
    if (!Player.bVaultRejected)
    {
        // Whoever exchanged something with this player goes in the message before this one.
        Save();
        while (Visit->Events.Num()>MostEvents) Push({Entry(Player,*Visit,false)});
        Push({Entry(Player,*Visit,true)});
    }
    Player.bFileWaiting=false;
    Visits.Remove(&Player);
}

void UPryorsProgress::Push(const TArray<TSharedPtr<FJsonValue>>& Players)
{
    const auto Body=MakeShared<FJsonObject>();
    const FString Id=FGuid::NewGuid().ToString(EGuidFormats::Digits);
    Body->SetStringField(TEXT("id"),Id);
    Body->SetArrayField(TEXT("players"),Players);
    const FString File=Folder/FString::Printf(TEXT("%08d-%s.json"),++Order,*Id);
    Queue.Add({File,Body});
    PersistPending();
}

bool UPryorsProgress::PersistPending()
{
    // Do not write a later snapshot past a gap in the journal.
    for (FMessage& Message : Queue)
    {
        if (Message.bStored) continue;
        const FString Temp=Message.File+TEXT(".tmp");
        if (!FFileHelper::SaveStringToFile(Text(Message.Body.ToSharedRef()),*Temp) ||
            !IFileManager::Get().Move(*Message.File,*Temp))
        {
            UE_LOG(LogTemp,Error,TEXT("PRYORS_PROGRESS journal pending"));
            NextSend=FPlatformTime::Seconds()+5;
            return false;
        }
        Message.bStored=true;
    }
    return true;
}

bool UPryorsProgress::Tick(float)
{
    const double Now=FPlatformTime::Seconds();
    auto* Service=GetGameInstance()->GetSubsystem<UPryorsGuild>();
    if (Service && Service->PublicKey.IsEmpty() && Now>=NextKey)
    {
        // The proofs of the players are checked here too, before asking the service.
        NextKey=Now+5;
        Post(TEXT("/v1/key"),nullptr,[this](int32 Code,const TSharedPtr<FJsonObject>& Json)
        {
            if (Code==200 && Json) Json->TryGetStringField(TEXT("ed25519"),GetGameInstance()->GetSubsystem<UPryorsGuild>()->PublicKey);
        });
    }
    for (auto It=Visits.CreateIterator();It;++It) if (!It.Key().IsValid()) It.RemoveCurrent();
    // Older messages of the same player go first, and the profile needs a body to dress.
    const TArray<FArrival> Ready=Arrivals.FilterByPredicate([this](const FArrival& Entry)
        { return Entry.Who.IsValid() && Entry.Who->GetPawn() && !Inside(Entry.Id) && !Unsent(Entry.Id); });
    Arrivals.RemoveAll([&Ready](const FArrival& Entry)
        { return !Entry.Who.IsValid() || Ready.ContainsByPredicate([&Entry](const FArrival& Each) { return Each.Who==Entry.Who; }); });
    for (const FArrival& Entry : Ready) Open(Entry);
#if !UE_BUILD_SHIPPING
    // Tests of the theft (Docs/Progress-Server.md): whoever has a file waiting always has a pass for the station.
    static const bool bTestPass=FParse::Param(FCommandLine::Get(),TEXT("TestStationPass"));
    if (bTestPass) for (auto& [Who,Visit] : Visits)
        if (Visit.bFile && Who.IsValid() && !Who->FieldCarries(BayHeists::PolicePass)) Who->GrantHeistItem(BayHeists::PolicePass);
#endif
    FollowFiles();
#if WITH_EDITOR
    static const bool bTransferTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsTransferTest")) &&
        FParse::Param(FCommandLine::Get(),TEXT("NullRHI")) && FParse::Param(FCommandLine::Get(),TEXT("unattended"));
    if (bTransferTest && Address.StartsWith(TEXT("127.0.0.1:")) && Service &&
        Service->Url.StartsWith(TEXT("http://127.0.0.1:")) && Of(GetWorld())==this && PryorsMaps::IsTwin(GetWorld()) &&
        Queue.IsEmpty() && !bSending)
    {
        static FProgressTransferTest Test;
        const int32 Before=Test.Phase;
        Test.Step(*this,Visits);
        if (Before==2 && Test.Phase==3 &&
            (Queue.Num()!=1 || Queue[0].Body->GetArrayField(TEXT("players")).Num()!=2))
            Test.Fail(TEXT("linked-save"));
    }
#endif
    if (Now>=NextCity) { NextCity=Now+CityEvery; Announce(); }
    if (Now>=NextSave) Save();
    Send();
    return true;
}

void UPryorsProgress::Announce()
{
    auto* World=GetWorld();
    if (Address.IsEmpty() || Key.IsEmpty() || Of(World)!=this || !PryorsMaps::IsCity(World)) return;
    auto* Mode=World->GetAuthGameMode();
    if (!Mode || !Mode->GameSession) return;
    const auto Body=MakeShared<FJsonObject>();
    Body->SetStringField(TEXT("city"),PryorsMaps::IsMarina(World) ? TEXT("marina") : TEXT("portogaia"));
    Body->SetStringField(TEXT("address"),Address);
    Body->SetNumberField(TEXT("players"),Mode->GetNumPlayers());
    Body->SetNumberField(TEXT("room"),Mode->GameSession->MaxPlayers);
    Body->SetStringField(TEXT("version"),FNetworkVersion::GetProjectVersion());
    Post(TEXT("/v1/match/city"),Body,[this](int32 Code,const TSharedPtr<FJsonObject>&)
    {
        if (Code!=CitySaid) UE_LOG(LogTemp,Display,TEXT("PRYORS_CITY open http=%d"),Code);
        CitySaid=Code;
    });
}

void UPryorsProgress::Send()
{
    // One at a time: the order is what makes a late message safe.
    if (bSending || Queue.IsEmpty() || Key.IsEmpty() || FPlatformTime::Seconds()<NextSend) return;
    if (!PersistPending()) return;
    bSending=true;
    Post(TEXT("/v1/match/save"),Queue[0].Body,[this](int32 Code,const TSharedPtr<FJsonObject>& Json) { bSending=false; Answer(Code,Json); Send(); });
}

void UPryorsProgress::Reject(const FString& Id)
{
    for (auto It=Visits.CreateIterator();It;++It)
    {
        if (It.Value().Player!=Id) continue;
        if (auto* Player=It.Key().Get())
        {
            Player->bVaultRejected=true;
            Player->bHasBase=false;
            Player->bFileWaiting=false;
            Player->CityNotice(TEXT("Online progress lost / Leave the city and come back"),false,true);
        }
        It.RemoveCurrent();
    }
}

void UPryorsProgress::Answer(int32 Code,const TSharedPtr<FJsonObject>& Json)
{
    // A proxy response or incomplete reply cannot retire a durable group.
    if (Code==200)
    {
        FString Receipt;
        const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
        const auto& Expected=Queue[0].Body->GetArrayField(TEXT("players"));
        if (!Json || !Json->TryGetStringField(TEXT("save"),Receipt) ||
            Receipt!=Queue[0].Body->GetStringField(TEXT("id")) ||
            !Json->TryGetArrayField(TEXT("players"),Rows) ||
            Rows->Num()!=Expected.Num()) Code=0;
        else for (int32 I=0;I<Expected.Num();++I)
        {
            const auto& Row=(*Rows)[I];
            FString Id;
            int32 Credits=0;
            if (!Row || Row->Type!=EJson::Object || !Row->AsObject() ||
                !Row->AsObject()->TryGetStringField(TEXT("player"),Id) ||
                Id!=Expected[I]->AsObject()->GetStringField(TEXT("player")) ||
                !Row->AsObject()->TryGetNumberField(TEXT("credits"),Credits) || Credits<0)
            {
                Code=0;
                break;
            }
        }
    }
    else if (!Json || !Json->HasTypedField<EJson::String>(TEXT("code"))) Code=0;
    // No answer, or a problem of the service: the same message again, waiting longer each time.
    if (Code!=200 && (Code==0 || Code==401 || Code==408 || Code==429 || Code>=500))
    {
        Wait=FMath::Clamp(Wait*2,2.,30.);
        NextSend=FPlatformTime::Seconds()+Wait;
        UE_LOG(LogTemp,Warning,TEXT("PRYORS_PROGRESS save http=%d waiting=%d"),Code,Queue.Num());
        return;
    }
    Wait=NextSend=0;
    const FMessage Sent=Queue[0];
    const TArray<TSharedPtr<FJsonValue>>* Players=nullptr;
    if (Code==200)
    {
        if (!IFileManager::Get().Delete(*Sent.File))
        {
            NextSend=FPlatformTime::Seconds()+5;
            return;
        }
        Queue.RemoveAt(0);
        // The service and the match disagree about a file, for example after its time ended. The service is right.
        const TArray<TSharedPtr<FJsonValue>>* Ignored=nullptr;
        if (Json && Json->TryGetArrayField(TEXT("ignored"),Ignored))
            for (const auto& Value : *Ignored) ForgetFile(Value->AsString(),false);
        // Match the exact acknowledged visit and sequence even if other visits are queued.
        const TArray<TSharedPtr<FJsonValue>>* Records=nullptr;
        if (Json && Json->TryGetArrayField(TEXT("players"),Players) &&
            Sent.Body->TryGetArrayField(TEXT("players"),Records))
            for (auto& [Who,Visit]:Visits)
            {
                auto* Player=Who.Get();
                if (!Player || !Visit.ExitSequence || Player->bVaultRejected) continue;
                const bool Matched=Records->ContainsByPredicate([&](const auto& Row)
                {
                    const auto Object=Row->AsObject();
                    return Object && Object->GetStringField(TEXT("visit"))==Visit.Id &&
                        Object->GetNumberField(TEXT("seq"))==Visit.ExitSequence;
                });
                if (Matched && Players->ContainsByPredicate([&](const auto& Row)
                    { return Row->AsObject() && Row->AsObject()->GetStringField(TEXT("player"))==Visit.Player; }))
                {
                    Visit.ExitSequence=0;
                    Player->ClientOnline(Player->Wallet.Encode(),-9,0);
                }
            }
        if (!Queue.IsEmpty() || !Json || !Json->TryGetArrayField(TEXT("players"),Players)) return;
        // Money that came from outside the match, such as a ransom.
        for (const auto& Value : *Players)
        {
            const auto State=Value->AsObject();
            FString Id;
            int32 Credits=0;
            if (!State || !State->TryGetStringField(TEXT("player"),Id) || !State->TryGetNumberField(TEXT("credits"),Credits)) continue;
            for (auto& [Who,Visit] : Visits)
            {
                auto* Player=Who.Get();
                const int32 Change=Credits-Visit.Credits;
                if (Visit.Player!=Id || !Player || !Change) continue;
                Visit.Credits=Credits;
                Player->Wallet.Credits=FMath::Max(0,Player->Wallet.Credits+Change);
                Player->Statement(Player->Wallet.Encode(),-1,0);
            }
        }
        return;
    }
    // No dependency metadata exists inside a snapshot. Preserve the entire
    // refused group and every later group linked by a participant.
    TSet<FString> Affected;
    TArray<int32> Archive;
    for (int32 I=0;I<Queue.Num();++I)
    {
        const auto& Rows=Queue[I].Body->GetArrayField(TEXT("players"));
        if (I && !Rows.ContainsByPredicate([&Affected](const auto& Row)
            { return Affected.Contains(Row->AsObject()->GetStringField(TEXT("player"))); })) continue;
        Archive.Add(I);
        for (const auto& Row : Rows) Affected.Add(Row->AsObject()->GetStringField(TEXT("player")));
    }
    for (const FString& Id : Affected) Reject(Id);
    UE_LOG(LogTemp,Error,TEXT("PRYORS_PROGRESS refused http=%d groups=%d"),Code,Archive.Num());
    // Move the head last so a restart never replays a dependent tail alone.
    if (!PersistPending()) return;
    for (int32 I=Archive.Num()-1;I>=0;--I)
    {
        const FString& File=Queue[Archive[I]].File;
        if (!IFileManager::Get().Move(*(File+TEXT(".bad")),*File))
        {
            NextSend=FPlatformTime::Seconds()+5;
            return;
        }
        Queue.RemoveAt(Archive[I]);
    }
}

// ---- The police file -----------------------------------------------------------------------------------------------

void UPryorsProgress::FileEvent(APryorsPlayerController& Player,const TCHAR* Type,const FString& Owner,bool bArrested)
{
    FVisit* Visit=Visits.Find(&Player);
    if (!Visit) return;
    Event(*Visit,Type,[&Owner,bArrested](FJsonObject& E)
    {
        E.SetStringField(TEXT("owner"),Owner);
        if (bArrested) E.SetBoolField(TEXT("arrested"),true);
    });
    // Each step in its own message: whoever drops it must come before whoever picks it up.
    Save();
}

bool UPryorsProgress::TakeFile(APryorsPlayerController& Player,int32& Number)
{
    FVisit* Visit=Visits.Find(&Player);
    if (!Visit || !Visit->bFile || Player.bVaultRejected) return false;
    const int32 Item=Player.GrantPoliceFile();
    if (!Item) { Player.CityNotice(TEXT("No space for your police file"),true); return false; }
    Visit->bFile=Player.bFileWaiting=false;
    Number=Visit->Number;
    Files.Add({Visit->Player,Item,&Player});
    Player.CityNotice(TEXT("You have your police file. Take it to the dock."));
    const FString Owner=Visit->Player;
    FileEvent(Player,TEXT("file_take"),Owner);
    return true;
}

void UPryorsProgress::ForgetFile(const FString& Owner,bool bStation)
{
    const int32 Index=Files.IndexOfByPredicate([&Owner](const FFile& File) { return File.Owner==Owner; });
    if (Index!=INDEX_NONE)
    {
        const int32 Item=Files[Index].Item;
        const auto Same=[Item](const FPryorsFieldItem& Entry) { return Entry.Id==Item; };
        for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It) It->RemovePoliceFile(Item);
        for (TActorIterator<APryorsFieldCache> It(GetWorld());It;++It)
            if (It->Stock.RemoveAll(Same)) It->ShowFolder();
        for (TActorIterator<APryorsCar> It(GetWorld());It;++It) It->FieldStock.RemoveAll(Same);
        if (auto* State=GetWorld()->GetGameState<APryorsGameState>())
            State->Folders.RemoveAll([Item](const FPryorsPoliceFolder& Entry) { return Entry.Item==Item; });
        Files.RemoveAt(Index);
    }
    // Back at the station the owner can try again in the same visit.
    if (bStation) for (auto& [Who,Visit] : Visits) if (Visit.Player==Owner)
    {
        Visit.bFile=true;
        if (Who.IsValid()) Who->bFileWaiting=true;
    }
}

bool UPryorsProgress::Exists(int32 Item) const
{
    const auto Same=[Item](const FPryorsFieldItem& Entry) { return Entry.Id==Item; };
    for (TActorIterator<APryorsFieldCache> It(GetWorld());It;++It) if (It->Stock.ContainsByPredicate(Same)) return true;
    for (TActorIterator<APryorsCar> It(GetWorld());It;++It) if (It->FieldStock.ContainsByPredicate(Same)) return true;
    return false;
}

void UPryorsProgress::Arrested(APryorsPlayerController& Player)
{
    FollowFiles();
    TArray<FString> Owners;
    for (const FFile& File : Files) if (File.Holder==&Player) Owners.Add(File.Owner);
    for (const FString& Owner : Owners)
    {
        FileEvent(Player,TEXT("file_police"),Owner,true);
        ForgetFile(Owner,true);
    }
}

void UPryorsProgress::KeepFiles(APryorsPlayerController& Player)
{
    FollowFiles();
    TArray<FString> Owners;
    for (const FFile& File : Files) if (File.Holder==&Player) Owners.Add(File.Owner);
    for (const FString& Owner : Owners) ForgetFile(Owner,false);
}

void UPryorsProgress::FollowFiles()
{
    if (Files.IsEmpty()) return;
    const double Now=FPlatformTime::Seconds();
    // Copies: every step below can change the list.
    for (const FFile Known : TArray<FFile>(Files))
    {
        const auto Has=[&Known](const APryorsPlayerController& Player)
        {
            return Player.SeizablePack().ContainsByPredicate([&Known](const FPryorsFieldItem& Entry) { return Entry.Id==Known.Item; });
        };
        auto* Holder=Known.Holder.Get();
        if (!Holder || !Has(*Holder))
        {
            APryorsPlayerController* Next=nullptr;
            for (auto& [Who,Visit] : Visits) if (Who.IsValid() && Has(*Who)) { Next=Who.Get(); break; }
            if (Holder) FileEvent(*Holder,TEXT("file_drop"),Known.Owner);
            FFile* File=Files.FindByPredicate([&Known](const FFile& Entry) { return Entry.Owner==Known.Owner; });
            if (!File) continue;
            if (Holder) File->Ground=Now;
            File->Holder=Next;
            Holder=Next;
            if (!Next)
            {
                // The body of whoever fell disappears after two minutes, with everything inside.
                if (Now-File->Ground<GroundSeconds && Exists(Known.Item)) continue;
                for (auto& [Who,Visit] : Visits)
                    if (Who.IsValid()) { FileEvent(*Who,TEXT("file_lost"),Known.Owner); break; }
                ForgetFile(Known.Owner,true);
                continue;
            }
            FileEvent(*Next,TEXT("file_pick"),Known.Owner);
        }
        const FVisit* Visit=Visits.Find(Holder);
        const auto* State=Holder->GetPlayerState<APryorsPlayerState>();
        const auto* Runner=Cast<APryorsCharacter>(Holder->GetPawn());
        if (!Visit || !State || !Runner || Runner->Out() || Runner->Downed()) continue;
        if (Visit->Player==Known.Owner)
        {
            // The boat at the dock takes it to the basement.
            if (!Runner->OnFootNow() || !PryorsPort::AtQuay(GetWorld(),Runner->GetActorLocation())) continue;
            FileEvent(*Holder,TEXT("file_home"),Known.Owner);
            ForgetFile(Known.Owner,false);
            Holder->CityNotice(TEXT("Your police file is in the basement. Burn it there."));
        }
        else if (State->Profile==PryorsCity::Police)
        {
            FileEvent(*Holder,TEXT("file_police"),Known.Owner);
            ForgetFile(Known.Owner,true);
            Holder->CityNotice(TEXT("Police file returned to the station"));
        }
    }
}
