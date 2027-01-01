#pragma once

#include "CoreMinimal.h"
#include "PryorsCity.h"
#include "PryorsFieldInventoryUI.h"
#include "UObject/StrongObjectPtr.h"

class AHUD;
class APawn;
class APryorsPlayerController;
class UCanvas;

// Plot, phases, safe, pouch and storage in My Base. Every change is saved at once in the practice profile.
struct FPryorsHomePanel
{
    enum class EPage : uint8 { House, Safe, Store, Raid, Box, Rent, Mei, Market, Conversation, KeyRack };
    bool BackToMei();

    bool IsOpen() const { return bOpen; }
    void Open(APryorsPlayerController& PC,EPage Page,int32 PlotNumber=0);
    void Close(APryorsPlayerController& PC);
    void Tick(APryorsPlayerController& PC);
    void Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;

private:
    bool bAtMei=false;
    FVector2D LastPointer=FVector2D(-1,-1);
    void TickMei(APryorsPlayerController& PC);
    void DrawMei(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;
    int32 MeiPending=INDEX_NONE;
    bool bMeiUnlock=false;
    // Changes the saved profile and reads it again. The panel then shows what is really on the disk.
    bool Commit(APryorsPlayerController& PC,TFunctionRef<bool(PryorsCity::FBase&)> Change,bool bCue=true);
    // Goes to a page of the same panel, with its pictures.
    void Enter(APryorsPlayerController& PC,EPage Next);
    void Show(EPage Next);
    // Back to the page of the house, or out.
    void Leave(APryorsPlayerController& PC);
    // The storage and the gate box are the inventory of the game, so they have its scale and pointer.
    bool ShowsItems() const { return Page==EPage::Store || Page==EPage::Box || Page==EPage::KeyRack; }
    // The other pages have the look of the inventory too, in the scale of PryorsCleanCanvas.h.
    void TickRent(APryorsPlayerController& PC);
    void DrawRent(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;
    int32 RentalNumber=0;
    void TickHouse(APryorsPlayerController& PC);
    void HousePointer(APryorsPlayerController& PC,FVector2D Point,bool bPressed,bool bDown,double Now);
#if !UE_BUILD_SHIPPING
    friend struct FPryorsSCProbe;
    friend struct FPryorsHomeKitProbe;
    friend struct FPryorsKeyRackProbe;
    void ProbePurchase(APryorsPlayerController& PC,int32 Phase);
#endif
    void DrawHouse(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;
    void TickSafe(APryorsPlayerController& PC);
    void DrawSafe(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;
    void TickItems(APryorsPlayerController& PC);
    void ItemsPointer(APryorsPlayerController& PC,float W,float H,FVector2D Pt,bool bLeft,bool bRight);
    void DrawItems(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;
    PryorsFieldInventoryUI::FView ItemsView(FVector2D Cursor) const;
    int32 RoomOf(PryorsFieldInventoryUI::EZone Zone) const;
    void TickRaid(APryorsPlayerController& PC);
    void DrawRaid(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;

    EPage Page=EPage::House;
    PryorsCity::FBase Base;
    TWeakObjectPtr<APawn> Suspended;
    bool bOpen=false,bLoaded=false,bError=false;
    int32 Row=0;
    // What the gate box holds on the page of the raid.
    int32 Place=0;
    // On the raid page, how old the security is.
    // On the page of the house: the phase on screen, from zero, and what is being held down.
    struct FHold { int32 What=0,Index=0; double Since=0; };
    int32 Stage=0;
    FHold Hold;
    // The pictures of the page on screen: the four phases, the safe with its door, and the money with the icon of the safe.
    // The safe animation and fourth plan are never displayed together.
    enum { SafeArt=3, MoneyArt, ArtCount };
    TStrongObjectPtr<UTexture2D> Art[ArtCount];
    // On the pages with objects or money: the locker shown, what is held and the last one that moved or was refused.
    struct FGrab { int32 Room=INDEX_NONE,Cell=0; FIntPoint Offset=FIntPoint::ZeroValue; FVector2D From=FVector2D::ZeroVector; bool bMoved=false; };
    struct FPulse { int32 Room=INDEX_NONE,Cell=0; bool bOk=false; double At=0; };
    int32 Locker=0;
    FString OnlineStamp;
    int32 OnlineRead=-1,OnlineResult=0;
    bool bArmoury=false;
    int32 ArmouryLevel=0;
    int32 ArmedDesign=INDEX_NONE,ArmedLevel=INDEX_NONE;
    bool bArmedResearch=false,bArmedUpgrade=false;
    FGrab Grab;
    // The same gestures as the inventory: the open card, the object about to be deleted, the stack being split and the
    // stroke of the quick move, with the places still waiting for their turn.
    struct FChosen { int32 Room=INDEX_NONE,Cell=0; };
    struct FParting : FChosen { int32 Count=0,Total=0; bool bSliding=false; };
    struct FStroke { int32 Room=INDEX_NONE; FVector2D At=FVector2D::ZeroVector; TArray<int32> Seen; TArray<FChosen> Waiting; double Next=0; };
    FChosen Opened,Doomed;
    FParting Parting;
    FStroke Passing;
    // Closes the dialog or the card on screen. False when there was none.
    bool Dismiss();
    FPulse Pulse;
    // Opened at the object itself, not at the computer, so leaving closes the panel.
    bool bDirect=false;
    bool bRentArmed=false,bBrickChoice=false;
    uint64 OpenFrame=0;
    double FeedbackUntil=0,ChangedAt=0;
    FString Feedback;
};
