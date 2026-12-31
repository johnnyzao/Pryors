#if !UE_BUILD_SHIPPING
#include "PryorsArena.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsPlayerState.h"
#include "PryorsKeys.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "Misc/DelayedAutoRegister.h"
#include "UnrealClient.h"

namespace
{
    FDelayedAutoRegisterHelper RegisterArenaScores(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FApp::IsUnattended() || !FParse::Param(FCommandLine::Get(),TEXT("FFAScores"))) return;
        static FString Folder;
        FParse::Value(FCommandLine::Get(),TEXT("FFAShots="),Folder);
        FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || !PryorsArena::Active(World)) return;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            const auto* GS=World->GetGameState<APryorsGameState>();
            if (!Pawn || !GS || !PC->IsLocalController() || !PC->FieldReady()) return;
            if (World->GetNetMode()!=NM_Client || !World->GetGameViewport() || Folder.IsEmpty()) return;
            static bool ResultCaptured=false;
            if (!ResultCaptured && !GS->ArenaWinner.IsEmpty() && GS->ArenaWinningCash>=1000000)
            {
                FScreenshotRequest::RequestScreenshot(Folder/TEXT("guest-result.png"),true,false);
                ResultCaptured=true;
            }
            static int32 Step=0;
            static double Due=0.;
            if (Step>=7 || FPlatformTime::Seconds()<Due) return;
            const auto* Local=Pawn->GetPlayerState<APryorsPlayerState>();
            if (!Local || GS->PlayerArray.Num()!=2) return;
            const auto* Other=Cast<APryorsPlayerState>(GS->PlayerArray[GS->PlayerArray[0]==Local ? 1 : 0]);
            if (!Other || Other->ArenaDeposited!=675000 || Other->ArenaKills!=0 || Other->ArenaDeaths!=1 ||
                Local->ArenaDeposited || Local->ArenaKills || Local->ArenaDeaths) return;
            const auto Input=[&](FKey Key,bool Down)
            {
                PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            const auto Shot=[](const TCHAR* Name){ FScreenshotRequest::RequestScreenshot(Folder/Name,true,false); };
            switch (Step)
            {
            case 0:
                UE_LOG(LogTemp,Display,TEXT("FFA_SCORES remote=%s kills=%d deaths=%d deposited=%d"),
                    *Other->GetPlayerName(),Other->ArenaKills,Other->ArenaDeaths,Other->ArenaDeposited);
                Input(EKeys::Tab,true);
                break;
            case 1:
                if (!PryorsKeys::Down(PC,EPryorsAction::Scores) || PC->MapOpen()) return;
                Shot(TEXT("scores.png"));
                break;
            case 2: Input(EKeys::Tab,false); break;
            case 3:
                if (PryorsKeys::Down(PC,EPryorsAction::Scores) || PC->MapOpen()) return;
                Shot(TEXT("released.png"));
                break;
            case 4: Input(EKeys::M,true); Input(EKeys::M,false); break;
            case 5:
                if (!PC->MapOpen()) return;
                Shot(TEXT("map.png"));
                break;
            case 6: UE_LOG(LogTemp,Display,TEXT("FFA_SCORES PASS")); break;
            }
            ++Step;
            Due=FPlatformTime::Seconds()+.45;
        });
    });
}
#endif
