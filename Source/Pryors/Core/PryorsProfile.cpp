#include "PryorsProfile.h"
#include "PryorsTradeRules.h"
#include "PryorsFpsRules.h"
#include "PryorsRoles.h"
#include "Heists/TierTwo.h"

FPryorsProfile PryorsProfile::Fresh()
{
    FPryorsProfile Profile;
    FPryorsFieldItem Pouch;
    Pouch.Id=1;
    Pouch.Kind=PryorsFieldGrid::PouchBase;
    Pouch.Cell=PryorsFieldGrid::PouchMount;
    Pouch.Rarity=PryorsFieldGrid::Epic;
    Profile.Equipment.Add(Pouch);
    return Profile;
}

namespace
{
    using namespace PryorsFieldGrid;
    constexpr int32 PackMount=4;

    bool IsPackItem(uint8 Kind)
    {
        return Kind>=PryorsTrade::Duffel2 && Kind<=PryorsTrade::Duffel5;
    }

    bool LegalSupply(uint8 Kind)
    {
        using namespace PryorsTrade;
        return Kind==MedicKit || Kind==RepairKit || Kind==Plate || Kind==Pills;
    }

    int32 WornPack(const FPryorsProfile& Profile)
    {
        for (const auto& Item : Profile.Equipment) if (IsPackItem(Item.Kind)) return Item.Kind;
        return 0;
    }

    bool BoundItem(const FPryorsProfile& Profile,int32 Cell,int32 Id)
    {
        const auto Matches=[=](const FPryorsFieldItem& Item){return Item.Id==Id && AcceptsShortcut(Cell,Item.Kind);};
        if (Cell<2) return Profile.Equipment.ContainsByPredicate(Matches);
        return Profile.Pack.ContainsByPredicate(Matches) || Profile.Pouch.ContainsByPredicate(Matches);
    }
}

FPryorsProfile PryorsProfile::Settle(const FPryorsProfile& Before,const FPryorsProfile& Now,EEnd End)
{
    auto Result=End==EEnd::Failure ? Before : Now;
    Result.bInBay=false;
    if (End==EEnd::Failure) return Result;
    // The local house and its contents never participate in a visit.
    Result.Stash=Before.Stash;
    Result.bHouse=Before.bHouse;
    Result.TableCash=Before.TableCash;
    Result.bBica=Before.bBica;
    Result.bArrivalSeen=Before.bArrivalSeen;
    if (End!=EEnd::Dock)
    {
        Result.Equipment.Reset();
        for (const auto& Item : Now.Equipment)
        {
            const bool LegalGear=End==EEnd::Arrest && (IsVest(Item.Kind) || IsPackItem(Item.Kind)) &&
                PryorsTrade::LegalWear(Item.Kind);
            if (IsPouch(Item.Kind) || LegalGear) Result.Equipment.Add(Item);
        }
    }
    Result.Pack.Reset();
    // Two pocket cells remain when an arrest takes the backpack. Preserve stack IDs and order.
    int32 Pockets=0;
    const bool bPocketsOnly=End==EEnd::Arrest && !WornPack(Result);
    for (auto Item : Now.Pack)
    {
        if (End==EEnd::Dock && !IsValuable(Item.Kind) && Item.Kind!=Case) Result.Pack.Add(Item);
        if (End!=EEnd::Arrest || !LegalSupply(Item.Kind)) continue;
        if (bPocketsOnly)
        {
            const int32 Width=Describe(Item.Kind).Width;
            if (Pockets+Width>2) continue;
            Item.Cell=uint8(Pockets);
            Pockets+=Width;
        }
        Result.Pack.Add(Item);
    }
    const int32 Keys=HotbarSize(WornPack(Result));
    if (Result.Shortcuts.Num()>Keys) Result.Shortcuts.SetNumZeroed(Keys);
    for (int32 I=0;I<Result.Shortcuts.Num();++I)
        if (!BoundItem(Result,I,Result.Shortcuts[I])) Result.Shortcuts[I]=0;
    return Result;
}


