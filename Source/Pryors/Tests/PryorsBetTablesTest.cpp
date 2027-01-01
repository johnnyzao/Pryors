#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Components/InstancedStaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PryorsBetTables.h"
#include "PryorsCharacter.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "UnrealClient.h"

// Pryors.TestBetTables, in the yard with a profile of its own (-UserDir): joins the tables, trades, bets, spins, plays and leaves.
// Pictures go to -BetShots=<folder>.
struct FPryorsBetProbe
{
    using FT=FPryorsBetTables;
    int32 Stage=0,Hands=0,Doubles=0,Splits=0;
    double Waited=0,Total=0;
    int64 Expect=0,Before=0;
    FString Folder,Failure;
    bool bShot=false;

    void Next() { ++Stage; Waited=0; bShot=false; }
    void Check(bool bGood,const FString& What)
    {
        UE_LOG(LogTemp,Display,TEXT("BET_TABLES %s %s"),bGood ? TEXT("ok") : TEXT("BAD"),*What);
        if (!bGood && Failure.IsEmpty()) Failure=What;
    }
    void Shot(const TCHAR* Name) { if (!bShot && !Folder.IsEmpty()) FScreenshotRequest::RequestScreenshot(Folder/Name,true,false); bShot=true; }
    static void Press(APryorsPlayerController& PC,const FKey& Key)
    {
        PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key,IE_Pressed,1.f));
        PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key,IE_Released,0.f));
    }
    static int64 Wealth() { PryorsCity::FBase A; return A.Load() ? int64(A.Chips)+A.Pouch+A.Credits : -1; }
    // The hand goes over a point of the paper through the real camera.
    static void Hover(FT& T,APryorsPlayerController& PC,double X,double Y)
    {
        FVector2D At;
        PC.ProjectWorldLocationToScreen(T.Tables[T.Seat].Frame.TransformPosition(T.On(T.Seat,X,Y,.05)),At);
        T.Pointer=FVector2f(At);
        T.Point(PC);
    }
    static void Stand(APryorsPlayerController& PC,APryorsCharacter& P,int32 Table,double Out=.957)
    {
        using namespace PryorsMatinePlan;
        const auto& Plan=Tables[Table];
        const FSpot At1=At(Plan.Frame,Plan.Paper+.1,-Out);
        const FVector Here=PryorsMatine::Point(At1.X,At1.Y,1),Way=PryorsMatine::Point(Plan.Frame.X,Plan.Frame.Y,1)-Here;
        P.SetActorLocation(FVector(Here.X,Here.Y,P.GetActorLocation().Z),false,nullptr,ETeleportType::TeleportPhysics);
        PC.SetControlRotation(FRotator(-14,Way.Rotation().Yaw,0));
    }
    bool Done()
    {
        UE_LOG(LogTemp,Display,TEXT("BET_TABLES %s %s"),Failure.IsEmpty() ? TEXT("PASS") : TEXT("FAIL"),*Failure);
        FPlatformMisc::RequestExit(false,TEXT("BetTables"));
        return false;
    }

    bool Tick(APryorsLobbyMode& Lobby,APryorsPlayerController& PC,APryorsCharacter& P,float Dt)
    {
        FT& T=Lobby.Tables;
        Waited+=Dt; Total+=Dt;
        if (Total>170) { Check(false,FString::Printf(TEXT("stage %d took too long"),Stage)); return Done(); }
        switch (Stage)
        {
        case 0:
        {
            FString User;
            if (!FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User)) { Check(false,TEXT("needs a profile of its own")); return Done(); }
            FParse::Value(FCommandLine::Get(),TEXT("BetShots="),Folder);
            PryorsCity::FBase A;
            A.Load();
            A.Pouch=20000; A.Chips=0;
            Check(A.Save(),TEXT("profile written"));
            // Old and new profiles.
            PryorsCity::FBase One,Two;
            One.Pouch=70; One.Chips=12350;
            Check(Two.Decode(One.Encode()) && Two.Chips==12350 && Two.Pouch==70,TEXT("chips in the profile"));
            One.Chips=0;
            const FString Plain=One.Encode();
            Check(Two.Decode(Plain) && !Two.Chips,TEXT("profile without chips"));
            Before=Wealth();
            Stand(PC,P,FT::Wheel,3.4);
            Next(); break;
        }
        case 1:
            if (Waited>2) Shot(TEXT("1-tables.png"));
            if (Waited>2.5) { Stand(PC,P,FT::Wheel); Next(); }
            break;
        case 2:
            if (Waited>1) Shot(TEXT("2-caption.png"));
            if (Waited<1.5) break;
            Check(Lobby.Spot(PC)==PryorsMatinePlan::Roulette,TEXT("roulette is the spot"));
            Press(PC,PryorsKeys::Get(EPryorsAction::Use));
            Check(T.Seat==FT::Wheel && T.bExchange,TEXT("joined with the exchange open"));
            Next(); break;
        case 3:
            if (Waited<2) break;
            Shot(TEXT("3-exchange.png"));
            if (Waited<2.4) break;
            T.ExchangeAll();
            Check(T.Held()==20000 && T.Pouch==0 && Wealth()==Before,TEXT("all notes became chips"));
            T.Tab=1; T.Exchange(4); T.Exchange(3); T.Exchange(2);
            Check(T.Held()==16000 && T.Pouch==4000 && Wealth()==Before,TEXT("chips became notes"));
            // Small ones for the bets.
            T.Tab=0;
            for (int32 I=0;I<4;++I) { T.Exchange(0); T.Exchange(1); }
            Press(PC,EKeys::Tab);
            Check(!T.bExchange && T.Have[2]>=4 && T.Have[3]>=3,TEXT("exchange closed, with chips to bet"));
            T.OpenWheel();
            Next(); break;
        case 4:
        {
            if (Waited<.3) break;
            Press(PC,EKeys::One);
            struct FAt { double X,Y; PryorsBetLayout::EBet Kind; } Spots[]={{82+5*66+33,36+88+44,PryorsBetLayout::EBet::Number},{82+2*66,36+44,PryorsBetLayout::EBet::Split},
                {82+3*66,36+88,PryorsBetLayout::EBet::Corner},{82+100,36+3*88+28,PryorsBetLayout::EBet::Dozen}};
            for (const FAt& S : Spots)
            {
                Hover(T,PC,S.X,S.Y);
                Check(T.Over && T.Over->Kind==S.Kind,FString::Printf(TEXT("the hand finds bet %d"),int32(S.Kind)));
                Press(PC,EKeys::LeftMouseButton);
            }
            Check(T.Staked()==200,TEXT("four chips on the paper"));
            Press(PC,EKeys::RightMouseButton);
            Check(T.Staked()==150,TEXT("one taken back"));
            Press(PC,EKeys::R);
            Check(!T.Staked(),TEXT("cleared"));
            Press(PC,EKeys::Four);
            Hover(T,PC,82+66*5,36+3*88+56+30);
            for (int32 I=0;I<3;++I) Press(PC,EKeys::LeftMouseButton);
            Press(PC,EKeys::Three);
            for (const FAt& S : Spots) { Hover(T,PC,S.X,S.Y); Press(PC,EKeys::LeftMouseButton); }
            Hover(T,PC,82+66*8,36+88);
            Check(T.Staked()==5000,TEXT("bets for the round"));
            Before=Wealth();
            Next(); break;
        }
        case 5:
            Hover(T,PC,82+66*8,36+88);
            if (Waited>.8) Shot(TEXT("4-bets.png"));
            if (Waited<1.2) break;
            T.WheelLeft=.01;
            Next(); break;
        case 6:
            if (T.WheelPhase!=FT::EPhase::Spin) break;
            if (!Expect)
            {
                Expect=Before;
                for (const auto& S : T.Bets) Expect+=PryorsCasino::Roulette::Return({S.Place.Kind,S.Place.At,S.Worth},T.Result)-S.Worth;
                Check(Wealth()==Expect,TEXT("the round is saved when the bets close"));
                Press(PC,EKeys::BackSpace);
                Check(T.Seat==FT::Wheel,TEXT("nobody leaves with a stake on a spin"));
            }
            if (T.Spin>3) Shot(TEXT("5-spin.png"));
            if (T.Spin>7.6) { bShot=false; Shot(*FString::Printf(TEXT("6-result-%d.png"),T.Result)); Next(); bShot=true; }
            break;
        case 7:
            if (T.WheelPhase!=FT::EPhase::Pay) break;
            Next(); break;
        case 8:
            if (Waited>3.9) Shot(TEXT("7-paid.png"));
            if (T.WheelPhase!=FT::EPhase::Bet) break;
            Check(T.Held()+T.Pouch==Expect-[]{ PryorsCity::FBase A; A.Load(); return int64(A.Credits); }(),TEXT("the hand has what the profile says"));
            Press(PC,EKeys::BackSpace);
            Check(!T.Seated() && P.InputEnabled() && !PC.bShowMouseCursor,TEXT("left the roulette"));
            Next(); break;
        case 9:
            if (Waited<1.3) break;
            Check(PC.GetViewTarget()==&P && !PC.HiddenActors.Contains(&P),TEXT("camera and body are back"));
            Stand(PC,P,FT::Fight);
            Next(); break;
        case 10:
            if (Waited>1) Shot(TEXT("8-fight.png"));
            if (Waited<1.5) break;
            Press(PC,PryorsKeys::Get(EPryorsAction::Use));
            Check(T.Seat==FT::Fight,TEXT("fight paper available alone"));
            Stage=20; Waited=0; bShot=false; break;
        case 20:
            if (Waited>1.8) Shot(TEXT("8-empty.png"));
            if (Waited<2.4) break;
            Press(PC,EKeys::BackSpace);
            Check(!T.Seated(),TEXT("left the empty fight paper"));
            Stand(PC,P,FT::Cards);
            Stage=11; Waited=0; bShot=false; break;
        case 11:
            if (Waited<.6) break;
            Press(PC,PryorsKeys::Get(EPryorsAction::Use));
            Check(T.Seat==FT::Cards,TEXT("joined blackjack"));
            Next(); break;
        case 12:
        {
            if (Waited<2 || T.CardPhase!=FT::EPhase::Bet) break;
            if (Hands==10) { Stage=14; Waited=0; bShot=false; break; }
            Press(PC,EKeys::Two);
            Hover(T,PC,170,360);
            Before=Wealth();
            Press(PC,EKeys::LeftMouseButton); Press(PC,EKeys::LeftMouseButton);
            Check(T.Staked()==200,TEXT("stake in the circle"));
            Press(PC,EKeys::E);
            Check(T.bLive && Wealth()==Before-200,TEXT("the stake left the profile"));
            ++Hands;
            Next(); break;
        }
        case 13:
            if (T.CardPhase==FT::EPhase::Play)
            {
                if (T.bBusy || Waited<1.2) break;
                if (Hands==1 && Waited<1.7) { Shot(TEXT("9-cards.png")); break; }
                if (T.Can(FT::EAct::Split)) { Press(PC,EKeys::G); ++Splits; }
                else if (Hands%3==2 && T.Can(FT::EAct::Double)) { Press(PC,EKeys::F); ++Doubles; }
                else Press(PC,T.Round.Playing() && T.Round.Playing()->Total()<15 ? EKeys::E : EKeys::Q);
                break;
            }
            if (T.CardPhase==FT::EPhase::Pay && !T.bLive)
            {
                if (Expect!=-Hands)
                {
                    int64 Stake=0; for (const auto& H : T.Round.Hands) Stake+=H.Stake;
                    Check(Wealth()==Before-Stake+T.Round.Return(),FString::Printf(TEXT("hand %d stake %lld back %lld"),Hands,Stake,T.Round.Return()));
                    Expect=-Hands;
                    Waited=0;
                }
                if (Waited>1.1 && Hands==1) Shot(TEXT("10-settled.png"));
            }
            if (T.CardPhase==FT::EPhase::Bet) { Stage=12; Waited=1.3; bShot=false; }
            break;
        case 14:
        {
            PryorsCity::FBase A; A.Load();
            Check(T.Held()==A.Chips && T.Pouch==A.Pouch,TEXT("chips in the hand equal the profile"));
            // Sent out of the yard in the middle of a hand: it stands and is paid.
            Before=Wealth();
            Hover(T,PC,170,360);
            Press(PC,EKeys::LeftMouseButton);
            Press(PC,EKeys::E);
            Check(T.bLive,TEXT("a last hand"));
            T.Leave(PC,true);
            Check(!T.Seated() && !T.bLive,TEXT("left by force"));
            const int64 Back=Wealth()-Before+100;
            Check(Back==0 || Back==100 || Back==200 || Back==250,TEXT("the last hand was paid"));
            UE_LOG(LogTemp,Display,TEXT("BET_TABLES hands=%d doubles=%d splits=%d"),Hands,Doubles,Splits);
            Next(); break;
        }
        default:
            if (Waited>1.2) { Check(PC.GetViewTarget()==&P && P.InputEnabled(),TEXT("walking again")); return Done(); }
        }
        return true;
    }
};

namespace
{
FAutoConsoleCommand BetTablesTest(TEXT("Pryors.TestBetTables"),TEXT("Pipas: the betting tables, their money and their pictures."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe=MakeShared<FPryorsBetProbe>()](float Dt)
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || World->GetTimeSeconds()<4) return true;
            auto* Lobby=World->GetAuthGameMode<APryorsLobbyMode>();
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            return Lobby && Runner ? Probe->Tick(*Lobby,*PC,*Runner,Dt) : true;
        }));
    }));
}
#endif
