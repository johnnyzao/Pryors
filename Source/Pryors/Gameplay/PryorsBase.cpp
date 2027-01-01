#include "Framework/Application/SlateApplication.h"
#include "PryorsCharacter.h"
#include "HAL/PlatformApplicationMisc.h"
#include "PryorsHomeMode.h"
#include "PryorsMapTravel.h"
#include "PryorsAlpha.h"
#include "PryorsArena.h"
#include "PryorsMenu.h"
#include "PryorsSfx.h"
#include "PryorsCity.h"
#include "PryorsHomeStore.h"
#include "PryorsHouseRules.h"
#include "PryorsGateBox.h"
#include "PryorsHomeGuards.h"
#include "PryorsHomeDoors.h"
#include "PryorsNeighbourhoodSpots.h"
#include "PryorsHomeSecurity.h"
#include "PryorsVault.h"
#include "PryorsProfile.h"
#include "PryorsOnline.h"
#include "PryorsCar.h"
#include "PryorsGallery.h"
#include "PryorsConnection.h"
#include "PryorsGuild.h"
#include "Engine/Texture2D.h"
#include "Engine/GameInstance.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/Crc.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#else
#include <cstdio>
#endif

namespace
{
    FString VaultFile()
    {
#if !UE_BUILD_SHIPPING
        FString Probe;
        if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),Probe) && !Probe.IsEmpty())
            return Probe+TEXT(".base");
#endif
        return FPaths::ProjectSavedDir()/TEXT("SaveGames/Base-v1.txt");
    }
    using PryorsMapTravel::ValidEndpoint;

    using FVaultRecord=PryorsVault::TRecord<FString>;
    // Keep an unwriteable receipt across controller destruction and travel. Never
    // let another visit proceed past it in this process without retrying the write.
    struct FUnwrittenReceipt { FString Data,Stamp; };
    TMap<FString,FUnwrittenReceipt> UnwrittenReceipts;

    bool VaultStamp(const FString& Path,FString& Stamp);

    bool WriteVaultFile(const FString& Path,const FString& Data,const FString* Expected=nullptr)
    {
        const FString Temp=Path+TEXT(".tmp");
        auto& Files=FPlatformFileManager::Get().GetPlatformFile();
        TUniquePtr<IFileHandle> File(Files.OpenWrite(*Temp));
        if (!File) return false;
        FTCHARToUTF8 Bytes(*Data);
        const bool Written=File->Write(reinterpret_cast<const uint8*>(Bytes.Get()),Bytes.Length()) && File->Flush(true);
        File.Reset();
        // IFileManager::Move can unlink the good copy before the rename fails.
        FString Stamp;
        if (Written && (!Expected || (VaultStamp(Path,Stamp) && Stamp==*Expected)))
        {
#if PLATFORM_WINDOWS
            if (::MoveFileExW(*Temp,*Path,MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) return true;
#else
            if (std::rename(TCHAR_TO_UTF8(*Temp),TCHAR_TO_UTF8(*Path))==0) return true;
#endif
        }
        Files.DeleteFile(*Temp);
        return false;
    }

    bool VaultStamp(const FString& Path,FString& Stamp)
    {
#if PLATFORM_WINDOWS
        HANDLE File=::CreateFileW(*Path,FILE_READ_ATTRIBUTES,FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
            nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        if (File==INVALID_HANDLE_VALUE)
        {
            if (::GetLastError()!=ERROR_FILE_NOT_FOUND) return false;
            Stamp=TEXT("missing");
            return true;
        }
        BY_HANDLE_FILE_INFORMATION Info{};
        const bool Ok=::GetFileInformationByHandle(File,&Info)!=0;
        ::CloseHandle(File);
        if (!Ok || Info.nFileSizeHigh || Info.nFileSizeLow>uint32(PryorsCity::FBase::FileMost)) return false;
        Stamp=FString::Printf(TEXT("%08x%08x%08x%08x"),uint32(Info.nFileIndexHigh),uint32(Info.nFileIndexLow),
            uint32(Info.ftLastWriteTime.dwHighDateTime),uint32(Info.ftLastWriteTime.dwLowDateTime));
#else
        const auto Info=IFileManager::Get().GetStatData(*Path);
        if (Info.FileSize>PryorsCity::FBase::FileMost) return false;
        Stamp=Info.bIsValid ? LexToString(Info.ModificationTime.GetTicks()) : FString(TEXT("missing"));
#endif
        return true;
    }
}

bool FPryorsVaultSession::Open()
{
    Path=FPaths::ConvertRelativePathToFull(VaultFile());
    if (!IFileManager::Get().MakeDirectory(*FPaths::GetPath(Path),true)) return false;
    Lock.Reset(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Path+TEXT(".lock")),false,false));
    if (!Lock) return false;
    if (const auto* Receipt=UnwrittenReceipts.Find(Path))
    {
        if (!WriteVaultFile(Path+TEXT(".retry"),Receipt->Data,&Receipt->Stamp)) return false;
        UnwrittenReceipts.Remove(Path);
    }
    return Journal.Open(*this);
}