namespace
{
    constexpr int32 MaxData=8192;

    // Decimal fields only. Check bounds before narrowing to an item kind or cell.
    constexpr int32 OldCashStack=50000;

    struct FProfileReader
    {
        const FString& Data;
        int32 Cursor=0;
        bool bOk=true;

        int32 Read(int32 Min,int32 Max)
        {
            if (!bOk) return 0;
            if (Cursor && (Cursor>=Data.Len() || Data[Cursor++]!=','))
            {
                bOk=false;
                return 0;
            }
            const bool Negative=Cursor<Data.Len() && Data[Cursor]=='-';
            if (Negative) ++Cursor;
            const int32 First=Cursor;
            int64 Value=0;
            while (Cursor<Data.Len() && Data[Cursor]>='0' && Data[Cursor]<='9')
            {
                if (Cursor-First>=10) { bOk=false; return 0; }
                Value=10*Value+(Data[Cursor++]-'0');
            }
            if (Negative) Value=-Value;
            if (First==Cursor || Value<Min || Value>Max) { bOk=false; return 0; }
            return int32(Value);
        }
    };

    bool ValidLayout(const FPryorsProfile& Profile)
    {
        if (!Profile.bHouse && (!Profile.Stash.IsEmpty() || Profile.TableCash || Profile.bBica)) return false;
        int32 Spaces=0;
        bool Mounts[PackMount+1]={};
        for (const auto& Item : Profile.Equipment)
        {
            const int32 Mount=IsWeapon(Item.Kind) ? int32(IsPistol(Item.Kind)) : IsVest(Item.Kind) ? 2 :
                IsPouch(Item.Kind) ? PouchMount : IsPackItem(Item.Kind) ? PackMount : INDEX_NONE;
            if (Mount!=Item.Cell || Mounts[Mount]) return false;
            Mounts[Mount]=true;
            if (Mount==PouchMount) Spaces=PouchSpaces(Item.Kind);
        }
        if (!FitsPouchLimits(Profile.Pouch,Spaces)) return false;
        bool Occupied[PouchCapacity]={};
        for (const auto& Item : Profile.Pouch)
        {
            const int32 Size=PouchSize(Item.Kind);
            if (Item.Cell>=Spaces || Item.Cell+Size>Spaces || (Size==2 && Item.Cell%2)) return false;
            for (int32 Cell=Item.Cell;Cell<Item.Cell+Size;++Cell)
            {
                if (Occupied[Cell]) return false;
                Occupied[Cell]=true;
            }
        }
        // House storage is two independent grids. An item cannot straddle their boundary.
        TArray<FPryorsFieldItem> Pages[2];
        for (auto Item : Profile.Stash)
        {
            if (Item.Cell>=2*Capacity) return false;
            auto& Page=Pages[Item.Cell/Capacity];
            Item.Cell%=Capacity;
            if (!CanPlace(Page,Item,Item.Cell)) return false;
            Page.Add(Item);
        }
        for (const auto& Item : Profile.Pack)
            if (!CanPlace(Profile.Pack,Item,Item.Cell,Item.Id,PackLimit)) return false;
        for (int32 I=0;I<Profile.Shortcuts.Num();++I)
        {
            const int32 Key=Profile.Shortcuts[I];
            if (Key && (Profile.Shortcuts.IndexOfByKey(Key)!=I || !BoundItem(Profile,I,Key))) return false;
        }
        return true;
    }
}

