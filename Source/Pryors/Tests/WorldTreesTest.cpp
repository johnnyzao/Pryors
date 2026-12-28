#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "UnrealClient.h"

namespace WorldTreesTest
{
    struct FRun
    {
        FString Folder,Rows;
        TArray<FVector> Targets;
        TWeakObjectPtr<ACameraActor> Camera;
        int32 Frame=0,Step=0;
        double Last=0;
        void Setup(UWorld* World,APlayerController* PC)
        {
            Camera=World->SpawnActor<ACameraActor>();
            Camera->GetCameraComponent()->SetFieldOfView(94);
            TArray<FVector> Trees,Bushes;
            int32 Total=0;
            for (TActorIterator<AActor> It(World);It;++It)
            {
                TInlineComponentArray<UInstancedStaticMeshComponent*> Parts(*It);
                for (auto* Part:Parts)
                {
                    const UStaticMesh* Mesh=Part->GetStaticMesh();
                    if (!Mesh || (!Part->ComponentHasTag(TEXT("WorldTreeControl")) &&
                        !Mesh->GetPathName().Contains(TEXT("/Pipas/TreesV2/")))) continue;
                    Total+=Part->GetInstanceCount();
                    auto& Points=Mesh->GetBoundingBox().GetSize().Z>240 ? Trees : Bushes;
                    for (int32 I=0;I<Part->GetInstanceCount();++I)
                    {
                        FTransform At;
                        if (Part->GetInstanceTransform(I,At,true)) Points.Add(At.GetLocation());
                    }
                }
            }
            UE_LOG(LogTemp,Display,TEXT("WORLD_SAMPLE count=%d trees=%d shrubs=%d"),Total,Trees.Num(),Bushes.Num());
            const FVector Origin=PC->GetPawn() ? PC->GetPawn()->GetActorLocation() : PC->GetFocalLocation();
            const auto Near=[Origin](const FVector& A,const FVector& B){return FVector::DistSquared(A,Origin)<FVector::DistSquared(B,Origin);};
            Trees.Sort(Near);
            Bushes.Sort(Near);
            const FString Route=FPaths::GetPath(Folder)/TEXT("route.txt");
            TArray<FString> Lines;
            if (FParse::Param(FCommandLine::Get(),TEXT("WorldTreesOriginal")))
            {
                Targets.Add(Trees.Num() ? Trees[0] : Origin);
                Targets.Add(Bushes.Num() ? Bushes[0] : Trees.Num() ? Trees[Trees.Num()/4] : Origin);
                Targets.Add(Trees.Num() ? Trees[Trees.Num()/2] : Origin);
                for (const auto& Point:Targets) Lines.Add(Point.ToString());
                FFileHelper::SaveStringArrayToFile(Lines,*Route);
            }
            else
            {
                FFileHelper::LoadFileToStringArray(Lines,*Route);
                for (const auto& Line:Lines)
                {
                    FVector P;
                    if (P.InitFromString(Line)) Targets.Add(P);
                }
            }
        }
        bool Tick(float)
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || World->GetTimeSeconds()<6) return true;
            auto* PC=World->GetFirstPlayerController();
            if (!PC) return true;
            if (!Camera.IsValid()) Setup(World,PC);
            if (Targets.Num()!=3) { FPlatformMisc::RequestExit(false); return false; }
            const int32 View=Step<3 ? Step : 5-Step;
            if (!Frame)
            {
                const FVector Aim=Targets[View]+FVector(0,0,View==1 ? 110 : 265);
                const FVector Offset[]={FVector(-920,450,-70),FVector(480,-610,60),FVector(1700,1350,780)};
                Camera->SetActorLocationAndRotation(Aim+Offset[View],(-Offset[View]).Rotation());
                PC->SetViewTarget(Camera.Get());
            }
            const double Now=FPlatformTime::Seconds();
            if (Frame==45 && Step<3)
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("view%d.png"),View),false,false);
            if (Frame>=90)
                Rows+=FString::Printf(TEXT("%d,%d,%.5f,%.4f,%.4f,%.4f,%d,%d\n"),Step,View,1000.*(Now-Last),
                    FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
                    FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
            Last=Now;
            if (++Frame==210)
            {
                Frame=0;
                if (++Step==6)
                {
                    FFileHelper::SaveStringToFile(Rows,*(Folder/TEXT("frames.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
                    FPlatformMisc::RequestExit(false);
                    return false;
                }
            }
            return true;
        }
    };
    FAutoConsoleCommand Test(TEXT("Pryors.TestWorldTrees"),TEXT("Replay the same outdoor views with and without V2."),
        FConsoleCommandDelegate::CreateLambda([]()
        {
            auto Run=MakeShared<FRun>();
            if (FParse::Value(FCommandLine::Get(),TEXT("WorldTreesShots="),Run->Folder))
                FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Run](float Dt){return Run->Tick(Dt);}));
        }));
}
#endif
