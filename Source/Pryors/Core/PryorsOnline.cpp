#include "PryorsOnline.h"
#include "PryorsCity.h"
#include "PryorsFpsRules.h"
#include "PryorsRecord.h"
#include "PryorsTrust.h"
#include "Dom/JsonObject.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformTime.h"

namespace
{
    bool bMatch=false,bPractice=false,bPlan=false;
    FString Known,Place,Reason;
    FString WeaponStamp;
    PryorsCity::FBase WeaponStore;
    bool bOrdering=false;
    int32 LastOrder=0;
    TArray<PryorsOnline::FStanding> Standings;
    double RankingTime=-1;
    double ProfileTime=-1;
    bool CurrentMenuProfile()
    {
        return PryorsOnline::On() && !bMatch && ProfileTime>=0 && FPlatformTime::Seconds()-ProfileTime<45;
    }
    PryorsOnline::FRoute Route;
    int32 Money=0,Asked=0,Reads=0;
    double Ends=0,Ahead=0;  // time of the service, and how far it is from the clock of this computer
    TArray<PryorsOnline::FHeld> Held;
    TArray<PryorsOnline::FPaid> Gains;
    // In the order of PryorsRecord::ETheme.
    const TCHAR* const Themes[]={TEXT(""),TEXT("ghost"),TEXT("driver")};
    static_assert(UE_ARRAY_COUNT(Themes)==PryorsRecord::ThemeCount);

    bool Always()
    {
        static const bool bAlways=FParse::Param(FCommandLine::Get(),TEXT("PryorsOnline"));
        return bAlways;
    }
    int32 Number(const FJsonObject& Json,const TCHAR* Name)
    {
        int64 Value=0;
        Json.TryGetNumberField(Name,Value);
        return int32(FMath::Clamp<int64>(Value,0,PryorsRecord::Most));
    }
    int32 ThemeOf(const FString& Name)
    {
        for (int32 I=1;I<PryorsRecord::ThemeCount;++I) if (Name==Themes[I]) return I;
        return PryorsRecord::NoTheme;
    }
    int32 MarksOf(const FJsonObject& Json)
    {
        int32 Out=0;
        const TArray<TSharedPtr<FJsonValue>>* List=nullptr;
        if (Json.TryGetArrayField(TEXT("marks"),List)) for (const auto& Mark : *List)
            if (FString Name;Mark && Mark->TryGetString(Name) && ThemeOf(Name)) Out|=1<<ThemeOf(Name);
        return Out;
    }
    void Send(const TCHAR* Path,const TSharedRef<FJsonObject>& Body,const PryorsOnline::FAnswer& Done)
    {
        if (PryorsOnline::On() && Route) Route(Path,Body,Done);
        else Done(false);
    }
}

bool PryorsOnline::ReadWeapons(const FJsonObject& Json,PryorsCity::FBase& Base,bool Match)
{
    using namespace PryorsFieldGrid;
    using PryorsCity::FBase;
    const TArray<TSharedPtr<FJsonValue>> *WeaponRows=nullptr,*Stages=nullptr,*Sold=nullptr;
    if (!Json.TryGetArrayField(TEXT("weapons"),WeaponRows) || WeaponRows->Num()>75 ||
        !Json.TryGetArrayField(TEXT("weaponResearch"),Stages) || Stages->Num()!=13 ||
        !Json.TryGetArrayField(TEXT("mythicSoldOut"),Sold) || Sold->Num()!=2) return false;
    if (!Match)
    {
        for (int32 I=0;I<13;++I)
        {
            int32 Stage;
            if (!(*Stages)[I]->TryGetNumber(Stage) || Stage<0 || Stage>3) return false;
            Base.WeaponResearch[I]=uint8(Stage);
        }
        // Only this storage view has lockers. Do not grant a plot to the real wallet.
        Base.House=1;
        for (int32 I=0;I<2;++I)
        {
            bool Out;
            if (!(*Sold)[I]->TryGetBool(Out)) return false;
            Base.MythicPurchaseDay[I]=Out ? MAX_int32 : 0;
        }
    }
    for (int32 I=0;I<WeaponRows->Num();++I)
    {
        const TSharedPtr<FJsonObject>* Row=nullptr;
        int32 Design,Level,Loaded;
        bool Carried;
        if (!(*WeaponRows)[I]->TryGetObject(Row) || !Row ||
            !(*Row)->TryGetNumberField(TEXT("design"),Design) || Design<0 || Design>=13 ||
            !(*Row)->TryGetNumberField(TEXT("level"),Level) || Level<0 || Level>2 ||
            !(*Row)->TryGetNumberField(TEXT("loaded"),Loaded) || Loaded< -1 || Loaded>PryorsFps::Magazine(Design,Level) ||
            !(*Row)->TryGetBoolField(TEXT("carried"),Carried)) return false;
        if (Match && !Carried) continue;
        FPryorsFieldItem Item;
        Item.Id=I+1;
        Item.Kind=uint8(WeaponBase+Design);
        Item.Level=uint8(Level);
        Item.Loaded=Loaded;
        Item.Rarity=LowestRarity(Design);
        if (Carried)
        {
            if (!Insert(Base.Rooms[FBase::Backpack],Item,INDEX_NONE,PackLimit)) return false;
        }
        else if (!Insert(Base.Rooms[0],Item) && !Insert(Base.Rooms[1],Item)) return false;
    }
    return true;
}

