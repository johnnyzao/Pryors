#pragma once

#include "PrySettings.h"

namespace PryVideo
{
    void Initialize();
    float HudScale();
    const TCHAR* Label(EPrySetting Setting);
    FString Text(EPrySetting Setting);
    bool AtLimit(EPrySetting Setting,int32 Direction);
    bool Enabled(EPrySetting Setting);
    bool Step(EPrySetting Setting,int32 Direction);
}
