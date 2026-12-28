#pragma once

#include "CoreMinimal.h"

// The game had two other names before December 2026. Settings, the guild identity and shared crosshair codes still
// carry them, so they are recognised here and nowhere else. They are kept as character codes and are never shown.
namespace PryorsLegacy
{
    inline FString Second() { const TCHAR Name[]={83,104,97,100,121,112,111,114,116,0}; return Name; }
    inline FString First() { const TCHAR Name[]={70,85,71,65,0}; return Name; }
}