bool PryorsOnline::Armoury(PryorsCity::FBase& Base,FString& Stamp)
{
    Stamp=WeaponStamp;
    Base=WeaponStore;
    return CurrentMenuProfile() && !Stamp.IsEmpty();
}
bool PryorsOnline::Ordering() { return bOrdering; }
int32 PryorsOnline::OrderResult() { return LastOrder; }
void PryorsOnline::OrderWeapon(const FString& Stamp,const TCHAR* Action,int32 Design,int32 Level,int32 Index)
{
    if (!CurrentMenuProfile() || bOrdering || Stamp.IsEmpty() || Stamp!=WeaponStamp) return;
    auto Body=MakeShared<FJsonObject>();
    Body->SetStringField(TEXT("revision"),Stamp);
    Body->SetStringField(TEXT("action"),Action);
    Body->SetNumberField(TEXT("design"),Design);
    Body->SetNumberField(TEXT("level"),Level);
    if (Index>=0) Body->SetNumberField(TEXT("index"),Index);
    bOrdering=true;
    Send(TEXT("/v1/progress/weapon"),Body,[](bool Ok)
    {
        bOrdering=false;
        LastOrder=(FMath::Abs(LastOrder)+1)*(Ok ? 1 : -1);
        if (!Ok) WeaponStamp.Reset();
    });
}

bool PryorsOnline::On() { return bMatch || (Always() && !bPractice); }
void PryorsOnline::MarkStale() { ProfileTime=-1; WeaponStamp.Reset(); }
void PryorsOnline::Enter() { MarkStale(); bMatch=true; bPractice=false; }
void PryorsOnline::Leave() { MarkStale(); bMatch=bPractice=false; }
void PryorsOnline::Practice()
{
    const bool bWas=On();
    MarkStale();
    bMatch=false;
    bPractice=true;
    if (!bWas) return;
    PryorsRecord::Reload();
    PryorsTrust::Reload();
}
int32 PryorsOnline::Burned(const FJsonObject& Profile)
{
    PryorsRecord::FFile File;
    File.Number=FMath::Max(1,Number(Profile,TEXT("number")));
    File.Marks=MarksOf(Profile);
    return File.Burned();
}
const FString& PryorsOnline::Wallet() { return Known; }
const FString& PryorsOnline::FileState() { return Place; }
bool PryorsOnline::Planned() { return bPlan; }
const TArray<PryorsOnline::FStanding>& PryorsOnline::Ranking() { return Standings; }
bool PryorsOnline::RankingAvailable()
{
    return On() && RankingTime>=0 && FPlatformTime::Seconds()-RankingTime<45;
}
const FString& PryorsOnline::MostWanted()
{
    static const FString Empty;
    return RankingAvailable() && !Standings.IsEmpty() ? Standings[0].Alias : Empty;
}
int32 PryorsOnline::Credits() { return Money; }
int32 PryorsOnline::Answers() { return Reads; }
int32 PryorsOnline::Price() { return Asked; }
double PryorsOnline::Until() { return Ends; }
int32 PryorsOnline::Hours(double Until) { return FMath::Max(1,FMath::CeilToInt32((Until-Ahead-FPlatformTime::Seconds())/3600)); }
const TArray<PryorsOnline::FHeld>& PryorsOnline::Holding() { return Held; }
const TArray<PryorsOnline::FPaid>& PryorsOnline::Paid() { return Gains; }
const FString& PryorsOnline::Refusal() { return Reason; }
// Every order response invalidates the old read until Read accepts its replacement.
void PryorsOnline::Refuse(const FString& Code) { MarkStale(); Reason=Code; }
void PryorsOnline::SetRoute(FRoute Next) { Route=MoveTemp(Next); }

void PryorsOnline::Plan(int32 Keep,FAnswer Done)
{
    const auto Body=MakeShared<FJsonObject>();
    Body->SetNumberField(TEXT("keep"),Keep);
    Send(TEXT("/v1/progress/plan"),Body,Done);
}

