#pragma once
#if !UE_BUILD_SHIPPING
class APryorsGameMode;

// Knockdown regression for the TestZone (PryorsDownTest.cpp).
struct FPryorsDownTest
{
    static bool Enabled();
    static void Tick(APryorsGameMode& Mode);
};
#endif
