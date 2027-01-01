#pragma once

#include "PryorsCity.h"

// Objects kept at home: 60 spaces in the lockers and the backpack for the next visit, with the spaces of its level. Practice only for now.
namespace PryorsHomeStore
{
    using FItems=TArray<FPryorsFieldItem>;

    // Equipment and Porto credentials. Practice keys and police files stay in the session.
    bool Keeps(uint8 Kind);
    // The online carried list also holds non-saleable Porto credentials.
    inline bool IsCargo(uint8 Kind) { return PryorsFieldGrid::IsValuable(Kind) || PryorsFieldGrid::IsPortoCredential(Kind); }
    // Unsold items return in the backpack on the next visit.
    bool StoreCargo(PryorsCity::FBase& Base,FPryorsFieldItem Item);
    bool Any(const PryorsCity::FBase& Base);
    // Puts an object that arrived from the city away: in the storage first, then in the backpack. All of it or nothing.
    bool Arrive(PryorsCity::FBase& Base,FPryorsFieldItem Item);

    // One text without commas, inside the profile.
    FString Write(const PryorsCity::FBase& Base);
    bool Read(const FString& Text,PryorsCity::FBase& Base);
}
