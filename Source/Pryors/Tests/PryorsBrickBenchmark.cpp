#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Camera/CameraActor.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "PryorsCharacter.h"
#include "PryorsGuards.h"
#include "PryorsRaidRules.h"
#include "PryorsNeighbourhood.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"

namespace HousePerf
{
    struct FView { FString Name; FVector Eye,Aim; };
    struct FRun
    {
        TWeakObjectPtr<ACameraActor> Camera;
        TWeakObjectPtr<APryorsCharacter> Target;
        FPryorsGuards Guards;
        PryorsRaidRules::FRaid Raid;
        TArray<FView> Route;
        FString Folder,Rows;
        int32 Frame=0,Pass=0,Choice=0,Shots=0;
        bool Tick(float Dt)
        {
            if (!Camera.IsValid()) return false;
            UWorld* Scene=Camera->GetWorld();
            auto* PC=Scene->GetFirstPlayerController();
            if (!PC || !PC->GetPawn()) return true;
            if (!Route.IsValidIndex(Pass))
            {
                if (FFileHelper::SaveStringToFile(Rows,*(Folder/TEXT("frames.csv"))))
                    UE_LOG(LogTemp,Display,TEXT("BRICK_BENCH_DONE choice=%d"),Choice);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto& V=Route[Pass];
            const bool Combat=V.Name.StartsWith(TEXT("combat"));
            const FVector Eye=V.Eye*100;
            const FVector Direction=(V.Aim-V.Eye).GetSafeNormal2D();
            if (Frame==0)
            {
                Shots=0;
                Camera->SetActorLocationAndRotation(Eye,(V.Aim-V.Eye).Rotation());
                PC->SetViewTarget(Camera.Get());
                PryorsNeighbourhood::TickGrass(*Scene,Eye,true);
                if (V.Name==TEXT("hidden") || V.Name==TEXT("restored") || V.Name==TEXT("unlit"))
                    for (TActorIterator<AActor> It(Scene);It;++It)
                    {
                        TInlineComponentArray<UPointLightComponent*> Lights(*It);
                        for (auto* Light:Lights)
                        {
                            const FVector P=Light->GetComponentLocation()/100;
                            if (P.X>-20 && P.X<-10 && P.Y>-5 && P.Y<12.5 && FMath::Abs(P.Z-2.7)<.1)
                            {
                                UE_LOG(LogTemp,Display,TEXT("HOUSE_LAMP %s shadow=%d"),*P.ToString(),int32(Light->CastShadows));
                                Light->SetVisibility(V.Name!=TEXT("unlit"));
                            }
                        }
                        TInlineComponentArray<UStaticMeshComponent*> Meshes(*It);
                        for (auto* Mesh:Meshes)
                            if (Mesh->GetStaticMesh() && Mesh->GetStaticMesh()->GetName()==TEXT("SM_Brick_Props"))
                            {
                                UE_LOG(LogTemp,Display,TEXT("BRICK_HIDE %s"),*Mesh->GetName());
                                Mesh->SetVisibility(V.Name!=TEXT("hidden"));
                            }
                    }
                if (Combat)
                {
                    const int32 Kind=PryorsNeighbourhoodPlan::Tier(Choice);
                    Target=Cast<APryorsCharacter>(PC->GetPawn());
                    if (!Target.IsValid()) return false;
                    Target->SetActorLocationAndRotation(FVector(Eye.X,Eye.Y,102)+Direction*145,Direction.Rotation());
                    Raid.Begin({0,Kind});
                    Raid.GateAt=0;
                    Guards.Begin(Kind,FTransform::Identity);
                }
            }
            if (Combat && Target.IsValid())
            {
                // Keep the isolated target alive through both samples. Count only ammunition actually consumed.
                Target->HP=100;
                Raid.Now+=Dt;
                int32 Old[PryorsGuardRules::Most]={};
                for (int32 I=0;I<Guards.List.Num();++I)
                    if (auto* Body=Guards.List[I].Body.Get()) Old[I]=Body->Ammo();
                Guards.Tick(*Scene,Raid,*Target,false,Dt);
                for (int32 I=0;I<Guards.List.Num();++I)
                {
                    auto& G=Guards.List[I];
                    if (auto* Body=G.Body.Get())
                    {
                        if (Old[I]>Body->Ammo()) Shots+=Old[I]-Body->Ammo();
                        if (!Old[I] && G.SeenAt<0 && !G.bFight)
                        {
                            const FVector Side(-Direction.Y,Direction.X,0);
                            Body->SetActorLocationAndRotation(FVector(Eye.X,Eye.Y,101)+Direction*(540+I*90)+Side*(I-1)*80,(-Direction).Rotation());
                            G.bFight=true;
                            G.Last=FVector2D(Target->GetActorLocation()/100);
                            G.KnownAt=Raid.Now;
                        }
                    }
                }
            }
            const int32 Warm=Combat ? 270 : 180;
            if (Frame==60)
            {
                UE_LOG(LogTemp,Display,TEXT("HOUSE_VIEW %s camera=%s pawn=%s"),*V.Name,*PC->PlayerCameraManager->GetCameraLocation().ToString(),*PC->GetPawn()->GetActorLocation().ToString());
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%02d-%s.png"),Pass,*V.Name),false,false);
            }
            if (Frame>=Warm)
                Rows+=FString::Printf(TEXT("%d,%s,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%d\n"),Pass,*V.Name,Frame,Dt*1000,
                    FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
                    FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0],Shots);
            if (++Frame==Warm+(Combat ? 480 : 300))
            {
                UE_LOG(LogTemp,Display,TEXT("HOUSE_PASS %d %s shots=%d"),Pass,*V.Name,Shots);
                if (Combat)
                {
                    Guards.Clear();
                    Target->SetActorLocation(FVector(0,1200,110));
                }
                Frame=0;
                ++Pass;
            }
            return true;
        }
    };
    static FAutoConsoleCommandWithWorldAndArgs Bench(TEXT("Pryors.BrickBench"),TEXT("Profile an isolated home game. Requires -BrickBenchmark and -BenchDir."),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args,UWorld* World)
        {
            if (!World || !World->IsGameWorld() || !FParse::Param(FCommandLine::Get(),TEXT("BrickBenchmark"))) return;
            const FString Output=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output"));
            if (World->GetNetMode()!=NM_Standalone || !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),Output)) return;
            auto Run=MakeShared<FRun>();
            if (!FParse::Value(FCommandLine::Get(),TEXT("BenchDir="),Run->Folder) || !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(Run->Folder),Output)) return;
            const int32 C=PryorsNeighbourhood::ResidenceChoice();
            UE_LOG(LogTemp,Display,TEXT("HOUSE_CHOICE %d"),C);
            if (Args.IsEmpty() || C!=FCString::Atoi(*Args[0])) { FPlatformMisc::RequestExit(false); return; }
            Run->Choice=C;
            Run->Camera=World->SpawnActor<ACameraActor>();
            Run->Camera->GetCameraComponent()->SetFieldOfView(94);
            const FView Rooms[]={
                {TEXT("room"),{-3.4,-5.29,1.75},{-7.35,-7.6,1.3}},
                {TEXT("room"),{-14,-4.8,1.8},{-17,-1,.65}},
                {TEXT("room"),{-14,-3,1.7},{-18,-9,1}},
                {TEXT("room"),{-6.9,-7.7,1.8},{-15.5,-11.5,.8}},
                {TEXT("room"),{-18.9,-7.8,1.7},{-25.5,-1,.9}},
                {TEXT("room"),{.9,-6,1.7},{8,-11,1.25}}};
            const FView Garages[]={
                {TEXT("kitchen"),{-4.45,-6.93,1.66},{-5.2,-3.27,1.3}},
                {TEXT("garage"),{0,-4.7,1.8},{3,-6.4,1}},
                {TEXT("garage"),{3,-1.2,1.8},{-3,-8.6,.9}},
                {TEXT("garage"),{4.2,-5.2,1.8},{-5.5,-12.5,.8}},
                {TEXT("garage"),{-1,0,1.65},{1.6,-4.8,1.25}},
                {TEXT("garage"),{-18,11,1.75},{-12,-4,1.1}}};
            const FView Yard{TEXT("yard"),{1,C==0 ? 11. : C==1 ? 14. : 17.,1.8},{-3,0,1.2}};
            for (int32 I=0;I<2;++I)
            {
                Run->Route.Add(Garages[C]);
                Run->Route.Add(Yard);
                Run->Route.Add(Rooms[C]);
                if (C>=2) Run->Route.Add(C==3 ? FView{TEXT("shop"),{-11,1,1.8},{-23,15,1}} :
                    FView{TEXT("shop"),{9,10,1.8},{26,6,1.2}});
            }
            for (int32 I=0;I<2;++I)
            {
                Run->Route.Add({TEXT("combat_yard"),Yard.Eye,Yard.Aim});
                if (C) Run->Route.Add({TEXT("combat_garage"),Garages[C].Eye,Garages[C].Aim});
            }
            if (C==5) for (const TCHAR* Name : {TEXT("restored"),TEXT("hidden"),TEXT("unlit"),TEXT("unlit"),TEXT("hidden"),TEXT("restored")})
                Run->Route.Add({Name,Garages[C].Eye,Garages[C].Aim});
            FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Run](float Dt){ return Run->Tick(Dt); }));
        }));
}
#endif


