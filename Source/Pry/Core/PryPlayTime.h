#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineBaseTypes.h"
#include "PryPlayTimeCounter.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PryPlayTime.generated.h"

UCLASS()
class UPryPlayTime : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
    FString DisplayTotal() const;

private:
    void OnWorldTick(UWorld* World,ELevelTick TickType,float DeltaSeconds);
    void OnWorldExit(UWorld* World);
    void Checkpoint();

    bool bIsolatedProbe=false;
    FString FilePath;
    FString MutexName;
    TWeakObjectPtr<UWorld> PlayedWorld;
    PryPlayTime::FCounter Counter;
    int64 SavedMilliseconds=0;
    double LastWorldTime=0.;
    double RetryAfter=0.;
};
