#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "PryorsBetLayout.h"

class ACameraActor;
class AHUD;
class APryorsPlayerController;
class UCanvas;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class USpotLightComponent;
class UStaticMeshComponent;
class UTextureRenderTarget2D;
namespace PryorsHUDCanvas { struct FHUDText; }

// The betting tables of the yard: roulette, blackjack and the one for the fights. Look and flow approved on 30 December 2026.
// The yard runs alone for now, so this holds the tables and the one player. Every sum comes from PryorsCasinoRules.h, and chips
// are in the saved profile: what is lost leaves it when the bets close, so nobody undoes a round by quitting.
struct FPryorsBetTables
{
    enum ETable : int32 { Wheel, Cards, Fight, Count };
    static constexpr int32 Values=5;
    static constexpr auto Worths=PryorsCasino::FFightBook::Chips;
    using FChips=TStaticArray<int32,Values>;

    void Start(UWorld& World);
    bool JoinBoard(APryorsPlayerController& PC,class APryorsBout& Bout,int32 Index);
    void Balance(const class APryorsFightDesk& Desk,const FString& Message);
    void Tick(APryorsPlayerController& PC,float Dt);
    // The visit ends. A hand in play stands as it is and is paid.
    void Quit();
    bool AtFightPaper() const { return Seat==Fight; }
    bool Seated() const { return Seat!=INDEX_NONE; }
    bool Join(APryorsPlayerController& PC,int32 Table);
    // False with something at stake. By force the round is settled at once.
    bool Leave(APryorsPlayerController& PC,bool bForce=false);
    void Key(APryorsPlayerController& PC,const FKey& Pressed);
    void Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const;

private:
    friend struct FPryorsBetProbe;
    enum class EPhase : uint8 { Bet, Spin, Pay, Play };
    // A chip or a card on its way somewhere, or at rest.
    struct FPiece
    {
        int32 Id=0,Cell=0;
        bool bCard=false,bGone=false;
        FVector Pos=FVector::ZeroVector,From=FVector::ZeroVector,To=FVector::ZeroVector;
        float Time=1,Take=0,Lift=0,Yaw=0;
        // 1 shows the face of a card, 0 its back.
        float Face=1,FaceFrom=1,FaceTo=1;
    };
    struct FStake
    {
        PryorsBetLayout::FPlace Place;
        TArray<TPair<int32,int32>> Chips; // value index and piece
        int64 Worth=0;
        bool bWon=false;
    };
    struct FTable
    {
        TWeakObjectPtr<UInstancedStaticMeshComponent> Chips,Cards;
        TWeakObjectPtr<UStaticMeshComponent> Paper;
        TWeakObjectPtr<USpotLightComponent> Lamp;
        TWeakObjectPtr<UTextureRenderTarget2D> Ink;
        FTransform Frame;
        TArray<FPiece> Pieces;
        bool bMoved=false,bInk=false;
    };
    struct FHint { FKey Key; FString Name,What; bool bOn=true,bRight=false; };
    struct FTouch { FBox2f Box; int32 Id=0; };

    // Table space in centimetres, from a point of the paper and a height in units of the drawing.
    FVector On(int32 Table,double PX,double PY,double High) const;
    FVector House(int32 Table) const;
    FVector Mine(int32 Table) const;
    int32 Add(int32 Table,bool bCard,int32 Cell,const FVector& From);
    FPiece* Piece(int32 Table,int32 Id);
    void Send(int32 Table,int32 Id,const FVector& To,float Take,float Wait=0,float Lift=7.7f,bool bGone=false,float Face=-1);
    void After(double Seconds,TFunction<void()> Do) { Later.Emplace(Clock+Seconds,MoveTemp(Do)); }
    void Upload(FTable& Table);
    void Numbers();

