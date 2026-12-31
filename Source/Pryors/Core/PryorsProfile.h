#pragma once

#include "CoreMinimal.h"
#include "PryorsFieldGrid.h"

// What a player keeps between places. Owner: A1.
struct FPryorsProfile
{
    static constexpr int32 FormatVersion=3;
    static constexpr int32 StartCredits=10000;

    int32 Credits=StartCredits;
    int32 TableCash=0;
    int32 Reputation=0;
    // Active seconds on duty in the Bay not yet paid. Carries over between visits.
    int32 DutySeconds=0;
    bool bHouse=false;
    bool bArrivalSeen=false;
    bool bBica=false;
    // Written before entering the Bay and cleared on a normal end. Still set at start-up: the game closed there.
    bool bInBay=false;
    TArray<FPryorsFieldItem> Pack,Equipment,Pouch,Stash;
    TArray<int32> Shortcuts;
};

namespace PryorsProfile
{
    // How a visit to the Bay ends. Failure is a lost connection with the game still open.
    enum class EEnd : uint8 { Dock, Death, Arrest, Quit, Failure };

    // A new player: starting credits and the two-cell pouch, nothing else.
    FPryorsProfile Fresh();
    FString Encode(const FPryorsProfile& Profile);
    // False leaves Out untouched.
    bool Decode(const FString& Data,FPryorsProfile& Out);
    // The local profile, read once. A damaged or old file gives a fresh profile.
    FPryorsProfile& Local();
    // Atomic. False when the file could not be written; the previous one stays.
    bool Save();
    bool ReadLegacyNotes(int32& Amount);
    // Pure rule: what is left after a visit that started with Before and ended with Now.
    FPryorsProfile Settle(const FPryorsProfile& Before,const FPryorsProfile& Now,EEnd End);
}
