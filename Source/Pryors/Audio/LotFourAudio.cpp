#include "LotFourAudio.h"
#include "PryorsSfx.h"
#include "Components/AudioComponent.h"
#include "GameFramework/Actor.h"
#include "Sound/SoundAttenuation.h"

namespace LotFourAudio
{
    struct FCue
    {
        const TCHAR* Name;
        float Gain;
        float Radius;
        bool Continuous=false;
    };

    // Distances in cm. Squad marks keep their bearing even beyond normal earshot.
    static constexpr FCue Cues[]={
        {TEXT("Mark"),.14f,0}, {TEXT("Danger"),.14f,0},
        {TEXT("AidStart"),.14f,950}, {TEXT("AidFinish"),.14f,950},
        {TEXT("CarHorn"),.18f,8000,true}, {TEXT("BikeHorn"),.18f,6500,true},
        {TEXT("Paint"),.14f,1250}, {TEXT("Wrench"),.14f,2000},
        {TEXT("Fire"),.14f,2400,true}, {TEXT("Stand"),.16f,1150}, {TEXT("Fall"),.16f,2200},
        {TEXT("HaulerOpen"),.021f,1600}, {TEXT("HaulerClose"),.024f,2000},
        {TEXT("GoliathOpen"),.019f,1600}, {TEXT("GoliathClose"),.024f,2000},
        {TEXT("PoliceSiren"),.12f,20000,true}
    };
    static_assert(UE_ARRAY_COUNT(Cues)==PoliceSiren);

#if !UE_BUILD_SHIPPING
    static bool TraceEnabled()
    {
        static const bool Enabled=FParse::Param(FCommandLine::Get(),TEXT("LotFourAudioTest")) ||
            FParse::Param(FCommandLine::Get(),TEXT("LotFourTest"));
        return Enabled;
    }
#endif

    static UAudioComponent* Start(AActor& Owner,int32 Event,const FVector& Point,USceneComponent* Parent)
    {
        if (Event<1 || Event>PoliceSiren || Point.ContainsNaN() || !PryorsSfx::CanPlay(Owner.GetWorld())) return nullptr;
        const FCue& Cue=Cues[Event-1];
        if (Cue.Continuous!=(Parent!=nullptr)) return nullptr;
        const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/TeamAndFleet/TF_%s.TF_%s"),Cue.Name,Cue.Name);
        auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
        if (!Wave || Wave->NumChannels!=1 || Wave->IsLooping()!=Cue.Continuous) return nullptr;
        PryorsSfx::Route(Wave);
        auto Rules=PryorsSfx::Direction()->Attenuation;
        Rules.bSpatialize=true;
        Rules.NonSpatializedRadiusStart=Rules.NonSpatializedRadiusEnd=0.f;
        Rules.bAttenuate=Cue.Radius>0;
        Rules.bAttenuateWithLPF=Cue.Radius>0;
        if (Cue.Radius>0)
        {
            Rules.AttenuationShapeExtents=FVector(250,0,0);
            Rules.FalloffDistance=Cue.Radius-250.f;
            Rules.LPFRadiusMin=400.f;
            Rules.LPFRadiusMax=Cue.Radius;
            Rules.LPFFrequencyAtMin=20000.f;
            Rules.LPFFrequencyAtMax=3200.f;
        }
        auto* Voice=NewObject<UAudioComponent>(&Owner);
        Voice->bAutoActivate=false;
        Voice->bAutoDestroy=true;
        Voice->bStopWhenOwnerDestroyed=true;
        Voice->SetSound(Wave);
        Voice->AdjustAttenuation(Rules);
        Voice->SetVolumeMultiplier(Cue.Gain);
        if (Parent)
        {
            Voice->SetupAttachment(Parent);
            Voice->SetRelativeLocation(Point);
        }
        else Voice->SetWorldLocation(Point);
        Voice->RegisterComponent();
        if (Parent) Voice->FadeIn(.015f,1.f);
        else Voice->Play();
#if !UE_BUILD_SHIPPING
        if (TraceEnabled() && Voice->IsPlaying())
        {
            const auto& Applied=Voice->AttenuationOverrides;
            const auto At=Voice->GetComponentTransform();
            const auto Gain=[&](float D){return Applied.Evaluate(At,At.GetLocation()+FVector(D,0,0));};
            UE_LOG(LogTemp,Display,TEXT("LOT4_AUDIO play event=%d net=%d spatial=%d mono=%d attached=%d loop=%d gain=%.3f at=%s owner=%s near=%.3f far=%.3f"),
                Event,int32(Owner.GetNetMode()),int32(Applied.bSpatialize && Voice->bAllowSpatialization &&
                    Applied.NonSpatializedRadiusStart==0.f),int32(Wave->NumChannels==1),
                int32(Voice->GetAttachParent()!=nullptr),int32(Wave->IsLooping()),Cue.Gain,
                *At.GetLocation().ToString(),*Owner.GetName(),Gain(100),Gain(Cue.Radius+500.f));
        }
#endif
        return Voice;
    }

    void Ping(AActor& Listener,int32 Event,const FVector& Point)
    {
        if (Event==Mark || Event==Danger) Start(Listener,Event,Point,nullptr);
    }

    void Play(AActor& Owner,int32 Event,const FVector& Location)
    {
        if (Event>=AidStart) Start(Owner,Event,Location,nullptr);
    }

    UAudioComponent* Loop(USceneComponent& Parent,int32 Event,const FVector& RelativeLocation)
    {
        auto* Owner=Parent.GetOwner();
        return IsValid(Owner) ? Start(*Owner,Event,RelativeLocation,&Parent) : nullptr;
    }

    void Stop(UAudioComponent* Component)
    {
        if (!IsValid(Component)) return;
#if !UE_BUILD_SHIPPING
        if (TraceEnabled() && Component->Sound)
        {
            for (int32 Id : {CarHorn,BikeHorn,Fire,PoliceSiren})
                if (Component->Sound->GetName().EndsWith(Cues[Id-1].Name))
                    UE_LOG(LogTemp,Display,TEXT("LOT4_AUDIO stop event=%d"),Id);
        }
#endif
        Component->FadeOut(.035f,0.f);
    }
}
