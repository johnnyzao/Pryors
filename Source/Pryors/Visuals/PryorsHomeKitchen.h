#pragma once

class UWorld;

namespace PryorsHomeKitchen
{
    void Begin(UWorld* World);
    void Tick(float DeltaSeconds);
    bool Use();
    void End();
}