FString PryorsProfile::Encode(const FPryorsProfile& Profile)
{
    FString Data=FString::FromInt(FPryorsProfile::FormatVersion);
    auto Add=[&](int32 Value)
    {
        Data.AppendChar(',');
        Data.AppendInt(Value);
    };
    Add(Profile.Credits);
    Add(Profile.Reputation);
    Add(Profile.DutySeconds);
    Add(Profile.bHouse);
    Add(Profile.bArrivalSeen);
    Add(Profile.bInBay);
    for (const auto* Items : {&Profile.Pack,&Profile.Equipment,&Profile.Pouch,&Profile.Stash})
    {
        Add(Items->Num());
        for (const auto& Item : *Items)
        {
            Add(Item.Id);
            Add(Item.Kind);
            Add(Item.Cell);
            Add(Item.bPersonal);
            Add(Item.StoredArmor);
            Add(Item.Rarity);
            Add(Item.Count);
            Add(Item.Level);
            Add(Item.Loaded);
            Add(Item.DrillUses);
        }
    }
    Add(Profile.Shortcuts.Num());
    for (int32 Key : Profile.Shortcuts) Add(Key);
    Add(Profile.bBica);
    Add(Profile.TableCash);
    return Data;
}

bool PryorsProfile::Decode(const FString& Data,FPryorsProfile& Out)
{
    if (Data.Len()>MaxData) return false;
    FProfileReader Reader{Data};
    const int32 Version=Reader.Read(1,FPryorsProfile::FormatVersion);
    if (Version<1 || Version>FPryorsProfile::FormatVersion) return false;
    FPryorsProfile Next;
    Next.Credits=Reader.Read(0,PryorsTrade::Limit);
    Next.Reputation=Reader.Read(-PryorsTrade::Limit,0);
    Next.DutySeconds=Reader.Read(0,PryorsRoles::SalarySeconds-1);
    Next.bHouse=Reader.Read(0,1)!=0;
    Next.bArrivalSeen=Reader.Read(0,1)!=0;
    Next.bInBay=Reader.Read(0,1)!=0;
    TArray<int32> Ids;
    const auto ReadItems=[&](TArray<FPryorsFieldItem>& Items,int32 Limit)
    {
        const int32 Size=Reader.Read(0,Limit);
        for (int32 I=0;I<Size;++I)
        {
            FPryorsFieldItem Item;
            Item.Id=Reader.Read(1,PryorsTrade::Limit);
            Item.Kind=uint8(Reader.Read(1,255));
            if (Item.Kind==PryorsTrade::Duffel1) Item.Kind=PryorsTrade::Duffel2;
            Item.Cell=uint8(Reader.Read(0,2*Capacity-1));
            if (Version>=2) Item.bPersonal=Reader.Read(0,1)!=0;
            if (!Reader.bOk || !Valid(Item.Kind) || Item.Kind==Case || Ids.IndexOfByKey(Item.Id)!=INDEX_NONE) return false;
            Ids.Add(Item.Id);
            const bool Weapon=IsWeapon(Item.Kind);
            Item.StoredArmor=Reader.Read(0,IsVest(Item.Kind) ? 100 : 0);
            const uint8 Grade=uint8(Reader.Read(0,Mythic));
            Item.Rarity=Weapon ? ClampRarity(Item.Kind-WeaponBase,Grade) : Describe(Item.Kind).Rarity;
            // Older profiles stored a variant grade. The model now determines the grade.
            Item.Count=Reader.Read(1,Item.Kind==Cash ? OldCashStack : StackLimit(Item.Kind));
            // Stacks of notes used to be twice as large. What no longer fits in the cell goes home.
            if (Item.Kind==Cash && Item.Count>CashStack)
            {
                const int32 Over=FMath::Min(Item.Count-CashStack,PryorsTrade::Limit-Next.Credits);
                Item.Count=CashStack;
                Next.Credits+=Over;
            }
            if (Version>=3) Item.Level=uint8(Reader.Read(0,Weapon ? 2 : 0));
            Item.Loaded=Reader.Read(INDEX_NONE,Weapon ? PryorsFps::Magazine(Item.Kind-WeaponBase,Item.Level) : INDEX_NONE);
            if (Version>=2) Item.DrillUses=uint8(Reader.Read(0,Item.Kind==BayHeists::DrillKind ? 2 : 0));
            if (!Reader.bOk) return false;
            Items.Add(Item);
        }
        return Reader.bOk;
    };
    if (!ReadItems(Next.Pack,PackLimit) || !ReadItems(Next.Equipment,PackMount+1) ||
        !ReadItems(Next.Pouch,PouchCapacity) || !ReadItems(Next.Stash,2*Capacity)) return false;
    const int32 Keys=Reader.Read(0,HotbarSize(WornPack(Next)));
    for (int32 I=0;I<Keys;++I) Next.Shortcuts.Add(Reader.Read(0,PryorsTrade::Limit));
    if (Version==1 && Reader.Cursor<Data.Len())
    {
        Next.bBica=Reader.Read(0,1)==1;
        if (Reader.Cursor<Data.Len()) Next.TableCash=Reader.Read(1,PryorsTrade::Limit);
        else if (!Next.bBica) return false;
    }
    else if (Version>=2)
    {
        Next.bBica=Reader.Read(0,1)!=0;
        Next.TableCash=Reader.Read(0,PryorsTrade::Limit);
    }
    if (!Reader.bOk || Reader.Cursor!=Data.Len() || !ValidLayout(Next)) return false;
    Out=MoveTemp(Next);
    return true;
}

