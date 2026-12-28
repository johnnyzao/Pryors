#pragma once
#include "CoreMinimal.h"
#include "PryorsBlockShop.h"

class APryorsGameMode;
class APryorsGameState;
class APryorsPlayerController;
class APryorsCharacter;
class APryorsCar;
namespace PryorsHUDCanvas { struct FHUDText; }

// Local Doca 09. The game state owns every run, including autonomous visits.
struct FPryorsBlock
{
    inline static const FVector Origin{0,36000,0};
    inline static const FVector Card=Origin+FVector(-1000,800,95);
    inline static const FVector Vault=Origin+FVector(1000,800,65);
    inline static const FVector Dispatch=Origin+FVector(-1650,1250,95);
    inline static const FVector Depot=Origin+FVector(1850,1250,95);
    inline static const FVector Ferry=Origin+FVector(2550,650,95);
    // TestZone targets keep the ids after the five street bots.
    static constexpr int32 LabFirst=6, LabLast=17;
    static constexpr double LabRoam=220;
    struct FAgent
    {
        TWeakObjectPtr<APryorsCharacter> Pawn;
        bool bParcel=false,bCard=false;
        int32 Cipher=0,Decoded=0;
        double NextReport=0,NextAction=0;
        FVector Goal=FVector::ZeroVector;
    };
    FAgent Agents[LabLast+1];
    // Run-over rig in the TestZone (PryorsRunOverRig.cpp), beside the entrance.
    // Shunt lane: your car, a parked car and someone standing just ahead of it.
    // Open lane: someone standing alone, level with the first. Offsets from Origin.
    static constexpr int32 RigFirst=LabLast+1, RigLast=LabLast+2;
    inline static const FVector RigStart{-9000,-3000,73};
    inline static const FVector RigParked{-5000,-3000,73};
    inline static const FVector RigOpen{0,-4200,0};
    inline static const FVector TargetAccess=Origin+FVector(-3250,3530,100);
    TWeakObjectPtr<APryorsCharacter> RigBots[RigLast-RigFirst+1];
    TWeakObjectPtr<APryorsCar> RigCars[2];
    double RigIdleAt=0;
    static FVector RigPost(int32 Id);
    void BuildRig(APryorsGameMode& GM);
    void ResetRig(APryorsGameMode& GM);
    bool HoldRig(APryorsCharacter& Bot);
    void TendRig(UWorld& World);
    // Furniture of the town, one piece spawned per frame. Each closes and refills when you walk away.
    TArray<TWeakObjectPtr<class APryorsFieldCache>> TownFurniture;
    void TendTown(APryorsGameMode& GM,const APryorsCharacter& Runner);
    FPryorsBlockShop Shop;
    // My Base: the kit, menu and cars of the TestZone without its town, bots and counters.
    bool bHome=false;
    // The lobby, together with bHome: the things of the player instead of the free kit, and no announcements.
    bool bLobby=false;
    TWeakObjectPtr<APryorsCar> Cars[3];
    double TrafficAt=0,PatrolAt=0,EnterAt=0,StepAt=0,NoticeUntil=0;
    bool bPaused=false,bCollision=false,bReady=false;
    bool bPracticeBuilt=false;
    float WalkAcceleration=2048.f;
    int32 Crashes=0,Falls=0,Arrests=0,Hauls=0,Deliveries=0,Reports=0;
    FString Bulletin;
    FVector Spawn(int32 Id) const;
    // Where an ordered car waits, 0 to 4.
    FTransform Bay(const UWorld& World,int32 Index) const;
    void Begin(APryorsGameMode& GM);
    int32 NextTarget=LabFirst;
    void BuildBots(APryorsGameMode& GM,bool bOneTarget=false);
    void EnsurePractice(APryorsGameMode& GM);
    void Reset(APryorsGameMode& GM,bool Cycle);
    void Traffic(APryorsGameMode& GM,bool Force);
    void Step(APryorsGameMode& GM);
    void Walk(APryorsCharacter& Bot);
    void Roam(APryorsCharacter& Bot);
    bool SquadFollow(APryorsCharacter& Bot);
    void Announce(UWorld* World,const FString& Line);
    void Reward(APryorsGameMode& GM,uint8 Profile);
    void ReportCrime(UWorld* World);
    void GoToTargets(APryorsPlayerController& PC);
    bool Input(APryorsPlayerController& PC,const FKey& Key);
    void Draw(const PryorsHUDCanvas::FHUDText& B,const APryorsPlayerController& PC,const APryorsCharacter& P,
              const APryorsGameState& GS,float Width,float Height) const;
    bool Aboard(FVector P) const
    {
        const FVector D=P-Ferry;
        return FMath::Abs(D.X)<300 && FMath::Abs(D.Y)<310 && FMath::Abs(D.Z)<60;
    }
};