bool FPryorsVaultSession::Read(FString& Data,FString& Revision) const
{
    if (!VaultStamp(Path,Revision)) return false;
    PryorsCity::FBase Base;
    if (Revision!=TEXT("missing"))
    {
        FString Raw,End;
        if (!FFileHelper::LoadFileToString(Raw,*Path) || !Base.Decode(Raw) ||
            !VaultStamp(Path,End) || End!=Revision) return false;
    }
    Data=Base.Encode();
    return true;
}

bool FPryorsVaultSession::NeedsRecovery() const
{
    return UnwrittenReceipts.Contains(Path) || IFileManager::Get().FileExists(*(Path+TEXT(".pending"))) ||
        IFileManager::Get().FileExists(*(Path+TEXT(".retry")));
}

bool FPryorsVaultSession::AddsReward(const FString& Before,const FString& After) const
{
    // A second reward may already have been in flight when the first write failed.
    // Never let a purchase, replay or older snapshot replace an unpaid receipt.
    PryorsCity::FBase A,B;
    if (!A.Decode(Before) || !B.Decode(After) || B.Credits<A.Credits || B.MissionPicks<A.MissionPicks ||
        B.Hauls<A.Hauls || B.Arrests<A.Arrests || B.Deliveries<A.Deliveries ||
        (B.Credits==A.Credits && B.MissionPicks==A.MissionPicks)) return false;
    A.Credits=B.Credits;
    A.MissionPicks=B.MissionPicks;
    A.Hauls=B.Hauls;
    A.Arrests=B.Arrests;
    A.Deliveries=B.Deliveries;
    return A.Encode()==After;
}

bool FPryorsVaultSession::LoadRecord(FVaultRecord& Record,bool& Found) const
{
    // A replacement may have failed because another program is reading the
    // primary receipt. A durable fallback supersedes that earlier snapshot.
    FString File=Path+TEXT(".retry");
    FString Stamp,Data;
    if (!VaultStamp(File,Stamp)) return false;
    if (Stamp==TEXT("missing"))
    {
        File=Path+TEXT(".pending");
        if (!VaultStamp(File,Stamp)) return false;
    }
    Found=Stamp!=TEXT("missing");
    if (!Found) return true;
    if (!FFileHelper::LoadFileToString(Data,*File)) return false;
    TArray<FString> Parts;
    Data.ParseIntoArray(Parts,TEXT("|"),false);
    PryorsCity::FBase Base;
    if (Parts.Num()!=5 || Parts[0].Len()!=1 || Parts[0][0]<'0' || Parts[0][0]>'3' ||
        Parts[1].IsEmpty() || !Base.Decode(Parts[2]) || Base.Encode()!=Parts[2] ||
        !Base.Decode(Parts[3]) || Base.Encode()!=Parts[3]) return false;
    const FString Body=Data.LeftChop(Parts[4].Len()+1);
    if (Parts[4]!=LexToString(FCrc::StrCrc32(*Body))) return false;
    Record={PryorsVault::EKind(Parts[0][0]-'0'),Parts[1],Parts[2],Parts[3]};
    return true;
}

