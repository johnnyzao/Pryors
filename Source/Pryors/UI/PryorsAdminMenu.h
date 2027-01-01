#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class AActor;
class AHUD;
class APryorsCharacter;
class APryorsPlayerController;
class UCanvas;
class UTexture;

// The administrator menu, direction Ink, chosen by the player on 29 December 2026. The world stays live behind it.
// PryorsAdminMenu.cpp holds the catalogue and what each row does on the authority, PryorsAdminTree.cpp the order of the
// lists and the keys, PryorsAdminEditor.cpp the objects in the world and PryorsAdminPanel.cpp the drawing.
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
        SpecialFinish,
        Helicopter
    };
    // Index of a CarOption. The first one swaps whatever the car wears.
    enum ECarOption : int32 { SwapTires, Workshop, StandardTires, ArmoredTires };
    // Index of the light actions of the street.
    enum ELight : int32 { SwapLight=121920, DayLight=121922, NightLight=121923 };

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

    // One row. Left and right walk through Values, with one entry for each of them.
    struct FNode
    {
        enum EDo : uint8 { List, Noclip, Go, Return, PlacedList, Select, RemoveAll, Use };
        FString Name, Detail, Verb;
        const TCHAR* Label = TEXT("");
        TArray<FString> Values;
        TArray<FEntry> Entries;
        TArray<TSharedRef<FNode>> Kids;
        FString Path;
        FVector At = FVector::ZeroVector;
        float Yaw = 0;
        TWeakObjectPtr<AActor> Actor;
        EDo Do = Use;
        int32 Value = 0;
        bool bDanger = false;
        const FEntry* Entry() const { return Entries.IsEmpty() ? nullptr : &Entries[FMath::Min(Value, Entries.Num() - 1)]; }
        bool Opens() const { return Do == List || Do == PlacedList; }
    };
    using FRow = TSharedRef<FNode>;

    bool bOpen = false;
    FString Status;
    inline static constexpr int32 MoneySteps[] = {10000,25000,100000,250000,500000,0};
    TArray<FEntry> Items;
    TArray<TWeakObjectPtr<AActor>> Spawned;
    // Items a client spawned through the server, as the server reports them.
    int32 RemoteSpawned = 0;

    void RefreshCatalog();
    void SetOpen(APryorsPlayerController& PC, bool bEnable);
    int32 SpawnedCount() const;
    // Runs on the authority: the listen host directly, a client through ServerAdminItem.
    void Apply(APryorsPlayerController& PC, APryorsCharacter& Runner, const FEntry& Entry, bool bForceWorldSpawn);
    // Transparent picture of an item, or null.
    static UTexture* Picture(const FEntry& Entry);

    // PryorsAdminTree.cpp
    TArray<FRow> Rows() const;
    TSharedPtr<FNode> Current() const;
    const FString& Title() const;
    bool Searching() const { return Query.IsSet(); }
    // Opens the list that holds an item, with its row and value chosen.
    bool Find(EKind Kind, int32 Index);
    void Search(const FString& Text);
    // True when the key belongs to the menu or to the editor. Movement, the view and noclip always pass.
    bool Input(APryorsPlayerController& PC, const FKey& Key, EInputEvent Event);

    // PryorsAdminEditor.cpp
    static bool Flying(const APryorsPlayerController& PC);
    static bool Placeable(const FEntry& Entry);
    // Authority only. A car that is still loading arrives a moment later.
    void Place(APryorsPlayerController& PC, const FEntry& Entry, const FVector& Ground, float Yaw);
    void Edit(APryorsPlayerController& PC, AActor* Actor, uint8 Action, const FVector& Ground, float Yaw);
    void Track(APryorsPlayerController& PC, AActor& Actor, const FEntry& Entry, float Lift);
    void PreviewVehicle(APryorsPlayerController& PC,int32 Model,FVector AimPoint,float Yaw,int32 Serial);
    void ReceiveSite(int32 Serial,const FTransform& Pose,float Distance);
    void ClearSpawned(APryorsPlayerController& PC);

    // PryorsAdminPanel.cpp. True when it takes the screen from the match HUD.
    bool Draw(AHUD& HUD, UCanvas& Canvas, APryorsPlayerController& PC);

    enum EEdit : uint8 { Move, Copy, Remove };

