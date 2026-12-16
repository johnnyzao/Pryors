#pragma once

#include "PryorsSettings.h"

namespace PryorsVideo
{
    void Initialize();
    float HudScale();
    const TCHAR* Label(EPryorsSetting Setting);
    FString Text(EPryorsSetting Setting);
    bool AtLimit(EPryorsSetting Setting,int32 Direction);
    bool Enabled(EPryorsSetting Setting);
    bool Step(EPryorsSetting Setting,int32 Direction);
}
