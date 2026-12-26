#pragma once

#include "CoreMinimal.h"
#include "PryorsGameMode.h"
#include "PryorsHardcoreMode.generated.h"

class APryorsCharacter;
class APryorsPlayerController;

// A local, isolated mission on the TestZone city block. The player brings the
// saved home kit and keeps it only if they extract alive.
UCLASS()
class APryorsHardcoreMode final : public APryorsGameMode
{
    GENERATED_BODY()
public:
    static void Launch(UObject* Context,int32 MissionId);
    static int32 NextMission();
    int32 Courier() const { return bTargetRecovered ? 0 : TargetBot; }

    virtual void InitGameState() override;
    virtual void BeginPlay() override;
    virtual void PostLogin(APlayerController* NewPlayer) override;
    virtual void RestartPlayer(AController* NewPlayer) override;
    virtual void Eliminate(APryorsCharacter* Victim,bool bArrest=false) override;
    virtual void Tick(float DeltaSeconds) override;
    void Confirmed(const APryorsCharacter& Victim,const APryorsCharacter& Killer);

private:
    void ReturnToLobby(bool bFailed);
    int32 MissionId=0;
    int32 TargetBot=0;
    double RetryAt=0;
    bool bTargetRecovered=false;
    bool bReturned=false;
};
