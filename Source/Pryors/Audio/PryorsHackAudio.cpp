#include "PryorsHackAudio.h"

#include "PryorsSfx.h"

void PryorsHackAudio::Play(const UObject* Owner,ECue Cue)
{
    if (!Owner || !PryorsSfx::CanPlay(Owner->GetWorld())) return;
    constexpr const TCHAR* Names[]={TEXT("Hit"),TEXT("Miss"),TEXT("Break"),TEXT("Box_Hit"),TEXT("Box_Miss")};
    // The takes alternate, so the same one never plays twice running.
    static int32 Turn[UE_ARRAY_COUNT(Names)]={};
    const int32 I=int32(Cue);
    const bool bBox=Cue>=ECue::BoxHit;
    const FString Name=bBox ? FString::Printf(TEXT("%s_%c"),Names[I],TCHAR('A'+Turn[I])) : FString::Printf(TEXT("Hack_%s_%d"),Names[I],1+Turn[I]);
    Turn[I]=(Turn[I]+1)%(bBox ? 3 : 2);
    auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("%s%s.%s"),bBox ? TEXT("/Game/Pryors/Audio/Gate/") : TEXT("/Game/Pryors/Audio/Hack/"),*Name,*Name),nullptr,LOAD_NoWarn);
    if (!Wave) return;
    PryorsSfx::Route(Wave);
    UGameplayStatics::PlaySound2D(Owner,Wave,.14f);
}
