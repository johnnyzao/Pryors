#pragma once

#include "CoreMinimal.h"

class APryorsCharacter;
class APlayerController;

namespace PryorsPings
{
    inline constexpr double Lifetime = 20.0;

    struct FMarker
    {
        FVector Point = FVector::ZeroVector;
        FString Author;
        int32 AuthorId = INDEX_NONE;
        double ExpiresAt = 0.0;
        bool bOwn = false;
    };

    bool Aim(APryorsCharacter& Player, const APlayerController& Controller);
    bool Mark(APryorsCharacter& Player, const FVector& WorldPoint);
    bool AreAllies(const APryorsCharacter& Observer, const APryorsCharacter& Other);
    TArray<FMarker> Active(const APryorsCharacter& Player);
}