void PryorsOnline::Burn(int32 Keep,FAnswer Done)
{
    if (!CurrentMenuProfile())
    {
        Done(false);
        return;
    }
    const auto Body=MakeShared<FJsonObject>();
    Body->SetNumberField(TEXT("keep"),Keep);
    Body->SetNumberField(TEXT("number"),PryorsRecord::Current().Number);
    Send(TEXT("/v1/progress/burn"),Body,Done);
}

void PryorsOnline::Choose(int32 Theme,FAnswer Done)
{
    const auto Body=MakeShared<FJsonObject>();
    Body->SetNumberField(TEXT("number"),PryorsRecord::Current().Number);
    Body->SetStringField(TEXT("theme"),Themes[FMath::Clamp(Theme,0,PryorsRecord::ThemeCount-1)]);
    Send(TEXT("/v1/progress/theme"),Body,Done);
}

void PryorsOnline::Ask(const FString& Owner,int32 Price,FAnswer Done)
{
    const auto Body=MakeShared<FJsonObject>();
    Body->SetStringField(TEXT("owner"),Owner);
    Body->SetNumberField(TEXT("price"),Price);
    Send(TEXT("/v1/progress/ransom"),Body,Done);
}

void PryorsOnline::Pay(int32 Price,FAnswer Done)
{
    const auto Body=MakeShared<FJsonObject>();
    Body->SetNumberField(TEXT("price"),Price);
    Send(TEXT("/v1/progress/ransom/pay"),Body,Done);
}

void PryorsOnline::SeenPaid(int32 Last)
{
    const auto Body=MakeShared<FJsonObject>();
    Body->SetNumberField(TEXT("last"),Last);
    Send(TEXT("/v1/progress/ransom/seen"),Body,[](bool){});
}

