#pragma once
#include "CoreMinimal.h"
#include "PryorsMatinePlan.h"

class APryorsPlayerController;
class UInstancedStaticMeshComponent;
class UPryorsBodyMesh;
class UTextRenderComponent;
class UStaticMeshComponent;
namespace PryorsHUDCanvas { struct FHUDText; }

// The yard currently runs as a standalone map. Keep each visit's state with its game mode.
struct FPryorsYardGames
{
    void Start(UWorld& World);
    void Tick(APryorsPlayerController& PC,float Dt,bool Modal);
    void Play(APryorsPlayerController& PC,int32 Id);
    FString Caption(int32 Id) const;
    void Draw(const PryorsHUDCanvas::FHUDText& Board) const;
    PryorsMatinePlan::FUse Place(int32 Id) const;
    void Quit();
    int32 Sign=0,Hide=INDEX_NONE,Gate=INDEX_NONE,Loads=0;
    bool Carry=false,Cranking=false,ByCar=false;
    double Returned=0,Heat=0,Elapsed=0,Spin=0,Spawn=0;
    float Best[2]={};
    struct FPart { TWeakObjectPtr<UStaticMeshComponent> Mesh; FTransform Base; };
    TArray<FPart> Parts;
    TWeakObjectPtr<UTextRenderComponent> Lines[3],Scores[2];
    TWeakObjectPtr<UInstancedStaticMeshComponent> Corn,Chalk;
    TWeakObjectPtr<UPryorsBodyMesh> Ada;
    struct FKernel { FVector Pos,Speed; float Age,Size; };
    TArray<FKernel> Kernels;
    void UpdateScores();
    void UpdateShoes();
    void Mark();
    void Pop(float Dt);
};