bool FPryorsVaultSession::ArchiveOffer() const
{
    // Only Stage(.pending) can issue an offer. Never suppress a retry or a payment.
    FString Stamp;
    if (!VaultStamp(Path+TEXT(".retry"),Stamp) || Stamp!=TEXT("missing")) return false;
    const FString Pending=Path+TEXT(".pending");
    const FString Archive=Path+TEXT(".quote-")+FGuid::NewGuid().ToString();
    return FPlatformFileManager::Get().GetPlatformFile().MoveFile(*Archive,*Pending);
}

bool FPryorsVaultSession::Stage(const FVaultRecord& Record) const
{
    FString Data=FString::Printf(TEXT("%d|%s|%s|%s"),int32(Record.Kind),*Record.Revision,*Record.Before,*Record.After);
    Data+=TEXT("|")+LexToString(FCrc::StrCrc32(*Data));
    const FString Retry=Path+TEXT(".retry");
    FString Stamp;
    const bool Known=VaultStamp(Retry,Stamp);
    if (Known && Stamp==TEXT("missing") && WriteVaultFile(Path+TEXT(".pending"),Data))
    {
        UnwrittenReceipts.Remove(Path);
        return true;
    }
    if (Record.Kind==PryorsVault::EKind::Payment || Record.Kind==PryorsVault::EKind::Conflict)
    {
        if (Known && WriteVaultFile(Retry,Data,&Stamp)) UnwrittenReceipts.Remove(Path);
        else UnwrittenReceipts.Add(Path,FUnwrittenReceipt{Data,Stamp});
    }
    return false;
}

bool FPryorsVaultSession::Clear() const
{
    auto& Files=IFileManager::Get();
    return Files.Delete(*(Path+TEXT(".pending"))) && Files.Delete(*(Path+TEXT(".retry")));
}

bool FPryorsVaultSession::Replace(const FString& Data) const
{
    return WriteVaultFile(Path,Data,&Journal.Revision);
}

bool PryorsCity::FBase::Load()
{
    *this={};
    // Kept by the service: this computer only shows it.
    if (PryorsOnline::On()) return Decode(PryorsOnline::Wallet());
    FPryorsVaultSession Visit;
    if (!Visit.Open() || !Decode(Visit.Journal.Current)) return false;
    // The old file remains an archive for outstanding farm receipts. Import and
    // checkpoint in the same vault replacement, including any excess at the cap.
    // Older bridge returns put banknotes in ordinary cargo.
    const int32 Recovered=PryorsFieldGrid::TakeUnits(Rooms[Backpack],PryorsFieldGrid::Cash,
        PryorsTrade::MostPackCells*PryorsFieldGrid::CashStack-PackNotes);
    PackNotes+=Recovered;
    int32 Legacy=LegacyRemainder;
    if ((Legacy<0 && PryorsProfile::ReadLegacyNotes(Legacy)) ||
        (Legacy>0 && Credits<PryorsTrade::Limit) || Recovered)
    {
        const int32 Moved=FMath::Min(PryorsTrade::Limit-Credits,FMath::Max(0,Legacy));
        Credits+=Moved;
        LegacyRemainder=Legacy-Moved;
        const FString Imported=Encode();
        FString Current,Stamp;
        if (!Visit.Replace(Imported) || !Visit.Read(Current,Stamp) || Current!=Imported) return false;
        LocalRevision=Stamp+TEXT("|")+Current;
        ++NotesRevision;
        return true;
    }
    LocalRevision=Visit.Journal.Revision+TEXT("|")+Visit.Journal.Current;
    return true;
}

