#include "PryorsPatrol.h"

#include "PryorsCaldera.h"
#include "PryorsCharacter.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsFpsRules.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "PryorsMaps.h"
#include "PryorsPlayerState.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
    // Public pavements in metres. The bank, jeweller, pawn shop and hospital
    // each have a separate beat. Only the spawn needs the nominal ground height.
    const FVector PortoBeats[][4]={
        {{130.8,-496.5,44.56},{146,-501.5,44.5},{182,-510,44.39},{87,-482,44.76}},
        {{357,-591,45},{394,-592.4,45},{411,-593,45},{319,-589.6,45}},
        {{-49,498.5,44.95},{-24,499.2,45},{10,500,45},{-70,498,44.88}},
        {{313,540,44.88},{286,537.7,44.9},{246,534,44.9},{330,541.5,44.87}}
    };
    const FVector MarinaBeats[][4]={
        {{-154,1103,4},{-122,1115.2,4},{-76,1132.7,4},{-180,1093.1,4}},
        {{-273.6,1063,4},{-255,1068.4,4},{-233,1074.6,4},{-282,1060.6,4}},
        {{-506.6,1316,4},{-491,1320.5,4},{-471,1326.3,4},{-545,1305,4}},
        {{-422.5,1333.7,4},{-400,1342.9,4},{-376,1352.7,4},{-447,1323.7,4}}
    };

    bool PatrolEnabled(APryorsGameMode& Game)
    {
        const auto* State=Game.GetGameState<APryorsGameState>();
        if (!Game.HasAuthority() || !State || !State->bCity || State->Block || State->bAlpha ||
            !PryorsMaps::IsCity(Game.GetWorld())) return false;
#if !UE_BUILD_SHIPPING
        const TCHAR* Args=FCommandLine::Get();
        if (FParse::Param(Args,TEXT("PryorsPatrolTest"))) return true;
        // Live city servers also launch unattended. Keep unrelated automated
        // fixtures at their original player count without disabling those servers.
        FString Probe;
        if (FParse::Value(Args,TEXT("PryorsBayProbe="),Probe) || FParse::Param(Args,TEXT("HeistTest")) ||
            (FApp::IsUnattended() && Game.GetNetMode()!=NM_DedicatedServer)) return false;
#endif
        return true;
    }

    bool ClearSpawn(UWorld& World,const FVector& Ground,FVector& Centre)
    {
        FHitResult Floor;
        const FVector Up(0,0,180);
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(PatrolSpawn));
        if (!World.LineTraceSingleByChannel(Floor,Ground+Up,Ground-Up,ECC_Pawn,Query) ||
            Floor.ImpactNormal.Z<.75 || FMath::Abs(Floor.ImpactPoint.Z-Ground.Z)>120.) return false;
        Centre=Floor.ImpactPoint+FVector(0,0,97);
        return !World.OverlapBlockingTestByChannel(Centre,FQuat::Identity,ECC_Pawn,
            FCollisionShape::MakeCapsule(40.f,92.f),Query);
    }

    bool VisibleTo(const APryorsCharacter& Officer,const APryorsCharacter& Suspect)
    {
        const FVector Point=Suspect.GetActorLocation();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PatrolSight),false,&Officer);
        Query.AddIgnoredActor(&Suspect);
        return !Officer.GetWorld()->LineTraceTestByChannel(Officer.GetPawnViewLocation(),Point,ECC_Visibility,Query)
            && Caldera::CanSee(Officer,Point);
    }

    // Look ahead with the walking capsule above step height. The movement
    // component still decides every step, collision, slope and ground contact.
    FVector WalkDirection(APryorsCharacter& Body,const FVector& Goal,const APryorsCharacter* Target,int32& Side)
    {
        const FVector Here=Body.GetActorLocation();
        const FVector Delta=Goal-Here;
        const double Reach=FMath::Min(Delta.Size2D(),210.);
        const FVector Forward=Delta.GetSafeNormal2D();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PatrolStep),false,&Body);
        if (Target) Query.AddIgnoredActor(Target);
        auto* World=Body.GetWorld();
        const auto CanWalk=[&](const FVector& Direction)
        {
            const FVector End=Here+Direction*Reach;
            FHitResult Floor;
            if (!World->LineTraceSingleByChannel(Floor,End+FVector(0,0,45),End-FVector(0,0,165),ECC_Pawn,Query) ||
                Floor.ImpactNormal.Z<.72 || Floor.ImpactPoint.Z>Here.Z-42.) return false;
            const FVector Step(0,0,18);
            return !World->SweepTestByChannel(Here+Step,Floor.ImpactPoint+FVector(0,0,112),FQuat::Identity,
                ECC_Pawn,FCollisionShape::MakeCapsule(41.f,70.f),Query);
        };
        if (CanWalk(Forward)) return Forward;
        for (const int32 Turn : {45,-45,90,-90,125,-125})
        {
            const FVector Direction=Forward.RotateAngleAxis(Turn*Side,FVector::UpVector);
            if (!CanWalk(Direction)) continue;
            if (Turn<0) Side=-Side;
            return Direction;
        }
        return FVector::ZeroVector;
    }
}

