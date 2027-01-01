#pragma once

#include "CoreMinimal.h"

class UWorld;
class APawn;
enum class EPryorsFloor : uint8;
namespace PryorsRaidRules { struct FRaid; }
namespace PryorsCity { struct FBase; }

// The street of walled plots around the private base, in plain shapes and town surfaces.
// Centimetres, with the middle of the player's own plot at the origin and its gate towards +Y.
namespace PryorsNeighbourhood
{
    // Home of this player: phases 1 to 3 are 0 to 2, and 3 is the owner of the street. It counts from the next visit.
    // The one bought, unless the admin menu chose another to test it.
    int32 ResidenceChoice();
    int32 Chosen();
    bool OwnsStreet();
    void Choose(int32 Kind);
    void Forget();
    // A confirmed lease includes the first house.
    bool Owned();
    bool Vacant(int32 Index);
    // Numbered plots, starting at one. Only the standalone base offers leases.
    bool RentalAvailable(int32 Number);
    FTransform RentalSign(int32 Number);
    void HideBoardText(UWorld& World,bool bHidden);
    int32 ResidentIndex();
    int32 TrialIndex(int32 Index);
    void Build(UWorld& World);
    void FurnishStreet(UWorld& World);
    // Draws the security devices of the profile on the own plot, instead of the ones there before.
    void ShowDevices(UWorld& World);
    // The leaves of the outer doors of the own house, one bit for each open one. Share goes from shut to open.
    void ShowDoors(UWorld& World,uint32 Open);
    void TurnDoor(UWorld& World,int32 Door,double Share,bool bSolid);
    // A test plot, closed like its neighbours or with the inside of the house, and then its gate, doors and devices.
    void ShowRaid(UWorld& World,int32 Plot,bool bRaided);
    void ShowRaidWork(UWorld& World,const PryorsRaidRules::FRaid& Raid);
    // Every frame of a raid: how far the leaf of the gate went, from shut to open, and what the lights of its box say.
    // Blocked ones go out as Gone goes from 0 to 1.
    enum class EGateLamp : uint8 { Shut, Hacked, Blocked, Open, Hit, Miss };
    void TickGate(int32 Plot,EGateLamp Lamp,double Share,float Gone);
    // Grass of the open land around the viewer. Every frame, or all of it at once for a photograph.
    void TickGrass(UWorld& World,const FVector& Eye,bool bAll=false);
    // The car of the raiders on the lane, with the boot towards the gate. False while its model is still loading.
    // Boot is the middle of its rear, in metres of the plot.
    bool ShowRaidCar(UWorld& World,const PryorsRaidRules::FRaid& Raid,FVector& Boot,bool bWait=false);
    // A car drawn whole and solid, for whoever moves it. Its zero is the ground under its middle.
    class AActor* StandCar(UWorld& World,const TCHAR* Tag,int32 Variant,int32 Skin=0);
    // Middle of a plot on its own ground, with the gate towards +Y.
    FTransform PlotFrame(int32 Plot);
    // The device on the gate pillar, in the axes of the plot: its front is +X.
    FTransform GateDevice(int32 Kind);
    // Ground under feet in My Base, for the footsteps. Without a kind, the home of this visit.
    EPryorsFloor StepFloor(const FVector& Feet,int32 Kind=INDEX_NONE);
    // Feet on the lane, facing the own gate.
    FTransform Start();
    // Main way into the basement: the lift at the back of the container, and its frame in the axes of a plot.
    // Without a home, the one of this player, whose plot is the zero of the world.
    FVector Hatch();
    FTransform LiftFrame(int32 Kind=INDEX_NONE);
    // Second way out of the basement, in the yard, and where a player stands after using it.
    FVector Grate();
    FVector GrateStep();
    // Plate and box beside the own gate, computer and safe of the first house.
    FVector Gate();
    FVector GateBox();
    FVector Desk();
    // The side the computer looks to.
    FVector DeskFront();
    FVector SafeFront();
    FVector LockerFront();
    FVector Safe();
    // Middle of the row of lockers of the storage room.
    FVector Lockers();
    // The private wall rack faces +X in its own frame.
    FTransform KeyRack();
    bool CanUseKeyRack(const APawn& Pawn);
    void ShowKeys(UWorld& World,const PryorsCity::FBase& Account);
    // Height of the lowest ground of the street, in centimetres: the owner's yard stands above it.
    double Lowest();
    // Middle of the sign with the name of the street, and its turn. Read from outside the entrance.
    FTransform Sign();
    // Puts the name chosen by the owner on the sign.
    void ShowName(UWorld& World);
    // Moonlight, street lamps and lamps of the house, or daylight. Every visit starts by day.
    void SetNight(UWorld& World,bool bNight);
    bool IsNight(const UWorld& World);
}
