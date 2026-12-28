#pragma once
#include "CoreMinimal.h"
#include "PryorsMatinePlan.h"

class APryorsPlayerController;
class UInstancedStaticMeshComponent;
class UPryorsBodyMesh;
// The yard currently runs as a standalone map. Keep each visit's state with its game mode.
struct FPryorsYardGames
{
    void Start(UWorld& World);
    void Tick(APryorsPlayerController& PC,float Dt,bool Modal);
    void Play(APryorsPlayerController& PC,int32 Id);
    FString Caption(int32 Id) const;
    void Quit();
    int32 Loads=0;
    double Heat=0,Spawn=0;
    TWeakObjectPtr<UInstancedStaticMeshComponent> Corn,Hulls;
    TArray<FTransform> White,Brown;
    FRandomStream Random{18273};
    int32 Burst=1;
    double MeshWidth=100;
    TWeakObjectPtr<UPryorsBodyMesh> Mei;
    struct FKernel
    {
        FVector Pos,Speed,Axis;
        float Age=0,Size=0;
        double Angle=0,Yaw=0,Spin=0,Surface=0;
        int32 Hits=0,Shape=0;
    };
    TArray<FKernel> Kernels;
    void Pop(float Dt);
};