bool FPryorsPatrol::FUnit::HasAuthority() const
{
    return Pawn.IsValid() && Pawn->HasAuthority();
}

APryorsCharacter* FPryorsPatrol::Officer(int32 Index) const
{
    return Index>=0 && Index<Count ? Units[Index].Pawn.Get() : nullptr;
}

bool FPryorsPatrol::IsOfficer(const APryorsCharacter& Runner) const
{
    for (const auto& Unit:Units)
        if (Unit.Pawn.Get()==&Runner) return true;
    return false;
}

#if !UE_BUILD_SHIPPING
int32 FPryorsPatrol::Phase(int32 Index) const
{
    return Officer(Index) ? int32(Units[Index].Task) : INDEX_NONE;
}

FVector FPryorsPatrol::Goal(int32 Index) const
{
    return Officer(Index) ? Units[Index].Destination : FVector::ZeroVector;
}
#endif

void FPryorsPatrol::Spawn(APryorsGameMode& Game,int32 Index)
{
    static_assert(UE_ARRAY_COUNT(PortoBeats)==Count && UE_ARRAY_COUNT(MarinaBeats)==Count);
    auto& Unit=Units[Index];
    auto* World=Game.GetWorld();
    const auto& Beat=bPorto ? PortoBeats[Index] : MarinaBeats[Index];
    FVector Centre;
    int32 Start=0;
    while (Start<UE_ARRAY_COUNT(Beat) && !ClearSpawn(*World,Beat[Start]*100.,Centre)) ++Start;
    if (Start==UE_ARRAY_COUNT(Beat)) return;
    const int32 Next=(Start+1)%UE_ARRAY_COUNT(Beat);
    const FRotator Facing(0,(Beat[Next]-Beat[Start]).Rotation().Yaw,0);
    const FTransform Where(Facing,Centre);
    auto* Body=Unit.Pawn.Get();
    if (!Body)
    {
        if (Unit.Identity.IsValid()) Unit.Identity->Destroy();
        Body=World->SpawnActorDeferred<APryorsCharacter>(APryorsCharacter::StaticClass(),Where,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding);
        if (!Body) return;
        auto* State=World->SpawnActor<APryorsPlayerState>();
        if (!State) { Body->Destroy(); return; }
        Body->BotNumber=300+Index;
        State->SetPlayerId(10000+Body->BotNumber);
        State->SetIsABot(true);
        State->SetPlayerName(PryorsCity::Name(PryorsCity::Police));
        State->Profile=PryorsCity::Police;
        Body->bBotEast=State->bEast=true;
        Body->SetPlayerState(State);
        Body->GetCharacterMovement()->bRunPhysicsWithNoController=true;
        Body->FinishSpawning(Where);
    }
    Body->StartLife(Centre,Facing);
    Body->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    Unit=FUnit{};
    Unit.Pawn=Body;
    Unit.Identity=Body->GetPlayerState<APryorsPlayerState>();
    Unit.Stop=Next;
}

