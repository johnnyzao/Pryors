#if WITH_EDITOR && __has_include("../Gameplay/Plantation/PryorsPlantationStations.h")
#include "PryorsKoukiBench.h"
#include "PryorsCar.h"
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
        if (!Player || !Player->TeleportTo(FVector(2925,1209,105),FRotator::ZeroRotator))
            return FinishKoukiBenchTest(false,TEXT("player"));
        PC->SetControlRotation(FRotator(-26,180,0));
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
        const bool Moving=PryorsKoukiBench::CanUse(*PC,*Car);
        Car->Speed=0;
        Car->Driver=Player;
        const bool Occupied=PryorsKoukiBench::CanUse(*PC,*Car);
        Car->Driver=nullptr;
        Car->SetOwner(nullptr);
        const bool Other=PryorsKoukiBench::CanUse(*PC,*Car);
        Car->SetOwner(PC);
        Car->SetActorLocation(FVector(1900,1209,73));
        const bool Outside=PryorsKoukiBench::CanUse(*PC,*Car);
        Car->Park();
        if (Moving || Occupied || Other || Outside || !PryorsKoukiBench::CanUse(*PC,*Car))
            return FinishKoukiBenchTest(false,TEXT("eligibility"));
        Car->SetActorLocationAndRotation(FVector(2460,800,73),FRotator(0,90,0));
        FTimerHandle Aim,Use,Shot,Done;
        auto& Timers=Mode.GetWorldTimerManager();
        Timers.SetTimer(Aim,FTimerDelegate::CreateWeakLambda(Car,[Folder]()
        {
            FScreenshotRequest::RequestScreenshot(Folder/TEXT("bench.png"),true,false);
        }),3.f,false);
        Timers.SetTimer(Use,FTimerDelegate::CreateWeakLambda(Car,[&Mode,PC,World,Car]()
        {
            if (FVector::Dist2D(Car->GetActorLocation(),FVector(2460,800,73))>5 ||
                !Car->GetActorRotation().Equals(FRotator(0,90,0),1)) return FinishKoukiBenchTest(false,TEXT("initial pose"));
            if (!Mode.PlantationFloor.HasFocus()) return FinishKoukiBenchTest(false,TEXT("focus"));
            for (bool Down:{true,false})
                PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    EKeys::E,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        }),4.f,false);
        Timers.SetTimer(Shot,FTimerDelegate::CreateWeakLambda(Car,[Car,PC,Folder]()
        {
            if (Car->WorkshopOperator.Get()!=PC || !PC->bShowMouseCursor)
                return FinishKoukiBenchTest(false,TEXT("open"));
            if (FVector::Dist2D(Car->GetActorLocation(),FVector(2370,1209,73))>1 ||
                !Car->GetActorRotation().Equals(FRotator::ZeroRotator,.1)) return FinishKoukiBenchTest(false,TEXT("lift alignment"));
            FScreenshotRequest::RequestScreenshot(Folder/TEXT("bench-workshop.png"),true,false);
        }),7.f,false);
        Timers.SetTimer(Done,FTimerDelegate::CreateWeakLambda(Car,[Car,PC]()
        {
            FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(EKeys::Escape,FModifierKeysState(),0,false,0,0));
            FinishKoukiBenchTest(!Car->WorkshopOperator.IsValid() && !PC->bShowMouseCursor,TEXT("escape"));
        }),8.f,false);
    }),3.f,false);
}
#endif
