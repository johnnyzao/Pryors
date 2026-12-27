#include "FieldSound.h"
#include "PryorsRaidLoot.h"
#include "PryorsConnection.h"
#include "PryorsSfx.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundAttenuation.h"

namespace FieldSound
{
    // One mono source at the interaction point. Keep the third-person camera
    // inside the audible range without centring nearby objects on the listener.
    struct FContact { const TCHAR* Name; float Range; };
    static constexpr FContact Contacts[]={
        {TEXT("Plant"),850}, {TEXT("Harvest"),900}, {TEXT("Clear"),950},
        {TEXT("Press"),1400}, {TEXT("Bag"),850}, {TEXT("Cash"),750},
        {TEXT("Weapon"),1100}, {TEXT("Object"),900}, {TEXT("Key"),950}, {TEXT("Cargo"),1250}
    };
    static_assert(UE_ARRAY_COUNT(Contacts)==int32(ECue::Cargo)+1);

    void OnPlantation(AActor& Source, const PryorsPlantation::Command& Command, FVector At)
    {
        using PryorsPlantation::Action;
        switch (Command.Op)
        {
        case Action::Plant: Play(Source,ECue::Plant,At); break;
        case Action::Harvest: Play(Source,ECue::Harvest,At); break;
        case Action::Clear: Play(Source,ECue::Clear,At); break;
        case Action::Process: Play(Source,ECue::Press,At); break;
        case Action::CollectBag: Play(Source,ECue::Bag,At); break;
        case Action::Pack:
        case Action::Unpack:
            if (Command.Index==0) Play(Source,ECue::Bag,At);
            break;
        default: break;
        }
    }

    void OnLoot(AActor& Source, uint8 Kind, FVector At)
    {
        Play(Source,Kind==PryorsFieldGrid::Cash ? ECue::Cash :
            PryorsFieldGrid::IsWeapon(Kind) ? ECue::Weapon :
            Kind==PryorsTrade::Cocaine ? ECue::Bag : ECue::Object,At);
    }

    void Play(AActor& Source, ECue Cue, FVector At)
    {
        UWorld* World=Source.GetWorld();
        const uint8 Id=uint8(Cue);
        if (!World || !Source.HasAuthority() || Id>=UE_ARRAY_COUNT(Contacts) || At.ContainsNaN()) return;
        // Only authoritative successes fan out. The listen host uses the same
        // client call as other listeners, with no second predicted sound.
        for (auto It=World->GetPlayerControllerIterator(); It; ++It)
        {
            auto* PC=Cast<APryorsPlayerController>(It->Get());
            if (!PC) continue;
            const AActor* Listener=PC->GetViewTarget();
            if (Listener && FVector::DistSquared(Listener->GetActorLocation(),At)>FMath::Square(Contacts[Id].Range+500.f)) continue;
            PC->ClientFieldSound(Id,At);
        }
    }
}

void APryorsPlayerController::ClientFieldSound_Implementation(uint8 CueId,FVector_NetQuantize10 Point)
{
    if (!IsLocalController() || !PryorsSfx::CanPlay(GetWorld()) || CueId>=UE_ARRAY_COUNT(FieldSound::Contacts)) return;
    const auto& Contact=FieldSound::Contacts[CueId];
    const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/FieldSounds/Field_%s.Field_%s"),Contact.Name,Contact.Name);
    auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
    if (!Wave) return;
    PryorsSfx::Route(Wave);
    auto Rules=PryorsSfx::Direction()->Attenuation;
    Rules.bAttenuate=true;
    Rules.bSpatialize=true;
    Rules.NonSpatializedRadiusStart=0.f;
    Rules.NonSpatializedRadiusEnd=0.f;
    Rules.AttenuationShapeExtents=FVector(250,0,0);
    Rules.FalloffDistance=Contact.Range-250.f;
    Rules.bAttenuateWithLPF=true;
    Rules.LPFRadiusMin=350.f;
    Rules.LPFRadiusMax=Contact.Range;
    Rules.LPFFrequencyAtMin=20000.f;
    Rules.LPFFrequencyAtMax=3200.f;
    auto* Voice=NewObject<UAudioComponent>(this);
    Voice->bAutoActivate=false;
    Voice->bAutoDestroy=true;
    Voice->SetSound(Wave);
    Voice->AdjustAttenuation(Rules);
    Voice->SetVolumeMultiplier(.14f);
    Voice->SetWorldLocation(Point);
    Voice->RegisterComponent();
    Voice->Play();
#if !UE_BUILD_SHIPPING
    if (Voice->IsPlaying() && FParse::Param(FCommandLine::Get(),TEXT("FieldSoundTest")))
    {
        const FTransform Origin=Voice->GetComponentTransform();
        const auto& Applied=Voice->AttenuationOverrides;
        const auto Gain=[&](float D){ return Applied.Evaluate(Origin,Origin.GetLocation()+FVector(D,0,0)); };
        UE_LOG(LogTemp,Display,TEXT("FIELD_SOUND play id=%d net=%d at=%s spatial=%d channels=%d gain=%.3f,%.3f,%.3f"),
            int32(CueId),int32(GetNetMode()),*Voice->GetComponentLocation().ToString(),
            int32(Applied.bSpatialize && Applied.NonSpatializedRadiusStart==0 && Voice->bAllowSpatialization),
            Wave->NumChannels,Gain(100),Gain(600),Gain(1800));
    }
#endif
}
