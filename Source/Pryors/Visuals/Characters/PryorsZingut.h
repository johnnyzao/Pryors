#pragma once
#include "CoreMinimal.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMeshComponent;

namespace PryorsZingut
{
    inline constexpr int32 Design=7;
    bool Selected();
    void Select(bool bWear);
}

// Allocated only for a worn finish. All distances in the two rows are millimetres.
struct FPryorsZingut
{
    bool Bind(UStaticMeshComponent& Model,UStaticMeshComponent& Body,UStaticMeshComponent& Piece,UStaticMeshComponent& Loose);
    void Remove(UStaticMeshComponent& Model);
    void Tick(UStaticMeshComponent& Model,UStaticMeshComponent& Piece,UStaticMeshComponent& Loose,
        float Phase,float Dt,int32 Rounds,double Shot,bool bNear);
    int32 Count=0;
private:
    struct FSlice
    {
        FVector3f P{},V{};
        float R=0,Angle=0,Spin=0;
    };
    FSlice Fruit[16]{};
    int32 Indices[20]{};
    TWeakObjectPtr<UStaticMeshComponent> Charm;
    TWeakObjectPtr<UMaterialInstanceDynamic> Glass;
    TWeakObjectPtr<UMaterialInterface> Paint;
    FVector Centre{},Speed{};
    FVector3f Gravity{};
    double LastShot=-10;
    int32 Shots=0,Burst=0,SeenRounds=32;
    float Quiet=0,Still=0,Debt=0,Previous=-1,Angle=.41f,Swing=0;
    bool bStarted=false,bWasLoose=false,bNearLast=false;
    void Fill();
    void Contacts();
    void Kick(bool bSeat);
    void Write();
    void Step();
};
