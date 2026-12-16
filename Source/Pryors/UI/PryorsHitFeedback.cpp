#include "PryorsHitFeedback.h"
#include "PryorsSfx.h"
#include "Components/AudioComponent.h"
#include "Engine/Texture2D.h"
#include "UObject/StrongObjectPtr.h"

// Loaded only for a local player or a Doca session. Keep the wave and atlas alive
// across respawns so a collection cannot stall a rapid sequence.
struct FPryorsSeriesMedia
{
    TStrongObjectPtr<UTexture2D> Sheets[FPryorsHitFeedback::Levels];
    TStrongObjectPtr<USoundWave> Voices[FPryorsHitFeedback::Levels];
    TStrongObjectPtr<USoundWave> Opening;

    FPryorsSeriesMedia()
    {
        for (int32 I=0; I<FPryorsHitFeedback::Levels; ++I)
        {
            const FString Name=FString::Printf(TEXT("Series13_%d"),I+1);
            const FString Path=TEXT("/Game/Pryors/Art/Barro/HUD/")+Name+TEXT(".")+Name;
            Sheets[I].Reset(LoadObject<UTexture2D>(nullptr,*Path));
            Voices[I].Reset(PryorsSfx::Load(*Name));
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsFirstKill")))
            Opening.Reset(PryorsSfx::Load(TEXT("Series13_First")));
    }
};

void FPryorsHitFeedback::Prepare()
{
    PryorsSfx::HitConfirmation(false);
    PryorsSfx::HitConfirmation(true);
    PryorsSfx::HitConfirmation(false,true,false);
    PryorsSfx::HitConfirmation(false,true,true);
    if (!Media) Media=MakeShared<FPryorsSeriesMedia>();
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
    HitAt=Now;
    Damage=Amount;
    Head=HeadHit;
    Alternate=!Alternate;
    if (!Eliminated) return;
    Prepare();
    Count=Count && Now>=EliminationAt && Now-EliminationAt<=Window ? Count+1 : 1;
    EliminationAt=Now;
}

void FPryorsHitFeedback::Announce(const UObject* Owner,bool Opening)
{
    if (!Count || !Media || !PryorsSfx::CanPlay(Owner->GetWorld())) return;
    USoundWave* Cue=Opening && Media->Opening.IsValid() ? Media->Opening.Get() : Media->Voices[Level()-1].Get();
    if (!Cue) return;
    if (Voice.IsValid()) Voice->FadeOut(.025f,0.f);
    Voice=UGameplayStatics::SpawnSound2D(Owner,Cue,.59f);
}

UTexture2D* FPryorsHitFeedback::Sheet() const
{
    return Count && Media ? Media->Sheets[Level()-1].Get() : nullptr;
}

FString FPryorsHitFeedback::Caption() const
{
    static const TCHAR* Names[]={TEXT("ELIMINATION"),TEXT("DOUBLE KILL"),TEXT("MULTI KILL"),
        TEXT("ULTRA KILL"),TEXT("FANTASTIC"),TEXT("UNBELIEVABLE")};
    static_assert(UE_ARRAY_COUNT(Names)==Levels);
    if (Count<2) return FString();
    // From the eighth elimination the series reads as endless: ∞ replaces the ×N counter.
    return Count>=8 ? FString::Printf(TEXT("%s   ∞"),Names[Level()-1])
        : FString::Printf(TEXT("%s   ×%d"),Names[Level()-1],Count);
}
