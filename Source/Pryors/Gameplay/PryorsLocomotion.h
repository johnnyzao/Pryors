#pragma once

#include "CoreMinimal.h"
#include "Engine/NetSerialization.h"
#include "PryorsLocomotion.generated.h"

UENUM()
enum class EPryorsLowMove : uint8
{
    None, SlideFront, SlideLeft, SlideRight
};

USTRUCT()
struct FPryorsLowMove
{
    GENERATED_BODY()

    UPROPERTY() EPryorsLowMove Kind=EPryorsLowMove::None;
    UPROPERTY() double Start=0;
    UPROPERTY() uint16 Request=0;
};

namespace PryorsLocomotion
{
    inline constexpr float CrouchHalfHeight=59.f;
    inline constexpr float CrouchSpeed=300.f;
    inline constexpr float SlideSeconds=.54f;

    inline bool IsSlide(EPryorsLowMove Move)
    {
        return Move==EPryorsLowMove::SlideFront || Move==EPryorsLowMove::SlideLeft || Move==EPryorsLowMove::SlideRight;
    }

}
