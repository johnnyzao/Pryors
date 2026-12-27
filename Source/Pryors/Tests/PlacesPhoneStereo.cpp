#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Audio.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "PlacesPhone.h"
#include "Misc/FileHelper.h"

// Measure the mixed output, not just component flags. Move the listener
// between positions to either side of a fixed emitter.
struct FPlacesPhoneStereo
{
    TWeakObjectPtr<UWorld> Scene;
    bool Started=false;
    TWeakObjectPtr<UAudioComponent> Voice;
    static constexpr int32 Events[]={5,6,10};
    const FVector Ear{0,0,400000};
    int32 Index=0,Step=0;
    double Next=0;

    bool Finish(bool Good)
    {
        if (Voice.IsValid()) Voice->Stop();

        if (Scene.IsValid() && Scene->GetFirstPlayerController()) Scene->GetFirstPlayerController()->ClearAudioListenerOverride();
        UE_LOG(LogTemp,Display,TEXT("PLACES_PHONE_STEREO %s"),Good ? TEXT("PASS") : TEXT("FAIL"));
        FPlatformMisc::RequestExit(false);
        return false;
    }

    bool Tick()
    {
        auto* World=Scene.Get();
        if (!World) return false;
        const double Now=FPlatformTime::Seconds();
        if (Now<Next) return true;
        auto* PC=World->GetFirstPlayerController();
        auto Device=World->GetAudioDevice();
        if (!PC || !Device.IsValid()) return Finish(false);
        if (!Started)
        {
            PC->SetAudioListenerOverride(nullptr,Ear,FRotator::ZeroRotator);
            Started=true;
            Next=Now+1.;
            return true;
        }
        const int32 Event=Events[Index];
        if (Step==0)
        {
            PC->SetAudioListenerOverride(nullptr,Ear+FVector(0,400,0),FRotator::ZeroRotator);
            Voice=PlacesPhone::Play(*World,Event,Ear,.14f,450,1800);
            if (!Voice.IsValid()) return Finish(false);
            Device->StartRecording(nullptr,6.f);
        }
        else if (Step==1) PC->SetAudioListenerOverride(nullptr,Ear+FVector(0,-400,0),FRotator::ZeroRotator);
        else if (Step==2) PC->SetAudioListenerOverride(nullptr,Ear+FVector(0,12000,0),FRotator::ZeroRotator);
        else if (Step==3) PC->SetAudioListenerOverride(nullptr,Ear+FVector(0,400,0),FRotator::ZeroRotator);
        else if (Step==4) Voice->Stop();
        else
        {
            float Channels=0,Rate=0;
            const auto& Data=Device->StopRecording(nullptr,Channels,Rate);
            if (Channels<2 || Rate<1 || Data.IsEmpty()) return Finish(false);
            TArray<int16> Samples;
            Samples.Reserve(Data.Num());
            for (float V : Data) Samples.Add(int16(FMath::Clamp(V,-1.f,1.f)*32767.f));
            TArray<uint8> Wav;
            SerializeWaveFile(Wav,reinterpret_cast<const uint8*>(Samples.GetData()),Samples.Num()*2,int32(Channels),int32(Rate));
            const FString Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("PlacesPhone%d.wav"),Event);
            if (!FFileHelper::SaveArrayToFile(Wav,*Path)) return Finish(false);
            if (++Index==UE_ARRAY_COUNT(Events)) return Finish(true);
            Step=-1;
        }
        ++Step;
        Next=Now+1.;
        return true;
    }

    static void Run(UWorld* World)
    {
        if (!World || World->GetNetMode()!=NM_Standalone || !FParse::Param(FCommandLine::Get(),TEXT("PlacesStereo")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        auto Probe=MakeShared<FPlacesPhoneStereo>();
        Probe->Scene=World;
        Probe->Next=FPlatformTime::Seconds()+3.;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe](float){return Probe->Tick();}));
    }
};

static FAutoConsoleCommandWithWorld PlacesPhoneStereoTest(TEXT("Pryors.TestPlacesPhoneStereo"),TEXT("Record stationary sources in a private test."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&FPlacesPhoneStereo::Run));
#endif
