#pragma once

#include "CoreMinimal.h"
#include "Engine/NetSerialization.h"
#include "PryLocomotion.generated.h"

UENUM()
enum class EPryLowMove : uint8
{
    None, SlideFront, SlideLeft, SlideRight, Dive, Prone
};

UENUM()
enum class EPryLowCommand : uint8
{
    Slide, Dive, Recover
};

USTRUCT()
struct FPryLowMove
{
    GENERATED_BODY()

    UPROPERTY() EPryLowMove Kind=EPryLowMove::None;
    UPROPERTY() double Start=0;
    UPROPERTY() FVector_NetQuantizeNormal Direction=FVector::ZeroVector;
    UPROPERTY() uint16 Request=0;
};

namespace PryLocomotion
{
    inline constexpr float CrouchHalfHeight=59.f;
    inline constexpr float ProneHalfHeight=40.f;
    inline constexpr float CrouchSpeed=300.f;
    inline constexpr float CrawlSpeed=125.f;
    inline constexpr float SlideSeconds=.54f;
    inline constexpr float DiveSeconds=.60f;

    inline bool IsSlide(EPryLowMove Move)
    {
        return Move==EPryLowMove::SlideFront || Move==EPryLowMove::SlideLeft || Move==EPryLowMove::SlideRight;
    }

    inline bool IsFlat(EPryLowMove Move)
    {
        return Move==EPryLowMove::Dive || Move==EPryLowMove::Prone;
    }
}
