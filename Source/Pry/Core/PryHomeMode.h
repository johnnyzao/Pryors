#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "PryHomeMode.generated.h"

UCLASS()
class APryHomeMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    APryHomeMode();
    static void Travel(UObject* Context);
    virtual void InitGameState() override;
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
};
