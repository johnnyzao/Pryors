#pragma once

#include "CoreMinimal.h"
#include "PryorsGameMode.h"
#include "PryorsLobbyMode.generated.h"

// Standalone drive-in for private missions.
UCLASS()
class APryorsLobbyMode : public APryorsGameMode
{
    GENERATED_BODY()
public:
    static void Travel(UObject* Context);
    virtual void InitGameState() override;
    virtual void BeginPlay() override;
    virtual void RestartPlayer(AController* Player) override;
    virtual void ResetRunner(APryorsCharacter* Player,bool bNewLife=false) override;
    virtual void Eliminate(APryorsCharacter* Victim,bool bArrest=false) override;
    virtual void Fall(APryorsCharacter* Victim) override;
    virtual void Tick(float Dt) override;
    static bool AtShop(const APryorsCharacter& Player);
private:
    bool bFell=false;
};
