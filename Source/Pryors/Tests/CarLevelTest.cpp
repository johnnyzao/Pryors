#if !UE_BUILD_SHIPPING
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsDoorAudio.h"
#include "LotFourAudio.h"
#include "PryorsMotorGears.h"
#include "PryorsWeaponBank.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Parse.h"

// -CarLevelTest, for Tests/car_level.py: the player's own shots, then a car heard from its seat: ignition, idle and full throttle.
// -CarLevelKnocks, for Tests/car_knocks.py: the shots, then doors, boots and crashes beside the player, one every two seconds.
// -CarLevelOutside gives every layer the level that someone in the street hears.
void PlayHoodAudio(AActor* Car,const FVector& Point,bool bOpening);

namespace
{
    void PlayKnock(UWorld* World,APryorsCar& Car,const FVector& Near,int32 Index)
    {
        static const TCHAR* Names[]={TEXT("door_open"),TEXT("door_shut"),TEXT("boot_open"),TEXT("boot_shut"),TEXT("hauler_open"),
            TEXT("hauler_shut"),TEXT("goliath_open"),TEXT("goliath_shut"),TEXT("crash_light"),TEXT("crash_hard")};
        UE_LOG(LogTemp,Display,TEXT("CAR_LEVEL knock %s"),Names[Index]);
        if (Index<2) PryorsDoorAudio::Play(World,Near,Index==0);
        else if (Index<4) PlayHoodAudio(&Car,Near,Index==2);
        else if (Index<8) LotFourAudio::Play(Car,LotFourAudio::HaulerOpen+Index-4,Near);
        else
        {
            // The same call a real crash makes, on a plain metal surface.
            struct { FVector_NetQuantize Point; FVector_NetQuantizeNormal Normal; uint8 Surface; uint8 Strength; }
                Hit{Near,FVector(0,0,1),0,uint8(Index==8 ? 25 : 255)};
            Car.ProcessEvent(Car.FindFunctionChecked(TEXT("WallImpact")),&Hit);
        }
    }

    void TestCarLevel(UWorld* World,ELevelTick,float)
    {
        static int32 Shots=0;
        static TWeakObjectPtr<APryorsCar> Car;
        static FTransform Place;
        static bool bGas=false;
        if (!World || !World->IsGameWorld()) return;
        auto* PC=World->GetFirstPlayerController();
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        const double Now=World->GetTimeSeconds();
        if (!Runner || Now<4.) return;
        if (Shots<3 && Now>=4.+Shots)
        {
            ++Shots;
            TArray<TObjectPtr<USoundBase>> Bank;
            PryorsWeaponBank::Load(Bank);
            constexpr int32 Rifle=4;
            UE_LOG(LogTemp,Display,TEXT("CAR_LEVEL shot"));
            UGameplayStatics::PlaySound2D(World,PryorsWeaponBank::Take(Bank,Rifle,PryorsWeaponBank::ECue::Shot),
                PryorsWeaponBank::Gain(Rifle,PryorsWeaponBank::ECue::Shot));
        }
        if (!Car.IsValid())
        {
            const bool bKnocks=FParse::Param(FCommandLine::Get(),TEXT("CarLevelKnocks"));
            if (Now<(bKnocks ? 7.5 : 10.)) return;
            int32 Model=11;
            FParse::Value(FCommandLine::Get(),TEXT("CarLevelModel="),Model);
            FActorSpawnParameters Params;
            Params.Owner=PC;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Place=FTransform(Runner->GetActorRotation(),Runner->GetActorLocation()+FVector(0,0,60));
            Car=World->SpawnActor<APryorsCar>(Place.GetLocation(),Place.Rotator(),Params);
            check(Car.IsValid() && Car->SelectFleetCar(Model));
            // An empty car, only to make the noises. Nothing may be heard from its engine.
            if (bKnocks) { Car->SetActorEnableCollision(false); Car->SetActorTickEnabled(false); return; }
            Car->Stand(Place.GetLocation(),Place.Rotator().Yaw);
            Place=Car->GetActorTransform();
            Car->TakeWheel(Runner);
            Runner->Ride=Car.Get();
            Runner->RideSeat=0;
            // Nobody is at the keyboard. The test holds the throttle.
            Runner->SetActorTickEnabled(false);
            UE_LOG(LogTemp,Display,TEXT("CAR_LEVEL enter model=%d driver=%d"),Model,int32(Car->Driver==Runner));
            return;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("CarLevelKnocks")))
        {
            static int32 Knock=0;
            if (Knock<10 && Now>=10.+2*Knock)
            {
                const auto* Eye=PC->PlayerCameraManager.Get();
                PlayKnock(World,*Car,Knock<8 ? Runner->GetActorLocation()+Runner->GetActorRightVector()*100. :
                    Eye->GetCameraLocation()+Eye->GetCameraRotation().Vector()*300.,Knock);
                ++Knock;
            }
            return;
        }
        if (!bGas && Now>=18.) { bGas=true; UE_LOG(LogTemp,Display,TEXT("CAR_LEVEL gas")); }
        Car->InputTime=Now;
        Car->Gas=bGas ? 1.f : 0.f;
        Car->Brake=!bGas;
        // It pulls through the gears without leaving its place.
        Car->SetActorLocation(Place.GetLocation(),false,nullptr,ETeleportType::TeleportPhysics);
        const bool bOutside=FParse::Param(FCommandLine::Get(),TEXT("CarLevelOutside"));
        TInlineComponentArray<UAudioComponent*> Layers(Car.Get());
        FString Line;
        for (auto* Layer:Layers)
        {
            if (!Layer->IsPlaying() || !Layer->GetSound()) continue;
            const bool bRoad=Layer->GetSound()->GetName().StartsWith(TEXT("Road"));
            if (bOutside && !bRoad) Layer->SetVolumeMultiplier(Layer->VolumeMultiplier/PryorsRiderLevel);
            Line+=FString::Printf(TEXT(" %s=%.4f"),*Layer->GetSound()->GetName(),Layer->VolumeMultiplier);
        }
        static double Next=0;
        if (Now<Next) return;
        Next=Now+1.;
        UE_LOG(LogTemp,Display,TEXT("CAR_LEVEL now=%.1f kmh=%.0f%s"),Now,Car->Speed*.036,*Line);
    }

    FDelayedAutoRegisterHelper RegisterCarLevel(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("CarLevelTest")))
            FWorldDelegates::OnWorldPostActorTick.AddStatic(&TestCarLevel);
    });
}
#endif
