#include "PlacesPhone.h"
#include "PryorsSfx.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "Components/AudioComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "Sound/SoundAttenuation.h"
#include "TimerManager.h"

namespace PlacesPhone
{
    UAudioComponent* Fixed(AActor& Owner,int32 Id,const FVector& At,float Gain,float NearCm,float FarCm)
    {
        if (Id<1 || Id>10 || !PryorsSfx::CanPlay(Owner.GetWorld())) return nullptr;
        const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/PlacesPhone/PP_%02d.PP_%02d"),Id,Id);
        auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
        const bool Loop=Id==4 || Id==5 || Id==6 || Id==8 || Id==10;
        // The open air of the street and of Pipas is all around, in stereo. The rest is a point.
        const bool bAround=Id==4 || Id==8;
        if (!Wave || Wave->NumChannels!=(bAround ? 2 : 1) || Wave->IsLooping()!=Loop) return nullptr;
        PryorsSfx::Route(Wave);
        // Keep distant machines available for the walk back into earshot.
        if (Loop) Wave->VirtualizationMode=EVirtualizationMode::Restart;
        auto Rules=PryorsSfx::Direction()->Attenuation;
        Rules.bSpatialize=!bAround;
        Rules.NonSpatializedRadiusStart=Rules.NonSpatializedRadiusEnd=0.f;
        Rules.bAttenuate=Rules.bAttenuateWithLPF=true;
        Rules.AttenuationShapeExtents=FVector(NearCm,0,0);
        Rules.FalloffDistance=FMath::Max(1.f,FarCm-NearCm);
        Rules.LPFRadiusMin=NearCm;
        Rules.LPFRadiusMax=FarCm;
        Rules.LPFFrequencyAtMin=20000.f;
        Rules.LPFFrequencyAtMax=2500.f;
        auto* Voice=NewObject<UAudioComponent>(&Owner);
        Voice->bAutoActivate=false;
        Voice->bAutoDestroy=true;
        Voice->bStopWhenOwnerDestroyed=true;
        Voice->SetSound(Wave);
        Voice->AdjustAttenuation(Rules);
        Voice->SetVolumeMultiplier(Gain);
        Voice->SetWorldLocation(At);
        Voice->RegisterComponent();
        if (Loop) Voice->FadeIn(.16f,1.f);
        else Voice->Play();
        #if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("PlacesPhoneTest")))
        {
            const auto WorldPoint=Voice->GetComponentTransform();
            const auto& Applied=Voice->AttenuationOverrides;
            UE_LOG(LogTemp,Display,TEXT("PLACES_AUDIO id=%d net=%d playing=%d spatial=%d loop=%d at=%s near=%.3f far=%.3f"),
                Id,int32(Owner.GetNetMode()),Voice->IsPlaying(),Applied.bSpatialize?1:0,Loop,*At.ToString(),
                Applied.Evaluate(WorldPoint,At),Applied.Evaluate(WorldPoint,At+FVector(FarCm+50,0,0)));
        }
#endif
        return Voice;
    }

    UAudioComponent* Play(UWorld& World,int32 Id,const FVector& At,float Gain,float NearCm,float FarCm)
    {
        return Fixed(*World.GetWorldSettings(),Id,At,Gain,NearCm,FarCm);
    }

    void Scatter(AActor& Owner,int32 Id,const FVector& At)
    {
        if (!PryorsSfx::CanPlay(Owner.GetWorld())) return;
        const float Delay=Id==7 ? FMath::FRandRange(4.f,10.f) : FMath::FRandRange(.65f,3.8f);
        FTimerHandle Timer;
        Owner.GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(&Owner,[&Owner,Id,At]()
        {
            const float Radius=Id==7 ? 560.f : 860.f;
            const auto* PC=Owner.GetWorld()->GetFirstPlayerController();
            if (PC && PC->IsLocalController())
            {
                FVector Ear,Front,Right;
                PC->GetAudioListenerPosition(Ear,Front,Right);
                if (FVector::DistSquared(Ear,At)<FMath::Square(Radius)) Fixed(Owner,Id,At,.14f,80,Radius);
            }
            Scatter(Owner,Id,At);
        }),Delay,false);
    }

    void Lobby(AActor& Owner)
    {
        using namespace PryorsMatinePlan;
        const FSpot Corn=At(Bar,-4.5,-BarDeep/2+.02);
        const FVector Kettle=PryorsMatine::Point(Corn.X,Corn.Y,1.66);
        Fixed(Owner,8,PryorsMatine::Point(0,30,6),.14f,4400,11500);
        Fixed(Owner,10,Kettle,.14f,95,910);
        Scatter(Owner,9,Kettle);
    }

    bool Phone(AActor& Owner,const TCHAR* Cue,const FVector& At,float Gain)
    {
        if (!FCString::Strcmp(Cue,TEXT("Cave_Ring")))
        {
            Fixed(Owner,1,At,.14f*Gain/.153f,150,580);
            return false; // Preserve the approved bell and call timing.
        }
        const int32 Id=!FCString::Strcmp(Cue,TEXT("Cave_Lift")) ? 2 : !FCString::Strcmp(Cue,TEXT("Cave_Down")) ? 3 : 0;
        return Id && Fixed(Owner,Id,At,Gain,150,580)!=nullptr;
    }
}
