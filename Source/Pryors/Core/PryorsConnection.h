#pragma once

#include "CoreMinimal.h"
#include "PryorsKeys.h"
#include "PryorsFFA.h"
#include "PryorsSettingsPanel.h"
#include "GameFramework/PlayerController.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PryorsCity.h"
#include "PryorsCashRules.h"
#include "PryorsFieldGrid.h"
#include "Heists/PoliceShift.h"
#include "Heists/PoliceDispatch.h"
#include "PryorsConnection.generated.h"

class APryorsCharacter;
namespace PryorsFieldInventoryUI { struct FView; }

UENUM()
enum class EPryorsTestZonePractice : uint8 { Restart, ClearCars, Targets };

// One object of the admin editor. Only its owner sees the list.
USTRUCT()
struct FPryorsAdminPlaced
{
    GENERATED_BODY()
    UPROPERTY() TObjectPtr<AActor> Actor=nullptr;
    UPROPERTY() FString Name;
    // Height of the actor above the ground.
    UPROPERTY() float Lift=0;
};

namespace PryorsConnection
{
    inline constexpr TCHAR HostLost[]=TEXT("Connection lost");
    inline constexpr TCHAR Full[]=TEXT("Match full");
    inline constexpr TCHAR Version[]=TEXT("The two games have different versions. Update both and try again.");
}

// Keep the reason across the engine's return to the local map.
UCLASS()
class UPryorsConnection : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
    FString Notice;
    TWeakPtr<class SWidget> HostNotice;
    FString LastAddress=TEXT("127.0.0.1:7777");
    FString LastSale;
    int32 LastProfile=0;
    int32 LastGarageCar=0; // APryorsCar::DefaultCar until the player picks one
    int32 LastGarageCoat=0;
    // Drawing each car wears, chosen in the Collection and kept on this machine. Zero shows the colour.
    static int32 CarSkin(int32 Variant);
    static void WearCarSkin(int32 Variant,int32 Skin);
    // The last visit was an Alpha-Tester room, so a lost connection selects TestZone.
    bool bAlpha=false;
    // City of the menu map this visit went to (PryorsWorldMap::EPlace), so that a lost connection says it there.
    int32 City=INDEX_NONE;
    // Weapons loaded by the opening, one entry for each round of the cylinder.
    TArray<TSharedPtr<struct FStreamableHandle>> Arsenal;
#if !UE_BUILD_SHIPPING
    // A client travel creates a new controller. Consume each probe command once.
    FString LastProbeCommand;
#endif
};

