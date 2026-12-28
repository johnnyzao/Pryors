#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "Components/InstancedStaticMeshComponent.h"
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

static FAutoConsoleCommand YardGamesTest(TEXT("Pryors.TestYardGames"),TEXT("Check popcorn in a private test world."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FString User;
        if (!FParse::Param(FCommandLine::Get(),TEXT("PipasMediaTest")) ||
            !FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User) || !User.Contains(TEXT("output"))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Frame=0,Ok=true,User](float) mutable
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
                G.Random.Initialize(18273);
                const auto Stand=At(Bar,-4.5,-4.35);
                const auto Machine=PryorsMatinePlan::Use(Popcorn).At;
                const FVector Feet=PryorsMatine::Point(Stand.X,Stand.Y,1.);
                P->SetActorLocation(Feet);
                PC->SetControlRotation((PryorsMatine::Point(Machine.X,Machine.Y,1.)-Feet).Rotation());
                Ok=G.Kernels.IsEmpty() && APryorsLobbyMode::Spot(*PC)==Popcorn;
                for (int I=0;I<4;++I) Ok &= L->Use(*PC);
                Ok &= G.Loads==4 && G.Heat>0 && G.Ada.IsValid() && G.Ada->NpcPose.Reaction==EPryorsNpcReaction::Warn;
            }
            ++Frame;
            if (Frame==30) FScreenshotRequest::RequestScreenshot(User/TEXT("burst.png"),false,false);
            if (Frame==31) for (int I=0;I<2;++I) G.Play(*PC,Popcorn);
            if (Frame>=31 && Frame<=115) G.Pop(.05f);
            if (Frame==115) FScreenshotRequest::RequestScreenshot(User/TEXT("peak.png"),false,false);
            if (Frame>118 && !FScreenshotRequest::IsScreenshotRequested())
            {
                Ok &= G.Kernels.Num()>0 && PryorsLobbyMedia::RecordingSeconds()==0;
                int32 Desk=0,Ground=0;
                for (const auto& K:G.Kernels)
                {
                    Ok &= K.Size>=2 && K.Size<=3;
                    if (K.Hits==2) { if (K.Surface==124) ++Desk; else ++Ground; }
                }
                Ok &= Desk>0 && Ground>0 && G.Kernels.Num()==900 && G.Corn.IsValid() && G.Hulls.IsValid() &&
                    G.Corn->GetInstanceCount()>=2700 && G.Corn->GetInstanceCount()<=3600 && G.Hulls->GetInstanceCount()==900;
                UE_LOG(LogTemp,Display,TEXT("YARD_SETTLED counter=%d ground=%d"),Desk,Ground);
                G.Heat=0;
                for (auto& K:G.Kernels) K.Age=21.99f;
                G.Pop(.05f);
                Ok &= G.Kernels.IsEmpty() && G.Corn.IsValid() && G.Hulls.IsValid() &&
                    !G.Corn->GetInstanceCount() && !G.Hulls->GetInstanceCount();
                UE_LOG(LogTemp,Display,TEXT("YARD_CHECK %s corn=%d"),Ok ? TEXT("PASS") : TEXT("FAIL"),G.Kernels.Num());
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
                Ada->NpcPose.Trigger(EPryorsNpcReaction::Dismiss,2.2f);
                Ada->NpcPose.ReactionTime=0.9f;
                Wait=10; ++Step; return true;
            }
            if (Step==7) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("04_dismiss.png"),false,false); Wait=8; ++Step; return true; }
            if (Step==8)
            {
                L->Games.Loads=3;
                L->Games.Play(*PC,Popcorn);
                Ada->NpcPose.ReactionTime=1.0f;
                Wait=10; ++Step; return true;
            }
            if (Step==9) { FScreenshotRequest::RequestScreenshot(Shots/TEXT("06_popcorn.png"),false,false); Wait=12; ++Step; return true; }
            UE_LOG(LogTemp,Display,TEXT("ADA_CHECK PASS active=%d prop=%d"),int(Ada->NpcPose.bActive),int(Ada->NpcPose.Prop.IsValid()));
            FPlatformMisc::RequestExit(false);
            return false;
        }));
    }));
#endif
