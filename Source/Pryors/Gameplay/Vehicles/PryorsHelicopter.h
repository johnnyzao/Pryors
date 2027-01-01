#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "Engine/HitResult.h"
#include "PryorsFlight.h"
#include "PryorsHelicopter.generated.h"

class APryorsCharacter;
class UStaticMeshComponent;
struct FCollisionQueryParams;

UCLASS()
class APryorsHelicopter : public APawn
{
    GENERATED_BODY()
public:
    APryorsHelicopter();
    virtual void Tick(float DeltaSeconds) override;
    virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& View) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    static bool LandingSite(UWorld& World,FVector Ground,float Heading,const FCollisionQueryParams& Query,FTransform& Out);
    static APryorsHelicopter* Create(UWorld& World, FVector Ground, float Heading);
    bool Board(APryorsCharacter& Pilot);
    bool Ridden() const { return Rider!=nullptr; }
    // Sets it down somewhere else, for the admin editor. Only while nobody flies it.
    void Stand(const FVector& Ground,float Heading);
private:
    friend struct FPryorsFlightContactTest;
    friend class APryorsGameMode;
    friend struct FPryorsFieldProbeAccess;
    bool bPreviousRelevance=false;
    bool bPilotTarget=false;
    uint16 PreviousKeys=0;
    double NextInput=0;
    UPROPERTY(Replicated) uint8 RotorSpeed=0;
    void StartRotorSound();
    void UpdateRotorSound(APlayerController* PC,double Speed);
    UFUNCTION(NetMulticast,Reliable) void MulticastPiece(UStaticMesh* Mesh,const FTransform& At,const FVector& Velocity,const FVector& Axis,double Spin);
#if UE_BUILD_DEVELOPMENT
    double ProbeSeconds=0, ProbeMaxStep=0, ProbeMaxYaw=0;
    int32 ProbeFrames=0, ProbeInputs=0;
#endif
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> MainRotor;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> TailRotor;
    UPROPERTY(Replicated) TObjectPtr<APryorsCharacter> Rider;
    UPROPERTY(ReplicatedUsing=OnRep_PilotMovement) FRepMovement PilotMovement;
    UFUNCTION() void OnRep_PilotMovement();
    UFUNCTION(Server,Unreliable) void ServerControls(float Lift,float Forward,float Right,float Turn);
    UFUNCTION(Server,Reliable) void ServerLeave();
    PryorsFlight::Controls Remote;
    float InputAge=1;
    PryorsFlight::State Flight;
    double Clearance=1000;
    double SupportCheck=0;
    FVector SupportNormal=FVector::UpVector;
    FQuat AppliedTilt=FQuat::Identity;
    double Orbit=0, Elevation=-14, Phase=0;
    float BoardingTime=0;
    void MoveFlight(PryorsFlight::Controls Command, double Step);
    // Loose blades and the tail rotor. Cosmetic, never block anything.
    struct FPiece { FVector Velocity=FVector::ZeroVector, Axis=FVector::UpVector; double Spin=0, Age=0; bool bRest=false; };
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Pieces;
    UPROPERTY() TObjectPtr<class UStaticMesh> BladePiece;
    UPROPERTY() TObjectPtr<class UStaticMesh> BrokenHub;
    TArray<FPiece> Motion;
    FHitResult Knock;
    // Health the pilot still has to lose. A fatal hit in the air waits for the ground.
    int32 Hurt=0;
    void Injure(double ClosingSpeed);
    void HurtPilot();
    double KnockSpeed=0, KnockQuiet=0, Sag=0;
    bool bMainShed=false, bTailShed=false;
    void Throw(class UStaticMesh* Mesh,const FTransform& At,const FVector& Velocity,const FVector& Axis,double Spin);
    void ShowDamage(float DeltaSeconds);
    bool CanLeave() const;
    void ResolveSkids(double Step,const FCollisionQueryParams& Query);
    FRotator BodyAttitude() const;
    void Disembark(bool Forced);
};