UCLASS()
class APryorsPlayerController : public APlayerController
{
    GENERATED_BODY()
public:
    APryorsPlayerController();
    UFUNCTION(Client,Reliable)
    void AnnounceKill(const FString& KillerName,const FString& KillerTag,int32 KillerLook,uint8 KillerRole,
                      const FString& VictimName,const FString& VictimTag,int32 VictimLook,uint8 VictimRole,
                      const FString& AssistName,const FString& AssistTag,int32 AssistLook,uint8 AssistRole,
                      bool bHead,bool bSmoke,bool bBlind,uint8 WeaponId,uint32 VictimKey,double KnockTime,bool bKnockEvent);
    UPROPERTY() TObjectPtr<class UPryorsChatComponent> Chat;
    TSharedPtr<class SPryorsChat> ChatView;
    void LayoutChat(float Scale,int32 Allies);
    bool OpenChat();
    void RemoveChat();
    virtual void PawnLeavingGame() override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual bool InputKey(const FInputKeyEventArgs& Args) override;
    virtual void PlayerTick(float DeltaTime) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    UPROPERTY(Replicated) bool bParcel=false;
    UPROPERTY(Replicated) bool bCard=false;
    UPROPERTY(Replicated) int32 Cipher=0;
    UPROPERTY(Replicated) int32 Decoded=0;
    UPROPERTY(Replicated) FVector Report=FVector::ZeroVector;
    BayHeists::PoliceShift Shift;
    UPROPERTY(Replicated) bool bPoliceKit=false;
    UPROPERTY(Replicated) int32 DutyPoints=0;
    BayHeists::PoliceDispatch Dispatch;
    UPROPERTY(Replicated) double ReportUntil=0;
    double NextReport=0;
    double NextAction=0;
    double MessageUntil=0;
    FString CityMessage;
    bool bMessageRefused=false,bMessageDanger=false;
    // Last object with a caption on screen, so that a refusal can take its place.
    mutable FVector PromptAt=FVector::ZeroVector;
    mutable double PromptSeen=-10,PromptStart=0;
    // Refused marks an action that did not happen. Danger marks a loss, an alarm or a failure, and stays longer. The rest is an event.
    UFUNCTION(Client,Unreliable) void ClientFieldSound(uint8 CueId,FVector_NetQuantize10 Point);
    UFUNCTION(Client,Reliable) void ClientGlareConfirmed();
    double GlareConfirmedAt=-10.;
    UFUNCTION(Client,Reliable) void CityNotice(const FString& Message,bool bRefused=false,bool bDanger=false);
    // The local base supplies a single initial profile. Only the server changes it during a visit.
    PryorsCity::FBase Wallet;
    bool bAskedForBase=false, bHasBase=false;
    FString LastSavedBase;
    TSharedPtr<class FPryorsVaultSession> VaultSession;
    bool bVaultRejected=false;
    // Their own file is complete and waits at the police station. Only its owner knows.
    UPROPERTY(Replicated)
    bool bFileWaiting=false;
    // Archive whose drawer this player is opening. On their own machine only.
    TWeakObjectPtr<class APryorsRecords> RecordsHeld;
    // The same archive on the server, so that whatever lets go of furniture lets go of it too.
    TWeakObjectPtr<class APryorsRecords> RecordsOpening;
    void LetGoOfRecords();
    int32 VaultPicks=0;
    int32 VaultSale=0;
    TWeakObjectPtr<class APryorsCar> RiverVehicle;
    FVector RiverPrevious=FVector::ZeroVector;
    double RiverTime=-1.;
    bool bRiverLeaving=false;
    bool LeavePorto(APryorsCharacter& Runner);
    UFUNCTION(Server,Reliable) void ServerVaultResult(int32 Operation,bool Saved);
    void DeliverReservedPicks(APryorsCharacter& Runner);
    TWeakObjectPtr<class APryorsCar> GarageVehicle;
    // Pinned on the server for this connection, even if social presence expires.
    FString GarageAccount;
    bool bAwaitingGarage=false;
    int32 PendingGarageModel=INDEX_NONE,PendingGarageCoat=0,PendingGarageSkin=0;
    bool bPendingTravelDrive=false;
    UPROPERTY(Replicated) int32 Cloth=0;
    UPROPERTY(Replicated) int32 Watches=0;
    UPROPERTY(Replicated) double SaleStart=-1;
    // One authoritative clock for all direct loot, independent of the current target.
    double NextDirectPickup=0.;
    bool CanPickUpNow() const;
    void RecordPickup();
    UFUNCTION(Client,Reliable) void ClientPickup(uint8 Kind,int32 Count,uint8 Level=0);
    struct FPickupLine
    {
        uint8 Kind,Level;
        int32 Count;
        double Start;
    };
    TArray<FPickupLine> PickupLines;
    void ReportFieldTake(const TArray<FPryorsFieldItem>& Before,const TArray<FPryorsFieldItem>& After);
    // Server: the hand that collects. Objects leave when it gets to them, one cycle after each other.
    bool ReachesOn(const APryorsCharacter& Runner) const;
    bool CanReachNow(const APryorsCharacter& Runner) const;
    void BeginReach(const APryorsCharacter& Runner);
    // Take runs as the hand arrives, and says whether anything was taken.
    void TakeAtContact(APryorsCharacter& Runner,TFunction<bool()> Take);
    FTimerHandle ReachTimer;
    bool HasRoomFor(uint8 Kind,int32 Count) const;
    bool TryDirectLoot(APryorsCharacter& Runner,int32 Revision,bool bRepeat);
    void HoldDirectLoot(bool bPayment);
    bool bHoldingLoot=false,bHoldingPayment=false;
    double NextLootRequest=0.,LootHeldSince=0.;
    // Strokes of the gesture when the next object was asked for. 0 before the first one.
    int32 LootAsked=0;
    UPROPERTY(Replicated) int32 SafeCash=0;
    UFUNCTION(Server,Reliable) void ServerPracticeCargo(uint8 Action);
    int32 FencePoint(const APryorsCharacter& Runner) const;
    TArray<FPryorsFieldItem> FenceStock() const;
    bool bFenceOpen=false;
    TArray<int32> FenceSelection,FenceCounts;
    UFUNCTION(Server,Reliable) void ServerFence(int32 Request,const TArray<int32>& Items,int32 Quote,const TArray<int32>& Counts);
    UPROPERTY(Replicated) int32 Applying=0;
    UPROPERTY(Replicated) double ApplyEnd=0;
    UPROPERTY(Replicated) double CocaineUntil=0;
    // Keep the source after Applying clears, including when the last unit is spent.
    UPROPERTY(Replicated) uint8 SprintBoostItem=0;
    // Server world time of the next allowed dose. Replicated so the hotbar can count it down.
    UPROPERTY(Replicated) double CocaineReady=0;
    double NextTrade=0;
    int32 HealthAtUse=0,ArmorAtUse=0;
    bool bHoldingSyringe=false;
    void BeginSyringeHold(APryorsCharacter& Runner);
    void EndSyringeHold(APryorsCharacter& Runner);
    // Server: an accepted shot drops a plate or medkit in progress. The next use starts from zero.
    UFUNCTION(Client,Reliable) void ClientUseInterrupted(int32 ItemId,uint8 Kind);
    int32 InterruptedItemId=0;
    uint8 InterruptedKind=0;
    double InterruptedAt=-1.;
    void InterruptUse(APryorsCharacter& Runner);
    void CancelUseOnShot(APryorsCharacter& Runner);
    // Server: another action takes the hands. The supply in use goes back whole; the syringe has its own hold.
    void DropUse(APryorsCharacter& Runner);
    TWeakObjectPtr<class APryorsCar> RepairTarget;
    int32 ShopTab=0, ShopRow=0;
    bool bShop=false, bBagMenu=false;
    bool Trading() const { return bShop || bBagMenu; }
    bool FieldOpen() const { return FieldLocalMode!=0; }
    bool FieldBlocksCrouch() const;
    bool CanSelectUtility(uint8 Slot) const;
    void ExpireAdminWeapons(APryorsCharacter& Runner);
    bool FieldReady() const { return bFieldReady; }
    void SelectFieldItem(int32 Id);
    bool FieldInput(const FInputKeyEventArgs& Args,APryorsCharacter& Runner);
    static class APryorsCar* FieldNearbyBoot(APryorsCharacter& Runner);
    bool OpenSeatedTrunk(APryorsCharacter& Runner);
    PryorsFieldInventoryUI::FView FieldView() const;
    void FieldTick(APryorsCharacter& Runner);
    void ResetTestZoneInventory(APryorsCharacter& Runner);
    // In the lobby: what the saved profile would take to the city, as a copy.
    void EquipLobby(APryorsCharacter& Runner);
    // Load the saved field kit for a private standalone mission. This uses the
    // same storage path as the lobby and never grants the TestZone practice kit.
    bool EquipHardcore(APryorsCharacter& Runner,bool bHardcore=true);
    // A trial raid of My Base is fought with the player's own kit. A copy of it, of the health and of the plates
    // is kept, and comes back at the end, so nothing is lost. Without a weapon, the kit of the TestZone is on loan.
    void KeepKit(APryorsCharacter& Runner);
    void TakeKitBack(APryorsCharacter& Runner);
    bool ChooseCombatKit(APryorsCharacter& Runner,int32 Choice);
    // Rarity is PryorsFieldGrid::ERarity; INDEX_NONE keeps the weapon's own rarity.
    bool EquipTestZoneItem(APryorsCharacter& Runner,int32 Design,int32 Rarity=INDEX_NONE,int32 Level=0,bool bCatalogue=false);
    // Full kit of an Alpha-Tester room, on arrival and after every knockout.
    void EquipAlpha(APryorsCharacter& Runner,bool bRoomRespawn=false);
    // bDeath also takes the supplies of the player. Only the pouch worn and what is inside it stay.
    void ClearFieldLoot(APryorsCharacter* Runner,bool bDrop,bool bDeath=false,bool bHardcore=false);
    void CloseFieldInventory();
    int32 FieldLootValue(bool IncludeSaleBonus=true) const;
    void CashTick(APryorsCharacter& Runner);
    void PileTick(APryorsCharacter& Runner);
    bool CashKey(FKey Key,EInputEvent Event);
    int32 PocketCash() const;
    bool TakeCash(int32 Amount);
    TWeakObjectPtr<AActor> CashDesk;
    TWeakObjectPtr<class UInstancedStaticMeshComponent> CashPile,CashLoose;
    PryorsCashRules::Layout CashLayout;
    // Credits left on the table, credits of the action under way, the place they leave and the actions before it in the same gesture.
    int32 CashBalance=0,CashAmount=0,CashPlace=INDEX_NONE,CashTurn=0;
    double CashStart=0,CashPressed=0;
    bool bCashNear=false,bCashTaking=false,bCashDirty=true;
    // The key is still down, it was pressed again during the gesture, and the credits of this action already left.
    bool bCashHeld=false,bCashAgain=false,bCashLeft=false;
    // A cart press can wait briefly for the player to stop.
    double PileAsked=-1;
    TWeakObjectPtr<class APryorsFieldCache> PendingCart;
    // Puts cash in the backpack, in stacks of up to PryorsFieldGrid::CashStack. All of it or none.
    bool GrantFieldCash(int32 Amount,bool bReport=true);
    // In practice, money in the city is the notes carried. Online and in the test rooms it is still the balance.
    bool UsesNotes() const;
    // What a shop can charge: the notes of the backpack and of the pouch.
    int32 Purse() const;
    // The backpack pays first: it is the money at risk.
    void SpendNotes(int32 Amount);
    // A salary or a reward. What does not fit in the backpack goes home.
    void EarnNotes(int32 Amount);
    // The profile always knows what is in the pouch, so leaving in any way keeps it.
    void KeepPouch();
    int32 GiveBanknotes(int32 Amount);
    void TakeCityNotes();
    bool SyncLocalNotes(bool bOpening=false);
    int32 MirroredPack=INDEX_NONE, MirroredPouch=INDEX_NONE;
    uint64 NotesRevision=0;
    // What the visit does not sell goes to the storage at home. False when it does not all fit, and then nothing moves.
    bool TakeHome(APryorsCharacter& Runner,bool bMove,bool bHardcore=false);
    // The backpack prepared at home comes out for this visit. What does not fit stays at home.
    TArray<FPryorsFieldItem> OnlineWeapons();
    bool OpenHomePack(bool bHardcore=false);
    // Notes earned this visit. They go home from the wharf but nobody stole them.
    int32 CleanNotes=0;
    bool GrantMissionPicks(int32 Count);
    bool SpendHeistTool(uint8 Kind);
    bool HasHeistGold() const;
    const TArray<FPryorsFieldItem>& SeizablePack() const { return FieldPack; }
    const TArray<FPryorsFieldItem>& EquippedKit() const { return FieldEquipment; }
    bool GrantHeistItem(uint8 Kind,const class APryorsMarket* SourceMarket=nullptr);
    // The item that stands for a police file. Zero without space in the backpack.
    int32 GrantPoliceFile();
    void RemovePoliceFile(int32 Item);
    // Puts one box of a calibre (PryorsFieldGrid::EAmmo) in the backpack. All of it or none.
    bool GrantFieldAmmo(int32 Ammo);
    // The same stack from the TestZone shop. A guest asks the server.
    bool BuyTestZoneAmmo(int32 Ammo);
    // One full stack of a grenade (Caldera::EKind) from the TestZone shop. All of it or none.
    bool BuyTestZoneGrenades(int32 Type);
    // Rounds in the backpack and the pouch for a weapon design, and the ones a finished reload takes out.
    int32 FieldReserve(int32 Design) const;
    int32 TakeFieldAmmo(int32 Design,int32 Rounds);
    // Keeps the rounds inside each equipped weapon with that weapon when it is swapped, stored or dropped.
    void SyncMagazines(APryorsCharacter& Runner);
    // Every life starts with at least one stack for each equipped weapon.
    void RestockFieldAmmo();
    // Puts one pouch in the backpack: 0 Epic, 1 Legendary, 2 Mythic.
    bool GrantFieldPouch(int32 Pouch);
    // Spaces of the pouch worn, 0 without one.
    int32 FieldPouchSpaces() const;
    // Spaces of the backpack worn: 18 without one, up to 54.
    int32 FieldPackCells() const;
    // The pouch extends the backpack: whatever is used, reloaded or bound to a key can come from either.
    TArray<FPryorsFieldItem> FieldCarried() const;
    const FPryorsFieldItem* FindCarried(int32 Id) const;
    bool FieldOwnsDesign(uint8 Design) const;
    bool FieldFitsCase() const;
    bool FieldFitsTradeItem(uint8 Kind) const;
    // Any carried field item of this kind (PryorsSquad.cpp).
    bool FieldCarries(uint8 Kind) const;
    bool ConsumeFieldSupply(int32 Kind);
    UFUNCTION(Server,Reliable) void ServerUseLoose(int32 Revision,AActor* Target);
    UFUNCTION(Server,Reliable) void ServerUseMarket(int32 Revision,int32 Slot);
    UFUNCTION(Server,Reliable) void ServerUseJeweller(int32 Revision,int32 Slot);
    UFUNCTION(Server,Reliable) void ServerFieldAccess(int32 Request,uint8 Mode,AActor* Target);
    UFUNCTION(Server,Reliable) void ServerFieldDelete(int32 Request,int32 Item);
    // One press empties a shelf into the backpack, up to the cash limit, or takes one bar of a gold cart.
    UFUNCTION(Server,Reliable) void ServerEmptyShelf(class APryorsFieldCache* Shelf,int32 ProductId=0);
    // The use key on the police archive, held or let go.
    UFUNCTION(Server,Reliable) void ServerRecords(class APryorsRecords* Cabinet,bool bDown);
    UFUNCTION(Server,Reliable) void ServerFieldMove(int32 Request,int32 Item,uint8 Zone,int32 Cell);
    // Moves only part of a stack.
    UFUNCTION(Server,Reliable) void ServerFieldSplit(int32 Request,int32 Item,uint8 Zone,int32 Cell,int32 Count);
    UFUNCTION(Server,Reliable) void ServerFieldUse(int32 Item,double ObservedReloadEnd=0.0);
    UFUNCTION(Client,Reliable) void ClientFieldAccess(int32 Request,uint8 Mode);
    PryorsTrade::Goods Goods() const { return {Cloth,Watches}; }
    void CityReward(uint8 Job,int32 Sale=0,bool Bank=false);
    void TradeTick(APryorsCharacter* Runner);
    void LoseGoods(APryorsCharacter* Runner,bool Drop,bool bDeath=false,bool bSold=false);
    void TradeMenu(bool Shop,bool Bag);
    void TradeInput(FKey Key);
    void FinishOrder(int32 Id,bool Store);
    void UpdateMarketVest(APryorsCharacter& Runner,uint8 Vest,bool bResetArmor);
    void StartUse(APryorsCharacter& Runner,int32 Id);
    UFUNCTION(Client,Reliable) void ClientAskBase();
    UFUNCTION(Server,Reliable) void ServerEnterCity(const FString& Data);
    UFUNCTION(Client,Reliable) void ClientStatement(const FString& Data,int32 Job,int32 Value);
    // Server: the wallet changed. Kept by the player's computer, or by the service on our match servers.
    void Statement(const FString& Data,int32 Job,int32 Value);
    void EnterOnline(const PryorsCity::FBase& Profile);
    // Shown only: on our match servers nothing is written on the player's computer.
    UFUNCTION(Client,Reliable) void ClientOnline(const FString& Data,int32 Job,int32 Value);
    void ShowStatement(const PryorsCity::FBase& Next,int32 Job,int32 Value);
    UFUNCTION(Client,Reliable) void ClientMarket();
    UFUNCTION(Server,Reliable) void ServerTrade(int32 Id,bool Store,bool Use);
    UFUNCTION(Server,Reliable) void ServerCityAction(int32 Choice);
    // Lobby interactions are validated against the server's view and pawn position.
    UFUNCTION(Server,Reliable) void ServerLobbyUse(int32 Model,int32 Coat,int32 Skin);
    // On its way out of the yard, or with the map key. The server answers with the map.
    UFUNCTION(Server,Reliable) void ServerLobbyLeave();
    UFUNCTION(Client,Reliable) void ClientLobbyMap();
    // The map was put away without a trip: back to the yard.
    UFUNCTION(Server,Reliable) void ServerLobbyReturn();
    PryorsFFA::FLife ArenaLife;
    UFUNCTION(Server,Reliable) void ServerArena(int32 Action,int32 Selection);
    UFUNCTION(Server,Reliable) void ServerArenaDraw(int32 Kit,int32 Car);
    UFUNCTION(Client,Reliable) void ClientArenaKit(int32 Selection);
    bool bRoomOpen=false;
    int32 RoomRow=0,RoomKit=INDEX_NONE;
    // Server: the player is choosing, after an elimination or on arrival in a room.
    bool bAwaitingReturn=false;
    bool bArrivalChoice=false,bArrivalAsked=false;
    // Client: the same choice is open on this screen.
    bool bChoosingReturn=false;
    UFUNCTION(Client,Reliable) void ClientChooseReturn(int32 Kit);
    UFUNCTION(Server,Reliable) void ServerChooseReturn(int32 Kit);
    // Row of the team list. The new name replicates to every open list at once.
    UFUNCTION(Server,Reliable) void ServerJoinTeam(int32 Choice);
    UFUNCTION(Client,Reliable) void ClientReturnReady();
    FString RoomAddress,RoomStatus;
    void RoomInput(FKey Key);
    bool SettingsOpen() const { return bSettingsOpen; }
    bool MapOpen() const { return bMapOpen; }
    // Solo development, or every player of an Alpha-Tester room. Admin is the inventory and flight, never immunity.
    bool AdminMode() const;
    bool SavedAdminSession() const;
    TSharedPtr<struct FPryorsAdminMenu> Admin;
    struct FPryorsAdminMenu& AdminMenu();
    // Flight of the admin. The server applies the same state, otherwise it corrects the client back to the ground.
    bool ToggleAdminFlight(APryorsCharacter& Runner);
    UFUNCTION(Server,Reliable) void ServerAdminFlight(bool bFly);
    UFUNCTION(Server,Reliable) void ServerAdminItem(uint8 Kind,int32 Index,const FString& Path,const FString& Name,bool bGround);
    UFUNCTION(Server,Reliable) void ServerAdminClear();
    // Editor. The server checks the reach and that the object belongs to this player's list.
    UPROPERTY(Replicated) TArray<FPryorsAdminPlaced> AdminPlaced;
    UFUNCTION(Server,Reliable) void ServerAdminSite(int32 Model,FVector AimPoint,float Yaw,int32 Serial);
    UFUNCTION(Client,Reliable) void ClientAdminSite(int32 Serial,FTransform Pose,float Distance);
    UFUNCTION(Server,Reliable) void ServerAdminPlace(uint8 Kind,int32 Index,const FString& Path,const FString& Name,FVector At,float Yaw);
    UFUNCTION(Server,Reliable) void ServerAdminEdit(AActor* Actor,uint8 Action,FVector At,float Yaw);
    UFUNCTION(Server,Unreliable) void ServerAdminDrag(AActor* Actor,FVector At,float Yaw);
    // Exact keeps the place in the air. Otherwise the player lands on the ground below it.
    UFUNCTION(Server,Reliable) void ServerAdminGo(FVector At,float Yaw,bool bExact);
    // Step of the noclip, 0 to 4.
    uint8 FlightSpeed=2;
    void SetFlightSpeed(int32 Step);
    UFUNCTION(Server,Reliable) void ServerAdminSpeed(uint8 Step);
    UFUNCTION(Client,Reliable) void ClientAdminStatus(const FString& Status,int32 Spawned);
    // Purchases at the TestZone desks of a shared room run on the server.
    UFUNCTION(Server,Reliable) void ServerAdminBoard(class APryorsHelicopter* Aircraft);
    UFUNCTION(Server,Reliable) void ServerTestZoneEquip(int32 Design,int32 Rarity,int32 Level);
    UFUNCTION(Server,Reliable) void ServerTestZoneAmmo(int32 Ammo);
    UFUNCTION(Server,Reliable) void ServerTestZoneGrenades(int32 Type);
    UFUNCTION(Server,Reliable) void ServerTestZoneCar(int32 Model,int32 Coat=-1,bool bStartDriving=false,int32 Skin=0);
    UFUNCTION(Server,Reliable) void ServerTestZonePractice(EPryorsTestZonePractice Action);
    bool ControlsOpen() const { return bSettingsOpen && SettingsPanel.OnKeys(); }
    bool CapturingKey() const { return bSettingsOpen && SettingsPanel.Keys.bCapture; }
    const PryorsKeys::FEditor& Keys() const { return SettingsPanel.Keys; }
    int32 SettingsSelection() const { return SettingsPanel.Row; }
    const PryorsSettingsPanel::FPanel& Settings() const { return SettingsPanel; }
    PryorsSettings::FValues MatchPrefs() const;
    // Position in the 1280 × 720 menu space of the shared Settings panel.
    bool SettingsMouse(FVector2D& MenuPosition) const;
    void SettingsPoint(FVector2D MenuPosition,bool bClick);
    void SettingsRelease();
private:
    friend struct FPryorsAdminMenu;
    friend struct FPryorsAlphaNet;
    friend struct FPryorsDamageTest;
    friend struct FPryorsFieldProbeAccess;
    friend struct FPryorsCargoTest;
    friend class APryorsFightDesk;
    friend struct FPryorsLootTest;
    friend struct FPryorsHomeKitProbe;
    friend struct FPryorsLobbySafeProbe;
    void ProcessTrade(int32 Id,bool Store,bool Use,int32 ItemId);
    bool ApplyCombatKit(APryorsCharacter& Runner,int32 Choice);
    UPROPERTY(Replicated)
    bool bFieldReady=false;
    // Item whose rounds are in the primary pool and in the pistol pool of the character. Server only.
    int32 MagazineItem[2]={0,0};
    // Server-only receipt for the last detachable magazine transfer.
    struct FReloadReceipt
    {
        TWeakObjectPtr<APryorsCharacter> Owner;
        double End=0;
        int32 Weapon=0,Loaded=0,Taken=0;
        TArray<FPryorsFieldItem> Pack,Pouch;
    } ReloadReceipt;
    UPROPERTY(Replicated)
#if !UE_BUILD_SHIPPING
    friend struct FPryorsSCProbe;
#endif
    TArray<FPryorsFieldItem> FieldPack;
    UPROPERTY(Replicated)
    TArray<FPryorsFieldItem> FieldEquipment;
    // Inside the pouch worn. Cell is the space.
    UPROPERTY(Replicated)
    TArray<FPryorsFieldItem> FieldPouch;
    UPROPERTY(Replicated)
    TArray<int32> FieldShortcuts;
    struct FKitAside
    {
        TArray<FPryorsFieldItem> Pack,Equipment,Pouch;
        TArray<int32> Shortcuts;
        PryorsCity::FBase Wallet;
        int32 Magazine[2]={0,0},HP=100,Armor=0,Charge=0,SpareCharge=0;
        uint8 Vest=0,Primary=0,Sidearm=1;
        bool bCompact=false,bHolstered=false;
    };
    TOptional<FKitAside> KitAside;
    UPROPERTY(Replicated)
    TArray<FPryorsFieldItem> FieldExternal;
    // Items of the open drawers still closed, and how fast this container goes.
    UPROPERTY(Replicated)
    TArray<FPryorsClosedItem> FieldClosed;
    UPROPERTY(Replicated)
    float FieldPace=1.f;
    UPROPERTY(Replicated)
    FString FieldTitle;
    UPROPERTY(Replicated)
    FString FieldSubtitle;
    UPROPERTY(Replicated)
    uint8 FieldContainerCells=30;
    UPROPERTY(Replicated)
    uint8 FieldCargoSlots=0;
    bool bFieldCargoTab=false;
    // Who owns the open container (a garage car): guild tag and player name. Empty for an unowned source.
    UPROPERTY(Replicated)
    FString FieldOwnerTag;
    UPROPERTY(Replicated)
    FString FieldOwner;
    void FieldCarOwner(const class APryorsCar& Car);
    int32 FieldRequest=0,FieldAuthorityRequest=0;
    bool bHoldingFurniture=false;
    FTimerHandle FurnitureTimer;
    TWeakObjectPtr<class APryorsFieldCache> OpeningFurniture;
    TWeakObjectPtr<APryorsCharacter> OpeningRunner;
    int32 OpeningHealth=0;
    void AdvanceFurniture();
    void ReleaseFurniture();
    // Shelf being emptied by this player. Server only.
    FTimerHandle ShelfTimer;
    TWeakObjectPtr<class APryorsFieldCache> EmptyingShelf;
    TWeakObjectPtr<APryorsCharacter> ShelfRunner;
    // What this player can take, in the order the hand passes. The rest stays on the boards.
    TArray<int32> ShelfPlan;
    int32 ShelfNext=0;
    // Start of the gesture, negative without one, and how many strokes it had before this one.
    double ShelfSince=-1;
    int32 ShelfTurn=0;
    // Cash this action may still take.
    int32 ShelfCash=0;
    // The sack is already drawn, so its items are not drawn one by one.
    bool bShelfQuiet=false;
    void AdvanceShelf();
    void AwaitShelf();
    void ReleaseShelf();
    uint8 FieldLocalMode=0,FieldAuthorityMode=0;
    TWeakObjectPtr<AActor> FieldTarget;
    int32 FieldPendingDelete=0;
    int32 FieldSelected=0,FieldPressed=0,FieldApplying=0;
    // The object whose grab was already heard.
    int32 FieldGrabbed=0;
    FVector2D FieldPressPoint=FVector2D::ZeroVector;
    FIntPoint FieldGrabOffset=FIntPoint::ZeroValue;
    bool bFieldPointerDown=false;
    // Object whose card stays open with its buttons.
    int32 FieldCard=0;
    // At the seller, whether that card was opened on the offer.
    bool bFieldCardOffer=false;
    // Quantity being chosen for part of a stack, and where it goes: the first free place there.
    struct FFieldSplit { int32 Id=0,Count=0,Total=0; uint8 Zone=0; bool bSliding=false; } FieldSplit;
    // Part just left in a container: it comes from the player's hand, so no reel stops for it.
    struct FFieldPlaced { uint8 Kind=0; int32 Count=0; double At=-1; } FieldPlaced;
    // Last object asked for by the quick move, so a click does not repeat it.
    int32 FieldAsked=0;
    double FieldAskedAt=0;
    // Quick move held down: the modifier plus the left button passes every object of one grid under the pointer.
    FKey FieldSweepKey;
    FKey FieldTransferOnlyKey;
    uint8 FieldSweepFrom=0,FieldSweepTo=0;
    FVector2D FieldSweepPoint=FVector2D::ZeroVector;
    TSet<int32> FieldSwept;
    // Objects waiting to pass, one at a time. "Take all" uses the same queue without a button held.
    TArray<int32> FieldQueue;
    double FieldQueueNext=0;
    // The furniture this window asked for, and when each of its reels stopped. An item seen before never stops again.
    TWeakObjectPtr<AActor> FieldSource;
    TMap<int32,double> FieldArrivals;
    TSet<int32> FieldKnown;
    // Closed items as this machine draws them. Counting is zero while they wait their turn. Turn is in pictures.
    struct FFieldSpin { double Dropped=0,Counting=0,Turn=0; bool bHeard=false; };
    TMap<int32,FFieldSpin> FieldSpins;
    double FieldSpunAt=0,FieldLandAt=0;
    // Loot sounds of this window: the reel in progress and everything still ringing.
    TArray<TWeakObjectPtr<class UAudioComponent>> FieldVoices;
    TWeakObjectPtr<class UAudioComponent> FieldReel;
    int32 FieldStage=0,FieldPlace=0;
    class UAudioComponent* FieldCue(const TCHAR* Name,float Pitch=1.f);
    void EndFieldCues();
    double FieldOpenedAt=0;
    // "Take all" goes on while items keep appearing. A second click stops it.
    bool bFieldTakeAll=false;
    double FieldTakeAt=0;
    void FieldRevealTick();
    void FieldSweepTick();
    void FieldQueueTick();
    void EndFieldSweep();
    void FieldSplitTick();
    void CloseFieldCard();
    void ClickFieldItem(uint8 FromZone,int32 Id,int32 Cell);
    void DiscardFieldItem(int32 Id);
    // Asks how many units go.
    void BeginFieldSplit(int32 Id);
    // At the seller: how many units of an object are on offer, and changing that number.
    int32 FenceOffered(int32 Id) const;
    void OfferFieldItem(int32 Id,int32 Units);
    bool LootsFurniture() const;
    bool FieldSplitInput(const FInputKeyEventArgs& Args);
    void SlideFieldSplit();
    void SetFieldMode(uint8 Mode);
    void RequestField(uint8 Mode,AActor* Target=nullptr);
    bool BeginField(APryorsCharacter& Runner,bool bHardcore=false);
    void SyncFieldPack(APryorsCharacter& Runner);
    void SyncFieldTarget(APryorsCharacter& Runner);
    bool CanAccessFieldTarget(const APryorsCharacter& Runner) const;
    bool FieldMouse(FVector2D& Position,float& Width,float& Height) const;
    void FieldButton(int32 Action);
    void FieldDefaultWeapon(APryorsCharacter& Runner);
    // A move returns the receiving stack id, or zero when refused.
    int32 MoveFieldItem(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell);
    // Trades places with the only object under the drop. Zero when it cannot.
    int32 SwapFieldItem(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell);
    int32 SplitFieldItem(int32 Request,int32 ItemId,uint8 RawZone,int32 Cell,int32 Count);
    // Server only, during one move: the object that is about to leave the destination, and the stack a split came from.
    int32 FieldLeaving=0,FieldOrigin=0;
    UFUNCTION(Client,Reliable) void ClientFieldResult(int32 Request,int32 ItemId,bool bAccepted);
    void PulseFieldItem(int32 ItemId,bool bAccepted);
    struct FFieldPulse { double Started; bool bAccepted; };
    TMap<int32,FFieldPulse> FieldPulses;
    int32 MoveToFieldPouch(APryorsCharacter& Runner,TArray<FPryorsFieldItem>& Source,FPryorsFieldItem Item,int32 Cell);
    bool bAdminMode=false;
    float FlightWalkAcceleration=0.f;
    void ApplyAdminFlight(APryorsCharacter& Runner,bool bFly);
    void SetSettingsOpen(bool bOpen);
    void SetMapOpen(bool bOpen);
    bool bMapOpen=false;
    void SettingsInput(APryorsCharacter& Runner,const FKey& Key,bool bRepeat);
    bool bSettingsOpen=false;
    PryorsSettingsPanel::FPanel SettingsPanel;
    UPROPERTY() TObjectPtr<class UPryorsSettingsWidget> SettingsView;
public:
    UPROPERTY() TObjectPtr<class UPryorsStoreWidget> StoreView;
private:
    void SettingsResult(PryorsSettingsPanel::EResult Result);
    void LeaveMatch();
    FTimerHandle LeavingMatch;
    bool SettingsStep(int32 Row,int32 Direction);
    bool SettingsSlide(int32 Row,float Fraction);
    TSet<FKey> MenuKeys;
#if !UE_BUILD_SHIPPING
    void Probe();
    FString ProbePath;
    FTimerHandle ProbeTimer;
#endif
};
