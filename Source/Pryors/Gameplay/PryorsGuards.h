#pragma once

#include "PryorsGuardRules.h"

class APryorsCharacter;
class UWorld;
namespace PryorsRaidRules { struct FRaid; }

// The guards of the plot under raid. They only exist in the world while a stranger is close or the gate is open.
struct FPryorsGuards
{
    // Who is guarding. Outside the world only this is kept.
    struct FGuard
    {
        TWeakObjectPtr<APryorsCharacter> Body;
        int32 Health=100,Armor=100,Stop=0,Plates=PryorsGuardRules::Plates;
        bool bDown=false,bFight=false,bSees=false,bOwner=false;
        // Known counts what the others say. Seen and tracking are with their own eyes.
        double Doubt=0,SeenAt=-99,KnownAt=-99,TrackAt=0,HeardAt=-99,FireAt=0,RestUntil=0,LookAt=0,WayAt=0,HurtAt=-10,ShotAt=-99;
        // A fight: run to cover, wait behind it, come out to shoot. Open is moving from side to side without cover.
        enum class EStep : uint8 { Open, Run, Hide, Peek } Step=EStep::Open;
        double StepUntil=0,CoverAt=0,SideUntil=0,PlateUntil=0;
        int32 Burst=0;
        float Side=1;
        // Low cover is shot over. From behind anything taller, a step to the side.
        bool bLow=false;
        FVector2D Cover=FVector2D::ZeroVector,Peek=FVector2D::ZeroVector;
        FVector2D Last=FVector2D::ZeroVector,Goal=FVector2D::ZeroVector;
        TArray<FVector2D> Way;
    };

    // Home is the plot of the player: no strangers.
    void Begin(int32 Phase,const FTransform& Plot,bool bHome=false);
    // Only the rounds, for the plot of the player. Posts are the ones taken, as bits.
    void Patrol(UWorld& World,uint32 Posts,double Now,uint32 OpenDoors);
    // Raider out of sight means under the ground.
    void Tick(UWorld& World,PryorsRaidRules::FRaid& Raid,APryorsCharacter& Raider,bool bHidden,float Dt);
    void Clear();
    // Somebody ran out of health. False when it is not one of the guards.
    bool Fell(APryorsCharacter& Body);
    int32 Down() const;
    // The owner of the plot, on foot from the car, in metres of the plot. Walk is the way up to the gate.
    void Arrive(UWorld& World,const FVector& At,const FVector& Facing,const TArray<FVector2D>& Walk);
    bool OwnerDown() const;
    TArray<FGuard> List;

private:
    void Wake(UWorld& World,int32 Index);
    void Spawn(UWorld& World,int32 Index,const FVector& Feet,const FRotator& Facing);
    void Search(PryorsRaidRules::FRaid& Raid,FGuard& Guard,bool bHidden,float Dt);
    void Unlock(PryorsRaidRules::FRaid& Raid,const FGuard& Guard) const;
    void Sleep(FGuard& Guard);
    void Stroll(FGuard& Guard,double Now);
    void Think(UWorld& World,PryorsRaidRules::FRaid& Raid,APryorsCharacter& Raider,FGuard& Guard,bool bHidden,float Dt);
    void Fight(UWorld& World,const APryorsCharacter& Raider,FGuard& Guard,double Now,float Dt);
    bool TakeCover(UWorld& World,const APryorsCharacter& Raider,FGuard& Guard,double Now);
    void Shoot(const APryorsCharacter& Raider,FGuard& Guard,double Now);
    void Tell(const FGuard& From,double Now,bool bStart);
    void Calm(FGuard& Guard);
    void Walk(FGuard& Guard,const FVector2D& To,float Pace,double Now,bool bTurn);
    FVector2D Metres(const FVector& At) const;

    // Whole has every door open: the owner carries the key.
    PryorsGuardRules::FGround Ground,Whole;
    TArray<FVector2D> Approach;
    // Where the raider was at the last warning.
    FVector2D Clue=FVector2D::ZeroVector;
    int32 Told=0;
    FTransform Frame;
    int32 Kind=0;
    uint32 Doors=0;
    double ShotAge=99,NextWake=0;
};
