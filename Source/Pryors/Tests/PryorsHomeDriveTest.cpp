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

    static bool Drive(UWorld& World,APryorsCharacter& Player,const FRun& Path,const TCHAR* Name,int32 Hz,bool Control)
    {
        FActorSpawnParameters Params;
        Params.Owner=Player.GetController();
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Car=World.SpawnActor<APryorsCar>(Path.Start,Path.Axis.Rotation(),Params);
        if (!Car || !Car->SelectFleetCar(13)) { if (Car) Car->Destroy(); return false; }
        Car->Stand(Path.Start,Path.Axis.Rotation().Yaw);
        Car->Driver=&Player;
        Player.Ride=Car;
        Car->Speed=82.f/.036f;
        Car->Brake=false;
        double Low=BIG_NUMBER,MinSpeed=Car->Speed,MaxRoll=0.,Travel=0.,Air=0.;
        // The control uses the former generic support and sweep rules on the exact same triangles.
        const FName Tag(TEXT("NeighbourhoodTerrain"));
        if (Control) Path.Ground->ComponentTags.Remove(Tag);
        double Touchdown=0.,MaxPitch=0.;
        bool Flying=false;
        for (int32 Frame=0;Frame<4*Hz && Travel<Path.Distance;++Frame)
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
                Low=FMath::Min(Low,At.Z-Floor.ImpactPoint.Z);
        }
        if (Control) Path.Ground->ComponentTags.AddUnique(Tag);
        const bool Landed=Path.Distance<6000. || (Air>.1 && Touchdown>0. && !Flying);
        const bool Ok=Travel>=Path.Distance && Landed && MinSpeed>1000. && Low>30. && Low<BIG_NUMBER &&
            MaxRoll<45. && MaxPitch<50. && Car->Integrity==100;
        UE_LOG(LogTemp,Display,TEXT("HOME_DRIVE %s route=%s hz=%d start=%s direction=%s relief=%.1f grade=%.3f travel=%.1f minKmh=%.1f clearance=%.1f roll=%.1f pitch=%.1f air=%.3f touchdown=%.1f integrity=%d"),
            Control ? TEXT("CONTROL") : Ok ? TEXT("PASS") : TEXT("FAIL"),Name,Hz,*Path.Start.ToString(),*Path.Axis.ToString(),
            Path.Score,Path.Grade,Travel,MinSpeed*.036,Low,MaxRoll,MaxPitch,Air,Touchdown,int32(Car->Integrity));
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
            UE_LOG(LogTemp,Display,TEXT("HOME_DRIVE RESULT %s crest=%.1f dip=%.1f roadX=%.1f"),Ok ? TEXT("PASS") : TEXT("FAIL"),Crest.Score,Dip.Score,Straight.Start.X);
            FPlatformMisc::RequestExit(false);
            return false;
        }),3.f);
    }));
#endif
