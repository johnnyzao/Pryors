#include "PryorsMapTravel.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsGuild.h"
#include "PryorsHomeMode.h"
#include "PryorsLoading.h"
#include "PryorsMaps.h"
#include "PryorsRoles.h"
#include "../Commerce/PryorsSCOutfits.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

bool PryorsMapTravel::ValidEndpoint(const FString& Value)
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

void PryorsMapTravel::Go(APlayerController& PC,const FTrip& Trip)
{
    auto* Game=PC.GetGameInstance();
    auto* Link=Game->GetSubsystem<UPryorsConnection>();
    Link->bAlpha=false;
    Link->LastProfile=Trip.Profile;
    if (Trip.Profile>=0 && Trip.Profile<PryorsSC::ProfessionCount)
        PryorsSC::Outfits().Rotate(static_cast<PryorsSC::EProfession>(Trip.Profile));
    Link->Notice.Reset();
    const int32 Coat=Trip.bDrive ? Trip.Coat : Link->LastGarageCoat;
    const int32 Skin=Trip.bDrive ? Trip.Skin : UPryorsConnection::CarSkin(Trip.Car);
    const FString Options=FString::Printf(TEXT("Profile=%d%s%s?PryorsName=%s?Garagem=%d?Coat=%d?Skin=%d"),Trip.Profile,
        Trip.bAdmin ? TEXT("?Admin") : TEXT(""),Trip.bDrive ? TEXT("?DriveCar") : TEXT(""),
        *Game->GetSubsystem<UPryorsGuild>()->TravelName(),Trip.Car,Coat,Skin);
    if (!Trip.Address.IsEmpty()) PC.ClientTravel(Trip.Address+TEXT("?")+Options,TRAVEL_Absolute);
    else UGameplayStatics::OpenLevel(&PC,Trip.Level.IsEmpty() ? FName(PryorsMaps::TwinPath) : FName(*Trip.Level),true,Options);
}

void PryorsMapTravel::Carry(APlayerController& PC,const PryorsWorldMap::FMap& Map,PryorsWorldMap::EResult Result,int32 Profile,
    TFunction<PryorsWorldMap::FMap*()> Live)
{
    using PryorsWorldMap::EResult;
    auto* Link=PC.GetGameInstance()->GetSubsystem<UPryorsConnection>();
    switch (Result)
    {
    case EResult::EnterTwin:
    case EResult::EnterMarina:
    {
        const bool bTwin=Result==EResult::EnterTwin;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MAP enter=%s"),bTwin ? TEXT("portogaia") : TEXT("marina"));
        FTrip Trip;
        Trip.Level=bTwin ? PryorsMaps::TwinPath : PryorsMaps::MarinaPath;
        Trip.Address=Map.Address;
        Trip.Car=APryorsCar::GarageSelection(Link->LastGarageCar);
        if (const auto* Runner=Cast<APryorsCharacter>(PC.GetPawn()))
            for (TActorIterator<APryorsCar> It(PC.GetWorld());It;++It)
                if (It->Driver==Runner)
                {
                    Trip.bDrive=true;
                    Trip.Car=It->FleetIndex();
                    Trip.Coat=It->CoatIndex();
                    Trip.Skin=It->SkinIndex();
                    break;
                }
        if (Trip.Address.IsEmpty())
        {
            // Whoever joined at the ticket booth of the lobby goes on duty this one time.
            const bool bDuty=PryorsRoles::Enlisted();
            Trip.Profile=bDuty ? int32(PryorsCity::Police) : Profile;
            Go(PC,Trip);
            if (bDuty) PryorsRoles::SetEnlisted(false);
            Link->LastProfile=Profile;
        }
        else
        {
            // On the server that the service chose, always as a thief. The address stays out of the pages that show one.
            Trip.Profile=PryorsCity::Thief;
            Link->City=Map.Entering;
            Go(PC,Trip);
        }
        break;
    }
    case EResult::Find:
        PC.GetGameInstance()->GetSubsystem<UPryorsGuild>()->FindCity(Map.Focus==PryorsWorldMap::Twin ? TEXT("portogaia") : TEXT("marina"),
            [Live=MoveTemp(Live),Asked=Map.Asked](const FString& Server,const FString& Code)
        {
            auto* Open=Live();
            if (!Open) return;
            if (ValidEndpoint(Server)) PryorsWorldMap::Found(*Open,Asked,Server);
            else PryorsWorldMap::Failed(*Open,Asked,Code==TEXT("city_full") ? TEXT("The city is full") :
                Code==TEXT("city_version") ? TEXT("Update the game to enter") :
                Code==TEXT("in_match") ? TEXT("Your last match is still closing") : TEXT("The city is not answering"));
        });
        break;
    case EResult::EnterHome:
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MAP enter=home"));
        APryorsHomeMode::Travel(&PC);
        break;
    case EResult::EnterFFA:
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MAP enter=ffa"));
        UGameplayStatics::OpenLevel(&PC,TEXT("/Game/Pryors/Maps/FFA"),true,TEXT("listen?Profile=1?Kit"));
        break;
    case EResult::EnterTestZone:
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK menu=1"));
        PryorsLoading::Going(PryorsLoading::EPlace::TestZone);
        UGameplayStatics::OpenLevel(&PC,TEXT("/Game/Pryors/Maps/TestZone"),true,TEXT("Admin?Parque?Profile=1?Kit"));
        break;
    default:
        break;
    }
}
