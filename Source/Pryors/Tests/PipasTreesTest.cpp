#include "CoreMinimal.h"
#if WITH_EDITOR
#include "PipasTreeReview.h"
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
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#include "Misc/FileHelper.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"

namespace
{
FAutoConsoleCommand PipasTreesTest(TEXT("Pryors.TestPipasTrees"),TEXT("Measure Pipas vegetation at fixed views."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FString Folder;
        if (!FParse::Value(FCommandLine::Get(),TEXT("PipasTreesShots="),Folder) || Folder.IsEmpty()) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Folder,Step=0,Pass=0,Frame=0,Last=0.,Rows=FString()](float) mutable
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || !World->GetAuthGameMode<APryorsLobbyMode>() || World->GetTimeSeconds()<5) return true;
            auto* PC=World->GetFirstPlayerController();
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P) return true;
            const bool Compare=FParse::Param(FCommandLine::Get(),TEXT("PipasTreeBench"));
            const int32 Version=Compare ? (Step+(Pass<3 ? Pass : 5-Pass))%3 : 2;
            if (Step==0 && Pass==0 && Frame==0)
            {
                for (TActorIterator<AActor> It(World);It;++It)
                {
                    TInlineComponentArray<UInstancedStaticMeshComponent*> Parts(*It);
                    for (auto* Part : Parts)
                    {
                        const UStaticMesh* Mesh=Part->GetStaticMesh();
                        if (!Mesh || !Mesh->GetPathName().Contains(TEXT("/Pipas/Trees"))) continue;
                        UE_LOG(LogTemp,Display,TEXT("PIPAS_PLANT %s count=%d collision=%d lods=%d"),
                            *Mesh->GetPathName(),Part->GetInstanceCount(),int32(Part->GetCollisionEnabled()),Mesh->GetNumLODs());
                    }
                }
            }
            struct FView { double X,Y,Yaw; };
            constexpr FView Views[]={{-5,37,-34},{-12,31,-58},{36,36,63},{-20,18,-72},{6,26,-42}};
            const auto& V=Views[Step];
            const double Now=FPlatformTime::Seconds();
            if (Frame==0)
            {
                if (Compare)
                {
                    for (TActorIterator<AActor> It(World);It;++It)
                        if (It->ActorHasTag(TEXT("Matine"))) PipasTreeReview::Show(**It,Version);
                }
                P->GetCharacterMovement()->StopMovementImmediately();
                P->SetActorLocationAndRotation(PryorsMatine::Point(V.X,V.Y,1),FRotator(0,V.Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(2,V.Yaw,0));
            }
            if (Frame==90 && Pass<3)
                FScreenshotRequest::RequestScreenshot(Folder/(Compare ? FString::Printf(TEXT("v%d-view%d.png"),Version,Step) : FString::Printf(TEXT("view%d.png"),Step)),true,false);
            if (Compare && Frame>=180) Rows+=FString::Printf(TEXT("%d,%d,"),Version,Pass);
            if (Frame>=180)
                Rows+=FString::Printf(TEXT("%d,%.5f,%.4f,%.4f,%.4f,%d,%d\n"),Step,1000.*(Now-Last),
                    FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
                    FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
            Last=Now;
            if (++Frame==540)
            {
                UE_LOG(LogTemp,Display,TEXT("PIPAS_TREES %d %s"),Step,*P->GetActorLocation().ToString());
                Frame=0;
                if (Compare && ++Pass<6) return true;
                Pass=0;
                if (++Step==UE_ARRAY_COUNT(Views))
                {
                    FFileHelper::SaveStringToFile(Rows,*(Folder/TEXT("frames.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
                    FPlatformMisc::RequestExit(false);
                    return false;
                }
            }
            return true;
        }));
    }));
}
#endif
