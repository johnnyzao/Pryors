#pragma once

#include "PryorsCity.h"

// Objects kept at home: 60 spaces in the lockers and the backpack for the next visit, with the spaces of its level. Practice only for now.
namespace PryorsHomeStore
{
    using FItems=TArray<FPryorsFieldItem>;

    // Weapons, ammunition, supplies, tools and equipment. Never money, loot the dock buys, keys or police files.
    bool Keeps(uint8 Kind);
    bool Any(const PryorsCity::FBase& Base);
    // Puts an object that arrived from the city away: in the storage first, then in the backpack. All of it or nothing.
    bool Arrive(PryorsCity::FBase& Base,FPryorsFieldItem Item);

    // One text without commas, inside the profile.
    FString Write(const PryorsCity::FBase& Base);
    bool Read(const FString& Text,PryorsCity::FBase& Base);
}
