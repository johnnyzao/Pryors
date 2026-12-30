#include "PryorsCharacter.h"
#include "PryorsConsume.h"
#include "PryorsSfx.h"
#include "PryorsTradeRules.h"
#include "Components/AudioComponent.h"

namespace
{
    // One finished mix per actual server duration. Never pitch-shift the repeating gestures.
    struct FSliceClip { int32 Item, Tenths, Family; const TCHAR* Stem; const TCHAR* Folder; int32 Takes=3; float Gain=.14f; };
    constexpr int32 MaxTakes=3;
    constexpr FSliceClip SliceClips[]={
        // Cocaine: the approved Discreta sniff, two takes that alternate. The sniff starts at 1.20 s, fist at the nose.
        {PryorsTrade::Cocaine,32,0,TEXT("Cocaine"),TEXT("WeaponGesture"),2},
        // Pills, medkit and plate: only the main actions, with silence between them.
        {PryorsTrade::Pills,20,2,TEXT("Pills"),TEXT("Consumables")}, {PryorsTrade::Pills,25,2,TEXT("Pills"),TEXT("Consumables")},
        {PryorsTrade::MedicKit,50,4,TEXT("Kit"),TEXT("Consumables")}, {PryorsTrade::MedicKit,55,4,TEXT("Kit"),TEXT("Consumables")},
        {PryorsTrade::RepairKit,60,5,TEXT("RepairKit"),TEXT("WeaponGesture"),3,.08f}, {PryorsTrade::RepairKit,65,5,TEXT("RepairKit"),TEXT("WeaponGesture"),3,.08f},
        // ADREX and ORVEX: the cap between the teeth and the gulp.
        {PryorsTrade::Adrenaline,25,3,TEXT("Drink"),TEXT("Consumables")},
        {PryorsTrade::Monstro,32,8,TEXT("Monstro"),TEXT("Consumables")},
        // Syringe while knocked: the needle and the plunger. A new hold resumes from the saved progress.
        {PryorsTrade::Syringe,40,1,TEXT("Syringe"),TEXT("Consumables")},
        {PryorsTrade::Plate,20,6,TEXT("Plate"),TEXT("Consumables")}, {PryorsTrade::Harbor,20,7,TEXT("Vest"),TEXT("WeaponGesture"),3,.11f}
    };
}

void APryorsCharacter::StopConsumeAudio()
{
    if (auto* Active=ConsumeVoice.Get()) Active->FadeOut(.009f,0.f);
    ConsumeVoice.Reset();
    AudioUseGroup=INDEX_NONE;
}

void APryorsCharacter::EndPlay(const EEndPlayReason::Type Reason)
{
    StopConsumeAudio();
    Super::EndPlay(Reason);
}

void APryorsCharacter::UpdateConsumeAudio()
{
    if (!IsLocallyControlled() || IsBot() || !PryorsSfx::CanPlay(GetWorld()))
    {
        if (AudioUseGroup!=INDEX_NONE) StopConsumeAudio();
        return;
    }
    if (ConsumeBank.IsEmpty())
    {
        ConsumeBank.Reserve(UE_ARRAY_COUNT(SliceClips)*MaxTakes);
        for (const auto& Clip : SliceClips)
            for (int32 Take=0;Take<MaxTakes;++Take)
            {
                const FString Name=FString::Printf(TEXT("%s_%d_%c"),Clip.Stem,Clip.Tenths,'A'+Take);
                const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/%s/%s.%s"),Clip.Folder,*Name,*Name);
                auto* Wave=Take<Clip.Takes ? LoadObject<USoundWave>(nullptr,*Path) : nullptr;
                PryorsSfx::Route(Wave);
                ConsumeBank.Add(Wave);
            }
    }
    // The weapon goes away and comes back within the same take.
    // The vial only sounds while the free hand holds it. In a seat there is no gesture to follow.
    if (PryorsTrade::TrialKit(Consuming) ? !Drinking() && !Ride : !ShowConsumeGesture() && (!Consuming ||
        PryorsConsume::GestureBeat(Consuming,ConsumeStart,ConsumeEnd,Clock())==PryorsConsume::EBeat::Hands))
    {
        if (AudioUseGroup!=INDEX_NONE) StopConsumeAudio();
        return;
    }
    const int32 Item=PryorsTrade::TrialKit(Consuming) ? PryorsTrade::Adrenaline : Consuming>=PryorsTrade::Harbor && Consuming<=PryorsTrade::Riverside ? PryorsTrade::Harbor : Consuming;
    const int32 Tenths=FMath::RoundToInt((ConsumeEnd-ConsumeStart)*10.);
    int32 Group=INDEX_NONE;
    for (int32 Index=0;Index<int32(UE_ARRAY_COUNT(SliceClips));++Index)
        if (SliceClips[Index].Item==Item && SliceClips[Index].Tenths==Tenths) { Group=Index; break; }
    if (Group==AudioUseGroup && AudioUseStart==ConsumeStart) return;
    StopConsumeAudio();
    if (Group==INDEX_NONE) return;
    const double Age=Clock()-ConsumeStart;
    if (Age<0. || Age>=ConsumeEnd-ConsumeStart) return;
    int32& Last=LastConsumeTake[SliceClips[Group].Family];
    // A briefly hidden gesture returns at its current position with the same take.
    const int32 Takes=SliceClips[Group].Takes;
    if (AudioUseStart!=ConsumeStart || !Last || Last>Takes)
        Last=Last && Last<=Takes ? (Takes<2 ? 1 : (Last-1+FMath::RandRange(1,Takes-1))%Takes+1) : FMath::RandRange(1,Takes);
    AudioUseStart=ConsumeStart;
    AudioUseGroup=Group;
    if (auto* Cue=ConsumeBank[Group*MaxTakes+Last-1].Get())
        // Well under the shots and reloads: the master limiter evens out anything louder.
        ConsumeVoice=UGameplayStatics::SpawnSound2D(this,Cue,SliceClips[Group].Gain,1.f,float(Age));
}
