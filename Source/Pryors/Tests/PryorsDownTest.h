#pragma once
#if !UE_BUILD_SHIPPING
class APryorsGameMode;

// Knockdown regression for the Pátio (PryorsDownTest.cpp).
struct FPryorsDownTest
{
    static bool Enabled();
    static void Tick(APryorsGameMode& Mode);
};
#endif
