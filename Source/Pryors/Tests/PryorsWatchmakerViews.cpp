#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsWatchmakerPlan.h"
#include "PryorsCharacter.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
    // Review shortcut in a local Development window. Never move a network player.
    void WatchmakerVisit(UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
        auto* PC=World->GetFirstPlayerController();
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Runner || !Runner->OnFootNow()) return;
        const FRotator Facing(0,180,0);
        if (!Runner->TeleportTo(FPryorsBlock::Origin+PryorsWatchmaker::At({1500,-1370,105}),Facing)) return;
        PC->SetControlRotation(FRotator(7,180,0));
        UE_LOG(LogTemp,Display,TEXT("WATCHMAKER_VISIT %s"),*Runner->GetActorLocation().ToString());
    }
    FAutoConsoleCommandWithWorld VisitWatchmaker(TEXT("Pryors.Watchmaker"),
        TEXT("Face the large west estate in the local TestZone."),
        FConsoleCommandWithWorldDelegate::CreateStatic(&WatchmakerVisit));

    FDelayedAutoRegisterHelper WatchmakerStart(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("WatchmakerReview"))) return;
        FWorldDelegates::OnWorldTickEnd.AddLambda([](UWorld* W,ELevelTick,float)
        {
            static bool bVisited=false;
            if (bVisited || !W || !W->IsGameWorld() || W->GetNetMode()!=NM_Standalone ||
                !W->GetMapName().EndsWith(TEXT("TestZone")) || W->GetTimeSeconds()<1.) return;
            auto* PC=W->GetFirstPlayerController();
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || !Pawn->OnFootNow()) return;
            bVisited=true;
            WatchmakerVisit(W);
        });
    });

    void WatchmakerViews(UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !World->GetMapName().EndsWith(TEXT("TestZone")) || !FParse::Param(FCommandLine::Get(),TEXT("unattended")) ||
            !FParse::Param(FCommandLine::Get(),TEXT("WatchmakerViews"))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [Scene=TWeakObjectPtr<UWorld>(World),Eye=TWeakObjectPtr<ACameraActor>(),Index=0,Next=4.,bWaiting=false](float) mutable
        {
            auto* W=Scene.Get();
            if (!W) return false;
            const double T=W->GetTimeSeconds();
            if (T<Next || FScreenshotRequest::IsScreenshotRequested()) return true;
            auto* PC=W->GetFirstPlayerController();
            if (!PC || !PC->GetPawn()) return true;
            struct FSpot { const TCHAR* Name; FVector Place; double Yaw,Pitch; };
            static const FSpot Views[]={
                {TEXT("approach"),{1500,-1370,105},90,7},
                {TEXT("street"),{1935,-1670,266},98,6},
                {TEXT("door"),{1690,-446,149},89,0},
                {TEXT("hall"),{1510,147,172},94,-2},
                {TEXT("bench"),{1480,856,182},-15,-5},
                {TEXT("clocks"),{2638,311,172},146,-2},
                {TEXT("case"),{2778,490,144},15,-16},
                {TEXT("kitchen"),{2170,1240,177},143,-5},
                {TEXT("stairs"),{355,64,178},90,14},
                {TEXT("gallery"),{180,1188,173},42,-4},
                {TEXT("salon"),{935,712,603},-10,-5},
                {TEXT("library"),{2110,370,598},107,-4},
                {TEXT("desk"),{2550,776,590},73,-12},
                {TEXT("suite"),{1650,1470,597},11,-5},
                {TEXT("dressing"),{1850,1910,590},-142,-7},
                {TEXT("rear"),{1570,3172,245},-93,9}
            };
            if (Index==UE_ARRAY_COUNT(Views))
            {
                UE_LOG(LogTemp,Display,TEXT("WATCHMAKER_VIEWS PASS count=%d"),Index);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto& V=Views[Index];
            if (!bWaiting)
            {
                if (!Index)
                {
                    if (!Cast<APryorsCharacter>(PC->GetPawn())) return true;
                    WatchmakerVisit(W);
                    bWaiting=true;
                    Next=T+3.5;
                    return true;
                }
                if (!Eye.IsValid())
                {
                    Eye=W->SpawnActor<ACameraActor>();
                    Eye->GetCameraComponent()->SetFieldOfView(94.f);
                    Eye->GetCameraComponent()->SetConstraintAspectRatio(false);
                    if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=false;
                }
                Eye->SetActorLocationAndRotation(FPryorsBlock::Origin+PryorsWatchmaker::At(V.Place),FRotator(V.Pitch,V.Yaw+90,0));
                PC->SetViewTarget(Eye.Get());
                bWaiting=true;
                Next=T+(Index==1 ? 2.5 : 1.3);
                return true;
            }
            FString Run;
            FParse::Value(FCommandLine::Get(),TEXT("WatchmakerRun="),Run);
            const FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output/legendary-house-01")/FPaths::GetCleanFilename(Run));
            IFileManager::Get().MakeDirectory(*Folder,true);
            FScreenshotRequest::RequestScreenshot(Folder/(FString(V.Name)+TEXT(".png")),false,false);
            ++Index;
            bWaiting=false;
            Next=T+.45;
            return true;
        }));
    }
    FAutoConsoleCommandWithWorld TakeWatchmakerViews(TEXT("Pryors.WatchmakerViews"),
        TEXT("Record the TestZone building in an unattended review run."),
        FConsoleCommandWithWorldDelegate::CreateStatic(&WatchmakerViews));
}
#endif
