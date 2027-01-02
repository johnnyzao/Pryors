#pragma once

#include "CoreMinimal.h"
#include "PryorsAmmoCard.h"
#include "PryorsFieldGrid.h"
#include "PryorsInventoryTypes.h"
#include "PryorsBullion.h"
#include "PryorsTide.h"

class UTexture;
class UTexture2D;
namespace PryorsHUDCanvas { struct FHUDText; }

struct FPryorsBlockShop;
struct FPryorsFieldItem;
class APryorsPlayerController;
namespace PryorsFieldInventoryUI
{
    UTexture2D* BagSilhouette();
    // Field-only loot and visit tools. ID 109 is a dispatch code, not an inventory item.
    inline bool HasLootIcon(int32 Id)
    {
        if (PryorsPortoFinds::Find(Id) || PryorsPortoKeys::Find(Id) || PryorsPortoItems::Find(Id)) return true;
        return (Id>=64 && Id<=66) || (Id>=100 && Id<=108) || (Id>=110 && Id<=141) || PryorsFieldGrid::IsPracticeKey(Id) || PryorsFieldGrid::IsElectronicsGoods(Id) || PryorsFieldGrid::IsGrocery(Id) || PryorsFieldGrid::IsBankContainer(Id) || PryorsFieldGrid::IsUnpricedBankItem(Id);
    }

    inline FString FieldIconPath(int32 Id)
    {
        // The round brass key already has a V3 cutout. The inventory supplies its rarity.
        if (Id==PryorsFieldGrid::LegendaryHouseKey) Id=102;
        return FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/T_Field_%d.T_Field_%d"),Id,Id);
    }

    // Home shows the storage and the backpack side by side, with an open box or not, and without the equipment.
    using PryorsInventory::EMode;
    using PryorsInventory::EZone;

    // Loot card of a weapon design at a rarity (PryorsFieldGrid::ERarity), loaded by the design's English
    // name: /Game/Pryors/Art/HUD/Inventory/Weapons/V3Adaptive/T_Weapon_<Id>_<Rarity>. A design added to
    // WeaponDesigns::Designs (Desert Hawk, VX-9) shows its card as soon as its textures are imported; until then the
    // inventory draws the plain fallback. Generator: Assets/Interface/Inventory/V3/build.cjs.
    class UTexture2D* WeaponCard(int32 Design,uint8 Rarity);
    // Transparent cutout of a weapon design for the closed hotbar: /Game/Pryors/Art/HUD/Hotbar/V3Adaptive/T_Hotbar_<Id>,
    // imported by Tools/import_hotbar_icons.py from Assets/Interface/HUD/Hotbar.
    // Level (0 to 2) asks for the picture with the parts of that level, for the weapons that have them.
    class UTexture2D* HotbarCutout(int32 Design,int32 Level=INDEX_NONE);

    // Picture of a cash stack by its value: /Game/Pryors/Art/HUD/Inventory/Cash/T_Cash_5k, 10k or 25k,
    // imported by Tools/import_cash_pictures.py from Assets/Interface/Inventory/V3/Textures.
    class UTexture2D* CashPicture(int32 Count);
    void DrawPickupFeed(const PryorsHUDCanvas::FHUDText& B,const APryorsPlayerController& PC);

    // Picture of a calibre (PryorsFieldGrid::EAmmo): /Game/Pryors/Equipment/Ammo/Icons2D/T_Ammo_<Name>, a
    // cutout for the tiles, or T_Ammo_<Name>_Card, the neutral card of the administrator menu. Both imported by
    // Tools/import_ammo_pictures.py from Assets/Equipment/Ammo/Icons2D.
    FString GrenadePicturePath(int32 Kind,bool bCard);
    class UTexture2D* GrenadePicture(int32 Kind);
    class UTexture2D* AmmoPicture(int32 Ammo,bool bCard=false);

    // The pouch: /Game/Pryors/Art/HUD/Inventory/Pouch/T_Pouch, a cutout for the tiles, or T_Pouch_<Rarity>, its
    // card for the administrator menu. Imported by Tools/import_pouch_pictures.py from Assets/Equipment/Pouch/Icons2D.
    class UTexture2D* PouchPicture(int32 CardRarity=INDEX_NONE);

    // Cutout of supplies, bags and vests (PryorsTrade), the one of the tiles.
    class UTexture2D* TradePicture(int32 Id);

