#pragma once

#include "CoreMinimal.h"
#include "Engine/NetSerialization.h"
#include "PryLocomotion.generated.h"

UENUM()
enum class EPryLowMove : uint8
{
    None, SlideFront, SlideLeft, SlideRight
};

USTRUCT()
struct FPryLowMove
{
    GENERATED_BODY()

    UPROPERTY() EPryLowMove Kind=EPryLowMove::None;
    UPROPERTY() double Start=0;
    UPROPERTY() uint16 Request=0;
};

namespace PryLocomotion
{
    inline constexpr float CrouchHalfHeight=59.f;
    inline constexpr float CrouchSpeed=300.f;
    inline constexpr float SlideSeconds=.54f;

    inline bool IsSlide(EPryLowMove Move)
    {
        return Move==EPryLowMove::SlideFront || Move==EPryLowMove::SlideLeft || Move==EPryLowMove::SlideRight;
    }

}
