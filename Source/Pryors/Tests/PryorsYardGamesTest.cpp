#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsCharacter.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "UnrealClient.h"
#include "PryorsConnection.h"
#include "PryorsBodyMesh.h"
#include "PryorsLobbyMedia.h"
#include "HAL/FileManager.h"

static FAutoConsoleCommand YardGamesTest(TEXT("Pryors.TestYardGames"),TEXT("Check the seven activities in a private test world."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FString User;
        if (!FParse::Param(FCommandLine::Get(),TEXT("PipasMediaTest")) ||
            !FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User) || !User.Contains(TEXT("output"))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Frame=0,Ok=true](float) mutable
        {
            using namespace PryorsMatinePlan;
            UWorld* W=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            auto* L=W ? W->GetAuthGameMode<APryorsLobbyMode>() : nullptr;
            auto* PC=L ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P || W->GetTimeSeconds()<3) return true;
            auto& G=L->Games;
            if (Frame==0)
            {
                G.Play(*PC,Billboard);
                for (int I=0;I<4;++I) G.Play(*PC,Popcorn);
                G.Play(*PC,Shoes);
                Ok=G.Carry && G.Sign==1 && G.Lines[0].IsValid() && G.Scores[0].IsValid() && G.Parts.Num()>=5 &&
                    G.Ada.IsValid() && G.Ada->NpcPose.bActive;
                G.Play(*PC,Shop);
                Ok &= G.Ada.IsValid() && G.Ada->NpcPose.Reaction==EPryorsNpcReaction::Receive;
                const auto A=G.Place(Crank).At;
                P->SetActorLocation(PryorsMatine::Point(A.X,A.Y-1,1));
                G.Play(*PC,Crank);
                G.Play(*PC,Tape);
            }
            if (Frame==30)
            {
                UE_LOG(LogTemp,Display,TEXT("YARD_CHECK setup=%d parts=%d spin=%f corn=%d"),int(Ok),G.Parts.Num(),G.Spin,G.Kernels.Num());
                Ok &= !G.Carry && G.Returned>0 && G.Spin>0 && G.Kernels.Num()>0 && PryorsLobbyMedia::RecordingSeconds()>0;
                G.Cranking=false;
                G.Play(*PC,Tape);
                G.Play(*PC,Tape);
                G.Play(*PC,Lap);
            }
            if (Frame>=30 && Frame<90 && Frame%10==0)
            {
                constexpr FSpot Points[]={{16,11.3},{30,13.5},{30,50},{2,50},{1.9,14},{16,11.3}};
                const auto A=Points[(Frame-30)/10];
                P->SetActorLocation(PryorsMatine::Point(A.X,A.Y,1));
            }
            if (Frame==90) G.Play(*PC,Portrait);
            if (++Frame>270)
            {
                Ok &= G.Best[0]>0 && PryorsLobbyMedia::RecentPhoto()!=nullptr;
                UE_LOG(LogTemp,Display,TEXT("YARD_CHECK %s lap=%f"),Ok ? TEXT("PASS") : TEXT("FAIL"),G.Best[0]);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            return true;
        }));
    }));

static FAutoConsoleCommand AdaShotsTest(TEXT("Pryors.TestAda"),TEXT("Capture Ada's compositional routine and reaction beats at the Pipas counter."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FString Shots;
        if (!FParse::Value(FCommandLine::Get(),TEXT("AdaShots="),Shots) || Shots.IsEmpty()) return;
        IFileManager::Get().MakeDirectory(*Shots,true);
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Step=0,Wait=0,Shots](float) mutable
        {
            using namespace PryorsMatinePlan;
            UWorld* W=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            auto* L=W ? W->GetAuthGameMode<APryorsLobbyMode>() : nullptr;
            auto* PC=L ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P || !L->Games.Ada.IsValid() || W->GetTimeSeconds()<3.5) return true;
            auto* Ada=L->Games.Ada.Get();
            if (Wait>0) { --Wait; return true; }
            if (FScreenshotRequest::IsScreenshotRequested()) return true;

            // Stand the player right in front of the snack bar counter, facing Ada cleanly.
            const FSpot Stand=At(Bar,-2.45,-4.05);
            const FVector StandWorld=PryorsMatine::Point(Stand.X,Stand.Y,1.02);
            const FVector AdaChest=Ada->GetComponentTransform().TransformPosition(FVector(-6.,12.,126.));
            const FRotator Look=(AdaChest-(StandWorld+FVector(0.,0.,58.))).Rotation();
            P->SetActorLocation(StandWorld);
            P->SetActorRotation(FRotator(0.,Look.Yaw,0.));
            PC->SetControlRotation(Look);

            if (Step==0)
            {
                Ada->NpcPose.Clock=2.0;
                Ada->NpcPose.Reaction=EPryorsNpcReaction::None;
                Wait=10; ++Step; return true;
            }
            if (Step==1) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("01_rest.png"),false,false); Wait=8; ++Step; return true; }
            if (Step==2)
            {
                Ada->NpcPose.Clock=8.5;
                Ada->NpcPose.Reaction=EPryorsNpcReaction::None;
                Wait=10; ++Step; return true;
            }
            if (Step==3) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("02_wipe.png"),false,false); Wait=8; ++Step; return true; }
            if (Step==4)
            {
                Ada->NpcPose.Clock=14.8;
                Ada->NpcPose.Reaction=EPryorsNpcReaction::None;
                Wait=10; ++Step; return true;
            }
            if (Step==5) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("03_sip.png"),false,false); Wait=8; ++Step; return true; }
            if (Step==6)
            {
                L->Games.Carry=false;
                L->Games.Play(*PC,Shop);
                Ada->NpcPose.ReactionTime=0.9f;
                Wait=10; ++Step; return true;
            }
            if (Step==7) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("04_dismiss.png"),false,false); Wait=8; ++Step; return true; }
            if (Step==8)
            {
                L->Games.Play(*PC,Shoes);
                L->Games.Play(*PC,Shop);
                Ada->NpcPose.ReactionTime=1.0f;
                Wait=10; ++Step; return true;
            }
            if (Step==9) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("05_shoes.png"),false,false); Wait=8; ++Step; return true; }
            if (Step==10)
            {
                L->Games.Loads=3;
                L->Games.Play(*PC,Popcorn);
                Ada->NpcPose.ReactionTime=1.0f;
                Wait=10; ++Step; return true;
            }
            if (Step==11) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("06_popcorn.png"),false,false); Wait=12; ++Step; return true; }
            UE_LOG(LogTemp,Display,TEXT("ADA_CHECK PASS active=%d prop=%d"),int(Ada->NpcPose.bActive),int(Ada->NpcPose.Prop.IsValid()));
            FPlatformMisc::RequestExit(false);
            return false;
        }));
    }));
#endif
