#include "PryorsWeaponBank.h"
#include "PryorsCharacter.h"
#include "PryorsSfx.h"
#include "Containers/Ticker.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundConcurrency.h"
#include "UObject/StrongObjectPtr.h"

namespace PryorsWeaponBank
{
    static constexpr const TCHAR* Names[]={
        TEXT("Shot"),TEXT("Silenced"),TEXT("Dry"),TEXT("Last"),TEXT("Reload"),TEXT("ReloadEmpty"),TEXT("Cycle"),TEXT("Case"),
        TEXT("Shot"),TEXT("Silenced"),TEXT("Reload"),TEXT("Cycle")
    };
    static_assert(UE_ARRAY_COUNT(Names)==int32(ECue::Count));

    static FString Path(int32 Design,int32 Cue,int32 Index)
    {
        const TCHAR* Id=WeaponDesigns::Designs[Design].Id;
        const FString Name=FString::Printf(TEXT("Weapon_%s_%s_%d"),Id,Names[Cue],Index+1);
        // The stereo take lives in Own, with the same name as the mono one.
        return FString::Printf(TEXT("/Game/Pryors/Equipment/Weapons/%s/Sound/%s%s.%s"),
            Id,ECue(Cue)<ECue::ShotWorld ? TEXT("Own/") : TEXT(""),*Name,*Name);
    }

    void Load(TArray<TObjectPtr<USoundBase>>& Bank)
    {
        Bank.Reset();
        Bank.SetNum(Slot(WeaponDesigns::Count,ECue(0),0));
        for (int32 Design=0;Design<WeaponDesigns::Count;++Design)
            for (int32 Cue=0;Cue<int32(ECue::Count);++Cue)
                for (int32 Index=0;Index<Banks[Design].Takes[Cue];++Index)
                {
                    auto* Wave=LoadObject<USoundWave>(nullptr,*Path(Design,Cue,Index));
                    PryorsSfx::Route(Wave);
                    Bank[Slot(Design,ECue(Cue),Index)]=Wave;
                }
    }

    // Never the one that has just played.
    static int32 Draw(int32 Design,ECue Cue)
    {
        const int32 Takes=Banks[Design].Takes[int32(Cue)];
        static uint8 Played[WeaponDesigns::Count][int32(ECue::Count)]={};
        uint8& Last=Played[Design][int32(Cue)];
        // Last holds the take plus one, so zero means none yet.
        int32 Index=FMath::RandRange(0,Last && Takes>1 ? Takes-2 : Takes-1);
        if (Last && Takes>1 && Index>=Last-1) ++Index;
        Last=uint8(Index+1);
        return Index;
    }

    USoundBase* Take(const TArray<TObjectPtr<USoundBase>>& Bank,int32 Design,ECue Cue)
    {
        if (Design<0 || Design>=WeaponDesigns::Count) return nullptr;
        const int32 Takes=Banks[Design].Takes[int32(Cue)];
        if (!Takes || !Bank.IsValidIndex(Slot(Design,Cue,Takes-1))) return nullptr;
        return Bank[Slot(Design,Cue,Draw(Design,Cue))];
    }

    // A small sound that stays down where the case fell: one point, dull and gone a few metres away.
    static USoundAttenuation* Ground()
    {
        static TStrongObjectPtr<USoundAttenuation> Space;
        if (!Space.IsValid())
        {
            Space.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
            auto& Rules=Space->Attenuation;
            Rules.bSpatialize=true;
            // Both sides of the take come from the same point, so it never spreads around the head.
            Rules.StereoSpread=0.f;
            Rules.bAttenuate=true;
            // Standing still, the camera is 3 to 4 m from the case. Every step away from there takes the sound down.
            Rules.AttenuationShapeExtents=FVector(400.f,0.f,0.f);
            Rules.FalloffDistance=1400.f;
            Rules.DistanceAlgorithm=EAttenuationDistanceModel::NaturalSound;
            Rules.dBAttenuationAtMax=-40.f;
            Rules.FalloffMode=ENaturalSoundFalloffMode::Silent;
            Rules.bAttenuateWithLPF=true;
            Rules.LPFRadiusMin=400.f;
            Rules.LPFRadiusMax=1800.f;
            Rules.LPFFrequencyAtMin=4500.f;
            Rules.LPFFrequencyAtMax=2000.f;
        }
        return Space.Get();
    }

#if !UE_BUILD_SHIPPING
    // The level of a landed case at the player's ears while it rings, for Tests/weapon_cues.py.
    static void Follow(const APryorsCharacter* Shooter,int32 Design,const FVector& At)
    {
        static const bool bTrace=FParse::Param(FCommandLine::Get(),TEXT("PryorsSoundTrace"));
        if (!bTrace) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [Runner=TWeakObjectPtr<const APryorsCharacter>(Shooter),Design,At,Left=16](float) mutable
            {
                const auto* PC=Runner.IsValid() ? Cast<APlayerController>(Runner->GetController()) : nullptr;
                if (!PC) return false;
                FVector Ears,Front,Right;
                PC->GetAudioListenerPosition(Ears,Front,Right);
                UE_LOG(LogTemp,Display,TEXT("CASE_LEVEL %s metres=%.2f level=%.4f"),WeaponDesigns::Designs[Design].Id,
                    FVector::Dist(Ears,At)/100.,Ground()->Attenuation.Evaluate(FTransform(At),Ears));
                return --Left>0;
            }),.1f);
    }
#endif

    void Land(const APryorsCharacter* Shooter,int32 Design,const FVector& At)
    {
        if (!Shooter || !Shooter->IsLocallyControlled() || Shooter->IsBot() || !PryorsSfx::CanPlay(Shooter->GetWorld()) ||
            Design<0 || Design>=WeaponDesigns::Count || !Banks[Design].Takes[int32(ECue::Case)]) return;
        static TStrongObjectPtr<USoundConcurrency> Rule;
        if (!Rule.IsValid())
        {
            Rule.Reset(NewObject<USoundConcurrency>(GetTransientPackage(),NAME_None,RF_Transient));
            Rule->Concurrency.MaxCount=2;
            Rule->Concurrency.bLimitToOwner=true;
            Rule->Concurrency.ResolutionRule=EMaxConcurrentResolutionRule::StopOldest;
            Rule->Concurrency.VoiceStealReleaseTime=.15f;
        }
        // The runner keeps the whole bank loaded.
        if (auto* Cue=LoadObject<USoundWave>(nullptr,*Path(Design,int32(ECue::Case),Draw(Design,ECue::Case))))
        {
            UGameplayStatics::PlaySoundAtLocation(Shooter,Cue,At,FRotator::ZeroRotator,Gain(Design,ECue::Case),1.f,0.f,Ground(),Rule.Get(),Shooter);
#if !UE_BUILD_SHIPPING
            Follow(Shooter,Design,At);
#endif
        }
    }

    USoundConcurrency* Tails(bool bOwn)
    {
        static TStrongObjectPtr<USoundConcurrency> Rules[2];
        auto& Rule=Rules[bOwn];
        if (!Rule.IsValid())
        {
            Rule.Reset(NewObject<USoundConcurrency>(GetTransientPackage(),NAME_None,RF_Transient));
            Rule->Concurrency.MaxCount=bOwn ? 10 : 5;
            Rule->Concurrency.bLimitToOwner=true;
            Rule->Concurrency.ResolutionRule=EMaxConcurrentResolutionRule::StopOldest;
            Rule->Concurrency.VoiceStealReleaseTime=.15f;
        }
        return Rule.Get();
    }
}
