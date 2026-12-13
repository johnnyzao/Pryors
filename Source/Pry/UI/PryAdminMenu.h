#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class AActor;
class APryCharacter;
class APryPlayerController;
namespace PryHUDCanvas { struct FClay; }

struct FPryAdminMenu
{
    enum ECategory : int32 { Weapons, Utilities, Gear, Vehicles, Objects, CategoryCount };
    enum EKind : uint8
    {
        WeaponDesign,
        KnifeDesign,
        CaldeiraUtility,
        TradeItem,
        DrivableCar,
        FleetVehicle,
        BuiltInProp,
        AssetMesh
    };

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
    int32 Row = 0;
    FString Status;
    TArray<FEntry> Items;
    TArray<int32> Visible;
    TArray<TWeakObjectPtr<AActor>> Spawned;

    void RefreshCatalog();
    void Filter();
    void SetOpen(APryPlayerController& PC, bool bEnable);
    bool Input(APryPlayerController& PC, const FKey& Key);
    void Draw(const PryHUDCanvas::FClay& Board, const APryPlayerController& PC, float Width, float Height) const;
    void ClearSpawned();

private:
    void Execute(APryPlayerController& PC, APryCharacter& Runner, const FEntry& Entry, bool bForceWorldSpawn);
    AActor* SpawnMeshInFront(APryPlayerController& PC, APryCharacter& Runner, const FString& Path, const FString& Label);
};
