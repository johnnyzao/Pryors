#pragma once
#include "CoreMinimal.h"
#include "PryorsFieldGrid.h"

class APryorsCharacter;
class APryorsCar;
class APryorsPlayerController;
namespace PryorsStore { struct FPage; }

// Owned by the standalone simulation, never by the profile or the shared city.
struct FPryorsBlockShop
{
    inline static const FVector Counter{-1500,555,0};
    // Cars is the catalogue on its page. Showroom looks at the turntable, see PryorsTurntable.h.
    enum class EView : uint8 { Closed, Shop, Inventory, Cars, Showroom, Teams, CombatKits, CarDraw };
    struct FWeaponRoll { int32 Design=0; uint8 Level=0; };
    TArray<FWeaponRoll> DrawPrimaries;
    TArray<FWeaponRoll> DrawSidearms;
    TArray<int32> DrawCars;
    int32 PendingDrawCar=INDEX_NONE;
    bool bDrawSubmitted=false;
    int32 LastReelStep[3]={INDEX_NONE,INDEX_NONE,INDEX_NONE};
    bool bReelLocked[3]={false,false,false};
    float LastTickSoundAt=-1.f;
    int32 TickSoundIndex=0;
    float DrawTime=0;
    static constexpr float PrimarySpinSeconds=1.15f;
    static constexpr float SidearmSpinSeconds=1.65f;
    static constexpr float SpinSeconds=2.15f;
    static constexpr float RevealSeconds=.65f;
    void BeginCarDraw(APryorsPlayerController& PC);
    void TickCarDraw(APryorsPlayerController& PC,float Delta);
    float ReelStopTime(int32 Reel) const { return Reel==0 ? PrimarySpinSeconds : Reel==1 ? SidearmSpinSeconds : SpinSeconds; }
    float ReelPosition(int32 Reel=2) const;
    int32 RolledKit() const;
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
    void DeliverCar(APryorsPlayerController& PC,int32 Model,int32 Coat=INDEX_NONE,bool bStartDriving=false,int32 Skin=0,bool bAdminCatalogue=false);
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
    bool SellsRarities() const { return bLab && View==EView::Shop && Tab==WeaponSection; }
    uint8 SampleLevel=0;
    uint8 RarityOf(int32 Design) const { return PryorsFieldGrid::LowestRarity(Design); }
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
};
