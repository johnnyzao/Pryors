#include "PryorsHitFeedback.h"
#include "PryorsSfx.h"
#include "PryorsPanelAudio.h"
#include "PryorsSettings.h"
#include "Components/AudioComponent.h"
#include "TimerManager.h"
#include "Engine/Texture2D.h"
#include "UObject/StrongObjectPtr.h"

// Loaded only for a local player or a Doca session. Keep the wave and atlas alive
// across respawns so a collection cannot stall a rapid sequence.
struct FPryorsSeriesMedia
{
    TStrongObjectPtr<UTexture2D> Sheets[FPryorsHitFeedback::Levels];
    TStrongObjectPtr<USoundWave> Voices[FPryorsHitFeedback::Levels];
    TStrongObjectPtr<USoundWave> Opening;

    // Keep the existing bank layout for live sessions. Prestige slots remain empty.
    void PrepareBase()
    {
        if (!Sheets[0].IsValid() || Sheets[0]->GetFName()!=FName(TEXT("BoneKill")))
            Sheets[0].Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/Clay/HUD/BoneKill.BoneKill")));
        // Two takes per victim: Hush first, then Raven.
        static constexpr const TCHAR* Grunts[]={
            TEXT("Series13_Hush_A"),TEXT("Series13_Hush_B"),TEXT("Series13_Raven_A"),TEXT("Series13_Raven_B")};
        static_assert(UE_ARRAY_COUNT(Grunts)<=FPryorsHitFeedback::Levels);
        for (int32 I=0;I<UE_ARRAY_COUNT(Grunts);++I)
            if (!Voices[I].IsValid() || Voices[I]->GetFName()!=FName(Grunts[I]))
                Voices[I].Reset(PryorsSfx::Load(Grunts[I]));
    }

    // The two takes of each voice alternate, so the same one never plays twice in a row.
    bool Second[2]={};
    USoundWave* NextGrunt(bool bRaven)
    {
        const int32 Take=Second[bRaven] ? 1 : 0;
        Second[bRaven]=!Second[bRaven];
        return Voices[(bRaven ? 2 : 0)+Take].Get();
    }
};

void FPryorsHitFeedback::Prepare()
{
    PryorsSfx::HitConfirmation(false);
    PryorsSfx::HitConfirmation(false,true,false);
    PryorsSfx::HitConfirmation(false,true,true);
    if (!Media) Media=MakeShared<FPryorsSeriesMedia>();
    Media->PrepareBase();
}

void FPryorsHitFeedback::Reset()
{
    if (Voice.IsValid()) Voice->FadeOut(.025f,0.f);
    auto Bank=MoveTemp(Media);
    *this=FPryorsHitFeedback{};
    Media=MoveTemp(Bank);
}

void FPryorsHitFeedback::Show(double Now,int32 Amount,bool HeadHit,bool Eliminated)
{
    if (Amount>0)
    {
        HitAt=Now;
        Damage=Amount;
        Head=HeadHit;
        ArmorDamage=0;
        ArmorRemaining=false;
    }
    if (!Eliminated) return;
    Prepare();
    Count=Count && Now>=EliminationAt && Now-EliminationAt<=Window ? Count+1 : 1;
    EliminationAt=Now;
}

void FPryorsHitFeedback::Announce(UObject* Owner,bool bRaven)
{
    if (!Media || !PryorsSfx::CanPlay(Owner->GetWorld())) return;
    auto* Grunt=Media->NextGrunt(bRaven);
    if (!Grunt) return;
    // Leave room for the hit transient during a burst. Delayed kills keep the isolated mix.
    auto* World=Owner->GetWorld();
    const auto* Shots=World->GetSubsystem<UPryorsPanelAudio>();
    const bool InBurst=Shots && Shots->HasRecentShot(World->GetTimeSeconds()) &&
        PryorsSfx::CategoryVolume(EPryorsSetting::Weapons)>0;
    FTimerHandle Handle;
    World->GetTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(Owner,[this,Owner,InBurst,Grunt=TStrongObjectPtr<USoundWave>(Grunt)]()
    {
        if (Count)
            Voice=UGameplayStatics::SpawnSound2D(Owner,Grunt.Get(),InBurst ? .65f : .19f);
    }),InBurst ? .110f : Contact,false);
}

UTexture2D* FPryorsHitFeedback::Sheet() const
{
    return Count && Media ? Media->Sheets[0].Get() : nullptr;
}
