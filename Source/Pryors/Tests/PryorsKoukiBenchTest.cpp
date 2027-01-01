#if WITH_EDITOR
#include "PryorsCarBench.h"
#include "PryorsCar.h"
#include "PryorsInteraction.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "TimerManager.h"
#include "UnrealClient.h"

static void FinishKoukiBenchTest(bool bPass,const TCHAR* Stage)
{
    UE_LOG(LogTemp,Display,TEXT("KOUKI BENCH %s stage=%s"),bPass ? TEXT("PASS") : TEXT("FAIL"),Stage);
    FPlatformMisc::RequestExit(false);
}

void RunPryorsKoukiBenchTest(APryorsHomeMode& Mode)
{
    FString Folder;
    if (!FParse::Value(FCommandLine::Get(),TEXT("KoukiCapture="),Folder))
        return FinishKoukiBenchTest(false,TEXT("folder"));
    FTimerHandle Start;
    Mode.GetWorldTimerManager().SetTimer(Start,FTimerDelegate::CreateWeakLambda(&Mode,[&Mode,Folder]()
    {
        auto* World=Mode.GetWorld();
        auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
        auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Player || !Player->TeleportTo(FVector(3010,1480,105),FRotator::ZeroRotator))
            return FinishKoukiBenchTest(false,TEXT("player"));
        PC->SetControlRotation(FRotator(-12,-32,0));
        FActorSpawnParameters Params;
        Params.Owner=PC;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        const FVector At(2370,1209,73);
        auto* Car=World->SpawnActor<APryorsCar>(At,FRotator::ZeroRotator,Params);
        if (!Car || !Car->SelectFleetCar(APryorsCar::KoukiVariant))
            return FinishKoukiBenchTest(false,TEXT("vehicle"));
        Car->SetGarageHome(At);
        Car->Park();
        Car->Speed=20;
        const bool Moving=PryorsCarBench::CanUse(*PC,*Car);
        Car->Speed=0;
        Car->Driver=Player;
        const bool Occupied=PryorsCarBench::CanUse(*PC,*Car);
        Car->Driver=nullptr;
        Car->SetOwner(nullptr);
        const bool Other=PryorsCarBench::CanUse(*PC,*Car);
        Car->SetOwner(PC);
        Car->SetActorLocation(FVector(1900,1209,73));
        const bool Outside=PryorsCarBench::CanUse(*PC,*Car);
        Car->Park();
        if (Moving || Occupied || Other || Outside || !PryorsCarBench::CanUse(*PC,*Car))
            return FinishKoukiBenchTest(false,TEXT("eligibility"));
        const FVector OldSpot(2860,1209,73);
        const FVector AtBench(3150-Car->CollisionExtent().X-1,1335,73);
        auto ParkAt=[Car](FVector Point)
        {
            Car->SetActorLocationAndRotation(Point,FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
        };
        ParkAt(OldSpot);
        FPryorsInteractionRay Ray(*Player);
        Ray.Origin=FVector(3050,1220,110);
        Ray.Direction=(FVector(3194,1137,110)-Ray.Origin).GetSafeNormal();
        FVector Target;
        if (PryorsCarBench::AtBench(Ray.Origin,Ray,Target))
            return FinishKoukiBenchTest(false,TEXT("tool chest"));
        Ray.Origin=FVector(2600,1209,90);
        Ray.Direction=(FVector(3192,1362,90)-Ray.Origin).GetSafeNormal();
        if (!PryorsCarBench::BehindCar(*World,Ray,FVector(3192,1362,120)))
            return FinishKoukiBenchTest(false,TEXT("car priority"));

        auto& Timers=Mode.GetWorldTimerManager();
        for (int32 Pass=0;Pass<2;++Pass)
        {
            const float Delay=Pass*7.f;
            const FVector Expected=Pass ? AtBench : OldSpot;
            FTimerHandle Aim,Use,Shot,Done;
            Timers.SetTimer(Aim,FTimerDelegate::CreateWeakLambda(Car,[&Mode,Car,PC,Folder,Pass]()
            {
                UE_LOG(LogTemp,Display,TEXT("BENCH pass=%d car=%s player=%s focus=%d"),Pass,
                    *Car->GetActorLocation().ToString(),*PC->GetPawn()->GetActorLocation().ToString(),Mode.PlantationFloor.HasFocus());
                FScreenshotRequest::RequestScreenshot(Folder/(Pass ? TEXT("bench-against.png") : TEXT("bench-old-spot.png")),true,false);
            }),Delay+3.f,false);
            Timers.SetTimer(Use,FTimerDelegate::CreateWeakLambda(Car,[&Mode,PC,World,Car,Expected]()
            {
                if (FVector::Dist2D(Car->GetActorLocation(),Expected)>5 || !Mode.PlantationFloor.HasFocus() ||
                    PryorsCarBench::Nearest(*PC)!=Car) return FinishKoukiBenchTest(false,TEXT("focus or parking"));
                for (bool Down:{true,false})
                    PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        EKeys::E,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            }),Delay+4.f,false);
            Timers.SetTimer(Shot,FTimerDelegate::CreateWeakLambda(Car,[Car,PC,Folder,Pass]()
            {
                if (Car->WorkshopOperator.Get()!=PC || !PC->bShowMouseCursor)
                    return FinishKoukiBenchTest(false,TEXT("open"));
                if (FVector::Dist2D(Car->GetActorLocation(),FVector(2370,1209,73))>1 ||
                    !Car->GetActorRotation().Equals(FRotator::ZeroRotator,.1)) return FinishKoukiBenchTest(false,TEXT("lift alignment"));
                if (Pass) FScreenshotRequest::RequestScreenshot(Folder/TEXT("bench-workshop.png"),true,false);
            }),Delay+6.f,false);
            Timers.SetTimer(Done,FTimerDelegate::CreateWeakLambda(Car,[&Mode,Car,PC,Pass,ParkAt,AtBench]()
            {
                FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(EKeys::Escape,FModifierKeysState(),0,false,0,0));
                if (Car->WorkshopOperator.IsValid() || PC->bShowMouseCursor) return FinishKoukiBenchTest(false,TEXT("escape"));
                if (Pass)
                {
                    if (!PryorsCarBench::CanUse(*PC,*Car)) return FinishKoukiBenchTest(false,TEXT("after escape"));
                    APawn* Pawn=PC->GetPawn();
                    const FTransform Standing=Pawn->GetActorTransform();
                    Mode.Raid.Start(*PC,2);
                    Pawn->SetActorTransform(Standing,false,nullptr,ETeleportType::TeleportPhysics);
                    const bool Denied=Mode.Raid.IsOn() && !PryorsCarBench::CanUse(*PC,*Car) && !PryorsCarBench::Open(*PC);
                    Mode.Raid.Stop(*PC);
                    return FinishKoukiBenchTest(Denied,TEXT("raid"));
                }
                ParkAt(AtBench);
                PC->SetControlRotation(FRotator(-12,-32,0));
            }),Delay+7.f,false);
        }
    }),3.f,false);
}
#endif
