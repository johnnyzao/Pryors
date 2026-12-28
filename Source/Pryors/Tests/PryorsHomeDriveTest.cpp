#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsHomeMode.h"
#include "PryorsNeighbourhoodLand.h"
#include "PryorsNeighbourhood.h"
#include "PryorsRoadTerrain.h"

namespace PryorsHomeDrive
{
    struct FRun
    {
        FVector Start,Axis;
        double Score=0,Grade=0;
        UPrimitiveComponent* Ground=nullptr;
        double Distance=2900.;
    };

    // Sample the cooked field. Reject corridors containing trees or other
    // obstructions and keep the sharpest rise-to-fall and fall-to-rise.
    static void FindRuns(UWorld& World,FRun& Crest,FRun& Dip,FRun& Slope)
    {
        using namespace PryorsNeighbourhoodPlan;
        const auto Boundary=Fence();
        const FSpot Origin=PlotAt(0);
        for (int32 X=10;X<=920;X+=10)
        for (int32 Y=-18;Y<=330;Y+=8)
        for (const FVector Axis : {FVector::ForwardVector,FVector::RightVector})
        {
            const FSpot Middle=From(Origin,X,Y);
            if (FLand::Outside(Boundary,Middle.X,Middle.Y)>0) continue;
            const FVector Start=FVector(X,Y,0)*100.-Axis*1500.;
            FRun Candidate{Start,Axis};
            double High[11]={};
            bool Clear=true;
            FCollisionQueryParams Q(SCENE_QUERY_STAT(HomeDrive));
            for (int32 I=0;I<=10;++I)
            {
                const FVector At=Start+Axis*(300.*I);
                FHitResult H;
                if (!World.LineTraceSingleByChannel(H,At+FVector(0,0,3500),At-FVector(0,0,200),
                    ECC_WorldStatic,Q) || !PryorsRoadTerrain::Field(H)) { Clear=false; break; }
                High[I]=H.ImpactPoint.Z;
                if (I>0 && I<10 && H.ImpactNormal.Z>.5)
                    Candidate.Grade=FMath::Max(Candidate.Grade,H.ImpactNormal.Size2D()/H.ImpactNormal.Z);
                Candidate.Ground=H.GetComponent();
            }
            if (!Clear) continue;
            const double Height=High[5]-(High[0]+High[10])*.5;
            FRun& Best=Height>0 ? Crest : Dip;
            if (FMath::Abs(Height)<=Best.Score && Candidate.Grade<=Slope.Grade) continue;
            Q.AddIgnoredComponent(Candidate.Ground);
            if (World.SweepTestByChannel(Start-Axis*300.+FVector(0,0,1000),Start+Axis*3300.+FVector(0,0,1000),
                FQuat::Identity,ECC_WorldDynamic,FCollisionShape::MakeBox(FVector(155,155,1220)),Q)) continue;
            Candidate.Start.Z=High[0]+73.;
            Candidate.Score=FMath::Abs(Height);
            if (Candidate.Grade>Slope.Grade) Slope=Candidate;
            if (Candidate.Score<=Best.Score) continue;
            if (Height>0)
            {
                // Include the landing and the suspension settling after a fast crest.
                if (World.SweepTestByChannel(Start+Axis*3300.+FVector(0,0,1000),Start+Axis*7200.+FVector(0,0,1000),
                    FQuat::Identity,ECC_WorldDynamic,FCollisionShape::MakeBox(FVector(155,155,1220)),Q)) continue;
                for (int32 I=11;I<=23;++I)
                {
                    const FVector At=Start+Axis*(300.*I);
                    FHitResult H;
                    if (!World.LineTraceSingleByChannel(H,At+FVector(0,0,3500),At-FVector(0,0,200),
                        ECC_WorldStatic) || H.GetComponent()!=Candidate.Ground) { Clear=false; break; }
                }
                if (!Clear) continue;
                Candidate.Distance=6800.;
            }
            Best=Candidate;
        }
    }

