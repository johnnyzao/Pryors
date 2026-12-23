#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class APlayerController;
class APryorsPlayerController;
class UStaticMeshComponent;
class UTexture;

namespace PryorsSCView
{
    UTexture* Preview(APlayerController& PC,int32 Id,float Yaw,float Zoom,bool bOriginal);
    void Clear();
    void Trial(APlayerController& PC,int32 Id);
    void BeginTrial(APryorsPlayerController& PC);
    bool Shortcut(APryorsPlayerController& PC,FKey Key);
    // The weapon of a finish and its paint, for the case of the STORE page.
    int32 DesignFor(int32 Id);
    void Finish(UStaticMeshComponent& Mesh,int32 Id);
    void Dress(UStaticMeshComponent& Part,int32 Design,bool bLocal);
}
