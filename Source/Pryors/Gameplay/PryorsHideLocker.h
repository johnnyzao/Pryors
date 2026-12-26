#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsHideLocker.generated.h"

UCLASS()
class APryorsHideLocker : public AActor
{
    GENERATED_BODY()
public:
    APryorsHideLocker();
    static FVector Place();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Door;
    UPROPERTY(ReplicatedUsing=OnRep_Open) double OpenAt=-10;
    UFUNCTION() void OnRep_Open();
    void Swing(double Delay=0.);
    static constexpr double ExitTime=.45, DrawTime=.20;
    static constexpr double Travel=.76, Approach=.135, Passage=ExitTime;
    static constexpr double PullTravel=Passage-Approach;
    double DoorDuration() const { return bPull ? PullTravel : Travel; }
    static double Angle(double Age,bool Pull)
    {
        // Keep the opening arc under the palm. Only the return swing speeds up.
        const double Open=FMath::SmoothStep(0.,.20,Age);
        const double Close=Pull ? FMath::SmoothStep(0.,.095,PullTravel-Age) :
            FMath::SmoothStep(0.,.20,Travel-Age);
        return -98.*FMath::Min(Open,Close);
    }
private:
    UPROPERTY(Replicated) bool bPull=false;
    bool bOpeningCue=false;
    bool bClosingCue=false;
    void PlayContact(bool Opening);
};
