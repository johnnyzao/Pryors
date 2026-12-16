#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class AActor;
class APryorsCharacter;
class APryorsPlayerController;
namespace PryorsHUDCanvas { struct FClay; }

struct FPryorsAdminMenu
{
    enum ECategory : int32 { Weapons, Utilities, Gear, Vehicles, Objects, CategoryCount };
    enum EKind : uint8
    {
        WeaponDesign,
        CaldeiraUtility,
        TradeItem,
        DrivableCar,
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
    void SetOpen(APryorsPlayerController& PC, bool bEnable);
    bool Input(APryorsPlayerController& PC, const FKey& Key);
    void Draw(const PryorsHUDCanvas::FClay& Board, const APryorsPlayerController& PC, float Width, float Height) const;
    void ClearSpawned();

private:
    void Execute(APryorsPlayerController& PC, APryorsCharacter& Runner, const FEntry& Entry, bool bForceWorldSpawn);
    AActor* SpawnMeshInFront(APryorsPlayerController& PC, APryorsCharacter& Runner, const FString& Path, const FString& Label);
};
