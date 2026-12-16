#pragma once
#include "CoreMinimal.h"
#include "PryorsBlockShop.h"

class APryorsGameMode;
class APryorsGameState;
class APryorsPlayerController;
class APryorsCharacter;
class APryorsCar;
namespace PryorsHUDCanvas { struct FClay; }

// Local Doca 09. The game state owns every run, including autonomous visits.
struct FPryorsBlock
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
        TWeakObjectPtr<APryorsCharacter> Pawn;
        bool bParcel=false,bCard=false;
        int32 Cipher=0,Decoded=0;
        double NextReport=0,NextAction=0;
        FVector Goal=FVector::ZeroVector;
    };
    FAgent Agents[LabLast+1];
    FPryorsBlockShop Shop;
    TWeakObjectPtr<APryorsCar> Cars[3];
    double TrafficAt=0,PatrolAt=0,EnterAt=0,StepAt=0,NoticeUntil=0;
    bool bPaused=false,bCollision=false,bReady=false;
    float WalkAcceleration=2048.f;
    int32 Crashes=0,Falls=0,Arrests=0,Hauls=0,Deliveries=0,Reports=0;
    FString Bulletin;
    FVector Spawn(int32 Id) const;
    void Begin(APryorsGameMode& GM);
    void Reset(APryorsGameMode& GM,bool Cycle);
    void Traffic(APryorsGameMode& GM,bool Force);
    void Step(APryorsGameMode& GM);
    void Walk(APryorsCharacter& Bot);
    void Roam(APryorsCharacter& Bot);
    void Announce(UWorld* World,const FString& Line);
    void Reward(APryorsGameMode& GM,uint8 Profile);
    void ReportCrime(UWorld* World);
    bool Input(APryorsPlayerController& PC,const FKey& Key);
    void Draw(const PryorsHUDCanvas::FClay& B,const APryorsPlayerController& PC,const APryorsCharacter& P,
              const APryorsGameState& GS,float Width,float Height) const;
    bool Aboard(FVector P) const
    {
        const FVector D=P-Ferry;
        return FMath::Abs(D.X)<300 && FMath::Abs(D.Y)<310 && FMath::Abs(D.Z)<60;
    }
};
