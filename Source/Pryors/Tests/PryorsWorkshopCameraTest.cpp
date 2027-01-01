#if WITH_EDITOR
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsHomeMode.h"
#include "PryorsHelicopter.h"
#include "PryorsNeighbourhood.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "Components/CapsuleComponent.h"
#include "Containers/Ticker.h"
#include "UnrealClient.h"

namespace
{
void TestWorkshopCamera(UWorld* World)
{
    FString Folder;
    if (!World || World->GetNetMode()!=NM_Standalone ||
        !FParse::Value(FCommandLine::Get(),TEXT("CameraShots="),Folder)) return;
    TWeakObjectPtr<UWorld> Scene=World;
    int32 Frame=0;
    FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Scene,Folder,Frame](float) mutable
    {
        if (!Scene.IsValid()) return false;
        auto* W=Scene.Get();
        auto* PC=W->GetFirstPlayerController();
        auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Player || W->GetTimeSeconds()<3 || FScreenshotRequest::IsScreenshotRequested()) return true;
        if (!W->GetAuthGameMode<APryorsHomeMode>()) return false;
        const int32 Home=PryorsNeighbourhood::ResidenceChoice();
        const FVector Lifts[]={{0,0,0},{0,0,0},{2370,1209,73},{-1490,1576,73},{2370,1475,73},{2364,1906,73},{-1440,369,73}};
        if (Home<2 || Home>5) return false;
        const FRotator Heading(0,-67,0);
        FPryorsCarLook Look;
        Look.BeginView(Heading.Yaw);
        Look.Pitch=-6.5f;
        if (++Frame==1)
        {
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Player->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            int32 Cases=0,Hidden=0,Road=0,Changed=0,Inside=0,SeatMismatch=0,SeatCases=0;
            FHitResult Ground;
            // Plot axes put the access road along +Y, past the front gate.
            if (!W->LineTraceSingleByChannel(Ground,FVector(0,4800,2000),FVector(0,4800,-2000),ECC_Camera))
            {
                UE_LOG(LogTemp,Error,TEXT("ROOF missing access road"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const FVector Lane=Ground.ImpactPoint+FVector(0,0,73);
            FCollisionQueryParams Original(SCENE_QUERY_STAT(OldChase),false);
            for (TActorIterator<AActor> It(W);It;++It)
                for (auto* C:It->GetComponents())
                    if (C && C->ComponentHasTag(TEXT("WorkshopCanvas"))) Original.AddIgnoredComponent(CastChecked<UPrimitiveComponent>(C));
            double Closest=1000;
            for (int32 Bay=Home;Bay<=(Home==5 ? 6 : Home);++Bay)
            for (int32 Model:{7,8,9,17,18,21})
            for (int32 Position=0;Position<4;++Position)
            {
                FVector At=Lifts[Bay];
                if (Position==1) At.Y+=360;
                if (Position==2) At.Y-=Bay==6 ? 450 : 1600;
                if (Position==3) At=Lane;
                auto* Car=W->SpawnActor<APryorsCar>(At,Heading,Params);
                if (!Car || !Car->SelectFleetCar(Model)) return false;
                const FVector Pivot=Car->DriverPosition()+FVector(0,0,121);
                const FVector Bounds=Car->CollisionExtent()+FVector(10);
                FCollisionQueryParams Old=Original;
                Old.AddIgnoredActor(Car);
                for (float Yaw:{0.f,180.f,-67.f,90.f,-90.f})
                for (float Pitch:{0.f,-53.f,17.f,-10.f})
                {
                    FPryorsCarLook Aim;
                    Aim.BeginView(Yaw);
                    Aim.Pitch=Pitch;
                    FMinimalViewInfo View;
                    Car->PlaceCamera(Aim,View);
                    const FVector End=Pivot+FRotator(Pitch,Yaw,0).RotateVector(FVector(-690,0,165));
                    if (Position==3)
                    {
                        ++Road;
                        FHitResult Prior;
                        const FVector Previous=W->SweepSingleByChannel(Prior,Pivot,End,FQuat::Identity,ECC_Camera,
                            FCollisionShape::MakeSphere(15),Old) ? Prior.Location : End;
                        Changed+=View.Location!=Previous || View.Rotation!=Aim.Rotation() || View.FOV!=87.f;
                        continue;
                    }
                    ++Cases;
                    if (Position==0)
                    {
                        Player->Ride=Car;
                        Player->CarLook=Aim;
                        for (int32 Seat:{0,1})
                        {
                            Player->RideSeat=Seat;
                            FMinimalViewInfo Seated;
                            Player->CalcCamera(1.f/60,Seated);
                            ++SeatCases;
                            SeatMismatch+=Seated.Location!=View.Location || Seated.Rotation!=View.Rotation || Seated.FOV!=View.FOV;
                        }
                        Player->Ride=nullptr;
                        Player->RideSeat=0;
                    }
                    FCollisionQueryParams Q(SCENE_QUERY_STAT(WorkshopCamera),true,Car);
                    FHitResult Hit;
                    if (W->LineTraceSingleByChannel(Hit,Pivot,View.Location,ECC_Camera,Q) && Hit.ImpactNormal.Z<-.3) ++Hidden;
                    const double D=FVector::Dist(Pivot,View.Location);
                    Closest=FMath::Min(D,Closest);
                    const FVector Local=Car->GetActorTransform().InverseTransformPosition(View.Location).GetAbs();
                    if ((Local.X<Bounds.X && Local.Y<Bounds.Y && Local.Z<Bounds.Z) || View.Location.Z<15)
                    {
                        if (Inside<8) UE_LOG(LogTemp,Display,TEXT("ROOF clearance bay=%d model=%d position=%d yaw=%.1f pitch=%.1f local=%s bounds=%s"),
                            Bay,Model,Position,Yaw,Pitch,*Local.ToString(),*Bounds.ToString());
                        ++Inside;
                    }
                }
                Car->Destroy();
            }
            UE_LOG(LogTemp,Display,TEXT("ROOF home=%d cases=%d hidden=%d inside=%d closest=%.2f road=%d changed=%d"),Home,Cases,Hidden,Inside,Closest,Road,Changed);
            UE_LOG(LogTemp,Display,TEXT("ROOF seats=%d mismatches=%d lane=%s"),SeatCases,SeatMismatch,*Lane.ToString());
            if (Home!=2) { FPlatformMisc::RequestExit(false); return false; }
            const FVector ShotAt(2730,420,73);
            // Match the player's compass, with the orbit above the canvas in the original view.
            auto* Aircraft=W->SpawnActor<APryorsHelicopter>(ShotAt,FRotator::ZeroRotator,Params);
            if (!Aircraft) return false;
            FMinimalViewInfo Aerial;
            Aircraft->CalcCamera(1.f/60,Aerial);
            Original.AddIgnoredActor(Aircraft);
            Original.bTraceComplex=true;
            const FVector Centre=Aircraft->GetActorLocation()+FVector(0,0,115);
            const bool FlightHidden=W->LineTraceTestByChannel(Centre,Aerial.Location,ECC_Camera,Original);
            UE_LOG(LogTemp,Display,TEXT("ROOF flight distance=%.2f hidden=%d"),FVector::Dist(Centre,Aerial.Location),int32(FlightHidden));
            Aircraft->Destroy();
            // The pedestrian boom keeps both its trim and simple queries.
            int32 FootChanged=0;
            const FVector Eye(2730,420,172);
            for (int32 I=0;I<16;++I)
            {
                const FVector Wanted=Eye+FRotator(0,I*22.5,0).RotateVector(FVector(-195,62,12));
                for (bool Complex:{false,true})
                {
                    Original.bTraceComplex=Complex;
                    FCollisionQueryParams Walking(SCENE_QUERY_STAT(WorkshopWalk),Complex,Player);
                    FHitResult A,B;
                    const auto Ball=FCollisionShape::MakeSphere(14);
                    const bool Before=W->SweepSingleByChannel(A,Eye,Wanted,FQuat::Identity,ECC_Camera,Ball,Original);
                    const bool After=W->SweepSingleByChannel(B,Eye,Wanted,FQuat::Identity,ECC_Camera,Ball,Walking);
                    FootChanged+=Before!=After || (Before && A.Location!=B.Location);
                }
            }
            UE_LOG(LogTemp,Display,TEXT("ROOF walking=32 changed=%d"),FootChanged);
            auto* Car=W->SpawnActor<APryorsCar>(ShotAt,Heading,Params);
            if (!Car || !Car->SelectFleetCar(21)) return false;
            // Traverse the clear west eave at five centimetres per sample and return.
            FPryorsCarLook Crossing;
            Crossing.BeginView(0);
            Crossing.Pitch=-10;
            FVector PriorArm=FVector::ZeroVector;
            double MaxStep=0;
            int32 Crossings=0;
            for (int32 I=0;I<=360;++I)
            {
                Car->Stand(FVector(1300+5*(180-FMath::Abs(I-180)),500,73),0);
                Car->Tick(.05f);
                FMinimalViewInfo Sample;
                Car->PlaceCamera(Crossing,Sample);
                const FVector Focus=Car->DriverPosition()+FVector(0,0,121);
                const FVector Arm=Sample.Location-Focus;
                if (I) MaxStep=FMath::Max(MaxStep,FVector::Dist(Arm,PriorArm));
                PriorArm=Arm;
                FCollisionQueryParams Sweep(SCENE_QUERY_STAT(Eave),true,Car);
                FHitResult EdgeHit;
                if (W->LineTraceSingleByChannel(EdgeHit,Focus,Sample.Location,ECC_Camera,Sweep) && EdgeHit.ImpactNormal.Z<-.3) ++Crossings;
            }
            UE_LOG(LogTemp,Display,TEXT("ROOF travel=361 hidden=%d maxStep=%.2f returned=%.2f"),Crossings,MaxStep,
                FVector::Dist(PriorArm,FRotator(-10,0,0).RotateVector(FVector(-690,0,165))));
            Car->SetGarageHome(ShotAt);
            Car->Stand(ShotAt,Heading.Yaw);
            Player->Ride=Car;
            Player->RideSeat=0;
            Car->TakeWheel(Player);
            PC->SetControlRotation(Look.Rotation());
            Player->CarLook=Look;
        }
        if (Frame==45)
        {
            auto* Car=Player->Ride.Get();
            if (!Car) return false;
            const FVector Pivot=Car->DriverPosition()+FVector(0,0,121);
            const FVector Back=Pivot+FRotator(Look.Pitch,Look.Yaw,0).RotateVector(FVector(-690,0,165));
            FCollisionQueryParams Q(SCENE_QUERY_STAT(OldChase),false,Car);
            for (TActorIterator<AActor> It(W);It;++It)
                for (auto* C:It->GetComponents())
                    if (C && C->ComponentHasTag(TEXT("WorkshopCanvas"))) Q.AddIgnoredComponent(CastChecked<UPrimitiveComponent>(C));
            FHitResult Hit;
            const FVector Before=W->SweepSingleByChannel(Hit,Pivot,Back,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(15),Q) ? Hit.Location : Back;
            Q.bTraceComplex=true;
            const bool Blocked=W->LineTraceSingleByChannel(Hit,Pivot,Before,ECC_Camera,Q);
            FMinimalViewInfo After;
            Car->PlaceCamera(Look,After);
            UE_LOG(LogTemp,Display,TEXT("ROOF shot pivot=%s before=%s blocked=%d after=%s"),*Pivot.ToString(),*Before.ToString(),int32(Blocked),*After.Location.ToString());
            auto* Lens=W->SpawnActor<ACameraActor>(Before,Look.Rotation());
            Lens->GetCameraComponent()->SetFieldOfView(87);
            Lens->GetCameraComponent()->bConstrainAspectRatio=false;
            PC->SetViewTarget(Lens);
        }
        if (Frame==75) FScreenshotRequest::RequestScreenshot(Folder/TEXT("camera-before.png"),false,false);
        if (Frame==80) { Player->CarLook=Look; PC->SetViewTarget(Player); }
        if (Frame==110) FScreenshotRequest::RequestScreenshot(Folder/TEXT("camera-after.png"),false,false);
        if (Frame==115) { FPlatformMisc::RequestExit(false); return false; }
        return true;
    }));
}
FAutoConsoleCommandWithWorld WorkshopCameraTest(TEXT("Pryors.TestWorkshopCamera"),TEXT("Check vehicle roof clearance in a temporary home."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&TestWorkshopCamera));
}
#endif
