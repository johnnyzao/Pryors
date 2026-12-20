#include "PryorsHomeMode.h"
#include "PryorsAlpha.h"
#include "PryorsMenu.h"
#include "PryorsSfx.h"
#include "PryorsCity.h"
#include "PryorsCar.h"
#include "PryorsGallery.h"
#include "../Commerce/PryorsSCOutfits.h"
#include "PryorsConnection.h"
#include "PryorsGuild.h"
#include "Engine/GameInstance.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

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
    bool ValidEndpoint(const FString& Value)
    {
        FString Host,Port;
        if (!Value.Split(TEXT(":"),&Host,&Port) || Port.IsEmpty() || Port.Len()>5) return false;
        for (TCHAR C : Port) if (!FChar::IsDigit(C)) return false;
        const int32 Number=FCString::Atoi(*Port);
        if (Number<1 || Number>65535) return false;
        TArray<FString> Parts;
        Host.ParseIntoArray(Parts,TEXT("."),false);
        if (Parts.Num()!=4) return false;
        for (const FString& Part : Parts)
        {
            if (Part.IsEmpty() || Part.Len()>3 || FCString::Atoi(*Part)>255) return false;
            for (TCHAR C : Part) if (!FChar::IsDigit(C)) return false;
        }
        return true;
    }
}

bool PryorsCity::FBase::Load()
{
    *this={};
    if (!IFileManager::Get().FileExists(*VaultFile())) return true;
    FString Data;
    if (!FFileHelper::LoadFileToString(Data,*VaultFile())) return false;
    return Decode(Data);
}

bool PryorsCity::FBase::Decode(const FString& Data)
{
    *this={};
    if (Data.Len()>130) return false;
    TArray<FString> Values;
    Data.ParseIntoArray(Values,TEXT(","),false);
    if (Values.Num()!=4 && Values.Num()!=9 && Values.Num()!=10) return false;
    FBase Next;
    int32* Fields[]={&Next.Credits,&Next.Hauls,&Next.Arrests,&Next.Deliveries,&Next.Owned,&Next.Pack,&Next.Vest};
    for (int32 I=0;I<Values.Num();++I)
    {
        if (Values[I].IsEmpty() || Values[I].Len()>(I<7 ? 10 : 11)) return false;
        for (const TCHAR C : Values[I]) if (C<'0' || C>'9') return false;
        const int64 V=FCString::Atoi64(*Values[I]);
        if (I<7)
        {
            if (V>PryorsTrade::Limit) return false;
            *Fields[I]=int32(V);
        }
        else if (I==9)
        {
            if (V>PryorsTrade::Limit) return false;
            Next.TableCash=int32(V);
        }
        else (I==7 ? Next.Carry : Next.Reserve)=uint64(V);
    }
    if (!Next.Check()) return false;
    *this=Next;
    return true;
}

FString PryorsCity::FBase::Encode() const
{
    FString Data=FString::Printf(TEXT("%d,%d,%d,%d"),Credits,Hauls,Arrests,Deliveries);
    if (Owned || Carry || Reserve || TableCash)
        Data+=FString::Printf(TEXT(",%d,%d,%d,%llu,%llu"),Owned,Pack,Vest,
            static_cast<unsigned long long>(Carry),static_cast<unsigned long long>(Reserve));
    if (TableCash) Data+=FString::Printf(TEXT(",%d"),TableCash);
    return Data;
}

bool PryorsCity::FBase::Save() const
{
    if (!Check()) return false;
    const FString Path=VaultFile(),Temp=Path+TEXT(".tmp");
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(Path),true);
    const FString Data=Encode();
    return FFileHelper::SaveStringToFile(Data,*Temp) && IFileManager::Get().Move(*Path,*Temp,true);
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

void APryorsGallery::OpenMap()
{
    if (!MapTerrain || !MapFog)
    {
        UTexture2D* Terrain=nullptr;
        UTexture2D* Fog=nullptr;
        PryorsWorldMap::Build(Terrain,Fog);
        MapTerrain=Terrain;
        MapFog=Fog;
    }
    PryorsWorldMap::Open(WorldMap);
    bMap=true;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_MAPA open"));
}

void APryorsGallery::MapResult(PryorsWorldMap::EResult Result)
{
    switch (Result)
    {
    case PryorsWorldMap::EResult::Close:
        bMap=false;
        break;
    case PryorsWorldMap::EResult::EnterBay:
        // O mesmo arranque que o antigo «Jogar Bahia»: solo, último perfil e último carro da garagem.
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MAPA enter=bay"));
        GarageCarIndex=APryorsCar::GarageSelection(GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCar);
        BaseRow=3;
        BaseAction(EKeys::Enter);
        break;
    case PryorsWorldMap::EResult::EnterHome:
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MAPA enter=home"));
        APryorsHomeMode::Travel(this);
        break;
    default:
        break;
    }
}