bool FPryorsPatrol::Report(APryorsGameMode& Game,const FVector& Point,int32 Site,int32 Suspect)
{
    if (!bEnabled || !Game.HasAuthority() || Point.ContainsNaN() || (Site<0 && Suspect<0)) return false;
    // Route camera and alarm calls for the same site to the same district.
    const FVector Address=Site>=0 && PryorsMaps::HasSite(Game.GetWorld(),Site)
        ? PryorsMaps::Site(Game.GetWorld(),Site,Point).GetLocation() : Point;
    FUnit* Best=nullptr;
    double Closest=MAX_dbl;
    for (int32 I=0;I<Count;++I)
    {
        const auto* Body=Officer(I);
        if (!Body || !Body->OnFootNow()) continue;
        const FVector Station=(bPorto ? PortoBeats[I][0] : MarinaBeats[I][0])*100.;
        const double D=FVector::DistSquared(Address,Site>=0 ? Station : Body->GetActorLocation());
        if (D<Closest) { Closest=D; Best=&Units[I]; }
    }
    const double Now=Game.GetWorld()->GetTimeSeconds();
    if (Best) Best->Dispatch.Record(*Best,Now,Site,Suspect,Point);
    return Best!=nullptr;
}

void FPryorsPatrol::CloseSite(APryorsGameMode& Game,int32 Site)
{
    if (!bEnabled || !Game.HasAuthority()) return;
    for (auto& Unit:Units) Unit.Dispatch.CloseSite(Unit,Game.GetWorld()->GetTimeSeconds(),Site);
}

void FPryorsPatrol::CloseSuspect(APryorsGameMode& Game,int32 Suspect)
{
    if (!bEnabled || !Game.HasAuthority() || Suspect<0) return;
    for (auto& Unit:Units)
    {
        Unit.Dispatch.CloseSuspect(Unit,Game.GetWorld()->GetTimeSeconds(),Suspect);
        if (Unit.Following!=Suspect) continue;
        Unit.Following=INDEX_NONE;
        Unit.SearchUntil=Unit.LookAt=0;
        Unit.Steering=FVector::ZeroVector;
    }
}

