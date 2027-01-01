#pragma once

#include "PryorsSfx.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

namespace PryorsBoxingAudio
{
    // The victim already hears this bank through React. Only other listeners need a world contact.
    inline void Play(UWorld* World, const FVector& Point, USoundBase* Cue)
    {
        if (!Cue || !PryorsSfx::CanPlay(World)) return;
        const auto* Controller=World->GetFirstPlayerController();
        const auto* Listener=Controller ? Controller->GetPawnOrSpectator() : nullptr;
        if (!Listener) return;

        constexpr float ReachCm=1200.f;
        constexpr float ContactGain=.15848932f; // Match the victim's damage cue at close range.
        const float DistanceCm=float(FVector::Distance(Listener->GetActorLocation(),Point));
        if (DistanceCm>=ReachCm) return;
        const float Gain=ContactGain*(1.f-DistanceCm/ReachCm);
        PryorsSfx::Route(Cue);
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBoxingNet")))
            UE_LOG(LogTemp,Display,TEXT("BOX_NET audio spatial cue=%s gain=%.4f"),*Cue->GetName(),Gain);
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsWeaponStrikeNet")))
            UE_LOG(LogTemp,Display,TEXT("STRIKE_NET audio spatial cue=%s gain=%.4f"),*Cue->GetName(),Gain);
#endif
        UGameplayStatics::PlaySoundAtLocation(World,Cue,Point,Gain,1.f,0.f,PryorsSfx::Direction());
    }
}
