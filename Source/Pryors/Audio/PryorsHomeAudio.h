#pragma once

#include "CoreMinimal.h"

class UAudioComponent;
class USoundWave;

// Sounds of My Base that are not of a player: wind, leaves and animals of the street, the lift and the doors of the house.
// Approved on 25 December 2026. Banks Assets/Shared/Audio/Ambience, Lift, Doors and Gate, with their levels and rules.
struct FPryorsHomeAudio
{
    enum EPlace : uint8 { Outside, House, Container, Underground };
    enum class ELift : uint8 { Button, DoorsShut, Start, Stop, DoorsOpen };

    // Every frame, only on the computer of the player.
    void Tick(UWorld& World,const FVector& Ears,bool bUnderground,float Dt);
    static void StartCity(AActor& Owner);
    static void Lift(UWorld& World,const FVector& At,ELift Cue);
    static void Door(UWorld& World,const FVector& At,bool bOpen);
    static UAudioComponent* GarageDoor(UWorld& World,const FVector& At,bool bOpen,float TravelSeconds);
    // The leaf of a gate, and its box when it locks for a minute.
    enum class EGate : uint8 { Run, Stop, Lock, Block };
    static UAudioComponent* Gate(UWorld& World,const FVector& At,EGate Cue);
    static EPlace PlaceOf(const FVector& Ears);

private:
    void Street(UWorld& World,const FVector& Ears,EPlace Now,bool bNight,float Dt);
    void UpdateShelter(EPlace Now,bool bNight,float Dt);
    void CityLoop(UWorld& World,int32 Slot,const FVector& At,float NearCm,float FarCm);
    void Animal(UWorld& World,const FVector& Ears,bool bNight);

    TWeakObjectPtr<UAudioComponent> Loops[3];
    TWeakObjectPtr<UAudioComponent> Bird;
    float BirdLevel=0,BirdPass=0;
    // Heard now: the loops, and the place around the player.
    float Levels[3]={}, Bed=1, Beasts=1, BedPass=20000, BeastPass=20000, Night=0;
    EPlace Place=Outside;
    float NextLook=0, NextAnimal=3;
    int32 LastKind=-1, LastTake[6]={-1,-1,-1,-1,-1,-1};
    bool bBegun=false, bWasNight=false;
};
