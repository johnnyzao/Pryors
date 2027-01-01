#pragma once

#include "CoreMinimal.h"
#include "HeistAudio.h"
#include "PryorsFieldGrid.h"
#include "PryorsLootReveal.h"
#include "GameFramework/Actor.h"
#include "PryorsFieldCache.generated.h"

class APryorsCharacter;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

// One place on a shelf. Id 0 is a place somebody has emptied.
USTRUCT()
struct FPryorsShownItem
{
    GENERATED_BODY()
    UPROPERTY() int32 Id=0;
    UPROPERTY() uint8 Kind=0;
    // Picture of the stack, for cash.
    UPROPERTY() bool bFull=false;
};

UCLASS()
class APryorsFieldCache : public AActor
{
    GENERATED_BODY()
    friend struct FHeistAudioTest;
public:
    enum EKind : uint8 { House, Locker, Crate, Safe, Person, VehicleCargo };

    APryorsFieldCache();
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    static APryorsFieldCache* Nearby(const APryorsCharacter& Runner,int32* ProductId=nullptr);
    // TestZone electronics. Open stock uses the existing shelf transfer, one physical item per press.
    UPROPERTY(ReplicatedUsing=OnRep_Shown)
    uint8 ElectronicsDisplay=0;
    bool IsProductDisplay() const { return ElectronicsDisplay>2; }
    bool ReachProduct(const APryorsCharacter& Runner,int32 Item) const;
    FVector ProductCentre(int32 Id) const;
    static APryorsFieldCache* Create(UWorld& World, EKind Kind, const FVector& Position,
        const FString& Name, TArray<FPryorsFieldItem> Contents, FRotator Rotation=FRotator::ZeroRotator);
    // Gesture anchor for opening. Reach is measured against the visible surfaces.
    FVector Handle() const;
    // Where items leave the piece at this moment: the drawer or door opened last, or the top.
    FVector SpillPoint() const;
    bool CanReach(const APryorsCharacter& Runner) const;
    static const TCHAR* Label(EKind Kind);

    UPROPERTY(Replicated)
    FString Title;
    // Server only. All viewers receive the same capacity, even after partial looting.
    uint8 BagCells=PryorsFieldGrid::Capacity;
    uint8 VehicleSlots=0;
    static constexpr float BagLifetime=300.f;
    UPROPERTY(Replicated)
    double BagExpiresAt=0;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    int32 FurnitureIndex=INDEX_NONE;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    int32 HeistSite=INDEX_NONE;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    uint8 FurnitureState=0;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    double OpeningUntil=0;
    void SetOpening(double Until);
    // Who is opening a piece that stands on its own. Server only: a building keeps its own list.
    TWeakObjectPtr<AController> OpeningBy;
    // Seconds the use key is held to open this piece. Zero opens with one press.
    double OpenSeconds() const;
    // False for panels and switches.
    bool HoldsLoot() const;
    // A display with loot behind glass, which is broken instead of opened (PryorsGlass.h).
    bool HasGlass() const;
    int32 GlassModel() const { return ModelId(); }
    // Server, once the opening has begun: where the runner strikes, in the world. Returns the UnlockGlass of the gesture,
    // zero when the glass is already gone.
    uint8 AimBlow(const APryorsCharacter& Runner,double Seconds,FVector& At);
    // Server: moves the reveal on. Called for every player looking inside; it stops when nobody is.
    void Search();
    bool IsHidden(int32 Item) const { return Hidden.Contains(Item); }
    // Server: what a player may know of the items still closed in the open drawers.
    TArray<FPryorsClosedItem> Closed() const;
    bool HidesCell(int32 Cell) const;
    float Tempo() const { return SearchPace; }
    void Reveal(int32 Item) { Hidden.Remove(Item); }
    void RevealAll();
    // Items still to appear. Which ones and how many stays on the server.
    UPROPERTY(Replicated)
    bool bSearching=false;
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    bool bAlertLight=false;
    void SetAlertLight(bool Enabled);
    UPROPERTY(ReplicatedUsing=OnRep_Drilling) bool bDrilling=false;
    UFUNCTION() void OnRep_Drilling();
    void SetDrilling(bool Active);
    UFUNCTION(NetMulticast,Reliable) void MulticastHeistContact(uint8 Contact);
    HeistAudio::FDrill DrillAudio;
    void SetFurnitureState(uint8 State);
    // Left out of the draw on this visit: plain scenery until the next refill.
    UPROPERTY(Replicated)
    bool bBare=false;
    void SetBare(bool Bare);
    UPROPERTY(ReplicatedUsing=OnRep_Kind)
    uint8 Kind=House;
    TArray<FPryorsFieldItem> Stock;
    // Police file sticking out of a dropped bag, by its item number, or zero.
    UPROPERTY(ReplicatedUsing=OnRep_Folder)
    int32 Folder=0;
    // Server: after the contents of a dropped bag change.
    void ShowFolder();
    UFUNCTION()
    void OnRep_Folder();

    // Shelves never open: what they hold stands on the boards and each press takes one batch without a window.
    bool IsShelf() const;
    int32 PickupSize() const;
    // The bars of a gold cart are taken from their place one by one, by a runner standing still.
    bool IsCart() const;
    bool InSight() const { return IsShelf() || IsCart(); }
    // Server: puts on the boards what the stock holds now. Whatever stays keeps its place.
    void Expose();
    const FPryorsShownItem* FindShown(int32 Item) const;
    // Items still on the boards, board by board.
    TArray<int32> Shown() const;
    // The same items in the order a hand empties the shelf: from the bottom board up, to and fro, ending beside the free arm.
    // A row of decoration is one more object, with a number below zero.
    TArray<int32> Sweep(bool bRightArm) const;
    int32 PlaceOf(int32 Item) const;
    static int32 BoardOf(int32 Row) { return -1-Row; }
    // Distance from the middle to the left of whoever faces the shelf.
    double ShelfSide(int32 Place) const;
    // Server: rows of books or goods on the boards without loot. They are scenery, but they leave with the loot.
    void Dress();
    // Server: the hand has taken the row of this board.
    void Undress(int32 Board);

