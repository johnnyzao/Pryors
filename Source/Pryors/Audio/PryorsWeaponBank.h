#pragma once

#include "CoreMinimal.h"
#include "PryorsWeaponDesigns.h"

class APryorsCharacter;
class USoundBase;
class USoundConcurrency;

// The approved sounds of the thirteen firearms (Docs/Identity/Weapon-Sound.md).
// Whoever holds the weapon hears stereo takes. Everybody else hears mono takes placed at the weapon's owner.
namespace PryorsWeaponBank
{
    enum class ECue : uint8
    {
        Shot, Silenced,
        Dry,         // The trigger on an empty chamber.
        Last,        // A layer over the shot that empties the magazine.
        Reload,      // From the start of the cycle. The R-880 has one shell per take.
        ReloadEmpty, // GR-12 only: with the handle.
        Cycle,       // R-880 pump and AWX bolt.
        Case,        // An empty case, from its first contact with the ground.
        ShotWorld, SilencedWorld, ReloadWorld, CycleWorld,
        Count
    };

    struct FBank { uint8 Takes[int32(ECue::Count)]; float Gains[int32(ECue::Count)]; };
#include "PryorsWeaponBank.inl"
    static_assert(UE_ARRAY_COUNT(Banks)==WeaponDesigns::Count);

    inline constexpr int32 MostTakes=8;
    inline constexpr int32 Slot(int32 Design,ECue Cue,int32 Take) { return (Design*int32(ECue::Count)+int32(Cue))*MostTakes+Take; }
    inline float Gain(int32 Design,ECue Cue) { return Design>=0 && Design<WeaponDesigns::Count ? Banks[Design].Gains[int32(Cue)] : 0.f; }

    // One place per Slot. Places without a take stay empty.
    void Load(TArray<TObjectPtr<USoundBase>>& Bank);
    // A take of the cue, never the one that has just played.
    USoundBase* Take(const TArray<TObjectPtr<USoundBase>>& Bank,int32 Design,ECue Cue);
    // The tails of a burst overlap. The oldest leaves under the newer shots.
    USoundConcurrency* Tails(bool bOwn);
    // One of the runner's cases has just touched the ground at this place. Only the player who fired hears it.
    void Land(const APryorsCharacter* Shooter,int32 Design,const FVector& At);
}
