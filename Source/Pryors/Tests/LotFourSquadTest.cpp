#if !UE_BUILD_SHIPPING
#include "Misc/DelayedAutoRegister.h"
#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsDownRules.h"
#include "PryorsGameMode.h"
#include "PryorsPlayerState.h"
#include "PryorsShot.h"

// Listen host marks a rival and revives a remote ally. Neither client drives the fixture.
struct FLotFourSquadTest
{
    TWeakObjectPtr<UWorld> World;
    int32 Step=0;
    double Due=0.;
    FVector MapPoint;

    bool Fail(const TCHAR* What) const
    {
        UE_LOG(LogTemp,Error,TEXT("LOT4_SQUAD FAIL step=%d %s"),Step,What);
        return false;
    }

    bool Tick(float)
    {
        UWorld* W=World.Get();
        if (!W || W->GetNetMode()!=NM_ListenServer) return false;
        const double Now=W->GetTimeSeconds();
        if (Now<Due) return true;
        APryorsCharacter *Host=nullptr,*Ally=nullptr,*Enemy=nullptr;
        for (auto It=W->GetPlayerControllerIterator();It;++It)
        {
            auto* PC=It->Get();
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            auto* PS=Pawn ? Pawn->GetPlayerState<APryorsPlayerState>() : nullptr;
            if (!PS) continue;
            if (PC->IsLocalController()) Host=Pawn;
            else if (PS->GetPlayerName()==TEXT("Scout")) Ally=Pawn;
            else if (PS->GetPlayerName()==TEXT("Rival")) Enemy=Pawn;
        }
        auto* Game=W->GetAuthGameMode<APryorsGameMode>();
        if (!Host || !Ally || !Enemy || !Game) return !Step || Fail(TEXT("missing participant"));
        Due=Now+.75;
        switch (Step++)
        {
        case 0:
        {
            const FVector Entry=FPryorsBlock::Origin+FVector(-4500,0,100);
            for (auto* Pawn : {Host,Ally,Enemy})
            {
                auto* PS=Pawn->GetPlayerState<APryorsPlayerState>();
                PS->Squad=Pawn==Enemy ? 0 : 77;
                PS->RoomTeam=Pawn==Enemy ? 2 : 1;
                PS->ForceNetUpdate();
                Pawn->ShieldUntil=Pawn->Clock()+60.;
                const FVector Offset=Pawn==Ally ? FVector(0,145,0) : Pawn==Enemy ? FVector(540,0,0) : FVector::ZeroVector;
                Pawn->SetActorLocation(Entry+Offset,false,nullptr,ETeleportType::TeleportPhysics);
                Pawn->ForceNetUpdate();
            }
            MapPoint=Entry-FVector(950,0,0);
            Due=Now+4.;
            break;
        }
        case 1:
            if (!PryorsPings::AreAllies(*Host,*Ally) || PryorsPings::AreAllies(*Host,*Enemy))
                return Fail(TEXT("team assignment"));
            PryorsPings::Mark(*Host,MapPoint);
            PryorsPings::Mark(*Host,MapPoint); // The immediate repeat must be throttled.
            if (Host->ReceivedPings.Num()!=1) return Fail(TEXT("map or cooldown"));
            UE_LOG(LogTemp,Display,TEXT("LOT4_SQUAD point=%s"),*Host->LastPingPoint.ToString());
            break;
        case 2:
            PryorsPings::Mark(*Host,MapPoint);
            if (!Host->ReceivedPings.IsEmpty()) return Fail(TEXT("silent removal"));
            break;
        case 3:
        {
            const FVector From=Host->GetPawnViewLocation();
            const FVector Chest=PryorsShot::SightPoints(*Enemy).Points[1];
            Host->ServerPryorsPing(false,From,(Chest-From).GetSafeNormal(),true);
            if (Host->ReceivedPings.Num()!=1 || FVector::Dist(Host->LastPingPoint,Chest)>70.)
                return Fail(TEXT("visible opponent"));
            UE_LOG(LogTemp,Display,TEXT("LOT4_SQUAD point=%s"),*Host->LastPingPoint.ToString());
            break;
        }
        case 4:
            Ally->Knock();
            break;
        case 5:
        case 7:
            UE_LOG(LogTemp,Display,TEXT("LOT4_SQUAD chest=%s"),*PryorsShot::SightPoints(*Ally).Points[1].ToString());
            if (!Game->SquadInteract(Host) || Ally->Rescuer!=Host) return Fail(TEXT("start"));
            if (Step==8) Due=Now+2.;
            break;
        case 6:
        case 8:
            Host->ServerRelease();
            if (Host->Patient || Ally->Rescuer || !Ally->Downed()) return Fail(TEXT("interrupt"));
            Due=Step==7 ? Ally->RescueEnd+1. : Now+.35;
            break;
        case 9:
            if (!Game->SquadInteract(Host) || Ally->Rescuer!=Host || Ally->RescueStart>=Host->Clock()-.1)
                return Fail(TEXT("resume"));
            Due=Now+PryorsDown::ReviveSeconds+.5;
            break;
        case 10:
            if (Ally->Downed() || Ally->HP!=PryorsDown::ReviveHealth || Host->Patient || Ally->Rescuer)
                return Fail(TEXT("finish"));
            // Self recovery never emits a second squad completion.
            Ally->Knock();
            Ally->StandUp(PryorsDown::SyringeHealth);
            Due=Now+1.5;
            break;
        default:
            UE_LOG(LogTemp,Display,TEXT("LOT4_SQUAD PASS"));
            return false;
        }
        return true;
    }

    static void Run(UWorld* W)
    {
        if (!W || W->GetNetMode()!=NM_ListenServer || !FParse::Param(FCommandLine::Get(),TEXT("LotFourSquad"))) return;
        UE_LOG(LogTemp,Display,TEXT("LOT4_SQUAD listening"));
        auto Test=MakeShared<FLotFourSquadTest>();
        Test->World=W;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Test](float Dt){return Test->Tick(Dt);}));
    }
};

static FAutoConsoleCommandWithWorld LotFourSquadTestCommand(
    TEXT("Pryors.TestLotFourSquad"),TEXT("Exercise marks and patient sounds in a TestZone room."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&FLotFourSquadTest::Run));
#endif
