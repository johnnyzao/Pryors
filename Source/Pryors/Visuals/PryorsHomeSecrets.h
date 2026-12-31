#pragma once
class UWorld;
namespace PryorsHomeSecrets
{
    void Begin(UWorld* World);
    void Tick(float DeltaSeconds);
    bool Use();
    void End();
}
