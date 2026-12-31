#pragma once

#include "CoreMinimal.h"
class UWorld;

namespace PryorsHomeKitchen
{
    void InstallPlot(UWorld* World,int32 Plot,int32 Choice,const FTransform& Frame,bool Resident);
    void RemovePlot(int32 Plot);
    void Tick(float DeltaSeconds);
    bool Use();
    void End();
}
