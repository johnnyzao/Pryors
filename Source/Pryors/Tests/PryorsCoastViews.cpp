#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "RHIStats.h"
#include "UnrealClient.h"
#include "PryorsCoastContact.h"
#include "PryorsDriftSurface.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"

namespace PryorsCoastViews
{
    // Sample the loaded collider, including the wheel path without a face index.
    static bool CheckContacts(UWorld* World)
    {
        using namespace PryorsCoastContact;
        using PryorsDrift::EFloor;
        for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
        {
            if (!It->ActorHasTag(TEXT("PortoOuterBeaches"))) continue;
            auto* Mesh=It->GetStaticMeshComponent();
            if (!Mesh || Mesh->GetNumMaterials()!=8) return false;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(CoastSurvey),true);
            Query.bReturnFaceIndex=true;
            uint32 Seen=0;
            for (int32 X=-90000; X<=90000; X+=1200)
            for (int32 Y=-90000; Y<=90000; Y+=1200)
            {
                FHitResult Hit;
                if (!Mesh->LineTraceComponent(Hit,FVector(X,Y,30000),FVector(X,Y,-20000),Query)) continue;
                int32 Slot=INDEX_NONE;
                if (!Mesh->GetMaterialFromCollisionFaceIndex(Hit.FaceIndex,Slot) || Slot<2 || Slot>7 ||
                    (Seen & (1u<<Slot)) || Hit.ImpactNormal.Z<.8) continue;
                const bool Sand=Slot==2 || Slot==6;
                const auto Floor=Sand ? EFloor::Sand : Slot==5 ? EFloor::Grass : EFloor::Cobbles;
                const auto Surface=Sand ? ESurface::Sand : Slot==5 ? ESurface::Grass : ESurface::Stone;
                if (Read(Hit)!=Surface) return false;
                Hit.FaceIndex=INDEX_NONE;
                if (PryorsDrift::Resolve(Hit)!=Floor) return false;
                Seen|=1u<<Slot;
                UE_LOG(LogTemp,Display,TEXT("PORTO_CONTACT slot=%d"),Slot);
                if (Seen==0xfc) return true;
            }
        }
        return false;
    }

    struct FSurvey
    {
        FString Folder,Rows;
        TArray<FString> Stops;
        TWeakObjectPtr<ACameraActor> Camera;
        int32 Index=0,Frame=0;
        double Last=0;
        bool Tick(float)
        {
            auto* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || World->GetTimeSeconds()<5) return true;
            auto* PC=World->GetFirstPlayerController();
            if (!PC || FScreenshotRequest::IsScreenshotRequested()) return true;
            if (FParse::Param(FCommandLine::Get(),TEXT("CoastContacts")))
            {
                const bool Passed=CheckContacts(World);
                UE_LOG(LogTemp,Display,TEXT("PORTO_CONTACT success=%d"),Passed);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            if (Index>=Stops.Num())
            {
                FFileHelper::SaveStringToFile(Rows,*(Folder/TEXT("frames.csv")));
                UE_LOG(LogTemp,Display,TEXT("PORTO_SURVEY done=%d"),Index);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            if (!Camera.IsValid())
            {
                Camera=World->SpawnActor<ACameraActor>();
                Camera->GetCameraComponent()->SetFieldOfView(94.f);
                if (PC->GetHUD()) PC->GetHUD()->bShowHUD=false;
            }
            if (!Frame)
            {
                FVector At;
                float Pitch=0,Yaw=0;
                const FString& Row=Stops[Index];
                if (!At.InitFromString(Row) || !FParse::Value(*Row,TEXT("Pitch="),Pitch) ||
                    !FParse::Value(*Row,TEXT("Yaw="),Yaw))
                {
                    UE_LOG(LogTemp,Error,TEXT("PORTO_SURVEY invalid=%d"),Index);
                    FPlatformMisc::RequestExit(false);
                    return false;
                }
                Camera->SetActorLocationAndRotation(At,FRotator(Pitch,Yaw,0));
                PC->SetViewTarget(Camera.Get());
            }
            const double Now=FPlatformTime::Seconds();
            if (Frame>=45)
                Rows+=FString::Printf(TEXT("%d,%.4f,%d,%d\n"),Index,1000.*(Now-Last),GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
            Last=Now;
            if (++Frame==(Stops[Index].Contains(TEXT("measure")) ? 125 : 46))
            {
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%02d.png"),Index),false,false);
                ++Index;
                Frame=0;
            }
            return true;
        }
    };
    static FAutoConsoleCommand Survey(TEXT("Pryors.CoastViews"),TEXT("Repeat the surveyed Porto cameras."),
        FConsoleCommandDelegate::CreateLambda([]()
        {
            auto Run=MakeShared<FSurvey>();
            if (FParse::Value(FCommandLine::Get(),TEXT("CoastViews="),Run->Folder) &&
                FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(Run->Folder),
                    FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output"))) &&
                (FParse::Param(FCommandLine::Get(),TEXT("CoastContacts")) ||
                 FFileHelper::LoadFileToStringArray(Run->Stops,*(Run->Folder/TEXT("poses.txt")))))
                FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Run](float Dt){return Run->Tick(Dt);}));
        }));
}
#endif