void APryorsGallery::EnterBase()
{
    // A base ainda não tem lugar no mundo: no mapa é um terreno vazio e lá dentro mantém perfis, garagem e cofre.
    // Ao sair da base volta-se ao mapa.
    if (!bMap) OpenMap();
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
    if (!bBase || !APryorsCar::IsGarageCar(Variant)) return false;
    if (!GarageCar.IsValid() || !GarageCar->SelectFleetCar(Variant))
    {
        Status=TEXT("Could not load the car.");
        return false;
    }
    GarageCarIndex=Variant;
    GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastGarageCar=Variant;
    GarageFocus=Variant;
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
            constexpr int32 Count=APryorsCar::GarageCount;
            const int32 Step=Key==EKeys::Down ? 1 : -1;
            for (int32 I=0;I<Count;++I)
                if (APryorsCar::GarageCars[I]==GarageFocus)
                {
                    GarageFocus=APryorsCar::GarageCars[(I+Step+Count)%Count];
                    break;
                }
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
    auto* Link=GetGameInstance()->GetSubsystem<UPryorsConnection>();
    Link->bAlpha=false;
    Link->LastAddress=Address;
    Link->LastProfile=BaseProfile;
    if (BaseProfile>=0 && BaseProfile<PryorsSC::ProfessionCount)
        PryorsSC::Outfits().Rotate(static_cast<PryorsSC::EProfession>(BaseProfile));
    Link->Notice.Reset();
    const bool bAdmin=BaseRow==6;
    const FString Options=FString::Printf(TEXT("Profile=%d%s?PryorsName=%s"),BaseProfile,
        bAdmin ? TEXT("?Admin") : TEXT(""),*GetGameInstance()->GetSubsystem<UPryorsGuild>()->TravelName());
    if (BaseRow==5)
    {
        Status=TEXT("Connecting to the Bay…");
        ClientTravel(Address+TEXT("?")+Options+FString::Printf(TEXT("?Garagem=%d"),GarageCarIndex),TRAVEL_Absolute);
    }
    else UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Baia"),true,
        Options+FString::Printf(TEXT("?Garagem=%d"),GarageCarIndex));
}

void APryorsGallery::OpenAlpha()
{
    bMenuBootDone=true;
    bMap=bBase=false;
    bAlphaPage=true;
    AlphaRow=PryorsMenu::Create;
    Status.Reset();
    Address=PryorsAlpha::LoadAddress(GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastAddress);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_ALPHA page address=%s"),*Address);
}

void APryorsGallery::TypeAddress(const FString& Typed)
{
    Status.Reset();
    for (const TCHAR C : Typed)
        if (Address.Len()<21 && (FChar::IsDigit(C) || C=='.' || C==':')) Address.AppendChar(C);
}

void APryorsGallery::AlphaAction(FKey Key)
{
    using namespace PryorsMenu;
    if (Key==EKeys::Escape || (Key==EKeys::Enter && AlphaRow==Back))
    {
        bAlphaPage=false;
        MenuRow=Alpha;
        Status.Reset();
        return;
    }
    if (Key==EKeys::Down || Key==EKeys::Up)
    {
        AlphaRow=(AlphaRow+(Key==EKeys::Down ? 1 : AlphaCount-1))%AlphaCount;
        PryorsSfx::MenuCue(this,false);
        return;
    }
    if (Key==EKeys::BackSpace && AlphaRow==Endpoint && !Address.IsEmpty()) Address.LeftChopInline(1);
    if (Key!=EKeys::Enter) return;
    if (AlphaRow==Endpoint) { AlphaRow=Join; return; }
    auto* Link=GetGameInstance()->GetSubsystem<UPryorsConnection>();
    if (AlphaRow==Join)
    {
        if (!Address.Contains(TEXT(":"))) Address+=TEXT(":7777");
        if (!ValidEndpoint(Address))
        {
            Status=TEXT("Use the IPv4 address of whoever created the room, such as 100.64.0.10:7777.");
            AlphaRow=Endpoint;
            return;
        }
        PryorsAlpha::SaveAddress(Address);
    }
    Link->bAlpha=true;
    Link->Notice.Reset();
    PryorsSfx::MenuCue(this,true);
    if (AlphaRow==Create)
    {
        Status=TEXT("Opening the room…");
        UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Patio"),true,PryorsAlpha::Room);
    }
    else
    {
        Status=TEXT("Joining the room…");
        ClientTravel(Address+TEXT("?Alpha?PryorsName=")+GetGameInstance()->GetSubsystem<UPryorsGuild>()->TravelName(),TRAVEL_Absolute);
    }
}