bool PryorsCity::FBase::Decode(const FString& Data)
{
    *this={};
    if (Data.Len()>TextMost) return false;
    TArray<FString> Values;
    Data.ParseIntoArray(Values,TEXT(","),false);
    FBase Next;
    if (!Values.IsEmpty() && Values.Last().StartsWith(TEXT("N"),ESearchCase::CaseSensitive))
    {
        FString PackText,LegacyText;
        if (!Values.Last().Mid(1).Split(TEXT(":"),&PackText,&LegacyText)) return false;
        auto Parse=[](const FString& Text,int32 Max,int32& Result)
        {
            if (Text.IsEmpty() || Text.Len()>10) return false;
            for (TCHAR Digit : Text) if (Digit<'0' || Digit>'9') return false;
            const int64 Value=FCString::Atoi64(*Text);
            if (Value>Max) return false;
            Result=int32(Value);
            return true;
        };
        if (!Parse(PackText,PryorsTrade::MostPackCells*PryorsFieldGrid::CashStack,Next.PackNotes) ||
            !Parse(LegacyText,PryorsTrade::Limit+1,Next.LegacyRemainder)) return false;
        --Next.LegacyRemainder;
        Values.Pop();
    }
    // Older owner records omit the choice and keep the ranch.
    if (!Values.IsEmpty() && Values.Last()==TEXT("Brick"))
    {
        Next.bBrickOwner=true;
        Values.Pop();
    }
    if (Values.Num()!=4 && Values.Num()!=9 && Values.Num()!=10 && Values.Num()!=11 && Values.Num()!=14 && Values.Num()!=15 && Values.Num()!=16 && Values.Num()!=17 && Values.Num()!=18 && Values.Num()!=19 && Values.Num()!=20 && Values.Num()!=21) return false;
    int32* Fields[]={&Next.Credits,&Next.Hauls,&Next.Arrests,&Next.Deliveries,&Next.Owned,&Next.Pack,&Next.Vest};
    for (int32 I=0;I<Values.Num();++I)
    {
        if (I==14)
        {
            // Empty only when something comes after it and there are no objects.
            if ((Values.Num()==15 || !Values[I].IsEmpty()) && !PryorsHomeStore::Read(Values[I],Next)) return false;
            continue;
        }
        if (I==15)
        {
            // Empty only when something comes after it and there are no devices.
            if ((Values.Num()==16 || !Values[I].IsEmpty()) && !PryorsHomeSecurity::Read(Values[I],Next)) return false;
            continue;
        }
        if (I==16)
        {
            // Empty only when there is something in the gate box and no guards.
            if ((Values.Num()==17 || !Values[I].IsEmpty()) && !PryorsHomeGuards::Read(Values[I],Next)) return false;
            continue;
        }
        if (I==17)
        {
            // Empty only when a door was left open and there is nothing in the box.
            if ((Values.Num()==18 || !Values[I].IsEmpty()) && !PryorsGateBox::Read(Values[I],Next)) return false;
            continue;
        }
        if (I==20)
        {
            if (Values[I].IsEmpty() || Values[I].Len()>10) return false;
            for (const TCHAR C : Values[I]) if (C<'0' || C>'9') return false;
            const int64 Worth=FCString::Atoi64(*Values[I]);
            if (!Worth || Worth>PryorsTrade::Limit) return false;
            Next.Chips=int32(Worth);
            continue;
        }
        if (I==19)
        {
            if (Values.Num()==21 && Values[I].IsEmpty()) continue;
            if (Values[I].Len()!=1 || !Next.House || Next.House==4) return false;
            Next.RentalPlot=Values[I][0]-'0';
            if (!PryorsHouseRules::CanRent(Next.RentalPlot)) return false;
            continue;
        }
        if (I==18)
        {
            if (Values.Num()>=20 && Values[I].IsEmpty()) continue;
            if (Values[I].IsEmpty() || Values[I].Len()>4 || !Next.House) return false;
            for (const TCHAR C : Values[I]) if (C<'0' || C>'9') return false;
            Next.Doors=uint32(FCString::Atoi(*Values[I]));
            // Preserve door bits from older layouts when the house now has fewer openings.
            if (Next.House<1 || Next.House>5) return false;
            const int32 DoorBits=PryorsNeighbourhoodPlan::SavedDoorBits(Next.HouseTier());
            if (!Next.Doors || Next.Doors>>DoorBits) return false;
            continue;
        }
        // Wide stock values use up to 63 bits.
        if (Values[I].IsEmpty() || Values[I].Len()>((I==7 || I==8) ? 19 : I<7 ? 10 : 11)) return false;
        for (const TCHAR C : Values[I]) if (C<'0' || C>'9') return false;
        const int64 V=FCString::Atoi64(*Values[I]);
        if (I<7)
        {
            if (V>PryorsTrade::Limit) return false;
            *Fields[I]=int32(V);
        }
        else if (I>=11)
        {
            const int32 Most[]={5,SafeMost,OldPouchMost};
            if (V>Most[I-11]) return false;
            (I==11 ? Next.House : I==12 ? Next.Safe : Next.Pouch)=int32(V);
        }
        else if (I==10)
        {
            if (V>PryorsTrade::Limit) return false;
            Next.MissionPicks=int32(V);
        }
        else if (I==9)
        {
            if (V>PryorsTrade::Limit) return false;
            Next.TableCash=int32(V);
        }
        else if (V<0 || !PryorsTrade::DecodeStock(uint64(V),I==7 ? Next.Carry : Next.Reserve)) return false;
    }
    PryorsTrade::UpgradeVest(Next);
    PryorsTrade::DropRetired(Next);
    // The pouch used to hold twice as much. The rest goes home, over the limit of the basement if need be.
    if (const int32 Over=FMath::Min(Next.Pouch-PouchMost,PryorsTrade::Limit-Next.Credits); Over>0)
    {
        Next.Pouch-=Over;
        Next.Credits+=Over;
    }
    if (Next.bBrickOwner && Next.House!=4) return false;
    if (!Next.Check()) return false;
    *this=Next;
    return true;
}

