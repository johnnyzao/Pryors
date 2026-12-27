#pragma once
#include "CoreMinimal.h"

class UAudioComponent;

namespace PlacesPhone
{
    UAudioComponent* Play(UWorld& World,int32 Id,const FVector& At,float Gain,float NearCm=120.f,float FarCm=2000.f);
    UAudioComponent* Fixed(AActor& Owner,int32 Id,const FVector& At,float Gain,float NearCm,float FarCm);
    void Scatter(AActor& Owner,int32 Id,const FVector& At);
    void Lobby(AActor& Owner);
    bool Phone(AActor& Owner,const TCHAR* Cue,const FVector& At,float Gain);
}