    // What this machine already knows of the search, for the sound of each stage.
    uint8 StagesOpen() const { return Drawn; }

private:
    UPROPERTY(ReplicatedUsing=OnRep_Shown)
    TArray<FPryorsShownItem> OnBoards;
    int32 FullShelfStock=0; // Server only. Empty slots and decorative rows are not loot.
    UFUNCTION()
    void OnRep_Shown();
    void ShowElectronics();
    UPROPERTY()
    TArray<TObjectPtr<UStaticMeshComponent>> ShownParts;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Paper;
    static constexpr int32 Boards=5;
    // Boards from the floor up.
    static constexpr int32 Upwards[Boards]={4,2,1,0,3};
    // One bit for each board that still has its row.
    UPROPERTY(ReplicatedUsing=OnRep_Dressed)
    uint8 Dressed=0;
    UFUNCTION()
    void OnRep_Dressed();
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Rows[Boards];
    FTimerHandle RowTimer;
    // One of the bars drawn with the cart.
    static constexpr int32 Bars=3;
    UStaticMeshComponent* Bar(int32 Place) const;
    // Top of a board, in actor space.
    double BoardTop(int32 Board) const;
    // Foot of a place on the boards, in actor space.
    FVector ShelfPlace(int32 Place) const;
    FVector ShownCentre(int32 Place) const;
    UFUNCTION()
    void OnRep_Furniture();
    // Drawers opened so far, from the bottom up. One for anything else that is open.
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    uint8 Drawn=0;
    // Rarity plus one of the item that is counting. Each machine climbs to it by itself. Zero is dark.
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    uint8 Glow=0;
    // Changes with each count, since two items in a row can share a rarity.
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    uint8 CountTurn=0;
    // Width plus height of that item, which sets the length of its count.
    UPROPERTY(Replicated)
    uint8 CountSides=2;
    UPROPERTY(Replicated)
    float SearchPace=1.f;
    uint8 TurnSeen=0;
    double LitAt=0;

    // Server side of the search.
    TArray<int32> Hidden;
    TMap<int32,uint8> Shelf;
    PryorsLootReveal::FClock Clock;
    double SearchedAt=-1;
    bool bSearched=false;
    // Item whose count was last published.
    int32 Counted=0;
    void BeginSearch();
    void Publish(int32 Opened,uint8 Lit,int32 Item=0,uint8 Sides=2);

    // Each machine draws the travel. Slid goes from 0 to 1 and ends at Goal.
    static constexpr int32 Groups=PryorsLootReveal::MostStages;
    double Slid[Groups]={}, SlidFrom[Groups]={}, Goal[Groups]={}, PulledAt[Groups]={};
    uint8 Heard=0;
    int32 ModelId() const;
    PryorsLootReveal::EShape Shape() const;
    // Dial, wheel and bolts of a safe: 0 locked, 1 free. They run while somebody holds the key and spin back if it is let go.
    double Turned=0;
    bool HasLock() const;
    // True while the lock still has something to do.
    bool TendLock(float Delta);
    bool Settled(int32 Group) const { return Slid[Group]==Goal[Group]; }
    void LayOut();
    void SoundDrawer() const;
public:
    // One slide of any drawer: its sound and its mark on screen, on this machine.
    static void PlayDrawer(const AActor& Piece,const TCHAR* Name,const FVector& At);
private:
    TArray<TWeakObjectPtr<UStaticMeshComponent>> FurnitureParts;
    TWeakObjectPtr<UStaticMeshComponent> Trays[Groups];
    // The closed piece is in place, in one mesh, instead of its body.
    bool bWhole=true;

    // Point of the blow on the pane (PryorsGlass::Strike). Zero before the first one.
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    FIntPoint Struck=FIntPoint::ZeroValue;
    // Blows of the opening in progress. The last one breaks the glass, the one before only cracks it.
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    uint8 Blows=0;
    // What an opening that was called off left behind: 1 cracked, 2 broken.
    UPROPERTY(ReplicatedUsing=OnRep_Furniture)
    uint8 Damage=0;
    // From piece space, with the floor at zero, to actor space.
    FTransform Stand;
    // The intact panes. The struck one gives its place to Shards.
    TWeakObjectPtr<UStaticMeshComponent> Panes[2];
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Shards;
    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> ShardPaint;
    FIntPoint ShardsOf=FIntPoint::ZeroValue;
    uint8 GlassShown=0;
    double BrokeAt=0;
    // When the last blow was due here, to tell a break that is happening from one that is only news to this machine.
    double BlowDue=-60;
    uint8 GlassTake=0;
    FTimerHandle GlassTimer;
    void ShowGlass();
    void SoundGlass(bool bBreaks);

    // Largest moving panel of each group, closed, in actor space.
    struct FFace { FVector Centre=FVector::ZeroVector, Size=FVector::ZeroVector, Slide=FVector::ZeroVector; bool bSwings=false; };
    FFace Faces[Groups];
    int32 FaceNow() const;

    // Two soft planes in the open drawer. No light and no particles.
    TWeakObjectPtr<UStaticMeshComponent> GlowPlanes[2];
    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> GlowPaint;
    float Shine=0;
    void TendGlow(float Delta);
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Mesh;
    UFUNCTION()
    void OnRep_Kind();
};
