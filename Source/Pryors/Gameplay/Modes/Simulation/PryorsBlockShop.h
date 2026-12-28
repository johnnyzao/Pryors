#pragma once
#include "CoreMinimal.h"
#include "PryorsFieldGrid.h"

class APryorsCharacter;
class APryorsCar;
class APryorsPlayerController;
namespace PryorsHUDCanvas { struct FHUDShapes; }
namespace PryorsStore { struct FPage; }

// Owned by the standalone simulation, never by the profile or the shared city.
struct FPryorsBlockShop
{
    inline static const FVector Counter{-1500,555,0};
    // Cars is the catalogue on its page. Showroom looks at the turntable, see PryorsTurntable.h.
    enum class EView : uint8 { Closed, Shop, Inventory, Cars, Showroom, Teams, CombatKits, CarDraw };
    TArray<int32> DrawCars;
    float DrawTime=0;
    static constexpr float SpinSeconds=1.2f;
    static constexpr float RevealSeconds=.4f;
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
    void DeliverCar(APryorsPlayerController& PC,int32 Model,int32 Coat=INDEX_NONE,bool bStartDriving=false,int32 Skin=0);
    // Car and colour on the turntable, chosen on each machine by its own player.
    int32 Shown=4,ShownCoat=4;
    // Drawing over the colour. Until one is picked here, the car comes as it is in the Collection.
    int32 ShownSkin=INDEX_NONE;
    int32 SkinOn(int32 CarRow) const;
    bool bTurning=false;
    EView View=EView::Closed;
    TArray<int32> Slots;
    int32 Selected=INDEX_NONE,Previous=INDEX_NONE,Row=0;
    // Section of the TestZone shop.
    enum ESection : int32 { WeaponSection, AmmoSection, GrenadeSection, SectionCount };
    int32 Tab=WeaponSection;
    bool SellsAmmo() const { return bLab && View==EView::Shop && Tab==AmmoSection; }
    bool SellsGrenades() const { return bLab && View==EView::Shop && Tab==GrenadeSection; }
    // Only the TestZone chooses a rarity. The choice stays from one weapon to the next, inside what each one allows.
    bool SellsRarities() const { return bLab && View==EView::Shop && Tab==WeaponSection; }
    uint8 Rarity=PryorsFieldGrid::Legendary;
    uint8 RarityOf(int32 Design) const { return PryorsFieldGrid::ClampRarity(Design,Rarity); }
    // The next rarity the highlighted weapon can have, going round at both ends.
    void CycleRarity(int32 By);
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
    void DrawGear(const PryorsHUDCanvas::FHUDShapes& B,const APryorsCharacter& P) const;
};
