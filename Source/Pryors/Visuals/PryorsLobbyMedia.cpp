#include "PryorsLobbyMedia.h"
#include "PryorsConnection.h"
#include "PryorsMatine.h"
#include "PryorsSfx.h"
#include "Components/AudioComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Containers/Ticker.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/FileManager.h"
#include "Interfaces/VoiceCapture.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWaveProcedural.h"
#include "TextureResource.h"
#include "UObject/StrongObjectPtr.h"
#include "VoiceModule.h"

namespace PryorsLobbyMedia
{
    namespace
    {
        constexpr int32 Width=800,Height=600,PhotoBytes=Width*Height*sizeof(FColor);
        constexpr int32 Rate=16000,Capacity=Rate*10;
        constexpr float Length=10.f;
        float Countdown=0,Showing=0,Remaining=0,Listen=0;
        TStrongObjectPtr<UTexture2D> Print;
        TSharedPtr<IVoiceCapture> Microphone;
        TWeakObjectPtr<UAudioComponent> Speaker;
        TArray<int16> Samples;
        double Started=0;
        FTSTicker::FDelegateHandle Guard;

        bool Test()
        {
#if !UE_BUILD_SHIPPING
            return FParse::Param(FCommandLine::Get(),TEXT("PipasMediaTest"));
#else
            return false;
#endif
        }

        bool Automatic()
        {
            return FApp::IsUnattended() || FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen"));
        }

        FString File()
        {
            return FPaths::ProjectSavedDir()/TEXT("SaveGames/PipasPortrait.bgra");
        }