private:
    struct FStep { TSharedPtr<FNode> List; int32 Row = 0; };
    TSharedPtr<FNode> Root, ObjectList, PlacedRow;
    TArray<FStep> Stack;
    TArray<FRow> Recent;
    TOptional<FString> Query;
    TArray<FRow> Found;
    int32 FoundRow = 0;
    TWeakPtr<FNode> Sure;
    double SureUntil = 0;
    bool bObjectsReady = false;
    int32 PlacedSeen = INDEX_NONE;

    void BuildTree(const APryorsPlayerController& PC);
    void LoadObjects();
    void FillObjects();
    void FillPlaced(const APryorsPlayerController& PC);
    void Refind();
    int32& Row() { return Query ? FoundRow : Stack.Last().Row; }
    int32 Row() const { return Query ? FoundRow : Stack.Last().Row; }
    void StepRow(const APryorsPlayerController& PC, int32 Way);
    void Change(APryorsPlayerController& PC, int32 Way);
    void Use(APryorsPlayerController& PC);
    void Back(const APryorsPlayerController& PC);
    void Section(const APryorsPlayerController& PC, int32 Way);
    void Remember(const FRow& Used);
    bool Type(const APryorsPlayerController& PC, const FKey& Key);
    void Execute(APryorsPlayerController& PC, APryorsCharacter& Runner, const FEntry& Entry);
    AActor* SpawnMeshInFront(APryorsPlayerController& PC, APryorsCharacter& Runner, const FString& Path, const FString& Label);

    // Editor of the local player.
    TWeakObjectPtr<AActor> Ghost, Hovered, Selected, Grabbed;
    FString GhostKey;
    FVector Spot = FVector::ZeroVector;
    float GrabYaw = 0;
    int32 Turn = 0;
    double SentMove = 0;
    TOptional<FTransform> Previous;
    // The newest object when a copy was ordered. The next one goes to the hand.
    TWeakObjectPtr<AActor> Awaiting;
    bool bAwaiting = false;
    double GhostAt = -1;
    // What each placed actor came from, for its copies. Authority only.
    TMap<TWeakObjectPtr<AActor>, FEntry> Sources;

    void Frame(APryorsPlayerController& PC);
    void ShowGhost(APryorsPlayerController& PC);
    void DropGhost();
    // Ground the player points at, in reach. Near is the distance without a target.
    FVector AimSpot(const APryorsPlayerController& PC, float Near, const AActor* Ignore) const;
    float PlaceYaw(const APryorsPlayerController& PC, const FEntry& Entry) const;
    bool EditorKey(APryorsPlayerController& PC, const FKey& Key, EInputEvent Event);
    void Click(APryorsPlayerController& PC);
    void SendEdit(APryorsPlayerController& PC, AActor& Actor, EEdit Action, const FVector& Ground, float Yaw);
    void Drop(APryorsPlayerController& PC);
    void Aim(APryorsPlayerController& PC, AActor& Actor);
    void Go(APryorsPlayerController& PC, const FVector& At, float Yaw);
    TArray<TSharedPtr<struct FPryorsSiteSearch>> SiteQueue;
    TSharedPtr<struct FPryorsSiteSearch> LastPreview;
    void QueueSite(APryorsPlayerController& PC,const FEntry& Entry,FVector At,float Yaw,AActor* Moving=nullptr,int32 Serial=0);
    void SearchSites(APryorsPlayerController& PC);
    bool FinishSite(APryorsPlayerController& PC,const FPryorsSiteSearch& Site);
    int32 PreviewSerial=0,PreviewModel=INDEX_NONE;
    FVector PreviewAim=FVector::ZeroVector;
    float PreviewYaw=0,SiteDistance=0;
    FTransform PreviewPose=FTransform::Identity;
    bool bSiteReady=false,bPreviewPending=false;
    friend class APryorsPlayerController;
    double PlacedUntil=0;
    double NextPreview=0;
    void PlaceCar(APryorsPlayerController& PC, const FEntry& Entry, const FVector& Ground, float Yaw);

    // Panel: how far it is open and since when the row is painted.
    float Blend = 0;
    double DrawnAt = 0, PaintedAt = 0;
    const FNode* PaintedRow = nullptr;
};