    struct FItem
    {
        int32 Id=0;
        FString Name, Detail;
        int32 Value=0;
        uint8 Rarity=0, Width=1, Height=1, Level=0;
        uint8 PricedUnits=1; // Ammunition is priced by the box.
        int32 Estimate() const { return Value*Count/PricedUnits; }
        int32 Cell=0;
        // A texture of the project, or the picture of a police file with the face of its owner.
        UTexture* Icon=nullptr;
        bool bMissionCase=false;
        // Weapons only: the transparent cutout drawn in the closed hotbar instead of the loot card.
        UTexture2D* Cutout=nullptr;
        // Weapons only: the picture shows the parts of its level.
        bool bLevelParts=false;
        // Pistols only: their cutout is drawn smaller in the tiles and the hotbar, so they never look bigger than a rifle.
        bool bPistol=false;
        FPryorsAmmoCard Ammo{};
        int32 UtilityIndex=INDEX_NONE;
        // Seconds until the next dose of this item. Zero hides the countdown.
        float Wait=0, WaitDuration=0;
        // Active consumption progress on this hotbar slot: [0, 1] (-1 when idle) and remaining seconds.
        float UseProgress=-1.f, UseRemaining=0.f;
        // Vests only: protection left, 0 to 100. -1 for anything else.
        int32 Armor=-1;
        // Units in the stack.
        int32 Count=1;
        // Cash shows its value in the corner instead of a number of units.
        bool bCash=false;
        // Seconds since its reel stopped, or -1 when it was already there.
        float Arrival=-1;
        // What the dock pays for it, shown as the reel stops. Zero shows nothing.
        int32 Price=0;
        bool bBonus=false;
        int32 OfferedInPlace=0;
        float IconAxis=0.f; // Degrees above horizontal in the source illustration.
    };

    // An item still closed in an open drawer, drawn as a spinning reel.
    struct FReel
    {
        int32 Cell=0;
        uint8 Width=1, Height=1;
        // Seconds since it dropped. Below zero it is still in the drawer.
        float Fall=10;
        // How far the reel has turned, in pictures.
        float Turn=0;
        // Rarity the count is showing, or INDEX_NONE while it waits, and how far this step has settled.
        int32 Step=INDEX_NONE;
        float Ease=0;
        int32 Price=0;
    };
    inline constexpr int32 ReelPictures=10;

    // Colour of a rarity (PryorsFieldGrid::ERarity), the same in the tiles and in the glow of an open drawer.
    FLinearColor RarityColour(int32 Rarity);

    struct FView
    {
        EMode Mode=EMode::Closed;
        float ReturnProgress=-1.f;
        FItem ReturnedItem;
        TArray<FItem> Pack, External, Equipment, Hotbar, Pouch;
        // Spaces of the pouch worn, 0 without one.
        int32 PouchSpaces=0;
        // Spaces of the backpack worn. What a larger one left below still shows and can be taken out.
        int32 PackCells=30;
        FString SourceName, SourceDetail, StoreName, StoreHint;
        // Signed remaining strength: positive for arrivals, negative for refusals.
        TMap<int32,float> Pulses;
        int32 ExternalCells=PryorsFieldGrid::Capacity;
        int32 CargoSlots=0;
        bool bCargoTab=false;
        int32 TrunkUsed=0,TrunkLimit=0,CargoUsed=0;
        int32 OutsideRows() const { return (ExternalCells+PryorsFieldGrid::Columns-1)/PryorsFieldGrid::Columns; }
        int32 StorageCell(int32 Cell) const { return bCargoTab && Cell>=0 ? PryorsFieldGrid::CargoStart+Cell : Cell; }
        TBitArray<> BagDrop;
        bool ExternalOpen(int32 Index) const
        {
            if (CargoSlots) return Index>=0 && Index<ExternalCells;
            return Index>=0 && Index<ExternalCells &&
                (ExternalCells>PryorsFieldGrid::Capacity || (ExternalMask & (1u<<Index)));
        }
        uint32 ExternalMask=0x3fffffffU;
        // Owner of the open container (a garage car): guild tag and player name.
        FString SourceOwnerTag, SourceOwner;
        // The backpack worn, shown in the equipment panel, and its name in the backpack footer.
        FItem PackItem;
        FString PackName;
        FItem Unbound;
        // Consumable being used directly from the backpack or pouch without a hotbar shortcut.
        FItem UnboundUse;
        int32 SlotCount=2, UsedCells=0, UtilityCount=0, UtilityCapacity=0;
        // Extra grenade types carried in inventory (excluding the active grenade) for the compact column above the active slot.
        TArray<FItem> GrenadeStack;
        int32 GrenadeTypes=0, GrenadeActiveIndex=0;
        float GlareAlpha=0.f;
        int32 PendingDelete=0;
        // Object whose card stays open, and the names of its buttons. An empty one is not drawn.
        enum ECard : int32 { CardMain, CardShortcut, CardSplit, CardDelete, CardCount };
        int32 Card=0;
        FString CardActions[CardCount];
        // Stack being split: how many units go, out of how many.
        int32 Split=0, SplitCount=0, SplitTotal=0;
        // While dragging: one bit for each cell, mount, space and key that takes the object.
        uint64 PackDrop=0, ExternalDrop=0;
        uint32 StoreDrop=0, MountDrop=0, PouchDrop=0, KeyDrop=0;
        int32 SafeBalance=0,SafeCash=0,SafeStack=0;
        float SafeAge=0;
        int32 Selected=0, Dragged=0, ActiveSlot=INDEX_NONE;
        // Objects waiting their turn in a sweep or in "Take all".
        TArray<int32> Queued;
        TArray<FReel> Reels;
        // The same pictures on every reel, whatever the item is.
        UTexture2D* ReelArt[ReelPictures]={};
        bool bTakingAll=false;
        FIntPoint GrabOffset=FIntPoint::ZeroValue;
        FVector2D Cursor=FVector2D::ZeroVector;
        bool bCanDrop=false;
        // The place is taken and the two objects trade.
        bool bSwap=false;
        bool bSelectedEquippable=false, bSelectedBound=false;
        FString PrimaryAction, SecondaryAction;
        // Home only: the tab of the storage on screen, how many objects each has, the count of the box, what closes and a warning.
        static constexpr int32 StoreTabs=3;
        // Only the ordinary storage page offers the weapon catalogue.
        int32 VisibleStoreTabs() const { return PackAction.IsEmpty() || bKeyRack ? StoreTabs-1 : StoreTabs; }
        bool bKeyRack=false;
        uint64 PackBlocked=0;
        TArray<FItem> Store;
        int32 StoreTab=0, StoreCounts[StoreTabs]={}, SourceCount=0;
        FString SourceUsed, CloseName, Notice;
        // With no box open: what the button of the backpack does. Empty while there is a box.
        int32 FenceQuote=0,FenceBonus=0,FenceTableCash=0;
        bool bFenceCanAdd=false,bFenceHasValuables=false,bFromOffer=false;
        FString FenceSpecialty,PackAction;
        uint32 StoreMask=0x3fffffffU;
    };

