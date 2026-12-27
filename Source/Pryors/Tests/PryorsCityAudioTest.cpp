#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Audio.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "PryorsSettings.h"
#include "PryorsSfx.h"
#include "TimerManager.h"
#include "UObject/UObjectIterator.h"

// Listen outside, inside a controlled enclosure, then outside with Environment muted and restored.
namespace
{
    void RecordCity(UWorld* World)
    {
        if (!World || World->GetNetMode()!=NM_Standalone || !FParse::Param(FCommandLine::Get(),TEXT("CityAudioTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        using E=EPryorsSetting;
        auto* PC=World->GetFirstPlayerController();
        auto Device=World->GetAudioDevice();
        if (!PC || !Device.IsValid()) return;
        const FVector Room(0,0,50000),Open(2500,0,50000);
        auto* Fixture=World->SpawnActor<AActor>();
        const auto Panel=[Fixture,Room](FVector Offset,FVector HalfSize)
        {
            auto* Box=NewObject<UBoxComponent>(Fixture);
            Box->InitBoxExtent(HalfSize);
            Box->SetCollisionProfileName(TEXT("BlockAll"));
            Box->SetWorldLocation(Room+Offset);
            Box->RegisterComponent();
        };
        Panel({0,0,200},{310,310,10});
        Panel({300,0,0},{10,310,200});
        Panel({-300,0,0},{10,310,200});
        Panel({0,300,0},{310,10,200});
        PryorsSfx::SetCategory(E::Music,0);
        PryorsSfx::SetCategory(E::Environment,25);
        PC->SetAudioListenerOverride(nullptr,Open,FRotator::ZeroRotator);
        FTimerHandle Timer;
        World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(PC,[World,PC,Room,Open,Second=-2]() mutable
        {
            auto Mixer=World->GetAudioDevice();
            if (!Mixer.IsValid()) return;
            if (++Second<0) return;
            if (Second==0) Mixer->StartRecording(nullptr,29.f);
            if (Second==4) PC->SetAudioListenerOverride(nullptr,Room,FRotator::ZeroRotator);
            if (Second==8) PC->SetAudioListenerOverride(nullptr,Open,FRotator::ZeroRotator);
            if (Second==12) PryorsSfx::SetCategory(E::Environment,0);
            if (Second==16) PryorsSfx::SetCategory(E::Environment,25);
            // Probe the same waterline from two positions, then move out of reach.
            if (Second==20 || Second==23)
            {
                const bool bMarina=World->GetMapName().EndsWith(TEXT("Marina"));
                const FVector Bank=bMarina ? FVector(-12699,154337,560) : FVector(-11200,40400,560);
                PC->SetAudioListenerOverride(nullptr,Bank+FVector(Second==23 ? 1500 : 0,0,0),FRotator::ZeroRotator);
            }
            if (Second==26) PC->SetAudioListenerOverride(nullptr,Open,FRotator::ZeroRotator);
            for (TObjectIterator<UAudioComponent> Voice;Voice;++Voice)
            {
                if (Voice->GetWorld()!=World || !Voice->Sound || !Voice->IsPlaying()) continue;
                if (Voice->Sound->GetName()==TEXT("PP_05"))
                {
                    const FVector Position=Voice->GetComponentLocation();
                    UE_LOG(LogTemp,Display,TEXT("CITY_SURF t=%d x=%.1f y=%.1f z=%.1f"),Second,Position.X,Position.Y,Position.Z);
                }
                UE_LOG(LogTemp,Display,TEXT("CITY_AUDIO t=%d cue=%s gain=%.4f filter=%.0f music=%d environment=%d"),
                    Second,*Voice->Sound->GetName(),Voice->VolumeMultiplier,Voice->LowPassFilterFrequency,
                    PryorsSfx::CategoryVolume(E::Music),PryorsSfx::CategoryVolume(E::Environment));
            }
            if (Second!=28) return;
            float Channels=0,Hz=0;
            const auto& Data=Mixer->StopRecording(nullptr,Channels,Hz);
            if (Channels>0 && Hz>0 && Data.Num()>0)
            {
                TArray<int16> PCM;
                PCM.Reserve(Data.Num());
                for (float V : Data) PCM.Add(int16(FMath::Clamp(V,-1.f,1.f)*32767.f));
                TArray<uint8> Wav;
                SerializeWaveFile(Wav,reinterpret_cast<const uint8*>(PCM.GetData()),PCM.Num()*2,int32(Channels),int32(Hz));
                FFileHelper::SaveArrayToFile(Wav,*(FPaths::ProjectSavedDir()/TEXT("CityAudio.wav")));
            }
            FPlatformMisc::RequestExit(false);
        }),1.f,true);
    }

    FAutoConsoleCommandWithWorld CityAudioTest(TEXT("Pryors.TestCityAudio"),TEXT("Record the city environment."),
        FConsoleCommandWithWorldDelegate::CreateStatic(&RecordCity));
}
#endif
