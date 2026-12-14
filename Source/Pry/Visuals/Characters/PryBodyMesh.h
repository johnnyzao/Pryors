#pragma once

#include "Components/SkeletalMeshComponent.h"
#include "PryLocomotion.h"
#include "PryBodyMesh.generated.h"

UCLASS()
class UPryBodyMesh final : public USkeletalMeshComponent
{
    GENERATED_BODY()

public:
    void UpdateLocomotion(EPryLowMove Move,bool bCrouched,double Elapsed,float Speed,float StrideYaw,const FVector& GroundVelocity,float Dt);
    void BeginStrideBlend();
    float ShoulderHeight(float PhysicalEyeHeight) const;
    virtual void FinalizeBoneTransform() override;

private:
    TArray<FTransform> PreviousStride;
    struct FBendMemory
    {
        FVector Point=FVector::ZeroVector;
        bool bValid=false;
    };
    FBendMemory Knees[2];
    float PoseDelta=0;
    bool bFrontSlide=false;
    float BlendAge=0;
    float CrouchWeight=0;
    float SlideWeight=0;
    FVector StepDirection=FVector::ZeroVector;
    float Cycle=0;
    float FrontCycle=0;
    float FrontStepWeight=0;
    float RunPhase=0;
    float RunWeight=0;
    float ActionAge=0;
    float SlideSide=0;
    float LegYaw=0;
};
