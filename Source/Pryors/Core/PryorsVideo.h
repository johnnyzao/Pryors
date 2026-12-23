#pragma once

#include "PryorsSettings.h"

namespace PryorsVideo
{
    void Initialize();
    float HudScale();
    // Performance line (UI/PryorsPerformance.h): 0 off, 1 only the FPS, 2 every reading.
    int32 Statistics();
    const TCHAR* Label(EPryorsSetting Setting);
    FString Text(EPryorsSetting Setting);
    bool AtLimit(EPryorsSetting Setting,int32 Direction);
    bool Enabled(EPryorsSetting Setting);
    // Position of the value on its list and the last position. INDEX_NONE when the quality levels are mixed.
    void Range(EPryorsSetting Setting,int32& Index,int32& Last);
    bool Step(EPryorsSetting Setting,int32 Direction);
}
