#pragma once

#include "CoreMinimal.h"

class AActor;
class UAudioComponent;
class USceneComponent;

// Local playback only. The gameplay owner decides who can receive each cue.
namespace LotFourAudio
{
    enum ECue : uint8
    {
        Mark=1, Danger, AidStart, AidFinish, CarHorn, BikeHorn, Paint, Wrench,
        Fire, Stand, Fall, HaulerOpen, HaulerClose, GoliathOpen, GoliathClose, PoliceSiren
    };
    void Ping(AActor& Listener,int32 Event,const FVector& Point);
    void Play(AActor& Owner,int32 Event,const FVector& Location);
    UAudioComponent* Loop(USceneComponent& Parent,int32 Event,const FVector& RelativeLocation);
    void Stop(UAudioComponent* Component);
}
