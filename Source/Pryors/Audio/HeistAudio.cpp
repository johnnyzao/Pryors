#include "HeistAudio.h"
#include "PryorsSfx.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundAttenuation.h"
#include "TimerManager.h"

namespace HeistAudio
{
    FVoice Play(AActor& Owner, const TCHAR* Id, FVector At, float Fade)
    {
        if (!PryorsSfx::CanPlay(Owner.GetWorld())) return {};
        const FString Name=FString(TEXT("Heist_"))+Id;
        const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/Heists/%s.%s"),*Name,*Name);
        auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
        if (!Wave) return {};
        PryorsSfx::Route(Wave);
        // Keep the shared directional preset immutable. Unreal tracks distance
        // continuously, including listeners walking into an active loop.
        auto Rules=PryorsSfx::Direction()->Attenuation;
        Rules.bAttenuate=true;
        Rules.AttenuationShapeExtents=FVector(350.f,0,0);
        Rules.FalloffDistance=Name==TEXT("Heist_C1") ? 8500.f :
            Name==TEXT("Heist_A2") ? 4000.f : Id[0]=='B' ? 2800.f : 1500.f;
        auto* Voice=NewObject<UAudioComponent>(&Owner);
        Voice->bAutoActivate=false;
        Voice->bAutoDestroy=true;
        Voice->bStopWhenOwnerDestroyed=true;
        Voice->SetSound(Wave);
        Voice->AdjustAttenuation(Rules);
        Voice->SetVolumeMultiplier(.14f);
        Voice->SetWorldLocation(At);
        Voice->RegisterComponent();
        if (Fade>0.f) Voice->FadeIn(Fade,1.f);
        else Voice->Play();
#if !UE_BUILD_SHIPPING
        if (Voice->IsPlaying() && FParse::Param(FCommandLine::Get(),TEXT("HeistAudioTest")))
            UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO play %s net=%d owner=%s at=%s"),Id,int32(Owner.GetNetMode()),*Owner.GetName(),*At.ToString());
#endif
        return Voice;
    }

    void Stop(FVoice& Voice)
    {
        if (auto* Active=Voice.Get())
        {
#if !UE_BUILD_SHIPPING
            if (FParse::Param(FCommandLine::Get(),TEXT("HeistAudioTest")))
                UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO stop %s net=%d"),*Active->GetSound()->GetName().Right(2),int32(Active->GetWorld()->GetNetMode()));
#endif
            Active->Stop();
        }
        Voice.Reset();
    }

    void FDrill::Run(AActor& Owner, FVector At, bool Restart, bool Initial)
    {
        if (!PryorsSfx::CanPlay(Owner.GetWorld()) || Motor.IsValid() ||
            Owner.GetWorldTimerManager().IsTimerActive(Start)) return;
        if (Initial)
        {
            Motor=Play(Owner,TEXT("A2"),At);
            return;
        }
        Play(Owner,Restart ? TEXT("A4") : TEXT("A1"),At);
        Owner.GetWorldTimerManager().SetTimer(Start,FTimerDelegate::CreateWeakLambda(&Owner,[this,&Owner,At]()
        {
            // The loop grows out of the start instead of cutting in.
            Motor=Play(Owner,TEXT("A2"),At,.12f);
        }),Restart ? .45f : .65f,false);
    }

    void FDrill::Halt(AActor& Owner)
    {
        Owner.GetWorldTimerManager().ClearTimer(Start);
        Stop(Motor);
    }
}