    static bool Drive(UWorld& World,APryorsCharacter& Player,const FRun& Path,const TCHAR* Name,int32 Hz,bool Control,int32 Model=13)
    {
        FActorSpawnParameters Params;
        Params.Owner=Player.GetController();
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Car=World.SpawnActor<APryorsCar>(Path.Start,Path.Axis.Rotation(),Params);
        if (!Car || !Car->SelectFleetCar(Model)) { if (Car) Car->Destroy(); return false; }
        if (Model==14)
        {
            FKoukiBuild Kit;
            Kit.Front.Height=Kit.Rear.Height=45;
            Kit.Front.Camber=Kit.Rear.Camber=20;
            Kit.Rim=Kit.Tire=1;
            if (!Car->InstallWorkshop(Kit)) { Car->Destroy(); return false; }
        }
        Car->Stand(Path.Start,Path.Axis.Rotation().Yaw);
        Car->Driver=&Player;
        Player.Ride=Car;
        Car->Speed=(Model==14 ? 100.f : 82.f)/.036f;
        Car->Brake=false;
        double High=0.,Low=BIG_NUMBER,MinSpeed=Car->Speed,MaxRoll=0.,Travel=0.,Air=0.;
        // The original control removes the field tag. The Kouki keeps the same
        // collision and wheel probes and disables only the field forces.
        const FName Tag(TEXT("NeighbourhoodTerrain"));
        if (Control && Model==14) Car->Tags.Add(TEXT("HomeDriveControl"));
        else if (Control) Path.Ground->ComponentTags.Remove(Tag);
        double Touchdown=0.,MaxPitch=0.;
        bool Flying=false;
        for (int32 Frame=0;Frame<6*Hz && Travel<Path.Distance;++Frame)
        {
            Car->InputTime=World.GetTimeSeconds();
            Car->Gas=1.f;
            Car->Tick(1.f/Hz);
            const FVector At=Car->GetActorLocation();
            Travel=Path.Axis.Dot(At-Path.Start);
            MinSpeed=FMath::Min(MinSpeed,double(Car->Speed));
            MaxRoll=FMath::Max(MaxRoll,FMath::Abs(Car->GetActorRotation().Roll));
            MaxPitch=FMath::Max(MaxPitch,FMath::Abs(Car->GetActorRotation().Pitch));
            if (Flying && !Car->IsAirborne()) Touchdown=Travel;
            Flying=Car->IsAirborne();
            if (Car->IsAirborne()) Air+=1./Hz;
            FHitResult Floor;
            if (World.LineTraceSingleByChannel(Floor,At+FVector(0,0,2000),At-FVector(0,0,4000),
                ECC_WorldStatic,FCollisionQueryParams(SCENE_QUERY_STAT(HomeDrive),false,Car)))
            {
                Low=FMath::Min(Low,At.Z-Floor.ImpactPoint.Z);
                High=FMath::Max(High,At.Z-Floor.ImpactPoint.Z);
            }
        }
        if (Control && Model!=14) Path.Ground->ComponentTags.AddUnique(Tag);
        const bool Landed=Path.Distance<6000. || (Air>.1 && Touchdown>0. && !Flying);
        const bool Ok=High<400. && Travel>=Path.Distance && Landed && MinSpeed>1000. && Low>30. && Low<BIG_NUMBER &&
            MaxRoll<45. && MaxPitch<50. && Car->Integrity==100;
        UE_LOG(LogTemp,Display,TEXT("HOME_DRIVE %s route=%s hz=%d start=%s direction=%s relief=%.1f grade=%.3f travel=%.1f minKmh=%.1f clearance=%.1f roll=%.1f pitch=%.1f air=%.3f touchdown=%.1f integrity=%d model=%d high=%.1f"),
            Control ? TEXT("CONTROL") : Ok ? TEXT("PASS") : TEXT("FAIL"),Name,Hz,*Path.Start.ToString(),*Path.Axis.ToString(),
            Path.Score,Path.Grade,Travel,MinSpeed*.036,Low,MaxRoll,MaxPitch,Air,Touchdown,int32(Car->Integrity),Model,High);
        Player.Ride=nullptr;
        Car->Driver=nullptr;
        Car->Destroy();
        return Ok;
    }
}

