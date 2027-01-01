#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsDumpster.generated.h"

class APryorsCharacter;

UCLASS()
class APryorsDumpster : public AActor
{
    GENERATED_BODY()
    friend struct FHeistAudioTest;
public:
    APryorsDumpster();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static APryorsDumpster* Nearby(const APryorsCharacter& Player);
    void Use(APryorsCharacter& Player);
    static constexpr double Duration=2.4;
    static constexpr double ExitTime=1.;
    static constexpr double ExitRate=Duration/ExitTime;
    static constexpr double TravelTime(bool Enter) { return Enter ? Duration : ExitTime; }
    static double Phase(bool Enter,double Age)
    {
        return FMath::Clamp(Enter ? Age : Duration-Age*ExitRate,0.,Duration);
    }
    static double LidPitch(double T)
    {
        return 100.*FMath::SmoothStep(.55,.98,T)*(1.-FMath::SmoothStep(2.10,Duration,T));
    }
    FVector Passage(const FVector& Outside,double T) const;
private:
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Lid;
    UPROPERTY(ReplicatedUsing=OnRep_Lid) double OpenAt=-10.;
    UPROPERTY(Replicated) bool bLeaving=false;
    double LastLidAge=-1.;
    UFUNCTION() void OnRep_Lid();
};
