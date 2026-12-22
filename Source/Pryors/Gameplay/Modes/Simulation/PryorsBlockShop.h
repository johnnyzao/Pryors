#pragma once
#include "CoreMinimal.h"

class APryorsCharacter;
class APryorsCar;
class APryorsPlayerController;
namespace PryorsHUDCanvas { struct FHaze; }
namespace PryorsStore { struct FPage; }

// Owned by the standalone simulation, never by the profile or the shared city.
struct FPryorsBlockShop
{
    inline static const FVector Counter{-1500,555,0};
    enum class EView : uint8 { Closed, Shop, Inventory, Cars };
    bool bLab=false;
    inline static const FVector EquipmentDesk{-3850,825,0};
    inline static const FVector CarDesk{-3850,-825,0};
    TArray<TWeakObjectPtr<APryorsCar>> Fleet;
    TMap<TWeakObjectPtr<APryorsCar>,TWeakObjectPtr<APryorsPlayerController>> Deliveries;
    bool AtCars(const APryorsCharacter& P) const;
    uint64 NextOrder=0;
    int32 NextCoat=0;
    TMap<TWeakObjectPtr<APryorsPlayerController>,uint64> PendingCars;
    void ClearFleet();
    int32 ClearDeliveredCars(APryorsPlayerController& PC);
    void BuyCar(APryorsPlayerController& PC);
    // Authority only. A shared room delivers the car of every player through the host's TestZone.
    void DeliverCar(APryorsPlayerController& PC,int32 Model);
    EView View=EView::Closed;
    TArray<int32> Slots;
    int32 Selected=INDEX_NONE,Previous=INDEX_NONE,Row=0;
    // Section of the TestZone shop: weapons or ammunition.
    int32 Tab=0;
    bool SellsAmmo() const { return bLab && View==EView::Shop && Tab==1; }
    bool Open() const { return View!=EView::Closed; }
    static FPryorsBlockShop* For(const APryorsCharacter& P);
    static bool Near(const APryorsCharacter& P);
    static bool Available(const APryorsCharacter& P);
    static bool EmptyHands(const APryorsCharacter& P);
    void SetView(APryorsPlayerController& PC,EView Next);
    void Reset(APryorsPlayerController& PC,APryorsCharacter& P);
    void Select(int32 Id,APryorsCharacter& P);
    bool Input(APryorsPlayerController& PC,const FKey& Key);
    void Page(const APryorsPlayerController& PC,PryorsStore::FPage& Out) const;
    void DrawGear(const PryorsHUDCanvas::FHaze& B,const APryorsCharacter& P) const;
};