#if !defined(PRYORS_PROFILE_RULES_ONLY)
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#endif

namespace
{
    FString ProfilePath(bool Legacy=false)
    {
#if !UE_BUILD_SHIPPING
        FString Probe;
        if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),Probe) && !Probe.IsEmpty())
            return Probe+(Legacy ? TEXT(".base") : TEXT(".profile"));
#endif
        return FPaths::ProjectSavedDir()/(Legacy ? TEXT("SaveGames/Base-v1.txt") : TEXT("SaveGames/Profile-v1.txt"));
    }

    bool ReplaceProfileFile(const FString& Path,const FString& Data)
    {
        const FString Temp=Path+TEXT(".tmp");
        bool Saved=FFileHelper::SaveStringToFile(Data,*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if (Saved)
        {
#if PLATFORM_WINDOWS
            // IFileManager::Move can delete the destination first. Rename on the same volume instead.
            Saved=::MoveFileExW(*Temp,*Path,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
#else
            Saved=FPlatformFileManager::Get().GetPlatformFile().MoveFile(*Path,*Temp);
#endif
        }
        if (!Saved) IFileManager::Get().Delete(*Temp);
        return Saved;
    }

    bool BackUpInvalidProfile(const FString& Path)
    {
        auto& Files=IFileManager::Get();
        FString Backup=Path+TEXT(".corrupt");
        for (int32 Suffix=1;Files.FileExists(*Backup);++Suffix)
            Backup=Path+TEXT(".corrupt.")+FString::FromInt(Suffix);
        return FPlatformFileManager::Get().GetPlatformFile().CopyFile(*Backup,*Path);
    }

    struct FProfileDisk
    {
        FPryorsProfile Current;
        FString Previous;
        bool bExists=false;
        bool bReadable=true;
#if PLATFORM_WINDOWS
        // A second running game must not mistake the first one's live visit for a crash.
        HANDLE Lease=INVALID_HANDLE_VALUE;
        ~FProfileDisk()
        {
            if (Lease!=INVALID_HANDLE_VALUE) ::CloseHandle(Lease);
        }
#endif

        bool Write()
        {
            FPryorsProfile Checked;
            const FString Data=PryorsProfile::Encode(Current);
            if (!bReadable || !PryorsProfile::Decode(Data,Checked)) return false;
            auto& Files=IFileManager::Get();
            const FString Path=FPaths::ConvertRelativePathToFull(ProfilePath());
            if (!Files.MakeDirectory(*FPaths::GetPath(Path),true)) return false;
#if PLATFORM_WINDOWS
            if (Lease==INVALID_HANDLE_VALUE)
            {
                const FString LockPath=Path+TEXT(".lock");
                Lease=::CreateFileW(*LockPath,GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_FLAG_DELETE_ON_CLOSE,nullptr);
                if (Lease==INVALID_HANDLE_VALUE) return false;
            }
#endif
            const FString Journal=Path+TEXT(".pending");
            FPryorsProfile Prior;
            const bool Ending=bExists && !Current.bInBay && PryorsProfile::Decode(Previous,Prior) && Prior.bInBay;
            FString Disk;
            if (Files.FileExists(*Path)!=bExists ||
                (bExists && (!FFileHelper::LoadFileToString(Disk,*Path) || !Disk.Equals(Previous,ESearchCase::CaseSensitive))))
                return false;
            if (bExists && Data==Previous) return true;
            // Record the exact transition only after confirming that the source profile is still ours.
            // A failed rename can then be retried after a crash without overwriting a stale journal.
            if (Ending && !ReplaceProfileFile(Journal,Previous+TEXT("|")+Data))
                UE_LOG(LogTemp,Warning,TEXT("PRYORS_PROFILE could not stage settlement"));
            if (!ReplaceProfileFile(Path,Data)) return false;
            bExists=true;
            Previous=Data;
            if (Files.FileExists(*Journal)) Files.Delete(*Journal);
            return true;
        }

        FProfileDisk()
        {
            const FString Path=ProfilePath();
            auto& Files=IFileManager::Get();
            bExists=Files.FileExists(*Path);
            bReadable=!bExists || FFileHelper::LoadFileToString(Previous,*Path);
            const bool ValidFile=bExists && bReadable && PryorsProfile::Decode(Previous,Current);
            if (!ValidFile)
            {
                Current=PryorsProfile::Fresh();
                if (bExists && !BackUpInvalidProfile(Path))
                {
                    bReadable=false;
                    UE_LOG(LogTemp,Warning,TEXT("PRYORS_PROFILE invalid save backup failed"));
                }
            }
            const bool Active=Current.bInBay;
            bool Abandoned=Active;
            if (Active)
            {
                FString Data,From,To;
                FPryorsProfile Recovered;
                const FString Journal=Path+TEXT(".pending");
                if (Files.FileExists(*Journal) && FFileHelper::LoadFileToString(Data,*Journal) &&
                    Data.Split(TEXT("|"),&From,&To) && From.Equals(Previous,ESearchCase::CaseSensitive) &&
                    PryorsProfile::Decode(To,Recovered) && !Recovered.bInBay)
                {
                    Current=MoveTemp(Recovered);
                    Abandoned=false;
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_PROFILE recovered settlement"));
                }
                else Current=PryorsProfile::Settle(Current,Current,PryorsProfile::EEnd::Quit);
            }
            if ((!ValidFile || Active) && !Write())
            {
                UE_LOG(LogTemp,Warning,TEXT("PRYORS_PROFILE initial save failed"));
                return;
            }
            UE_LOG(LogTemp,Display,TEXT("PRYORS_PROFILE fresh=%d quit=%d credits=%d"),int32(!ValidFile),int32(Abandoned),Current.Credits);
        }
    };

    FProfileDisk& LocalDisk()
    {
        static FProfileDisk Disk;
        return Disk;
    }
}

FPryorsProfile& PryorsProfile::Local()
{
    return LocalDisk().Current;
}

bool PryorsProfile::ReadLegacyNotes(int32& Amount)
{
    // Do not create a plantation account when opening a new vault.
    const FString Path=ProfilePath();
    if (!IFileManager::Get().FileExists(*Path)) return false;
    FString Raw;
    FPryorsProfile Old;
    if (!FFileHelper::LoadFileToString(Raw,*Path) || !Decode(Raw,Old) || Old.bInBay) return false;
    Amount=Old.Credits;
    return true;
}

bool PryorsProfile::Save()
{
    return LocalDisk().Write();
}
#endif
