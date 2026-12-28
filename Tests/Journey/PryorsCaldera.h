#pragma once
// The grenade kinds alone. The real header needs the engine.
namespace Caldera
{
    enum EKind : uint8 { Mist, Shock, Light, Fire, Flare, Gas, Decoy, Count };
    inline constexpr bool IsActive(int32 K) { return K==Mist || K==Shock || K==Light || K==Gas; }
}
