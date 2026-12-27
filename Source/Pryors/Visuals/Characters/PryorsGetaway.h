#pragma once

#include "CoreMinimal.h"
#include "PryorsFpsRules.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMeshComponent;

namespace PryorsGetaway
{
    inline constexpr int32 Design=4;
    inline constexpr int32 Capacity=PryorsFps::Magazine(Design);
    inline constexpr float Seat=float(PryorsFps::ReloadCommitPhase(Design,false));
    bool Selected();
    void Select(bool bWear);
}

// The film is a sheet of stills. Only the local owner knows the actual load.
struct FPryorsGetaway
{
    bool Bind(UStaticMeshComponent& Model,UStaticMeshComponent& Body,UStaticMeshComponent& Piece,UStaticMeshComponent& Loose);
    void Remove(UStaticMeshComponent& Model);
    void Tick(UStaticMeshComponent& Model,UStaticMeshComponent& Loose,float Phase,float Dt,int32 Rounds,double Shot,bool bNear);
    int32 Frame=INDEX_NONE;
private:
    TWeakObjectPtr<UMaterialInstanceDynamic> Film,Discarded;
    TWeakObjectPtr<UMaterialInterface> Paint;
    TWeakObjectPtr<UStaticMeshComponent> Reel;
    FVector LastDown=FVector::ZeroVector;
    double LastShot=-10;
    float Previous=-1,Strike=0,Glint=0,Angle=.2f,Speed=0;
    int32 Seen=0;
    bool bNearLast=false,bWasLoose=false,bStarted=false;
};
