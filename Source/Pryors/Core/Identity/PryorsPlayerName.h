#pragma once

#include "CoreMinimal.h"

namespace PryorsPlayerName
{
    inline constexpr int32 MinLength=3;
    inline constexpr int32 MaxLength=14;

    // Entry accepts ASCII only. Network names retain the engine's alphanumeric rules.
    bool IsEntryCharacter(TCHAR C);
    bool IsValidEntry(const FString& Name);
    FString Clean(const FString& Wanted,int32 PlayerId);
}