    int64 Held() const;
    static FChips Split(int64 Worth);
    // The same sum with small chips to bet with, and not only the largest ones.
    static FChips Mix(int64 Worth);
    void Regroup(int64 Change);
    int64 Staked() const;
    FStake* StakeAt(const PryorsBetLayout::FPlace& Place,bool bMake);
    void Put(FStake& Stake,int32 Value);
    void TakeBack(FStake& Stake);
    void Sweep(FStake& Stake,bool bWin);
    void Pay(const FStake& Stake,int64 Worth);
    void ClearBets();
    // Notes of the pouch and chips change together in the saved profile, or not at all.
    bool Save(int64 Notes,int64 Chips);
    // What a hand gives back. A profile in use is tried again until it takes it.
    void Give(int64 Notes,int64 Chips);

    void OpenWheel();
    void CloseWheel();
    void TickWheel(float Dt);
    void OpenCards();
    void Deal();
    void Sync(double FirstWait=0);
    void Next();
    void Settle();
    void Busy(double Seconds);
    enum class EAct : uint8 { Hit, Stand, Double, Split };
    bool Can(EAct Act) const;
    void Act(EAct Act);

    void Point(APryorsPlayerController& PC);
    bool Mouse(const APryorsPlayerController& PC,float& X,float& Y) const;
    void Click(APryorsPlayerController& PC,bool bBack);
    void Touch(APryorsPlayerController& PC,int32 Id);
    void Exchange(int32 Value);
    void ExchangeAll();
    void Tell(const FString& Message,double Seconds=2.6);
    TArray<FHint> Hints() const;
    void Look(int32 View);
    void DrawInk(APryorsPlayerController& PC);
    void Show(APryorsPlayerController& PC,bool bShow);

    FTable Tables[Count];
    TWeakObjectPtr<UStaticMeshComponent> Rotor,Ball;
    TWeakObjectPtr<UInstancedStaticMeshComponent> Plates;
    TWeakObjectPtr<ACameraActor> Camera;
    TWeakObjectPtr<UWorld> World;
    TArray<TPair<double,TFunction<void()>>> Later;
    TArray<TWeakObjectPtr<AActor>> Hidden;
    double Clock=0;
    int32 NextId=1;
    int64 OwedNotes=0,OwedChips=0;
    double TryAt=0;

    TWeakObjectPtr<class APryorsBout> Venue;
    TWeakObjectPtr<class APryorsFightDesk> Counter;
    int32 BoardIndex=INDEX_NONE,MyStake=0,MyPick=-1;
    double RedrawAt=0;
    // The player.
    bool bServerWallet=false;
    int32 Seat=INDEX_NONE;
    double SeatedFor=0,ShowIn=0;
    FVector EyeFrom=FVector::ZeroVector,EyeTo=FVector::ZeroVector,LookFrom=FVector::ZeroVector,LookTo=FVector::ZeroVector;
    float Glide=1;
    FChips Have=FChips(InPlace,0);
    int32 Pouch=0,Pick=2,Tab=0;
    int32 InPouch=0,ChangeLeft=0;
    bool bExchange=false;
    TOptional<PryorsBetLayout::FPlace> Over;
    // Set only by the probe, which has no mouse.
    TOptional<FVector2f> Pointer;
    FString Told;
    double ToldAt=0,ToldUntil=0;
    mutable TArray<FTouch> Touches;

    // Roulette, on its own clock with or without a player.
    EPhase WheelPhase=EPhase::Bet;
    double WheelLeft=20,WheelTime=0,Angle=0,Spin=0;
    int32 Result=INDEX_NONE;
    float Ring=0;
    bool bPaid=false;
    TArray<FStake> Bets;
    TArray<int32> Past;

    // Blackjack.
    EPhase CardPhase=EPhase::Bet;
    double CardLeft=12;
    FStake Base;
    PryorsCasino::Blackjack::FShoe Shoe;
    PryorsCasino::Blackjack::FRound Round;
    TArray<int32> HandCards[2],HouseCards;
    bool bBusy=false,bLive=false,bShown=false;
};