        bool Disk()
        {
            // Never replace a player's print during an unattended run, even without -UserDir.
            if (!Automatic() && !Test()) return true;
            FString User;
            return Test() && FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User) &&
                FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(File()),
                    FPaths::ConvertRelativePathToFull(User));
        }

        UTexture2D* Texture(const void* Pixels)
        {
            auto* Result=UTexture2D::CreateTransient(Width,Height,PF_B8G8R8A8);
            if (!Result) return nullptr;
            auto& Mip=Result->GetPlatformData()->Mips[0].BulkData;
            FMemory::Memcpy(Mip.Lock(LOCK_READ_WRITE),Pixels,PhotoBytes);
            Mip.Unlock();
            Result->SRGB=true;
            Result->UpdateResource();
            return Result;
        }

        bool Expose(APryorsPlayerController& PC)
        {
            if (!FApp::CanEverRender() || !PC.GetWorld() || FParse::Param(FCommandLine::Get(),TEXT("NullRHI"))) return false;
            auto* Target=NewObject<UTextureRenderTarget2D>();
            Target->RenderTargetFormat=RTF_RGBA8_SRGB;
            Target->InitAutoFormat(Width,Height);
            Target->UpdateResourceImmediate(true);
            auto* Lens=NewObject<USceneCaptureComponent2D>(&PC);
            Lens->TextureTarget=Target;
            Lens->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;
            Lens->bCaptureEveryFrame=false;
            Lens->bCaptureOnMovement=false;
            // The approved tripod faces the bar. Convert its vertical 50 degrees into Unreal's horizontal angle.
            Lens->FOVAngle=FMath::RadiansToDegrees(2.*FMath::Atan(FMath::Tan(FMath::DegreesToRadians(25.))*Width/Height));
            const FVector Eye=PryorsMatine::Point(3.25,7.5,1.5);
            Lens->SetWorldLocationAndRotation(Eye,(PryorsMatine::Point(-3.9,17.8,2.7)-Eye).Rotation());
            Lens->RegisterComponent();
            Lens->CaptureScene();
            TArray<FColor> Pixels;
            auto* Resource=Target->GameThread_GetRenderTargetResource();
            FReadSurfaceDataFlags Flags;
            Flags.SetLinearToGamma(false);
            const bool Ok=Resource && Resource->ReadPixels(Pixels,Flags) && Pixels.Num()==Width*Height;
            Lens->DestroyComponent();
            if (!Ok) return false;
            for (auto& Pixel:Pixels) Pixel.A=255;
            if (Disk())
            {
                const FString Path=File(),Temp=Path+FString::Printf(TEXT(".%u.tmp"),FPlatformProcess::GetCurrentProcessId());
                auto& Files=IFileManager::Get();
                Files.MakeDirectory(*FPaths::GetPath(Path),true);
                const TArrayView<const uint8> Bytes(reinterpret_cast<const uint8*>(Pixels.GetData()),PhotoBytes);
                if (!FFileHelper::SaveArrayToFile(Bytes,*Temp) || !Files.Move(*Path,*Temp,true))
                {
                    Files.Delete(*Temp);
                    return false;
                }
            }
            Print.Reset(Texture(Pixels.GetData()));
            if (Test()) UE_LOG(LogTemp,Display,TEXT("PIPAS_MEDIA photo=%d bytes=%d saved=%d"),int32(Print.IsValid()),PhotoBytes,int32(Disk()));
            return Print.IsValid();
        }

        bool Focused(const APryorsPlayerController& PC)
        {
            const auto* View=PC.GetWorld() ? PC.GetWorld()->GetGameViewport() : nullptr;
            return View && View->Viewport && View->Viewport->HasFocus() && FSlateApplication::IsInitialized() &&
                FSlateApplication::Get().IsActive();
        }

        void CloseMic()
        {
            if (Guard.IsValid()) { FTSTicker::GetCoreTicker().RemoveTicker(Guard); Guard.Reset(); }
            if (Microphone) Microphone->Stop();
            Microphone.Reset();
            Remaining=0;
        }

        void Finish(APryorsPlayerController& PC)
        {
            CloseMic();
            if (Test()) UE_LOG(LogTemp,Display,TEXT("PIPAS_MEDIA recorded=%d"),Samples.Num());
            if (Samples.IsEmpty()) PC.CityNotice(TEXT("No voice recorded"),true);
            else PC.CityNotice(TEXT("Tape ready"));
        }

        bool ReadMic()
        {
            uint32 Available=0;
            const auto State=Microphone->GetCaptureState(Available);
            if (State==EVoiceCaptureState::NoData) return true;
            if (State!=EVoiceCaptureState::Ok || Available>65536) return false;
            if (!Available) return true;
            TArray<int16> Chunk;
            Chunk.SetNumUninitialized((Available+1)/2);
            uint32 Read=0;
            uint64 Clock=0;
            const auto Status=Microphone->GetVoiceData(reinterpret_cast<uint8*>(Chunk.GetData()),Available,Read,Clock);
            if (Status==EVoiceCaptureState::NoData) return true;
            if (Status!=EVoiceCaptureState::Ok || Read>Available) return false;
            Samples.Append(Chunk.GetData(),FMath::Min(int32(Read/2),Capacity-Samples.Num()));
            return true;
        }

        void Silence()
        {
            if (Speaker.IsValid()) Speaker->Stop();
            Speaker.Reset();
            Listen=0;
        }

        FVector Deck() { return PryorsMatine::Point(-8.4,10.4,.81); }

        void Play(APryorsPlayerController& PC)
        {
            auto* Wave=NewObject<USoundWaveProcedural>(&PC);
            Wave->SetSampleRate(Rate);
            Wave->NumChannels=1;
            Wave->Duration=Samples.Num()/float(Rate);
            Wave->SoundGroup=SOUNDGROUP_Voice;
            Wave->bLooping=false;
            Wave->QueueAudio(reinterpret_cast<const uint8*>(Samples.GetData()),Samples.Num()*sizeof(int16));
            PryorsSfx::Route(Wave);
#if !UE_BUILD_SHIPPING
            if (Test())
            {
                TArray<int16> Read;
                Read.Reserve(Samples.Num());
                int16 Block[1024];
                while (Read.Num()<Samples.Num())
                {
                    const int32 Got=Wave->GeneratePCMData(reinterpret_cast<uint8*>(Block),UE_ARRAY_COUNT(Block));
                    if (Got<=0) break;
                    Read.Append(Block,FMath::Min(int32(Got/sizeof(int16)),Samples.Num()-Read.Num()));
                }
                const int32 Bytes=Read.Num()*sizeof(int16);
                UE_LOG(LogTemp,Display,TEXT("PIPAS_MEDIA playback=%d match=%d"),Bytes,int32(Read==Samples));
            }
            else
#endif
            {
                Speaker=UGameplayStatics::SpawnSoundAtLocation(&PC,Wave,Deck(),FRotator::ZeroRotator,1,1,0,PryorsSfx::Direction());
                if (!Speaker.IsValid()) return;
                Speaker->StopDelayed(Wave->Duration+.1f);
            }
            Listen=Wave->Duration;
            Samples.Empty();
        }
    }

    UTexture2D* WallPhoto()
    {
        if (!Disk()) return Print.Get();
        const FString Path=File();
        if (IFileManager::Get().FileSize(*Path)!=PhotoBytes) return nullptr;
        TArray<uint8> Pixels;
        if (!FFileHelper::LoadFileToArray(Pixels,*Path) || Pixels.Num()!=PhotoBytes) return nullptr;
        return Texture(Pixels.GetData());
    }

    UTexture2D* RecentPhoto() { return Showing>0 ? Print.Get() : nullptr; }
    float PhotoSeconds() { return Countdown; }
    float RecordingSeconds() { return Remaining; }
    bool Playing() { return Listen>0; }

    FString TapePrompt()
    {
        if (Remaining>0) return TEXT("Stop recording");
        if (Playing()) return TEXT("Stop playback");
        return Samples.IsEmpty() ? TEXT("Record 10 seconds") : TEXT("Play tape");
    }

    void Photograph(APryorsPlayerController& PC)
    {
        if (PC.IsLocalController() && Countdown<=0) Countdown=5.f;
    }

    void Tape(APryorsPlayerController& PC)
    {
        if (!PC.IsLocalController()) return;
        if (Remaining>0) { Finish(PC); return; }
        if (Playing()) { Silence(); return; }
        if (!Samples.IsEmpty()) { Play(PC); return; }
        if (!Test())
        {
            if (!Automatic() && Focused(PC)) Microphone=FVoiceModule::Get().CreateVoiceCapture(FString(),Rate,1);
            if (!Microphone || !Microphone->Start())
            {
                CloseMic();
                PC.CityNotice(TEXT("Microphone unavailable"),true);
                return;
            }
            // Independent of the match clock, so a pause cannot keep the device open.
            Started=FPlatformTime::Seconds();
            Guard=FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(&PC,[&PC](float)
            {
                if (Focused(PC) && FPlatformTime::Seconds()-Started<Length) return true;
                Guard.Reset();
                Finish(PC);
                return false;
            }));
        }
        Samples.Reserve(Capacity);
        Remaining=Length;
        PC.CityNotice(TEXT("Say your name first"));
    }

    void Tick(APryorsPlayerController& PC,float Dt)
    {
        if (!PC.IsLocalController()) return;
        if (Showing>0 && (Showing-=Dt)<=0 && Disk()) Print.Reset();
        if (Countdown>0 && (Countdown-=Dt)<=0)
        {
            Countdown=0;
            if (Expose(PC)) { Showing=7; PC.CityNotice(TEXT("Photo on the basement wall")); }
            else PC.CityNotice(TEXT("Photo failed"),true);
        }
        if (Playing())
        {
            if (Speaker.IsValid() && PC.GetPawn())
                Speaker->SetVolumeMultiplier(FMath::Clamp((1500.f-float(FVector::Dist(PC.GetPawn()->GetActorLocation(),Deck())))/1200.f,0.f,1.f));
            if ((Listen-=Dt)<=0) Silence();
        }
        if (Remaining<=0) return;
        if (Test())
        {
            Remaining=FMath::Max(0.f,Remaining-Dt);
            const int32 Target=FMath::Clamp(FMath::RoundToInt((Length-Remaining)*Rate),0,Capacity);
            while (Samples.Num()<Target) Samples.Add(int16((Samples.Num()%193)-96));
        }
        else
        {
            if (!Microphone || !ReadMic())
            {
                CloseMic();
                Samples.Empty();
                PC.CityNotice(TEXT("Microphone unavailable"),true);
                return;
            }
            Remaining=FMath::Max(0.f,Length-float(FPlatformTime::Seconds()-Started));
        }
        if (Remaining<=0 || Samples.Num()>=Capacity) Finish(PC);
    }

    void Stop()
    {
        CloseMic();
        Silence();
        Samples.Empty();
        Countdown=Showing=0;
        if (Disk()) Print.Reset();
    }
}
