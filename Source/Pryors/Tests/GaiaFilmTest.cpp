#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/HUD.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"

namespace GaiaFilm
{
    struct FTake
    {
        FString Folder,Rows;
        TWeakObjectPtr<ACameraActor> Camera;
        TWeakObjectPtr<UInstancedStaticMeshComponent> Cars;
        int32 Frame=-60, Count=180, Index=0;
        FVector Offset, Focus;
        bool Follow=false;

        bool Finish(bool Success)
        {
            FFileHelper::SaveStringToFile(Rows,*(Folder/TEXT("motion.csv")));
            UE_LOG(LogTemp,Display,TEXT("GAIA_FILM %s frames=%d"),Success?TEXT("PASS"):TEXT("FAIL"),Frame);
            FPlatformMisc::RequestExit(false);
            return false;
        }

        bool Tick(float)
        {
            auto* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || World->GetTimeSeconds()<5) return true;
            auto* PC=World->GetFirstPlayerController();
            if (!PC) return true;
            if (!Camera.IsValid())
            {
                for (TActorIterator<AActor> It(World);It;++It)
                {
                    TInlineComponentArray<UInstancedStaticMeshComponent*> Parts(*It);
                    for (auto* Part:Parts)
                    {
                        if (Part->GetStaticMesh() && Part->GetStaticMesh()->GetPathName()==
                            TEXT("/Game/Pryors/Environments/Porto07/SM_Cabin.SM_Cabin")) Cars=Part;
                    }
                }
                if (!Cars.IsValid() || Cars->GetInstanceCount()!=20 ||
                    Cars->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) return Finish(false);
                TArray<FString> Lines;
                FFileHelper::LoadFileToStringArray(Lines,*(Folder/TEXT("camera.txt")));
                if (Lines.Num()!=3 || !Offset.InitFromString(Lines[0]) || !Focus.InitFromString(Lines[1]))
                    return Finish(false);
                Follow=Lines[2].StartsWith(TEXT("follow"));
                FParse::Value(*Lines[2],TEXT("index="),Index);
                FParse::Value(*Lines[2],TEXT("frames="),Count);
                Camera=World->SpawnActor<ACameraActor>();
                Camera->GetCameraComponent()->SetFieldOfView(94.f);
                if (PC->GetHUD()) PC->GetHUD()->bShowHUD=false;
                PC->SetViewTarget(Camera.Get());
            }
            if (Frame>=Count) return Finish(true);
            FTransform Pose;
            if (!Cars.IsValid() || !Cars->GetInstanceTransform(Index,Pose,true)) return Finish(false);
            const FVector Pivot=Pose.GetLocation();
            Camera->SetActorLocationAndRotation(Offset+(Follow?Pivot:FVector::ZeroVector),(Focus-Offset).Rotation());
            if (Frame>=0)
            {
                Rows+=FString::Printf(TEXT("%d,%.6f,%.3f,%.3f,%.3f\n"),Frame,World->GetTimeSeconds(),Pivot.X,Pivot.Y,Pivot.Z);
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%04d.png"),Frame),false,false);
            }
            ++Frame;
            return true;
        }
    };

    static FAutoConsoleCommand Film(TEXT("Pryors.GaiaFilm"),TEXT("Record an isolated cable car test."),
        FConsoleCommandDelegate::CreateLambda([]()
        {
            auto Take=MakeShared<FTake>();
            if (FParse::Param(FCommandLine::Get(),TEXT("GaiaCableTest")) &&
                FParse::Value(FCommandLine::Get(),TEXT("GaiaFilmDir="),Take->Folder))
                FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
                    [Take](float Delta){ return Take->Tick(Delta); }));
        }));
}
#endif
