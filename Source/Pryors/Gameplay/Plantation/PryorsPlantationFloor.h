#pragma once

#include "CoreMinimal.h"
#include "PryorsHomeDoors.h"
#include "PryorsPlantationStations.h"
#include "PryorsPlantationPanel.h"
#include "PryorsHomePanel.h"
#include "PryorsStreetName.h"
#include "PryorsLift.h"

class AHUD;
class APryorsPlayerController;
class UCanvas;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;

// Owned by the private HomeMode. No persistent references across level travel.
struct FPryorsPlantationFloor
{
    void Tick(APryorsPlayerController& PC,float Dt);
    void Draw(AHUD& HUD,UCanvas& Canvas,APryorsPlayerController& PC);
    bool Contains(FVector Position) const;
    bool Modal() const { return Panel.IsOpen() || Home.IsOpen() || Passage>0.f || PryorsStreetName::IsOpen(); }
    void Use() { bUse=true; }
    // Something of the house or of the plantation takes the use key now.
    bool HasFocus() const { return Focus.Station!=PryorsPlantation::EStation::None; }
    // Down into the plantation of somebody else, and up again. Both ends in the world: the frame of the lift, and beside the grate.
    // Grate: feet of whoever comes out. Turn: how the plot stands in the world, in degrees.
    struct FGuest { PryorsPlantation::State Plantation; FTransform Lift; FVector Grate=FVector::ZeroVector; double Turn=0; };
    void Visit(APryorsPlayerController& PC,const FGuest& Other,bool bByLadder);
    void Climb(APryorsPlayerController& PC,bool bByLadder);
    // Under the ground, and not still in the first part of the way down.
    bool Visiting() const { return Guest.IsSet() && Room.IsValid() && (!Riding() || bUnder); }
    // Inside a cabin that waits with its doors open. Only there its button does something.
    bool Aboard(const APawn& Body,const FTransform& Lift) const { return !Riding() && APryorsLift::Aboard(Lift,Body.GetActorLocation()); }
    bool Riding() const { return Ride>=0; }
    // The cabin the player rides in is the one below.
    bool Under() const { return bUnder; }
    void Show(const PryorsPlantation::State& Plantation) { if (Guest) Guest->Plantation=Plantation; }
    const FPryorsHomeDoors& HouseDoors() const { return Leaves; }
    const PryorsPlantation::FStations& Places() const { return Layout; }

private:
    friend struct FPlacesPhoneTest;
    friend struct FPryorsHomeKitProbe;
    friend struct FPryorsKeyRackProbe;
    PryorsPlantation::FStations Layout;
    PryorsPlantation::FFocus Focus;
    FPryorsHomeDoors Leaves;
    FPryorsPlantationPanel Panel;
    FPryorsHomePanel Home;
    TOptional<FGuest> Guest;
    bool bUse=false,bReady=false,bReported=false,bDescending=false,bUnder=false;
    float Passage=0;
    // Seconds since the button of the lift was pressed. Negative when it stands.
    float Ride=-1;
    bool bRideDown=false;
    TWeakObjectPtr<APryorsLift> Above,Below;
    TWeakObjectPtr<class UExponentialHeightFogComponent> Haze;
    // Last problem of the save that was announced.
    const TCHAR* Warned=TEXT("");
    PryorsPlantation::Time LastRead=-1;
    TWeakObjectPtr<AActor> Entrance,Room,Fixtures,Stock;
    TWeakObjectPtr<UInstancedStaticMeshComponent> Plants[6];
    TArray<TWeakObjectPtr<UStaticMeshComponent>> Rotors;
    int32 Structure=-1;
    uint64 Stages=MAX_uint64;
    int Stored[9]{},OnBench=-1,Fill=-1;

    void BuildEntrance(UWorld& World);
    void BuildRoom(UWorld& World);
    void LeaveRoom();
    void Refresh(UWorld& World,const PryorsPlantation::State& Plantation);
    // The ladder, behind a black screen. The lift is seen all the way.
    void Pass(APryorsPlayerController& PC,bool bDown);
    void StartRide(APryorsPlayerController& PC,bool bDown);
    void TickRide(APryorsPlayerController& PC,float Dt);
    void Transition(APryorsPlayerController& PC,float Dt);
    void Interact(APryorsPlayerController& PC,PryorsPlantation::Store& Plantation,PryorsPlantation::Time Now);
};