static FAutoConsoleCommand HomeDriveCommand(TEXT("Pryors.TestHomeDrive"),TEXT("Check the private base meadow and through road."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
        {
            using namespace PryorsHomeDrive;
            using namespace PryorsNeighbourhoodPlan;
            UWorld* W=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!W || !W->HasBegunPlay()) return true;
            if (W->GetNetMode()!=NM_Standalone || !W->GetAuthGameMode<APryorsHomeMode>()) return false;
            auto* PC=W->GetFirstPlayerController();
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P || P->Ride) return W->GetTimeSeconds()<30.;
            if (PryorsNeighbourhood::Chosen()==Owner)
            {
                const FLand Terrain;
                const auto Origin=OwnerAt();
                const auto Boundary=Fence();
                int32 Fields=0, Bad=0;
                for (int32 X=-350;X<=350;X+=3)
                for (int32 Y=35;Y<=430;Y+=3)
                {
                    const auto XY=From(Origin,X,Y);
                    if (FLand::Outside(Boundary,XY.X,XY.Y)>0) continue;
                    const double Z=(Terrain.Ground(XY.X,XY.Y)-EndHigh())*100.;
                    const FVector At(X*100.,Y*100.,Z);
                    FHitResult Floor;
                    if (!W->LineTraceSingleByChannel(Floor,At+FVector(0,0,1800),At-FVector(0,0,2000),ECC_WorldStatic)
                        || !PryorsRoadTerrain::Field(Floor)) continue;
                    ++Fields;
                    if (FMath::Abs(Floor.ImpactPoint.Z-Z)>30. && ++Bad<=12)
                        UE_LOG(LogTemp,Display,TEXT("OWNER mismatch %s hit=%s"),*At.ToString(),*Floor.ImpactPoint.ToString());
                }
                UE_LOG(LogTemp,Display,TEXT("OWNER samples=%d bad=%d"),Fields,Bad);
                bool Ok=Fields>15000 && Bad==0;
                // Clear exits from both verges, avoiding trees and plot walls.
                for (int32 M : {800,820,830,840,850,890,900,920,940,950,970,990,1000,1010,1020,1030,1050,1060,1070,1080})
                {
                    const auto Lane=Seen(Origin,RoadAt(M));
                    const FVector Start=FVector(Lane.X,Lane.Y,RoadHigh(M)-EndHigh())*100.+FVector(0,0,73);
                    for (double Side : {-1.,1.})
                    {
                        const double Angle=Lane.A+Pi+Side*.58;
                        FRun Run{Start,FVector(std::cos(Angle),std::sin(Angle),0)};
                        Run.Distance=5800.;
                        Ok&=Drive(*W,*P,Run,TEXT("sturm"),42,false,7);
                    }
                }
                UE_LOG(LogTemp,Display,TEXT("HOME_DRIVE RESULT %s owner"),Ok ? TEXT("PASS") : TEXT("FAIL"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            FRun Crest,Dip,Slope;
            FindRuns(*W,Crest,Dip,Slope);
            const FSpot Lane=Seen(PlotAt(0),RoadAt(198));
            const FRun Straight{FVector(Lane.X,Lane.Y,RoadHigh(198))*100.+FVector(0,0,73),
                FVector(std::cos(Lane.A),std::sin(Lane.A),0)};
            bool Ok=Crest.Score>50 && Dip.Score>50 && Slope.Grade>.3 && Straight.Start.X<15600 && Straight.Start.X+2900*Straight.Axis.X>15600;
            if (Ok) for (int32 Hz : {30,60,120})
            {
                for (bool Control : {true,false})
                {
                    const bool A=Drive(*W,*P,Crest,TEXT("crest"),Hz,Control);
                    const bool B=Drive(*W,*P,Dip,TEXT("dip"),Hz,Control);
                    const bool C=Drive(*W,*P,Slope,TEXT("slope"),Hz,Control);
                    if (!Control) Ok&=A && B && C;
                }
                Ok&=Drive(*W,*P,Straight,TEXT("street"),Hz,false);
            }
            for (int32 Hz : {30,60,120})
            {
                // Start before the climb, not on the lip with an injected uphill speed.
                FRun Approach{FVector(80000.,13200.,0.),FVector::RightVector};
                FHitResult Floor;
                if (!W->LineTraceSingleByChannel(Floor,Approach.Start+FVector(0,0,3500),
                    Approach.Start-FVector(0,0,1000),ECC_WorldStatic))
                {
                    Ok=false;
                    continue;
                }
                Approach.Start.Z=Floor.ImpactPoint.Z+73.;
                Approach.Distance=10500.;
                Drive(*W,*P,Approach,TEXT("fastCrest"),Hz,true,14);
                Ok&=Drive(*W,*P,Approach,TEXT("fastCrest"),Hz,false,14);
                for (int32 Metres : {200,660})
                {
                    const FSpot Centre=Seen(PlotAt(0),RoadAt(Metres));
                    const FVector Start=FVector(Centre.X,Centre.Y,RoadHigh(Metres))*100.+FVector(0,0,73);
                    for (double Side : {-1.,1.})
                    {
                        const double Angle=Centre.A+Side*.75;
                        const FRun Crossing{Start,FVector(std::cos(Angle),std::sin(Angle),0)};
                        Ok&=Drive(*W,*P,Crossing,TEXT("verge"),Hz,false,14);
                    }
                }
            }
            UE_LOG(LogTemp,Display,TEXT("HOME_DRIVE RESULT %s crest=%.1f dip=%.1f roadX=%.1f"),Ok ? TEXT("PASS") : TEXT("FAIL"),Crest.Score,Dip.Score,Straight.Start.X);
            FPlatformMisc::RequestExit(false);
            return false;
        }),3.f);
    }));
#endif
