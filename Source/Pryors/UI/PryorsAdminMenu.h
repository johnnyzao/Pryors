#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class AActor;
class APryorsCharacter;
class APryorsPlayerController;
namespace PryorsStore { struct FPage; }

struct FPryorsAdminMenu
{
    enum ECategory : int32 { Weapons, Utilities, Gear, Vehicles, Objects, Testing, Economy, CategoryCount };
    enum EKind : uint8
    {
        WeaponDesign,
        CalderaUtility,
        TradeItem,
        DrivableCar,
        CarOption,
        AssetMesh,
        CashStack,
        AmmoStack,
        PouchItem,
        TestAction,
        LocalEconomy, // Beyond the accepted ServerAdminItem range.
        SpecialFinish,
        Helicopter
    };

    static FString SquadBot(class APryorsCharacter& Runner);
    static FString TakeHit(class APryorsCharacter& Runner);

    struct FEntry
    {
        FString Name;
        FString Detail;
        FString AssetPath;
        int32 Category = 0;
        EKind Kind = AssetMesh;
        int32 Index = 0;
    };

    bool bOpen = false;
    int32 Tab = 0;
    bool bHeists = false;
    int32 Row = 0;
    FString Status;
    FString Query;
    bool bTyping = false;
    double ConfirmResetUntil = 0;
    TArray<FEntry> Items;
    TArray<int32> Visible;
    TArray<TWeakObjectPtr<AActor>> Spawned;
    // Items a client spawned through the server, as the server reports them.
    int32 RemoteSpawned = 0;

    bool bObjectsReady = false;
    void LoadObjects();
    void RefreshCatalog();
    void Filter();
    void SetOpen(APryorsPlayerController& PC, bool bEnable);
    bool Input(APryorsPlayerController& PC, const FKey& Key);
    void Page(PryorsStore::FPage& Out) const;
    void ClearSpawned(APryorsPlayerController& PC);
    int32 SpawnedCount() const;
    // Runs on the authority: the listen host directly, a client through ServerAdminItem.
    void Apply(APryorsPlayerController& PC, APryorsCharacter& Runner, const FEntry& Entry, bool bForceWorldSpawn);

    // Key of the photograph of an item, for the tests.
    static FString PhotoKey(const FEntry& Entry);

private:
    void SwitchCatalog(const APryorsPlayerController& PC, bool bEnter);
    bool Type(const APryorsPlayerController& PC, const FKey& Key);
    void Choose(const APryorsPlayerController& PC, int32 NextTab);
    void Execute(APryorsPlayerController& PC, APryorsCharacter& Runner, const FEntry& Entry, bool bForceWorldSpawn);
    AActor* SpawnMeshInFront(APryorsPlayerController& PC, APryorsCharacter& Runner, const FString& Path, const FString& Label);
};