FString PryorsCity::FBase::Encode() const
{
    FString Data=FString::Printf(TEXT("%d,%d,%d,%d"),Credits,Hauls,Arrests,Deliveries);
    const bool bRooms=PryorsHomeStore::Any(*this);
    const bool bNotes=House || Safe || Pouch || Chips || bRooms;
    const bool bDevices=PryorsHomeSecurity::Any(Security);
    const bool bGuards=PryorsHomeGuards::Count(*this)>0;
    const bool bBox=PryorsGateBox::Any(Box);
    if (Owned || Carry || Reserve || TableCash || MissionPicks || bNotes)
        Data+=FString::Printf(TEXT(",%d,%d,%d,%llu,%llu"),Owned,Pack,Vest,
            static_cast<unsigned long long>(PryorsTrade::EncodeStock(Carry)),static_cast<unsigned long long>(PryorsTrade::EncodeStock(Reserve)));
    if (TableCash || MissionPicks || bNotes) Data+=FString::Printf(TEXT(",%d"),TableCash);
    if (MissionPicks || bNotes) Data+=FString::Printf(TEXT(",%d"),MissionPicks);
    if (bNotes) Data+=FString::Printf(TEXT(",%d,%d,%d"),House,Safe,Pouch);
    const bool bDoorsOrLease=Doors || RentalPlot || Chips;
    if (bRooms || bDevices || bGuards || bBox || bDoorsOrLease) Data+=TEXT(",")+PryorsHomeStore::Write(*this);
    if (bDevices || bGuards || bBox || bDoorsOrLease) Data+=TEXT(",")+(bDevices ? PryorsHomeSecurity::Write(Security) : FString());
    if (bGuards || bBox || bDoorsOrLease) Data+=TEXT(",")+(bGuards ? PryorsHomeGuards::Write(*this) : FString());
    if (bBox || bDoorsOrLease) Data+=TEXT(",")+(bBox ? PryorsGateBox::Write(Box) : FString());
    if (bDoorsOrLease) Data+=Doors ? FString::Printf(TEXT(",%u"),Doors) : TEXT(",");
    if (RentalPlot || Chips) Data+=RentalPlot ? FString::Printf(TEXT(",%d"),RentalPlot) : TEXT(",");
    if (Chips) Data+=FString::Printf(TEXT(",%d"),Chips);
    if (House==4 && bBrickOwner) Data+=TEXT(",Brick");
    if (PackNotes || LegacyRemainder>=0) Data+=FString::Printf(TEXT(",N%d:%d"),PackNotes,LegacyRemainder+1);
    return Data;
}

