#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Camera/CameraTypes.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "PryorsCar.h"
#include "PryorsCarLook.h"
#include "PryorsCharacter.h"
#include "PryorsHomeMode.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodSpots.h"

namespace
{
using namespace PryorsNeighbourhoodPlan;

bool DriveBay(UWorld& World, APryorsCharacter& Driver, int32 Door, const FDoorway& Bay, int32 Model)
{
    const FVector Mouth=FVector(Bay.X,Bay.Y,0)*100;
    const FVector In=Bay.bAlongX ? FVector(0,-Bay.Out,0) : FVector(-Bay.Out,0,0);
    const FVector Start=Mouth-In*400+FVector(0,0,73);
    FActorSpawnParameters Params;
    Params.Owner=Driver.GetController();
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Car=World.SpawnActor<APryorsCar>(Start,In.Rotation(),Params);
    if (!Car || !Car->SelectFleetCar(Model))
    {
        if (Car) Car->Destroy();
        return false;
    }
    Car->SetActorLocationAndRotation(Start,In.Rotation());
    Car->ResetMotion();
    Driver.Ride=Car;
    Car->Driver=&Driver;
    FPryorsCarLook Look;
    Look.BeginView(In.Rotation().Yaw);
    FCollisionQueryParams Query(SCENE_QUERY_STAT(GarageTest),false,Car);
    Query.AddIgnoredActor(&Driver);
    double Depth=-400,Parked=0,Shortest=1000,RearShortest=1000,MaxSide=0;
    double BrakeAt[2]={0,0},Braking[2]={0,0};
    int32 Hidden=0,Inside=0,Frames=0;
    bool Stable=true;
    for (int32 Leg=0;Leg<2;++Leg)
    {
        const double Direction=Leg ? -1 : 1;
        const double Target=Leg ? -350 : 350;
        for (int32 Frame=0;Frame<600;++Frame)
        {
            const bool Stop=(Target-Depth)*Direction<=25;
            if (Stop && !Car->Brake) BrakeAt[Leg]=Depth;
            Car->InputTime=World.GetTimeSeconds();
            Car->Gas=Stop ? 0 : Direction*(FMath::Abs(Car->Speed)<250 ? 1 : 0);
            Car->Brake=Stop;
            Car->Tick(1.f/60);
            const FVector Offset=Car->GetActorLocation()-Mouth;
            Depth=Offset|In;
            MaxSide=FMath::Max(MaxSide,(Offset-In*Depth).Size2D());
            Stable&=FMath::IsFinite(Depth) && !Car->IsOverturned() && !Car->IsAirborne();
            const FVector Focus=Car->GetActorLocation()+FVector(0,0,121);
            const auto CheckView=[&](const FPryorsCarLook& DirectionOfView,double& Minimum)
            {
                FMinimalViewInfo View;
                Car->PlaceCamera(DirectionOfView,View);
                Minimum=FMath::Min(Minimum,FVector::Dist(View.Location,Focus));
                FHitResult Hit;
                Hidden+=World.LineTraceSingleByChannel(Hit,View.Location,Focus,ECC_Camera,Query);
                Inside+=World.OverlapBlockingTestByChannel(View.Location,FQuat::Identity,ECC_Camera,
                    FCollisionShape::MakeSphere(5),Query);
            };
            CheckView(Look,Shortest);
            if (Leg)
            {
                FPryorsCarLook Rear;
                Rear.Yaw=180;
                Rear.BeginView(Car->CameraHeading());
                CheckView(Rear,RearShortest);
            }
            ++Frames;
            if (Stop && FMath::Abs(Car->Speed)<1)
            {
                Braking[Leg]=(Depth-BrakeAt[Leg])*Direction;
                break;
            }
        }
        if (!Leg) Parked=Depth;
    }
    const bool Passed=Stable && Parked>=325 && Depth<=-325 && MaxSide<75 && !Hidden && !Inside && FMath::Abs(Car->Speed)<1;
    UE_LOG(LogTemp,Display,TEXT("GARAGE %s door=%d model=%d park=%.1f exit=%.1f brake=%.1f/%.1f drift=%.1f camera=%.1f rear=%.1f hidden=%d inside=%d frames=%d"),
        Passed ? TEXT("PASS") : TEXT("FAIL"),Door,Model,Parked,Depth,Braking[0],Braking[1],MaxSide,Shortest,RearShortest,Hidden,Inside,Frames);
    Driver.Ride=nullptr;
    Car->Driver=nullptr;
    Car->Destroy();
    return Passed;
}

FAutoConsoleCommand GarageTest(TEXT("Pryors.TestGarages"),TEXT("Check the selected home's bays in a temporary profile."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        int32 Choice=INDEX_NONE;
        FString User;
        if (!FParse::Value(FCommandLine::Get(),TEXT("GarageChoice="),Choice) ||
            !FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User)) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Choice](float)
        {
            auto* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay()) return true;
            if (!World->GetAuthGameMode<APryorsHomeMode>() || World->GetNetMode()!=NM_Standalone) return false;
            auto* PC=World->GetFirstPlayerController();
            auto* Driver=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Driver || World->GetTimeSeconds()<2) return true;
            if (Driver->Ride || PryorsNeighbourhood::ResidenceChoice()!=Choice)
            {
                UE_LOG(LogTemp,Error,TEXT("GARAGE wrong home expected=%d actual=%d"),Choice,PryorsNeighbourhood::ResidenceChoice());
                FPlatformMisc::RequestExit(false);
                return false;
            }
            FDoorway Doors[MostDoors];
            const int32 Count=Doorways(Tier(Choice),Doors);
            int32 Total=0,Passed=0;
            const auto Run=[&](int32 Door,const FDoorway& Bay)
            {
                if (Door>=0) PryorsNeighbourhood::TurnDoor(*World,Door,1,false);
                for (int32 Model:APryorsCar::GarageCars)
                {
                    if (!APryorsCar::IsCivilianCar(Model)) continue;
                    ++Total;
                    Passed+=DriveBay(*World,*Driver,Door,Bay,Model);
                }
            };
            for (int32 I=0;I<Count;++I)
                if (Doors[I].bGate) Run(I,Doors[I]);
            if (Choice==Phase1 && Home[Phase1].Data==&FirstData)
            {
                // Check the former lift, bench and roof, even when there are no garage bays.
                for (double X : {23.7,31.9}) for (double Y : {4.9,8.6})
                {
                    ++Total;
                    if (!World->LineTraceTestByChannel(FVector(X,Y,5)*100,FVector(X,Y,.35)*100,ECC_WorldDynamic)) ++Passed;
                }
            }
            else if (Choice==Phase1 && Home[Phase1].Workshop.X1>Home[Phase1].Workshop.X0)
            {
                const FArea& Shop=Home[Phase1].Workshop;
                // Identify the first blocking surface on each lane at bumper and roof height.
                for (double Y:{-6.5,-3.2,0.,3.43,6.7,9.})
                for (double Z:{50.,120.,190.})
                {
                    FHitResult Hit;
                    const FVector Start(Shop.X0*100-400,Y*100,Z);
                    if (!World->LineTraceSingleByChannel(Hit,Start,Start+FVector(800,0,0),ECC_WorldDynamic)) continue;
                    const auto* Mesh=Cast<UStaticMeshComponent>(Hit.GetComponent());
                    UE_LOG(LogTemp,Display,TEXT("GARAGE OBSTACLE start=%s hit=%s actor=%s mesh=%s"),
                        *Start.ToString(),*Hit.ImpactPoint.ToString(),*GetNameSafe(Hit.GetActor()),
                        *GetNameSafe(Mesh ? Mesh->GetStaticMesh() : nullptr));
                }
                // The open workshop faces the drive. Centre the approach between the lift posts.
                Run(INDEX_NONE,{Shop.X0,Shop.Y0+(Shop.Y1-Shop.Y0)*5/6,Shop.Y1-Shop.Y0,false,-1});
            }
            UE_LOG(LogTemp,Display,TEXT("GARAGE RESULT home=%d passed=%d total=%d"),Choice,Passed,Total);
            FPlatformMisc::RequestExit(false);
            return false;
        }));
    }));
}
#endif
