#include "PryorsGame.h"
#include "PryorsSfx.h"
#include "PryorsTradeRules.h"
#include "Components/AudioComponent.h"

namespace
{
    // One finished mix per actual server duration. Never pitch-shift the repeating gestures.
    struct FRecorteClip { int32 Item, Tenths, Family; const TCHAR* Stem; };
    constexpr FRecorteClip RecorteClips[]={
        {PryorsTrade::Cafe,10,0,TEXT("Cafe")}, {PryorsTrade::Cafe,15,0,TEXT("Cafe")},
        {PryorsTrade::Fonte,10,1,TEXT("Fonte")}, {PryorsTrade::Fonte,15,1,TEXT("Fonte")},
        {PryorsTrade::Conserva,20,2,TEXT("Conserva")}, {PryorsTrade::Conserva,25,2,TEXT("Conserva")},
        {PryorsTrade::Dobra,15,3,TEXT("Dobra")}, {PryorsTrade::Dobra,20,3,TEXT("Dobra")}, {PryorsTrade::Dobra,25,3,TEXT("Dobra")},
        {PryorsTrade::Posto,50,4,TEXT("Posto")}, {PryorsTrade::Posto,55,4,TEXT("Posto")},
        {PryorsTrade::Estiva,60,5,TEXT("Estiva")}, {PryorsTrade::Estiva,65,5,TEXT("Estiva")},
        {PryorsTrade::Plate,20,6,TEXT("Placa")}, {PryorsTrade::Lota,20,7,TEXT("Colete")}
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
        ConsumeBank.Reserve(UE_ARRAY_COUNT(RecorteClips)*3);
        for (const auto& Clip : RecorteClips)
            for (int32 Take=0;Take<3;++Take)
            {
                const FString Name=FString::Printf(TEXT("%s_%d_%c"),Clip.Stem,Clip.Tenths,'A'+Take);
                const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/Recorte09/%s.%s"),*Name,*Name);
                auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
                PryorsSfx::Route(Wave);
                ConsumeBank.Add(Wave);
            }
    }
    if (!ShowConsumeGesture())
    {
        if (AudioUseGroup!=INDEX_NONE) StopConsumeAudio();
        return;
    }
    const int32 Item=Consuming>=PryorsTrade::Lota && Consuming<=PryorsTrade::Ribeira ? PryorsTrade::Lota : Consuming;
    const int32 Tenths=FMath::RoundToInt((ConsumeEnd-ConsumeStart)*10.);
    int32 Group=INDEX_NONE;
    for (int32 Index=0;Index<int32(UE_ARRAY_COUNT(RecorteClips));++Index)
        if (RecorteClips[Index].Item==Item && RecorteClips[Index].Tenths==Tenths) { Group=Index; break; }
    if (Group==AudioUseGroup && AudioUseStart==ConsumeStart) return;
    StopConsumeAudio();
    if (Group==INDEX_NONE) return;
    const double Age=Clock()-ConsumeStart;
    if (Age<0. || Age>=ConsumeEnd-ConsumeStart) return;
    int32& Last=LastConsumeTake[RecorteClips[Group].Family];
    // A briefly hidden gesture returns at its current position with the same take.
    if (AudioUseStart!=ConsumeStart || !Last)
        Last=Last ? (Last-1+FMath::RandRange(1,2))%3+1 : FMath::RandRange(1,3);
    AudioUseStart=ConsumeStart;
    AudioUseGroup=Group;
    if (auto* Cue=ConsumeBank[Group*3+Last-1].Get())
        ConsumeVoice=UGameplayStatics::SpawnSound2D(this,Cue,.58f,1.f,float(Age));
}
