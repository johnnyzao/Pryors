#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "PryorsHomeMode.generated.h"

UCLASS()
class APryorsHomeMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    APryorsHomeMode();
    static void Travel(UObject* Context);
    virtual void InitGameState() override;
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
};