bool PryorsCity::FBase::Save() const
{
    if (PryorsOnline::On() || !Check() || LocalRevision.IsEmpty()) return false;
    FPryorsVaultSession Visit;
    FBase Valid;
    const bool bSaved=Visit.Open() && LocalRevision==Visit.Journal.Revision+TEXT("|")+Visit.Journal.Current &&
        Valid.Decode(Encode()) && Visit.Replace(Encode());
    if (bSaved) ++NotesRevision;
    return bSaved;
}

void APryorsGallery::EnterGarage()
{
    auto* Link=GetGameInstance()->GetSubsystem<UPryorsConnection>();
    GarageCarIndex=APryorsCar::GarageSelection(Link->LastGarageCar);
    bGarageMenu=false;
    if (!GarageCar.IsValid() && GetNetMode()==NM_Standalone)
    {
        FActorSpawnParameters Spawn;
        Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        GarageCar=GetWorld()->SpawnActor<APryorsCar>(FVector(11900,-1100,73),FRotator(0,144,0),Spawn);
        if (GarageCar.IsValid()) GarageCar->SetActorEnableCollision(false);
    }
    ChooseGarageCar(GarageCarIndex);
}

void APryorsGallery::OpenMap(bool bAtOnce)
{
    PryorsWorldMap::Open(WorldMap,bAtOnce);
    bMap=true;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_MAP open"));
}

void APryorsGallery::MapResult(PryorsWorldMap::EResult Result)
{
    if (Result==PryorsWorldMap::EResult::Close) { bMap=false; return; }
    PryorsMapTravel::Carry(*this,WorldMap,Result,BaseProfile,[Self=TWeakObjectPtr<APryorsGallery>(this)]
    {
        return Self.IsValid() ? &Self->WorldMap : nullptr;
    });
    if (Result==PryorsWorldMap::EResult::EnterTwin || Result==PryorsWorldMap::EResult::EnterMarina)
        BaseProfile=GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastProfile;
}

void APryorsGallery::EnterBase()
{
    // The base has no place in the world yet: the map shows an empty plot, and inside it keeps profiles, garage and vault.
    // Leaving the base returns to the map.
    if (!bMap) OpenMap(true);
    // Only the base shows the bay: the menu does not carry it in memory.
    if (!MenuArt) MenuArt=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/Menu/T_Bay.T_Bay"),nullptr,LOAD_NoWarn);
    bBase=true;
    BaseRow=BaseProfile;
    Status=Home.Load() ? TEXT("") : TEXT("Could not read the local vault.");
    EnterGarage();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_BASE credits=%d hauls=%d jobs=%d arrests=%d"),Home.Credits,Home.Hauls,Home.Deliveries,Home.Arrests);
}

void APryorsGallery::LeaveGarage()
{
    if (GarageCar.IsValid()) GarageCar->Destroy();
    GarageCar.Reset();
    bGarageMenu=false;
    bBase=false;
}

bool APryorsGallery::ChooseGarageCar(int32 Variant)
{
    if (!bBase || !APryorsCar::IsCivilianCar(Variant)) return false;
    if (!GarageCar.IsValid() || !GarageCar->SelectFleetCar(Variant))
    {
        Status=TEXT("Could not load the car.");
        return false;
    }
    GarageCarIndex=Variant;
    GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCar=Variant;
    GarageFocus=Variant;
    GarageCar->SetCoat(GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCoat);
    GarageCar->SetSkin(UPryorsConnection::CarSkin(Variant));
    Status.Reset();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_GARAGE selected=%d %s"),Variant,GarageCar->FleetName());
    return true;
}

