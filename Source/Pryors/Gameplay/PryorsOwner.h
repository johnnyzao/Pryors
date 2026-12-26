#pragma once

#include "PryorsOwnerDrive.h"

class AActor;
class APryorsCharacter;
class UAudioComponent;
class UWorld;
struct FPryorsGuards;
namespace PryorsRaidRules { struct FRaid; }

// The owner of the plot under trial raid: siren from the phone, the car on loan and the way back, once per raid.
struct FPryorsOwner
{
    enum class EState : uint8 { Away, Driving, Here, Down };
    // Metres from the walls of the plot, approved by the player on 2026-12-24. The seconds are a study value.
    static constexpr double SirenReach=300, SirenSeconds=60, SirenAfter=2;
    static float SirenGain(double Outside,bool bUnder);

    void Begin(int32 Kind,int32 Plot,const FTransform& Frame);
    void Tick(UWorld& World,PryorsRaidRules::FRaid& Raid,FPryorsGuards& Guards,const APryorsCharacter& Raider,bool bHidden,float Dt);
    void Clear(UWorld& World);
    EState State=EState::Away;
    // The gate was opened by its owner, not by the raiders.
    bool bOwnGate=false;

private:
    void Siren(UWorld& World,const PryorsRaidRules::FRaid& Raid,const FVector& Ears,bool bHidden);
    void Drive(UWorld& World,PryorsRaidRules::FRaid& Raid,FPryorsGuards& Guards,const APryorsCharacter& Raider,bool bHidden,float Dt);

    FPryorsOwnerDrive Way;
    FTransform Plot;
    int32 Home=0;
    double Clock=0,Held=0,Far=0;
    float Rate=1;
    TWeakObjectPtr<AActor> Car;
    TWeakObjectPtr<UAudioComponent> Wail,Motor;
};
