#include "PryorsSwimMovement.h"
#include "PryorsCharacter.h"
#include "PryorsGameState.h"
#include "PryorsMaps.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

void UPryorsSwimMovement::OnRegister()
{
    Super::OnRegister();
    Water={};
    const UWorld* World=GetWorld();
    if (!World || !World->IsGameWorld()) return;
    if (PryorsMaps::IsTwin(World)) Water=PryorsSwim::Porto;
    else if (PryorsMaps::IsMarina(World)) Water=PryorsSwim::Marina;
#if UE_BUILD_DEVELOPMENT
    else if (World->GetMapName().EndsWith(TEXT("TestZone")) ||
        (World->WorldType==EWorldType::Game && World->GetName()==TEXT("Untitled") &&
            FParse::Param(FCommandLine::Get(),TEXT("PryorsSwimTest"))))
    {
        double SurfaceZ=0.;
        if (FParse::Value(FCommandLine::Get(),TEXT("SwimSurface="),SurfaceZ) && FMath::IsFinite(SurfaceZ))
            Water={SurfaceZ,0.,0.,true};
    }
#endif
}

bool UPryorsSwimMovement::Eligible() const
{
    const auto* Runner=Cast<APryorsCharacter>(CharacterOwner);
    return Runner && !Runner->IsBot() && Runner->OnFootNow() && !Runner->LockerMoving() &&
        (IsMovingOnGround() || IsFalling() || IsSwimming());
}

bool UPryorsSwimMovement::NeedsRecovery() const
{
    // Pipas has dry, walkable ground below the water recovery plane.
    // LobbyMode checks support under the actual walker or vehicle instead.
    const UWorld* World=GetWorld();
    if (const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr; State && State->bLobby)
        return false;
    if (!UpdatedComponent) return true;
    const FVector P=UpdatedComponent->GetComponentLocation();
    return Water.Recover(P.X,P.Y,P.Z,Eligible());
}

void UPryorsSwimMovement::CheckWater()
{
    if ((!Water.Test && Water.HalfExtent==0.) || !HasValidData() || CharacterOwner->GetLocalRole()==ROLE_SimulatedProxy) return;
    const FVector P=UpdatedComponent->GetComponentLocation();
    if (IsSwimming())
    {
        // A teleport or a respawn on land must not drag the player back under the ground.
        if (!Eligible() || !Water.Covers(P.X,P.Y) || P.Z>Water.Centre()+3.)
            SetMovementMode(MOVE_Falling);
        return;
    }
    if (!Water.Deep(P.Z,IsMovingOnGround()) || !Water.Covers(P.X,P.Y) || !Eligible() ||
        (Water.Test && P.Z<Water.Centre()-180.) ||
        Water.Recover(P.X,P.Y,P.Z,true) || (IsFalling() && Velocity.Z>0.)) return;
    bWantsToCrouch=false;
    if (IsCrouching())
    {
        UnCrouch(false);
        if (IsCrouching() || !Water.Deep(UpdatedComponent->GetComponentLocation().Z,IsMovingOnGround())) return;
    }
    // Correct the remainder of the frame that crossed the surface, even after a fast fall.
    FHitResult Hit;
    const double Lift=Water.Centre()-UpdatedComponent->GetComponentLocation().Z;
    if (Lift>0.) SafeMoveUpdatedComponent(FVector(0,0,Lift),UpdatedComponent->GetComponentQuat(),true,Hit);
    if (Hit.bBlockingHit) return;
    Velocity.Z=0.;
    Velocity=Velocity.GetClampedToMaxSize2D(MaxSwimSpeed);
    SetMovementMode(MOVE_Swimming);
}

void UPryorsSwimMovement::UpdateCharacterStateBeforeMovement(float DeltaSeconds)
{
    Super::UpdateCharacterStateBeforeMovement(DeltaSeconds);
    CheckWater();
}

void UPryorsSwimMovement::UpdateCharacterStateAfterMovement(float DeltaSeconds)
{
    Super::UpdateCharacterStateAfterMovement(DeltaSeconds);
    CheckWater();
}

float UPryorsSwimMovement::SlideAlongSurface(const FVector& Delta,float Time,const FVector& Normal,
    FHitResult& Hit,bool bHandleImpact)
{
    // MoveSmooth extrapolates remote pawns without PhysSwimming. Stop at the bank
    // until the server sends walking instead of projecting swim velocity uphill.
    if (IsSwimming() && CharacterOwner && CharacterOwner->GetLocalRole()==ROLE_SimulatedProxy &&
        (Water.Test || Water.HalfExtent>0.) && IsWalkable(Hit))
        return 0.f;
    return Super::SlideAlongSurface(Delta,Time,Normal,Hit,bHandleImpact);
}

void UPryorsSwimMovement::PhysSwimming(float DeltaTime,int32 Iterations)
{
    if (DeltaTime<MIN_TICK_TIME || !HasValidData()) return;
    // Native PhysSwimming switches to falling without a water volume. Keep its movement mode
    // for replication, but solve only on the surface, with normal capsule sweeps against shore.
    Acceleration.Z=Velocity.Z=0.;
    CalcVelocity(DeltaTime,4.f,false,BrakingDecelerationSwimming);
    Velocity=Velocity.GetClampedToMaxSize2D(MaxSwimSpeed);
    const FVector Start=UpdatedComponent->GetComponentLocation();
    FVector Delta=Velocity*DeltaTime;
    Delta.Z=Water.Centre()-Start.Z;
    FHitResult Hit(1.f);
    SafeMoveUpdatedComponent(Delta,UpdatedComponent->GetComponentQuat(),true,Hit);
    if (Hit.IsValidBlockingHit())
    {
        if (IsWalkable(Hit))
        {
            SetMovementMode(MOVE_Walking);
            StartNewPhysics((1.f-Hit.Time)*DeltaTime,Iterations+1);
            return;
        }
        HandleImpact(Hit,DeltaTime,Delta);
        if (!IsSwimming() || !HasValidData()) return;
        const FVector Wall=Hit.Normal.GetSafeNormal2D();
        if (!Wall.IsNearlyZero()) SlideAlongSurface(Delta,1.f-Hit.Time,Wall,Hit,true);
    }
    Velocity=((UpdatedComponent->GetComponentLocation()-Start)/DeltaTime).GetClampedToMaxSize2D(MaxSwimSpeed);
    Velocity.Z=0.;
}