void APryorsGallery::BaseAction(FKey Key)
{
    if (bGarageMenu)
    {
        if (Key==EKeys::Escape) bGarageMenu=false;
        if (Key==EKeys::Up || Key==EKeys::Down)
        {
            constexpr int32 Count=APryorsCar::CivilianCount;
            const int32 Step=Key==EKeys::Down ? 1 : -1;
            for (int32 I=0;I<Count;++I)
                if (APryorsCar::GarageCars[I]==GarageFocus)
                {
                    GarageFocus=APryorsCar::GarageCars[(I+Step+Count)%Count];
                    break;
                }
        }
        // One colour for whichever car is taken. It shows at once on the one in the garage.
        if (Key==EKeys::Left || Key==EKeys::Right)
        {
            const int32 Count=APryorsCar::Coats().Num();
            auto& Coat=GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCoat;
            Coat=(Coat+(Key==EKeys::Right ? 1 : Count-1))%Count;
            UPryorsConnection::WearCarSkin(GarageCarIndex,0); // a picked colour shows
            if (GarageCar.IsValid()) { GarageCar->SetSkin(0); GarageCar->SetCoat(Coat); }
        }
        if (Key==EKeys::Enter && ChooseGarageCar(GarageFocus)) bGarageMenu=false;
        return;
    }
    if (Key==EKeys::Escape || (Key==EKeys::Enter && BaseRow==7))
    {
        LeaveGarage();
        Status.Reset();
        return;
    }
    if (Key==EKeys::Down || Key==EKeys::Up)
    {
        BaseRow=(BaseRow+(Key==EKeys::Down ? 1 : 8))%9;
        return;
    }
    if (Key==EKeys::BackSpace && BaseRow==4 && !Address.IsEmpty()) Address.LeftChopInline(1);
    if (Key!=EKeys::Enter) return;
    if (BaseRow==8) { GarageFocus=GarageCarIndex; bGarageMenu=true; return; }
    if (BaseRow<3) { BaseProfile=BaseRow; BaseRow=3; return; }
    if (BaseRow==4) { BaseRow=5; return; }
    if (BaseRow==5 && !ValidEndpoint(Address))
    {
        Status=TEXT("Use an IPv4 address with a port, such as 127.0.0.1:7777.");
        BaseRow=4;
        return;
    }
    GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastAddress=Address;
    PryorsMapTravel::FTrip Trip;
    Trip.Profile=BaseProfile;
    Trip.Car=GarageCarIndex;
    Trip.bAdmin=BaseRow==6;
    if (BaseRow==5)
    {
        Status=TEXT("Connecting to the city…");
        Trip.Address=Address;
    }
    PryorsMapTravel::Go(*this,Trip);
}


