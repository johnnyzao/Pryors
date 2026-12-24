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
    // Cars is the catalogue on its page. Showroom looks at the turntable, see PryorsTurntable.h.
    enum class EView : uint8 { Closed, Shop, Inventory, Cars, Showroom, Teams, CombatKits, CarDraw };
    TArray<int32> DrawCars;
    float DrawTime=0;
    static constexpr float SpinSeconds=3.2f;
    static constexpr float RevealSeconds=.95f;
    void BeginCarDraw(APryorsPlayerController& PC);
    void TickCarDraw(APryorsPlayerController& PC,float Delta);
    float ReelPosition() const;
    bool bLab=false;
    inline static const FVector EquipmentDesk{-3850,825,0};
    // Kiosk of the car dealer, in front of the turntable.
    inline static const FVector CarDesk{-4310,-825,0};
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
    void DeliverCar(APryorsPlayerController& PC,int32 Model,int32 Coat=INDEX_NONE,bool bStartDriving=false);
    // Car and colour on the turntable, chosen on each machine by its own player.
    int32 Shown=4,ShownCoat=4;
    bool bTurning=false;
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
    int32 HoverKit(const APryorsPlayerController& PC) const;
    void OpenTeams(APryorsPlayerController& PC);
    void OpenKits(APryorsPlayerController& PC);
    int32 LastKitHover=INDEX_NONE;
    void Page(const APryorsPlayerController& PC,PryorsStore::FPage& Out) const;
    void DrawGear(const PryorsHUDCanvas::FHaze& B,const APryorsCharacter& P) const;
};
