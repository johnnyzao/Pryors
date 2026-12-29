#pragma once

#include "CoreMinimal.h"
#include "Heists/PoliceDispatch.h"

class APryorsCharacter;
class APryorsGameMode;
class APryorsPlayerState;

// Owned by the city game mode. Only the normal character and player state replicate.
struct FPryorsPatrol
{
    void Tick(APryorsGameMode& Game,float Dt);
    bool Report(APryorsGameMode& Game,const FVector& Point,int32 Site,int32 Suspect);
    void CloseSite(APryorsGameMode& Game,int32 Site);
    void CloseSuspect(APryorsGameMode& Game,int32 Suspect);
    bool IsOfficer(const APryorsCharacter& Runner) const;
    APryorsCharacter* Officer(int32 Index) const;

#if !UE_BUILD_SHIPPING
    int32 Phase(int32 Index) const;
    FVector Goal(int32 Index) const;
#endif

private:
    enum class ETask : uint8 { Round, Report, Pursuit, Search };
    struct FUnit
    {
        TWeakObjectPtr<APryorsCharacter> Pawn;
        TWeakObjectPtr<APryorsPlayerState> Identity;
        BayHeists::PoliceDispatch Dispatch;
        FVector Report=FVector::ZeroVector;
        double ReportUntil=0;
        // Dispatch uses the same expiry and priority rules as a human officer.
        // A changed call wakes the unit instead of publishing a map marker.
        bool HasAuthority() const;
        void ForceNetUpdate() { LookAt=0; }

        ETask Task=ETask::Round;
        int32 Stop=1,Side=1,Following=INDEX_NONE;
        FVector LastSeen=FVector::ZeroVector,Destination=FVector::ZeroVector,Steering=FVector::ZeroVector;
        double SearchUntil=0,LookAt=0,RetryAt=0;
    };
    static constexpr int32 Count=4;
    FUnit Units[Count];
    bool bStarted=false,bEnabled=false,bPorto=false;
    double NextSpawn=0;
    void Spawn(APryorsGameMode& Game,int32 Index);
    void Decide(APryorsGameMode& Game,int32 Index,double Now);
};
