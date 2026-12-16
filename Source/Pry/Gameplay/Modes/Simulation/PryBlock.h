#pragma once
#include "CoreMinimal.h"
#include "PryBlockShop.h"

class APryGameMode;
class APryGameState;
class APryPlayerController;
class APryCharacter;
class APryCar;
namespace PryHUDCanvas { struct FClay; }

// Local Doca 09. The game state owns every run, including autonomous visits.
struct FPryBlock
{
    inline static const FVector Origin{0,36000,0};
    inline static const FVector Card=Origin+FVector(-1000,800,95);
    inline static const FVector Vault=Origin+FVector(1000,800,65);
    inline static const FVector Dispatch=Origin+FVector(-1650,1250,95);
    inline static const FVector Depot=Origin+FVector(1850,1250,95);
    inline static const FVector Ferry=Origin+FVector(2550,650,95);
    // Pátio da Foz targets keep the ids after the five street bots.
    static constexpr int32 LabFirst=6, LabLast=17;
    static constexpr double LabRoam=220;
    struct FAgent
    {
        TWeakObjectPtr<APryCharacter> Pawn;
        bool bParcel=false,bCard=false;
        int32 Cipher=0,Decoded=0;
        double NextReport=0,NextAction=0;
        FVector Goal=FVector::ZeroVector;
    };
    FAgent Agents[LabLast+1];
    FPryBlockShop Shop;
    TWeakObjectPtr<APryCar> Cars[3];
    double TrafficAt=0,PatrolAt=0,EnterAt=0,StepAt=0,NoticeUntil=0;
    bool bPaused=false,bCollision=false,bReady=false;
    float WalkAcceleration=2048.f;
    int32 Crashes=0,Falls=0,Arrests=0,Hauls=0,Deliveries=0,Reports=0;
    FString Bulletin;
    FVector Spawn(int32 Id) const;
    void Begin(APryGameMode& GM);
    void Reset(APryGameMode& GM,bool Cycle);
    void Traffic(APryGameMode& GM,bool Force);
    void Step(APryGameMode& GM);
    void Walk(APryCharacter& Bot);
    void Roam(APryCharacter& Bot);
    void Announce(UWorld* World,const FString& Line);
    void Reward(APryGameMode& GM,uint8 Profile);
    void ReportCrime(UWorld* World);
    bool Input(APryPlayerController& PC,const FKey& Key);
    void Draw(const PryHUDCanvas::FClay& B,const APryPlayerController& PC,const APryCharacter& P,
              const APryGameState& GS,float Width,float Height) const;
    bool Aboard(FVector P) const
    {
        const FVector D=P-Ferry;
        return FMath::Abs(D.X)<300 && FMath::Abs(D.Y)<310 && FMath::Abs(D.Z)<60;
    }
};