bool PryorsOnline::Read(const FJsonObject& Json,const FString& OrderRevision)
{
    // A menu reply may arrive after the player has entered practice.
    if (!On()) return false;
    MarkStale();
    const TSharedPtr<FJsonObject> *Charges=nullptr,*Counts=nullptr,*Shelf=nullptr,*Trust=nullptr;
    FString Kit;
    PryorsCity::FBase Base;
    if (!Json.TryGetObjectField(TEXT("charges"),Charges) || !Json.TryGetObjectField(TEXT("counts"),Counts) ||
        !Json.TryGetObjectField(TEXT("shelf"),Shelf) || !Json.TryGetObjectField(TEXT("trust"),Trust) ||
        !Json.TryGetStringField(TEXT("kit"),Kit) || (!Kit.IsEmpty() && !Base.Decode(Kit))) return false;
    int64 Credits=0;
    if (!Json.TryGetNumberField(TEXT("credits"),Credits)) return false;
    Base.Credits=int32(FMath::Clamp<int64>(Credits,0,PryorsTrade::Limit));
    FString Stamp;
    auto Store=Base;
    bool bVisiting=true;
    if (Json.TryGetBoolField(TEXT("visiting"),bVisiting) && !bVisiting &&
        Json.TryGetStringField(TEXT("weaponRevision"),Stamp) && !Stamp.IsEmpty() &&
        Stamp!=OrderRevision && ReadWeapons(Json,Store,false))
    {
        WeaponStore=MoveTemp(Store);
        WeaponStamp=Stamp;
    }
    else if (!OrderRevision.IsEmpty()) return false;
    Money=Base.Credits;
    Known=Base.Encode();
    const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
    RankingTime=-1;
    Standings.Reset();
    if (Json.TryGetArrayField(TEXT("ranking"),Rows) && Rows->Num()<=10)
    {
        for (const auto& Row : *Rows)
        {
            const TSharedPtr<FJsonObject>* Entry=nullptr;
            FStanding Item;
            if (!Row || !Row->TryGetObject(Entry) ||
                !(*Entry)->TryGetStringField(TEXT("alias"),Item.Alias) || Item.Alias.IsEmpty() || Item.Alias.Len()>14 ||
                !(*Entry)->TryGetStringField(TEXT("tag"),Item.Tag) || Item.Tag.Len()!=4 ||
                !(*Entry)->TryGetNumberField(TEXT("money"),Item.Money) || Item.Money<=0) break;
            Standings.Add(MoveTemp(Item));
        }
        if (Standings.Num()==Rows->Num()) RankingTime=FPlatformTime::Seconds();
        else Standings.Reset();
        const TArray<TSharedPtr<FJsonValue>>* Portrait=nullptr;
        if (!Standings.IsEmpty() && Json.TryGetArrayField(TEXT("portrait"),Portrait) && Portrait->Num()<=64)
        {
            for (const auto& Byte : *Portrait)
            {
                double Value=0;
                if (!Byte || !Byte->TryGetNumber(Value) || !(Value>=0 && Value<=255) || Value!=int32(Value))
                {
                    Standings[0].Street.Reset();
                    break;
                }
                Standings[0].Street.Add(uint8(Value));
            }
        }
    }
    const TSharedPtr<FJsonObject>* Where=nullptr;
    Place.Reset();
    const TSharedPtr<FJsonObject>* Plan=nullptr;
    bPlan=Json.TryGetObjectField(TEXT("plan"),Plan);
    Asked=0;
    Ends=0;
    if (Json.TryGetObjectField(TEXT("file"),Where))
    {
        (*Where)->TryGetStringField(TEXT("state"),Place);
        (*Where)->TryGetNumberField(TEXT("until"),Ends);
        Asked=Number(**Where,TEXT("price"));
    }
    if (double Now=0;Json.TryGetNumberField(TEXT("now"),Now)) Ahead=Now-FPlatformTime::Seconds();
    // Each entry of a list, when it is there.
    const auto Each=[&Json](const TCHAR* Name,TFunctionRef<void(const FJsonObject&)> Take)
    {
        const TArray<TSharedPtr<FJsonValue>>* List=nullptr;
        if (Json.TryGetArrayField(Name,List)) for (const auto& Value : *List)
            if (const TSharedPtr<FJsonObject>* Entry=nullptr;Value && Value->TryGetObject(Entry)) Take(**Entry);
    };
    Held.Reset();
    Each(TEXT("holding"),[](const FJsonObject& Entry)
    {
        auto& File=Held.AddDefaulted_GetRef();
        Entry.TryGetStringField(TEXT("owner"),File.Owner);
        Entry.TryGetStringField(TEXT("alias"),File.Alias);
        Entry.TryGetNumberField(TEXT("until"),File.Until);
        File.Number=Number(Entry,TEXT("number"));
        File.Price=Number(Entry,TEXT("price"));
        File.Most=Number(Entry,TEXT("most"));
    });
    Gains.Reset();
    Each(TEXT("paid"),[](const FJsonObject& Entry)
    {
        auto& Gain=Gains.AddDefaulted_GetRef();
        Entry.TryGetStringField(TEXT("alias"),Gain.Alias);
        Gain.Amount=Number(Entry,TEXT("amount"));
        Gain.Id=Number(Entry,TEXT("id"));
    });
    ++Reads;
    ProfileTime=FPlatformTime::Seconds();

    PryorsRecord::FFile File;
    File.Number=FMath::Max(1,Number(Json,TEXT("number")));
    File.Stolen=Number(Json,TEXT("sold"));
    File.Fame=Number(Json,TEXT("fame"));
    File.Houses=Number(**Counts,TEXT("houses"));
    File.AlarmCount=Number(**Counts,TEXT("alarms"));
    File.Jobs=Number(**Counts,TEXT("jobs"));
    File.Heists=Number(**Counts,TEXT("heists"));
    File.CaughtTimes=Number(**Counts,TEXT("caught"));
    File.Car=Number(**Counts,TEXT("car"));
    for (int32 I=0;I<PryorsRecord::ChargeCount;++I) File.Day[I]=Number(**Charges,*FString::FromInt(I));
    for (int32 I=0;I<PryorsRecord::TrophyCount;++I)
    {
        const TSharedPtr<FJsonObject>* Kept=nullptr;
        if ((*Shelf)->TryGetObjectField(FString::FromInt(I),Kept)) File.Shelf[I]={Number(**Kept,TEXT("day")),Number(**Kept,TEXT("file"))};
    }
    if (FString Theme;File.Number>1 && Json.TryGetStringField(TEXT("theme"),Theme)) File.Theme=ThemeOf(Theme);
    File.Marks=MarksOf(Json);
    const TArray<TSharedPtr<FJsonValue>>* List=nullptr;
    if (Json.TryGetArrayField(TEXT("cars"),List)) for (const auto& Car : *List)
        if (int32 Model=0;Car && Car->TryGetNumber(Model) && Model>=0 && Model<28) File.Cars|=1<<Model;
    const bool bNext=File.Number!=PryorsRecord::Current().Number;
    PryorsRecord::Change([&File](PryorsRecord::FFile& Out) { Out=File; return true; });

    // The marks are the service's. The calls and the page belong to this computer.
    const int32 Marks=FMath::Clamp(Number(**Trust,TEXT("ksum")),0,PryorsTrust::Limit);
    PryorsTrust::Change([Marks,bNext](PryorsTrust::FContact& Ksum)
    {
        if (bNext) Ksum={};
        if (Ksum.Trust==Marks && !bNext) return false;
        int32 Fresh=0;
        for (int32 I=0;I<Ksum.Fresh;++I) Fresh+=Ksum.News[I].Change;
        Ksum.Trust=Marks;
        Ksum.Heard=FMath::Clamp(Marks-Fresh,0,PryorsTrust::Limit);
        return true;
    });
    return true;
}
