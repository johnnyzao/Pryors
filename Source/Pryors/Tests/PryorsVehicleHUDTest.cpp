#if !UE_BUILD_SHIPPING
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsBlock.h"
#include "PryorsRepair.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Containers/Ticker.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "UnrealClient.h"
#include "PryorsNeighbourhood.h"
#include "DynamicRHI.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"

namespace
{
    // Standalone TestZone only. Sample steady damage independently of impact and ignition.
    void CaptureVehicleHUD(UWorld* World)
    {
        if (!World || World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
        TWeakObjectPtr<UWorld> Scene=World;
        TWeakObjectPtr<APryorsCar> Car;
        TWeakObjectPtr<ACameraActor> Lens;
        int32 Index=0,Frames=0;
        const bool Study=FParse::Param(FCommandLine::Get(),TEXT("SmokeStudy"));
        const bool Reference=FParse::Param(FCommandLine::Get(),TEXT("SmokeReference"));
        const bool Night=FParse::Param(FCommandLine::Get(),TEXT("SmokeNight"));
        int32 Only=0;
        FParse::Value(FCommandLine::Get(),TEXT("SmokeModel="),Only);
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([=](float) mutable
        {
            if (!Scene.IsValid()) return false;
            auto* PC=Scene->GetFirstPlayerController();
            auto* Rider=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Rider || Scene->GetTimeSeconds()<3 || FScreenshotRequest::IsScreenshotRequested()) return true;
            static constexpr int32 Models[]={7,10,11,12,13,14,15,16,17,18,19,20,21};
            static constexpr int32 Levels[]={80,46,45,21,20};
            static constexpr int32 StudyLevels[]={46,45,38,30,21,20,45,100,30};
            const int32 Views=Study ? 9 : 11;
            if (Index==Views*(Only ? 1 : int32(UE_ARRAY_COUNT(Models))))
            {
                UE_LOG(LogTemp,Display,TEXT("VEHICLE_HUD complete %d"),Index);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const int32 Model=Only ? Only : Models[Index/Views],View=Index%Views;
            const bool Passenger=View==10,Outside=Study ? View==6 : !Passenger && View%2;
            const bool Moving=Study && View==8;
            const int32 HP=Study ? StudyLevels[View] : Passenger ? 45 : Levels[View/2];
            if (!Frames)
            {
                if (!View)
                {
                    if (Night && !Index) PryorsNeighbourhood::SetNight(*Scene.Get(),true);
                    if (Car.IsValid()) { Rider->Ride=nullptr; Car->Destroy(); }
                    const FVector Spot=FPryorsBlock::Origin+FVector(2094,8175,73);
                    if (!Lens.IsValid()) Lens=Scene->SpawnActor<ACameraActor>();
                    Car=Scene->SpawnActor<APryorsCar>(Spot,FRotator::ZeroRotator);
                    if (!Car.IsValid() || !Lens.IsValid()) return false;
                    Car->SetGarageHome(Spot);
                    Car->Park();
                    if (!Car->SelectFleetCar(Model)) return false;
                    Rider->StartLife(Spot+FVector(0,-195,28),FRotator::ZeroRotator);
                    Rider->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Rider->Ride=Car.Get();
                    Rider->RideSeat=0;
                    Car->TakeWheel(Rider);
                    PC->SetControlRotation(FRotator(-10,0,0));
                }
                if (!Car.IsValid() || !Lens.IsValid()) return false;
                if (Passenger) { Car->ReleaseDriver(false); Rider->RideSeat=1; }
                if (HP==100)
                {
                    if (!Car->RepairInPlace()) return false;
                }
                else Car->Integrity=HP;
                if (Moving) Car->Speed=1050.f;
                if (Outside)
                {
                    const FVector Centre=Car->GetActorLocation()+FVector(0,0,45);
                    const FVector Offset(420*Car->EngineEnd(),-620,210);
                    Lens->GetCameraComponent()->SetFieldOfView(55);
                    Lens->SetActorLocationAndRotation(Centre+Offset,(-Offset).Rotation());
                    PC->SetViewTarget(Lens.Get());
                }
                else PC->SetViewTarget(Rider);
            }
            if (Study && Frames>=10 && !Moving && !Outside)
                UE_LOG(LogTemp,Display,TEXT("PLUME_COST model=%d hp=%d frame=%d draws=%u primitives=%u gpu=%.3f"),
                    Model,HP,Frames,uint32(GNumDrawCallsRHI[0]),uint32(GNumPrimitivesDrawnRHI[0]),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
            if (++Frames<(Study ? (Moving ? 12 : 32) : (!View ? 25 : 8))) return true;
            if (!Car.IsValid()) return false;
            const FString Name=Study ? FString::Printf(TEXT("smoke-%02d-%02d-%s-%s-%s"),Model,HP,Reference ? TEXT("old") : TEXT("new"),
                Night ? TEXT("night") : TEXT("day"),Moving ? TEXT("moving") : Outside ? TEXT("outside") : TEXT("driver")) : FString::Printf(TEXT("hud-%02d-%02d-%s"),Model,HP,Passenger ? TEXT("passenger") : Outside ? TEXT("outside") : TEXT("driver"));
            const bool Ok=Car->FleetIndex()==Model && Car->Integrity==HP && Car->HasSmoke()==(HP<=45) &&
                Car->Running()==(HP>20) && (Moving ? Car->Speed>100 : PryorsRepair::CanRepair(*Car)==(HP<100)) && Car->Occupant(Passenger ? 1 : 0)==Rider &&
                PC->GetViewTarget()==(Outside ? static_cast<AActor*>(Lens.Get()) : static_cast<AActor*>(Rider));
            UE_LOG(LogTemp,Display,TEXT("VEHICLE_HUD %s %s smoke=%d running=%d repair=%d"),*Name,Ok ? TEXT("PASS") : TEXT("FAIL"),
                int32(Car->HasSmoke()),int32(Car->Running()),int32(PryorsRepair::CanRepair(*Car)));
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("output/oficina-carros/shots2")/(Name+TEXT(".png")),false,false);
            ++Index;
            Frames=0;
            return true;
        }));
    }
    // TestZone listen server and late observer. Only the server writes damage.
    void SmokePeerTrial()
    {
        int32 Phase=0;
        double Since=0.;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([=](float) mutable
        {
            if (!GEngine) return false;
            UWorld* Scene=nullptr;
            for (const auto& Context:GEngine->GetWorldContexts())
                if (Context.World() && Context.World()->IsGameWorld() && Context.World()->GetMapName().EndsWith(TEXT("TestZone")))
                    Scene=Context.World();
            if (!Scene || Scene->GetTimeSeconds()<2.) return true;
            const bool Host=Scene->GetNetMode()==NM_ListenServer;
            if (!Host && Scene->GetNetMode()!=NM_Client) return true;
            static constexpr int32 Models[]={7,8,9,10,11,12,13,14,15,16,17,18,19,20,21};
            static constexpr int32 Levels[]={45,30,21,20,100};
            const double Now=FPlatformTime::Seconds();
            int32 Passed=0;
            for (int32 I=0;I<15;++I)
            {
                const FVector Spot=FPryorsBlock::Origin+FVector(2094+760*(I%5),8175+450*(I/5),73);
                APryorsCar* Subject=nullptr;
                for (TActorIterator<APryorsCar> It(Scene);It;++It)
                    if (It->FleetIndex()==Models[I] && FVector::Dist2D(It->GetActorLocation(),Spot)<200.) { Subject=*It; break; }
                if (Host && !Subject && !Phase)
                {
                    Subject=Scene->SpawnActor<APryorsCar>(Spot,FRotator::ZeroRotator);
                    if (!Subject) return false;
                    Subject->SetGarageHome(Spot);
                    Subject->Park();
                    if (!Subject->SelectFleetCar(Models[I])) return false;
                }
                if (!Subject) continue;
                if (Host && Subject->Integrity!=Levels[Phase])
                {
                    if (Levels[Phase]==100) Subject->RepairInPlace();
                    else Subject->Integrity=Levels[Phase];
                    Subject->ForceNetUpdate();
                }
                if (Subject->Integrity==Levels[Phase] && Subject->HasSmoke()==(Levels[Phase]!=100)) ++Passed;
            }
            if (Passed<15 || (Host && Phase<4 && Scene->GetNumPlayerControllers()<2)) return true;
            if (Since==0.) Since=Now;
            if (Host && Now-Since<(Phase ? 3. : 8.)) return true;
            UE_LOG(LogTemp,Display,TEXT("SMOKE_PEER %s hp=%d passed=%d"),Host ? TEXT("host") : TEXT("observer"),Levels[Phase],Passed);
            Since=0.;
            if (++Phase<5) return true;
            FPlatformMisc::RequestExit(false);
            return false;
        }),.1f);
    }
    FAutoConsoleCommand VehicleSmokePeer(TEXT("Pryors.TestSmokePeer"),TEXT("Check replicated smoke on a local TestZone pair."),
        FConsoleCommandDelegate::CreateStatic(&SmokePeerTrial));

    FAutoConsoleCommandWithWorld VehicleHUDShots(TEXT("Pryors.TestVehicleHUD"),TEXT("Capture seated HUD and engine smoke in TestZone."),
        FConsoleCommandWithWorldDelegate::CreateStatic(&CaptureVehicleHUD));
}
#endif
