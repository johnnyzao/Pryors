#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Audio.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "LotFourAudio.h"
#include "Misc/FileHelper.h"

// Measure the mixed output, not just component flags. Move the same parent
// between positions so a loop stuck at its spawn point cannot pass.
struct FTeamFleetStereo
{
    TWeakObjectPtr<UWorld> Scene;
    TWeakObjectPtr<USceneComponent> Anchor;
    TWeakObjectPtr<UAudioComponent> Voice;
    static constexpr int32 Events[]={LotFourAudio::CarHorn,LotFourAudio::BikeHorn,LotFourAudio::Fire};
    const FVector Ear{0,0,50000};
    int32 Index=0,Step=0;
    double Next=0;

    bool Finish(bool Good)
    {
        if (Voice.IsValid()) LotFourAudio::Stop(Voice.Get());
        if (Anchor.IsValid()) Anchor->DestroyComponent();
        if (Scene.IsValid() && Scene->GetFirstPlayerController()) Scene->GetFirstPlayerController()->ClearAudioListenerOverride();
        UE_LOG(LogTemp,Display,TEXT("TEAM_FLEET_STEREO %s"),Good ? TEXT("PASS") : TEXT("FAIL"));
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
        if (!Anchor.IsValid())
        {
            PC->SetAudioListenerOverride(nullptr,Ear,FRotator::ZeroRotator);
            Anchor=NewObject<USceneComponent>(PC);
            Anchor->RegisterComponent();
            Next=Now+1.;
            return true;
        }
        const int32 Event=Events[Index];
        if (Step==0)
        {
            Anchor->SetWorldLocation(Ear+FVector(0,-400,0));
            Voice=LotFourAudio::Loop(*Anchor.Get(),Event,FVector::ZeroVector);
            if (!Voice.IsValid()) return Finish(false);
            Device->StartRecording(nullptr,6.f);
        }
        else if (Step==1) Anchor->SetWorldLocation(Ear+FVector(0,400,0));
        else if (Step==2) Anchor->SetWorldLocation(Ear+FVector(0,12000,0));
        else if (Step==3) Anchor->SetWorldLocation(Ear+FVector(0,-400,0));
        else if (Step==4) LotFourAudio::Stop(Voice.Get());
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
            const FString Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("TeamFleet%d.wav"),Event);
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
        if (!World || World->GetNetMode()!=NM_Standalone || !FParse::Param(FCommandLine::Get(),TEXT("LotFourStereo")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        auto Probe=MakeShared<FTeamFleetStereo>();
        Probe->Scene=World;
        Probe->Next=FPlatformTime::Seconds()+3.;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe](float){return Probe->Tick();}));
    }
};

static FAutoConsoleCommandWithWorld TeamFleetStereoTest(TEXT("Pryors.TestTeamFleetStereo"),TEXT("Record moving vehicle sources in a private test."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&FTeamFleetStereo::Run));
#endif
