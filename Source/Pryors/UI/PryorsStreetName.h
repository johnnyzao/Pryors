#pragma once

#include "CoreMinimal.h"

class APryorsPlayerController;

// The name on the sign at the entrance of the street, written by its owner.
// Kept with the settings of this player until streets are bought and shared through the server.
namespace PryorsStreetName
{
    inline constexpr int32 MaxLength=14;
    // Capitals, digits, single spaces, hyphens and apostrophes. Empty leaves the sign without a name.
    FString Clean(const FString& Wanted);
    FString Get();
    void Set(const FString& Name);

    bool IsOpen();
    void Open(APryorsPlayerController& PC);
    void Close();
}
