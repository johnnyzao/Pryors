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
    void Dress(UStaticMeshComponent& Part,int32 Design,bool bLocal);
}