void FPryorsPatrol::Decide(APryorsGameMode& Game,int32 Index,double Now)
{
    auto& Unit=Units[Index];
    auto& Body=*Unit.Pawn;
    const FVector Here=Body.GetActorLocation();
    Unit.Dispatch.Step(Unit,Now,true);
    const bool Alert=Unit.ReportUntil>Now;
    APryorsCharacter* Target=nullptr;
    double Best=FMath::Square(3200.);
    bool Nearby=false;
    for (auto It=Game.GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        auto* PC=Cast<APryorsPlayerController>(It->Get());
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Runner) continue;
        const FVector Delta=Runner->GetActorLocation()-Here;
        const double D=Delta.SizeSquared();
        Nearby|=D<FMath::Square(22000.);
        if (D>Best || !PC->bHasBase || Runner->InCustody() || !Runner->Present() || Runner->Swimming() ||
            (!Runner->StandingOnFoot() && !Runner->Downed())) continue;
        const auto* State=Runner->GetPlayerState<APryorsPlayerState>();
        if (!State || State->Profile!=PryorsCity::Thief || State->bReturning) continue;
        if (!State->IsWanted() && !Runner->Surrendered() &&
            !(Runner->Downed() && Unit.Dispatch.Identified(State->GetPlayerId(),Now))) continue;
        if (!Alert && Unit.Following!=State->GetPlayerId() && D>FMath::Square(350.) &&
            FVector::DotProduct(Delta.GetSafeNormal2D(),Body.GetActorForwardVector())<.5) continue;
        if (!VisibleTo(Body,*Runner)) continue;
        Best=D;
        Target=Runner;
    }
    // Authoritative animated hit volumes must stay current within firearm range.
    Body.GetMesh()->VisibilityBasedAnimTickOption=Nearby ? EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones
        : EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
    Unit.LookAt=Now+(Target ? .1 : Alert || Nearby ? .2 : .5);
    if (Target)
    {
        Unit.Following=Target->GetPlayerState()->GetPlayerId();
        Unit.LastSeen=Target->GetActorLocation();
        Unit.SearchUntil=Now+5.;
        Unit.Task=ETask::Pursuit;
        Unit.Destination=Unit.LastSeen;
        if (Best<=FMath::Square(210.))
        {
            Unit.Steering=FVector::ZeroVector;
            Game.CityAction(&Body,0,Target);
            if (Target->InCustody() || Target->Out()) CloseSuspect(Game,Unit.Following);
            return;
        }
    }
    else if (Unit.SearchUntil>Now)
    {
        Unit.Task=ETask::Search;
        Unit.Destination=Unit.LastSeen;
    }
    else
    {
        Unit.Following=INDEX_NONE;
        if (Alert)
        {
            Unit.Task=ETask::Report;
            Unit.Destination=Unit.Report;
        }
        else
        {
            Unit.Task=ETask::Round;
            const auto& Beat=bPorto ? PortoBeats[Index] : MarinaBeats[Index];
            if (FVector::DistSquared2D(Here,Beat[Unit.Stop]*100.)<FMath::Square(105.))
                Unit.Stop=(Unit.Stop+1)%UE_ARRAY_COUNT(Beat);
            Unit.Destination=Beat[Unit.Stop]*100.;
        }
    }
    Body.GetCharacterMovement()->MaxWalkSpeed=PryorsFps::Pace(Unit.Task==ETask::Round ? 2 : 1);
    Unit.Steering=FVector::DistSquared2D(Here,Unit.Destination)<FMath::Square(90.)
        ? FVector::ZeroVector : WalkDirection(Body,Unit.Destination,Target,Unit.Side);
}

void FPryorsPatrol::Tick(APryorsGameMode& Game,float Dt)
{
    if (!bStarted)
    {
        bStarted=true;
        bEnabled=PatrolEnabled(Game);
        bPorto=PryorsMaps::IsTwin(Game.GetWorld());
    }
    if (!bEnabled || !Game.HasAuthority()) return;
    const double Now=Game.GetWorld()->GetTimeSeconds();
    int32 Active=0;
    for (int32 I=0;I<Count;++I)
    {
        auto& Unit=Units[I];
        auto* Body=Officer(I);
        if ((!Body || (Body->Out() && Body->ReturnAt<=Body->Clock())) && Now>=NextSpawn && Now>=Unit.RetryAt)
        {
            Unit.RetryAt=Now+2.;
            Spawn(Game,I);
            Body=Officer(I);
            if (Body && !Body->Out()) NextSpawn=Now+.25;
        }
        if (!Body) continue;
        ++Active;
        if (!Body->OnFootNow() || Body->BlindUntil>Body->Clock() || Body->Swimming())
        {
            Unit.Steering=FVector::ZeroVector;
            Unit.LookAt=0;
            continue;
        }
        if (Now>=Unit.LookAt) Decide(Game,I,Now);
        if (Unit.Steering.IsNearlyZero()) continue;
        const FRotator Turn=FMath::RInterpConstantTo(Body->GetActorRotation(),Unit.Steering.Rotation(),Dt,420.f);
        Body->SetActorRotation(Turn);
        if (FVector::DotProduct(Body->GetActorForwardVector(),Unit.Steering)>.5)
            Body->AddMovementInput(Unit.Steering,1.f,true);
    }
    Game.GetGameState<APryorsGameState>()->BotCount=Active;
}