    struct FHit
    {
        EZone Zone=EZone::None;
        // Grid cell under the pointer, even inside a multi-cell object. Slots are zero-based.
        int32 Cell=INDEX_NONE;
        int32 Id=0;
    };

    // Positions and dimensions are in the same reference units as FHUDText.
    FHit Hit(const FView& View,float Width,float Height,FVector2D Position);
    void Draw(const PryorsHUDCanvas::FHUDText& Board,const FView& View,float Width,float Height);
    // The dialog that splits a stack, and the bar that chooses the quantity.
    PryorsTide::FLayout SplitDialog(float Width,float Height);
    PryorsTide::FButton SplitBar(float Width,float Height);
    FItem KitCard(uint8 Kind,int32 Count,uint8 Level=0);
    // The card of an object kept at home.
    FItem StoredCard(const FPryorsFieldItem& Item);
    // What the hands do in the inventory. One family of recordings, approved by the player on 30 December 2026.
    enum class EHandCue : uint8 { Open, Close, Grab, Drop, Swap, Pass, Split, Card, Discard, Refused,
        Weapon, Notes, Jewel, Gold, Pills, Cloth, LongGun, Pistol, VestOn, VestOff, Count };
    void InventoryCue(const UObject* Owner,EHandCue Cue);
    // An object let go in a cell sounds like what it is, and one that is worn like putting it on.
    EHandCue DropCue(uint8 Kind);
    EHandCue WearCue(uint8 Kind);
    // An object that changes place with one click.
    void TransferCue(const UObject* Owner);
    void DrawCarDraw(const PryorsHUDCanvas::FHUDText& Board,float Width,float Height,const FPryorsBlockShop& Shop);
    void DrawCombatKits(const PryorsHUDCanvas::FHUDText& Board,float Width,float Height,int32 Row);
    // Team list of a room, with the names of who is in each team.
    void DrawRoomTeams(const PryorsHUDCanvas::FHUDText& Board,float Width,float Height,int32 Row,const APryorsPlayerController& PC);

    // Seat picker of a car (PryorsSeats), drawn with the same veil, tiles and key caps as the inventory.
    struct FSeat
    {
        FString Key, Place, Rider;
        bool bMine=false, bFree=false;
    };
    void DrawSeats(const PryorsHUDCanvas::FHUDText& Board,const TArray<FSeat>& Seats,float X,float Y);
}
