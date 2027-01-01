#pragma once

#include "CoreMinimal.h"
#include "PryorsGameMode.h"
#include "PryorsHomePanel.h"
#include "PryorsBetTables.h"
#include "PryorsYardGames.h"
#include "PryorsLobbyMode.generated.h"

class AHUD;
class APryorsCar;
class APryorsPlayerController;
class UCanvas;
namespace PryorsHUDCanvas { struct FHUDText; }

// The Matiné: a closed drive-in cinema where players walk around between the basement and the city.
// The HUD of a match and a copy of the things of the player, but nobody shoots or gets hurt. Leaving the yard on any side opens the flat map over it. Alone for now: the shared one needs the server.
UCLASS()
class APryorsLobbyMode : public APryorsGameMode
{
    GENERATED_BODY()
public:
    static void Travel(UObject* Context);
    virtual void InitGameState() override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    FPryorsYardGames Games;
    FPryorsBetTables Tables;
    virtual void Logout(AController* Exiting) override;
    virtual void RestartPlayer(AController* Player) override;
    virtual void Tick(float Dt) override;
    virtual void ResetRunner(APryorsCharacter* Player,bool bNewLife=false) override;
    virtual void Eliminate(APryorsCharacter* Victim,bool bArrest=false) override;
    virtual void Fall(APryorsCharacter* Victim) override;

    void CloseStorage(APryorsPlayerController& PC);
    bool Modal() const { return Storage.IsOpen() || Tables.Seated(); }
    // PryorsMatinePlan::ESpot in reach, or INDEX_NONE. Needs no server, so the client knows whose key it is.
    static int32 Spot(const APryorsPlayerController& PC);
    // False when there is nothing to use in front of the player.
    bool Use(APryorsPlayerController& PC,int32 Model=INDEX_NONE,int32 Coat=INDEX_NONE,int32 Skin=INDEX_NONE);
    void RequestCar(APryorsPlayerController& PC,int32 Model,int32 Coat,int32 Skin);
    // The city map over the yard, for this player only. The level does not change until a destination is chosen.
    void OpenMap(APryorsPlayerController& PC);
    // The map was put away. Whoever had walked or driven out goes back inside, turned to the yard.
    void Return(APryorsPlayerController& PC);
    void Draw(AHUD& HUD,UCanvas& Canvas,const PryorsHUDCanvas::FHUDText& Board,const APryorsPlayerController& PC) const;

private:
    friend struct FPryorsLobbyCarProbe;
    friend struct FPryorsLobbySafeProbe;
    struct FCarRequest { int32 Model=INDEX_NONE,Coat=0,Skin=0; };
    int32 AvailableBay(const APryorsPlayerController& PC,APryorsCar* Ignore=nullptr) const;
    bool BayOccupied(int32 Index,const APryorsCar* Ignore=nullptr) const;
    // The car of a player, found by its owner. There is never a second one.
    APryorsCar* OwnCar(const APryorsPlayerController& PC) const;
    void ReleasePlayer(APryorsPlayerController& PC);
    FPryorsHomePanel Storage;
    TSharedPtr<struct FStreamableHandle> TravelArt;
    // The bay of each player who called a car, also while the car is out of it.
    TMap<TWeakObjectPtr<APryorsPlayerController>,int32> ReservedBays;
    TMap<TWeakObjectPtr<APryorsPlayerController>,FCarRequest> PendingCars;
    // Metres left before the map opens for this player, on foot or in a car.
    static double Left(const APryorsPlayerController& PC);
    // Looking at the map.
    TSet<TWeakObjectPtr<APryorsPlayerController>> Away;
    // Manual map use stays in place, even in the outer margin.
    TSet<TWeakObjectPtr<APryorsPlayerController>> Crossed;
    struct FInside
    {
        FVector At;
        double Yaw,FloorZ;
        TWeakObjectPtr<UPrimitiveComponent> Floor;
        TWeakObjectPtr<APryorsCar> Vehicle;
    };
    TMap<TWeakObjectPtr<APryorsPlayerController>,FInside> Inside;
    bool bFell=false;
};
