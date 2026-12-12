#pragma once

#include "CoreMinimal.h"

class APryCharacter;
class APlayerController;

namespace PryPings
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

    bool Aim(APryCharacter& Player, const APlayerController& Controller);
    bool Mark(APryCharacter& Player, const FVector& WorldPoint);
    bool AreAllies(const APryCharacter& Observer, const APryCharacter& Other);
    TArray<FMarker> Active(const APryCharacter& Player);
}