void APryorsPlayerController::RoomInput(FKey Key)
{
    const bool bFFA=PryorsArena::Active(GetWorld());
    if (!IsLocalController() || GetNetMode()!=NM_Standalone || (!bFFA && !GetWorld()->GetMapName().EndsWith(TEXT("TestZone"))) ||
        !GetWorld()->URL.HasOption(TEXT("Kit"))) return;
    auto* Link=GetGameInstance()->GetSubsystem<UPryorsConnection>();
    enum { Create, Endpoint, Join, Back, Count };
    if (!bRoomOpen)
    {
        if (!PryorsKeys::Is(EPryorsAction::TestZoneRoom,Key)) return;
        RoomAddress=PryorsAlpha::LoadAddress(Link->LastAddress);
        RoomStatus.Reset();
        RoomRow=Create;
        if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) Runner->SuspendMatchInput();
        FlushPressedKeys();
        bRoomOpen=bShowMouseCursor=true;
        SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
        return;
    }
    if (Key==EKeys::LeftMouseButton)
    {
        int32 W,H;
        float X,Y;
        GetViewportSize(W,H);
        if (!GetMousePosition(X,Y) || W<=0 || H<=0) return;
        const float Scale=FMath::Min(W/1152.f,H/684.f);
        const float RowY=(Y-H*.5f)/Scale+130;
        if (FMath::Abs(X-W*.5f)>Scale*224 || RowY<0 || RowY>=Count*52 || FMath::Fmod(RowY,52.f)>44) return;
        RoomRow=int32(RowY/52);
        if (RoomRow==Endpoint) return;
        Key=EKeys::Enter;
    }
    // The room key also closes the panel. A key that moves the selection or may type in the address keeps that use.
    const bool bToggle=PryorsKeys::Is(EPryorsAction::TestZoneRoom,Key) && Key!=EKeys::Enter && Key!=EKeys::Tab &&
        Key!=EKeys::Up && Key!=EKeys::Down && (RoomRow!=Endpoint || Key==EKeys::F4);
    if (Key==EKeys::Escape || bToggle || (Key==EKeys::Enter && RoomRow==Back))
    {
        bRoomOpen=bShowMouseCursor=false;
        FlushPressedKeys();
        SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
        return;
    }
    if (Key==EKeys::Down || Key==EKeys::Tab || Key==EKeys::Up)
    {
        RoomRow=(RoomRow+(Key==EKeys::Up ? Count-1 : 1))%Count;
        PryorsSfx::MenuCue(this,false);
        return;
    }
    if (RoomRow==Endpoint && Key!=EKeys::Enter)
    {
        RoomStatus.Reset();
        if (Key==EKeys::BackSpace && !RoomAddress.IsEmpty()) RoomAddress.LeftChopInline(1);
        if (Key==EKeys::Delete) RoomAddress.Reset();
        if (Key==EKeys::V && FSlateApplication::Get().GetModifierKeys().IsControlDown())
        {
            FString Pasted;
            FPlatformApplicationMisc::ClipboardPaste(Pasted);
            Pasted.TrimStartAndEndInline();
            RoomAddress=Pasted.Len()<=21 ? Pasted : FString();
        }
        const FKey Digits[]={EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
        const FKey Pad[]={EKeys::NumPadZero,EKeys::NumPadOne,EKeys::NumPadTwo,EKeys::NumPadThree,EKeys::NumPadFour,EKeys::NumPadFive,EKeys::NumPadSix,EKeys::NumPadSeven,EKeys::NumPadEight,EKeys::NumPadNine};
        if (RoomAddress.Len()<21)
        {
            for (int32 I=0;I<10;++I) if (Key==Digits[I] || Key==Pad[I]) RoomAddress.AppendChar('0'+I);
            if ((Key==EKeys::Period && !FSlateApplication::Get().GetModifierKeys().IsShiftDown()) || Key==EKeys::Decimal) RoomAddress.AppendChar('.');
            if (Key==EKeys::Semicolon || (Key==EKeys::Period && FSlateApplication::Get().GetModifierKeys().IsShiftDown())) RoomAddress.AppendChar(':');
        }
        return;
    }
    if (Key!=EKeys::Enter) return;
    if (RoomRow==Endpoint) { RoomRow=Join; return; }
    if (RoomRow==Join)
    {
        if (!RoomAddress.Contains(TEXT(":"))) RoomAddress+=TEXT(":7777");
        if (!ValidEndpoint(RoomAddress))
        {
            RoomStatus=TEXT("Use the IPv4 address of whoever created the room, such as 100.64.0.10:7777.");
            RoomRow=Endpoint;
            return;
        }
        PryorsAlpha::SaveAddress(RoomAddress);
    }
    RoomInput(EKeys::Escape);
    Link->bAlpha=!bFFA;
    Link->Notice.Reset();
    PryorsSfx::MenuCue(this,true);
    if (bFFA)
    {
        if (RoomRow==Create)
            UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/FFA"),true,TEXT("listen?Profile=1?Kit"));
        else
            ClientTravel(RoomAddress+TEXT("?FFARoom?PryorsName=")+GetGameInstance()->GetSubsystem<UPryorsGuild>()->TravelName(),TRAVEL_Absolute);
        return;
    }
    FString Loadout;
    if (RoomKit!=INDEX_NONE) Loadout+=FString::Printf(TEXT("?TestKit=%d"),RoomKit);
    if (RoomRow==Create)
        UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/TestZone"),true,FString(PryorsAlpha::Room)+Loadout);
    else
        ClientTravel(RoomAddress+Loadout+TEXT("?Alpha?PryorsName=")+GetGameInstance()->GetSubsystem<UPryorsGuild>()->TravelName(),TRAVEL_Absolute);
}
