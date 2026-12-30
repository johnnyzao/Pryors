#if !UE_BUILD_SHIPPING
#include "PryorsCaldera.h"
#include "PryorsCharacter.h"
#include "PryorsContact.h"
#include "PryorsHomeAudio.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Parse.h"
#include "UObject/UObjectIterator.h"

// -SoundDistanceTest, for Tests/sound_distance.py: every sound that has to follow the distance, played by the game's own code,
// and its level at the ears as they move away from it.
namespace
{
    void Levels(UWorld& World,const TCHAR* Name,const TCHAR* Cue,const FVector& From)
    {
        for (TObjectIterator<UAudioComponent> It;It;++It)
        {
            if (It->GetWorld()!=&World || !It->IsPlaying() || !It->Sound || !It->Sound->GetName().StartsWith(Cue)) continue;
            const auto* Rules=It->GetAttenuationSettingsToApply();
            const FVector At=It->GetComponentLocation();
            for (const float Metres:{1.f,3.f,5.f,10.f,20.f,30.f,40.f,50.f,60.f,80.f})
                UE_LOG(LogTemp,Display,TEXT("SOUND_FADE %s metres=%.0f level=%.4f offset=%.0f"),Name,Metres,
                    Rules ? It->VolumeMultiplier*Rules->Evaluate(FTransform(At),At+FVector(Metres*100.f,0,0)) : -1.f,FVector::Dist(At,From));
        }
    }

    void TestDistance(UWorld* World,ELevelTick,float)
    {
        static int32 Step=0;
        static double Next=0;
        if (!World || !World->IsGameWorld()) return;
        auto* PC=World->GetFirstPlayerController();
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Runner || World->GetTimeSeconds()<3. || World->GetTimeSeconds()<Next) return;
        Next=World->GetTimeSeconds()+.35;
        FVector Ears,Front,Right;
        PC->GetAudioListenerPosition(Ears,Front,Right);
        const FVector At=Ears+Front*300.;
        static FVector Placed;
        const auto Cloud=[&](uint8 Kind)
        {
            FActorSpawnParameters Params;
            Params.Owner=Params.Instigator=Runner;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            auto* Grenade=World->SpawnActor<APryorsCloud>(At,FRotator::ZeroRotator,Params);
            Grenade->Launch(*Runner,Kind,FVector::ZeroVector);
            Grenade->Origin=Grenade->GetActorLocation();
            Grenade->ActiveAt=Grenade->Clock();
            Placed=Grenade->Origin;
        };
        switch (Step++)
        {
        case 0: Cloud(Caldera::Mist); break;
        case 1: Levels(*World,TEXT("Mist"),TEXT("S_Mist"),Placed); Cloud(Caldera::Gas); break;
        case 2: Levels(*World,TEXT("Kelp"),TEXT("S_Kelp"),Placed); Placed=At; FPryorsHomeAudio::Gate(*World,At,FPryorsHomeAudio::EGate::Run); break;
        case 3: Levels(*World,TEXT("Gate"),TEXT("Gate_Run"),Placed); Placed=At; FPryorsHomeAudio::GarageDoor(*World,At,true,2.4f); break;
        case 4: Levels(*World,TEXT("Garage"),TEXT("GarageDoor_Open"),Placed); FPryorsHomeAudio::Door(*World,At,true); break;
        case 5: case 6: case 7:
        {
            // The player's own round, against stone at 3, 25 and 50 m.
            const double Far=Step==6 ? 300. : Step==7 ? 2500. : 5000.;
            struct { FVector_NetQuantize10 Point; FVector_NetQuantizeNormal Normal; uint8 Surface; bool bFixed, bCarPanel, bTyre, bLamp; }
                Hit{Runner->GetActorLocation()+FVector(Far,0,0),FVector(-1,0,0),PryorsContact::Stone,false,false,false,false};
            Runner->ProcessEvent(Runner->FindFunctionChecked(TEXT("Impact")),&Hit);
            break;
        }
        default:
            UE_LOG(LogTemp,Display,TEXT("SOUND_DISTANCE done"));
            FPlatformMisc::RequestExit(false);
            Next=1e9;
        }
    }

    FDelayedAutoRegisterHelper RegisterSoundDistance(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("SoundDistanceTest")))
            FWorldDelegates::OnWorldPostActorTick.AddStatic(&TestDistance);
    });
}
#endif
