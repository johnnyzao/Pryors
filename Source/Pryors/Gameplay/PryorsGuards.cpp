#include "PryorsGuards.h"

#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsCaldera.h"
#include "PryorsCharacter.h"
#include "PryorsFpsRules.h"
#include "PryorsPlayerState.h"
#include "PryorsRaidRules.h"
#include "PryorsRules.h"
#include "PryorsTrade.h"

void FPryorsGuards::Begin(int32 Phase,const FTransform& Plot,bool bHome)
{
    Clear();
    Kind=Phase;
    Frame=Plot;
    Doors=bHome ? MAX_uint32 : 0;
    Ground.Build(Kind,Doors);
    Whole.Build(Kind,MAX_uint32);
    Approach.Reset();
    Clue=FVector2D(-19.4,-4);
    Told=0;
    List.SetNum(PryorsGuardRules::Posts(Kind));
}

void FPryorsGuards::Clear()
{
    for (auto& Guard : List) Sleep(Guard);
    List.Reset();
}

int32 FPryorsGuards::Down() const
{
    int32 Total=0;
    for (const auto& Guard : List) Total+=Guard.bDown && !Guard.bOwner;
    return Total;
}

bool FPryorsGuards::OwnerDown() const { return List.ContainsByPredicate([](const FGuard& Guard) { return Guard.bOwner && Guard.bDown; }); }

void FPryorsGuards::Arrive(UWorld& World,const FVector& At,const FVector& Facing,const TArray<FVector2D>& Walk)
{
    Approach=Walk;
    Approach.Add(PryorsGuardRules::GateOut(Kind));
    Approach.Add(PryorsGuardRules::GateIn(Kind));
    const int32 Index=List.AddDefaulted();
    List[Index].bOwner=true;
    Spawn(World,Index,Frame.TransformPosition((At+FVector(0,0,.3))*100),FRotator(0,Frame.TransformVectorNoScale(Facing).Rotation().Yaw,0));
}

FVector2D FPryorsGuards::Metres(const FVector& At) const { return FVector2D(Frame.InverseTransformPosition(At)/100); }

void FPryorsGuards::Sleep(FGuard& Guard)
{
    if (auto* Body=Guard.Body.Get())
    {
        if (!Guard.bDown) { Guard.Health=Body->HP; Guard.Armor=Body->Armor; }
        auto* State=Body->GetPlayerState();
        Body->Destroy();
        if (State) State->Destroy();
    }
    const FGuard Old=Guard;
    Guard=FGuard();
    Guard.Health=Old.Health;
    Guard.Armor=Old.Armor;
    Guard.Plates=Old.Plates;
    Guard.bDown=Old.bDown;
    Guard.Stop=Old.Stop;
}

void FPryorsGuards::Wake(UWorld& World,int32 Index)
{
    auto& Guard=List[Index];
    const auto Round=PryorsGuardRules::Round(Kind,Index);
    const FVector2D At=Ground.At(Ground.Nearest(Round[Guard.Stop%Round.Num()])),Next=PryorsGuardRules::Watch(Kind,Index);
    const FVector Feet=Frame.TransformPosition(FVector(At,.05)*100);
    const FRotator Facing(0,Frame.TransformVectorNoScale(FVector(Next-At,0)).Rotation().Yaw,0);
    Spawn(World,Index,Feet,Facing);
}

void FPryorsGuards::Spawn(UWorld& World,int32 Index,const FVector& Feet,const FRotator& Facing)
{
    auto& Guard=List[Index];
    const FTransform Where(Facing,Feet+FVector(0,0,96));
    auto* Body=World.SpawnActorDeferred<APryorsCharacter>(APryorsCharacter::StaticClass(),Where,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (!Body) return;
    auto* State=World.SpawnActor<APryorsPlayerState>();
    if (!State) { Body->Destroy(); return; }
    // Clear of the numbers of the practice bots.
    Body->BotNumber=200+Index;
    State->SetPlayerId(10000+Body->BotNumber);
    State->SetIsABot(true);
    State->SetPlayerName(Guard.bOwner ? TEXT("Owner") : TEXT("Guard"));
    Body->bBotEast=State->bEast=true;
    Body->SetPlayerState(State);
    auto* Movement=Body->GetCharacterMovement();
    Movement->bRunPhysicsWithNoController=true;
    Movement->MaxWalkSpeed=PryorsGuardRules::Stroll;
    Body->FinishSpawning(Where);
    Body->StartLife(Where.GetLocation(),Facing);
    // The owner has the simple pistol, and the guards the weapon of their post.
    Body->bCompact=Guard.bOwner;
    if (!Guard.bOwner) Body->PrimaryDesign=PryorsGuardRules::Weapon(Index);
    Body->RefreshPractice();
    Body->HP=Guard.Health;
    // A vest with every plate, like anybody else in the world.
    Body->SetPlateVest(PryorsTrade::Harbor,true);
    Body->Armor=FMath::Min(Guard.Armor,PryorsRules::PlateCapacity(Body->PlateVest));
    Movement->SetMovementMode(MOVE_Walking);
    Guard.Body=Body;
    Guard.HurtAt=Body->HurtAt;
}

bool FPryorsGuards::Fell(APryorsCharacter& Body)
{
    for (auto& Guard : List)
    {
        if (Guard.Body.Get()!=&Body) continue;
        Guard.bDown=true;
        Guard.Health=0;
        Body.ReloadUntil=Body.EquipUntil=0;
        Body.Consuming=0;
        Body.ConsumeStart=Body.ConsumeEnd=0;
        Body.bAimPose=false;
        // Nobody returns during a raid. The body goes away with the plot.
        Body.ReturnAt=Body.Clock()+1e6;
        return true;
    }
    return false;
}

void FPryorsGuards::Tick(UWorld& World,PryorsRaidRules::FRaid& Raid,APryorsCharacter& Raider,bool bHidden,float Dt)
{
    using namespace PryorsGuardRules;
    const FVector2D At=Metres(Raider.GetActorLocation());
    const double Away=bHidden ? 0 : Outside(Kind,At);
    const bool bAwake=Raid.GateOpen() || Away<=Awake;
    if (Raid.Doors!=Doors)
    {
        Doors=Raid.Doors;
        Ground.Build(Kind,Doors);
        for (auto& Guard : List) Guard.Way.Reset();
    }
    // One at a time, so that nothing stops when a raider arrives.
    for (int32 I=0;I<List.Num();++I)
    {
        auto& Guard=List[I];
        if (Guard.bOwner) continue;
        if (bAwake && !Guard.bDown && !Guard.Body.IsValid() && Raid.Now>=NextWake) { Wake(World,I); NextWake=Raid.Now+.2; }
        // A few metres more before they go, so that nobody flickers at the edge.
        else if (!Raid.GateOpen() && Away>Awake+5 && Guard.Body.IsValid()) Sleep(Guard);
    }
    if (const int32 Sent=Raid.Sent(); Sent!=Told)
    {
        Told=Sent;
        const auto Mouth=PryorsNeighbourhoodPlan::DoorsOf(PryorsNeighbourhoodPlan::Home[Kind]);
        Clue=bHidden ? FVector2D(Mouth.X,Mouth.Y+1.5) : At;
    }
    // A shot of the raider, once for each one.
    const double Age=Raider.ShotAge();
    const bool bShot=Age<.3 && Age<ShotAge;
    ShotAge=Age;
    for (auto& Guard : List)
    {
        auto* Body=Guard.Body.Get();
        if (!Body) continue;
        // Until the gate opens there is no raid: guards ignore the street and nothing hurts them.
        // Whoever is already inside the plot is no passer-by.
        const bool bWaits=!Guard.bOwner && !Raid.GateOpen() && !bHidden && Outside(Kind,At)>0;
        if (!Guard.bOwner) Body->ShieldUntil=bWaits ? Body->Clock()+1 : 0;
        if (bWaits) Guard.HurtAt=Body->HurtAt;
        // Hurt from anywhere warns the owner, even with the last bullet.
        if (Body->HurtAt>Guard.HurtAt)
        {
            Guard.HurtAt=Body->HurtAt;
            if (!Guard.bOwner) Raid.Warn(TEXT("A guard was hit"),TEXT("In the yard"),0,false,true,true);
            const bool bStart=!Guard.bFight;
            if (bStart) Guard.FireAt=Raid.Now+FirstShot;
            Guard.bFight=true;
            Guard.SeenAt=Guard.KnownAt=Raid.Now;
            Guard.Last=At;
            // Hit behind cover: it covers nothing. Otherwise down again sooner.
            if (Guard.Step==FGuard::EStep::Hide) Guard.CoverAt=0,Guard.Step=FGuard::EStep::Open;
            else if (Guard.Step==FGuard::EStep::Peek) Guard.StepUntil=FMath::Min(Guard.StepUntil,Raid.Now+.35);
            Tell(Guard,Raid.Now,bStart);
        }
        if (Guard.bDown) continue;
        if (bShot && !bWaits && !bHidden && FVector2D::Distance(Metres(Body->GetActorLocation()),At)<=(Guard.bOwner ? OwnerHearing : Hearing)) { Guard.HeardAt=Raid.Now; Guard.Goal=At; }
        Think(World,Raid,Raider,Guard,bHidden,Dt);
    }
}

void FPryorsGuards::Think(UWorld& World,PryorsRaidRules::FRaid& Raid,APryorsCharacter& Raider,FGuard& Guard,bool bHidden,float Dt)
{
    using namespace PryorsGuardRules;
    auto& Body=*Guard.Body;
    if (!Body.OnFootNow()) return;
    const double Now=Raid.Now;
    const FVector Here=Body.GetActorLocation(),There=Raider.GetActorLocation();
    const FVector2D Mine=Metres(Here),Theirs=Metres(There);
    const bool bBlind=Body.BlindUntil>Body.Clock();
    if (Now>=Guard.LookAt)
    {
        const double Gap=.1;
        Guard.LookAt=Now+Gap;
        // Whoever is still outside a shut gate is a passer-by.
        const bool bIn=Guard.bOwner || Raid.GateOpen() || Outside(Kind,Theirs)<=0;
        Guard.bSees=false;
        if (!bHidden && !bBlind && bIn && Raider.OnFootNow() &&
            InView(Mine,FVector2D(Frame.InverseTransformVectorNoScale(Body.GetActorForwardVector())).GetSafeNormal(),Theirs,Guard.bFight,Guard.bFight ? FightSight : Guard.bOwner ? OwnerSight : Sight))
        {
            // The chest, or else the head over what hides it.
            for (const FVector& Part : {There,Raider.ShotOrigin()})
            {
                FHitResult Hit;
                World.LineTraceSingleByChannel(Hit,Body.ShotOrigin(),Part,ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(PryorsGuardSight),false,&Body));
                Guard.bSees=(!Hit.bBlockingHit || Hit.GetActor()==&Raider) && Caldera::CanSee(Body,Part);
                if (Guard.bSees) break;
            }
        }
        if (Guard.bSees)
        {
            Guard.Doubt+=Gap/Doubt(FVector2D::Distance(Mine,Theirs),Raider.bIsCrouched);
            if (Now-Guard.SeenAt>1) Guard.TrackAt=Now;
            Guard.Last=Theirs;
            Guard.SeenAt=Guard.KnownAt=Now;
            const bool bStart=!Guard.bFight && Guard.Doubt>=1;
            if (Guard.bFight || bStart) Tell(Guard,Now,bStart);
            if (bStart)
            {
                Guard.bFight=true;
                Guard.FireAt=Now+FirstShot;
                Guard.Way.Reset();
                if (!Guard.bOwner) Raid.Warn(TEXT("A guard found somebody"),TEXT("In the yard"),0,false,true,true);
            }
        }
        else Guard.Doubt=FMath::Max(0.,Guard.Doubt-Gap/2);
    }
    if (Guard.bFight && Now-Guard.KnownAt>Forget) Calm(Guard);

    if (bBlind) return;
    if (Guard.bOwner) Unlock(Raid,Guard);
    if (Guard.bFight) { Fight(World,Raider,Guard,Now,Dt); return; }
    // Somebody is there, but who? Stop and look.
    if (Guard.bSees && Guard.Doubt>.25)
    {
        Body.SetActorRotation(FMath::RInterpConstantTo(Body.GetActorRotation(),FRotator(0,(There-Here).Rotation().Yaw,0),Dt,200));
        return;
    }
    if (Now-Guard.HeardAt<Forget) { Walk(Guard,Guard.Goal,Rush*.7f,Now,true); return; }
    if (Guard.bOwner) { Search(Raid,Guard,bHidden,Dt); return; }
    Stroll(Guard,Now);
}

void FPryorsGuards::Tell(const FGuard& From,double Now,bool bStart)
{
    using namespace PryorsGuardRules;
    const FVector2D Mine=Metres(From.Body->GetActorLocation());
    for (auto& Other : List)
    {
        if (&Other==&From || Other.bDown || !Other.Body.IsValid() || FVector2D::Distance(Metres(Other.Body->GetActorLocation()),Mine)>Call) continue;
        if (!Other.bFight)
        {
            if (!bStart) continue;
            Other.bFight=true;
            Other.FireAt=Now+FirstShot+FMath::FRandRange(.4,1.);
            Other.SeenAt=Now;
            Other.Way.Reset();
        }
        Other.Last=From.Last;
        Other.KnownAt=Now;
    }
}

void FPryorsGuards::Calm(FGuard& Guard)
{
    auto& Body=*Guard.Body;
    Guard.bFight=false;
    Guard.Doubt=Guard.CoverAt=0;
    Guard.Burst=0;
    Guard.Step=FGuard::EStep::Open;
    Guard.Way.Reset();
    Body.bAimPose=false;
    Body.UnCrouch();
    if (Body.Ammo()<Body.Capacity()) Body.ServerReload_Implementation();
}

// The nearest place that hides a crouched body and lets it shoot, over the top or from one side.
bool FPryorsGuards::TakeCover(UWorld& World,const APryorsCharacter& Raider,FGuard& Guard,double Now)
{
    using namespace PryorsGuardRules;
    Guard.CoverAt=Now+FMath::FRandRange(1.8,2.6);
    const auto& Floor=Guard.bOwner ? Whole : Ground;
    const FVector2D Mine=Metres(Guard.Body->GetActorLocation());
    if (Outside(Kind,Mine)>0) return false;
    TArray<FVector2D> Taken;
    FCollisionQueryParams Skip(SCENE_QUERY_STAT(PryorsGuardCover),false,&Raider);
    for (const auto& Other : List)
    {
        if (!Other.Body.IsValid()) continue;
        Skip.AddIgnoredActor(Other.Body.Get());
        if (&Other!=&Guard && !Other.bDown) Taken.Add(Other.Step==FGuard::EStep::Open ? Metres(Other.Body->GetActorLocation()) : Other.Cover);
    }
    // Where the raider is believed to be, never where they really are.
    const FVector Eye=Frame.TransformPosition(FVector(Guard.Last,1.5)*100);
    const auto Clear=[&](const FVector2D& From,double High) { return !World.LineTraceTestByChannel(Frame.TransformPosition(FVector(From,High)*100),Eye,ECC_Visibility,Skip); };
    for (const FVector2D& At : Floor.Shelter(Mine,Guard.Last,Taken))
    {
        if (Clear(At,.65)) continue;
        bool bLow=Clear(At,1.5),bGood=bLow;
        FVector2D Peek=At;
        const FVector2D Way=(Guard.Last-At).GetSafeNormal(),Across(-Way.Y,Way.X);
        for (double Step : {1.,-1.,1.6,-1.6})
        {
            if (bGood) break;
            Peek=At+Across*Step;
            bGood=Floor.Straight(At,Peek) && Clear(Peek,1.5);
        }
        if (!bGood) continue;
        const auto Path=Floor.Way(Mine,At);
        // Behind a shut door: the way ends before it.
        if (FVector2D::Distance(Path.IsEmpty() ? Mine : Path.Last(),At)>1) continue;
        double Long=0;
        FVector2D From=Mine;
        for (const auto& Corner : Path) { Long+=FVector2D::Distance(From,Corner); From=Corner; }
        if (Long>CoverNear*1.7) continue;
        Guard.Cover=At;
        Guard.Peek=Peek;
        Guard.bLow=bLow;
        Guard.Step=FGuard::EStep::Run;
        Guard.StepUntil=Now+4.5;
        Guard.Way.Reset();
        return true;
    }
    return false;
}

void FPryorsGuards::Shoot(const APryorsCharacter& Raider,FGuard& Guard,double Now)
{
    using namespace PryorsGuardRules;
    auto& Body=*Guard.Body;
    if (Now<Guard.FireAt || Body.ReloadUntil>0) return;
    if (!Body.Ammo()) { Body.ServerReload_Implementation(); return; }
    if (Guard.Burst<=0)
    {
        // Never all at once.
        int32 Busy=0;
        for (const auto& Other : List) Busy+=&Other!=&Guard && !Other.bDown && Now-Other.ShotAt<.45;
        if (Busy>=Shooters) { Guard.FireAt=Now+.2; return; }
        Guard.Burst=Body.bCompact ? FMath::RandRange(1,2) : FMath::RandRange(3,5);
    }
    // The body turns before it shoots.
    const FVector From=Body.ShotOrigin();
    FVector Target=Raider.GetActorLocation()+FVector(0,0,18);
    if (FHitResult Hit; Body.GetWorld()->LineTraceSingleByChannel(Hit,From,Target,ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(PryorsGuardAim),false,&Body)) && Hit.GetActor()!=&Raider) Target=Raider.ShotOrigin();
    const FVector Way=(Target-From).GetSafeNormal();
    if (FVector::DotProduct(Way.GetSafeNormal2D(),Body.GetActorForwardVector())<.9) return;
    const double Wide=PryorsGuardRules::Spread(Now-Guard.TrackAt,Raider.GetVelocity().Size2D(),Body.GetVelocity().Size2D()>80);
    Body.AimBot=FMath::VRandCone(Way,FMath::DegreesToRadians(Wide));
    Body.ServerAttempt_Implementation();
    Guard.ShotAt=Now;
    --Guard.Burst;
    const double Beat=PryorsFps::Patterns[Body.DesignIndex()].Interval;
    Guard.FireAt=Now+(Guard.Burst>0 ? FMath::Max(Beat*1.05,.09) : FMath::FRandRange(.5,.95));
}

void FPryorsGuards::Fight(UWorld& World,const APryorsCharacter& Raider,FGuard& Guard,double Now,float Dt)
{
    using namespace PryorsGuardRules;
    using E=FGuard::EStep;
    auto& Body=*Guard.Body;
    const FVector2D Mine=Metres(Body.GetActorLocation());
    const auto Face=[&]
    {
        const FVector Way=Guard.bSees ? Raider.GetActorLocation()-Body.GetActorLocation() : Frame.TransformVectorNoScale(FVector(Guard.Last-Mine,0));
        Body.SetActorRotation(FMath::RInterpConstantTo(Body.GetActorRotation(),FRotator(0,Way.Rotation().Yaw,0),Dt,540));
    };
    // A plate going in: the hands do nothing else, and a hit stops it.
    if (Guard.PlateUntil>0)
    {
        const bool bDone=Now>=Guard.PlateUntil,bHit=Body.Clock()-Body.HurtAt<.2;
        if (!bDone && !bHit) { Face(); return; }
        Guard.PlateUntil=0;
        Body.Consuming=0;
        Body.ConsumeStart=Body.ConsumeEnd=0;
        if (bDone) { --Guard.Plates; Body.ApplyArmorPlate(); }
        Body.ForceNetUpdate();
    }
    Body.bAimPose=Guard.bSees && Guard.Step!=E::Run && Body.ReloadUntil<=0;
    if (Guard.Step==E::Open && Now>=Guard.CoverAt) TakeCover(World,Raider,Guard,Now);
    switch (Guard.Step)
    {
    case E::Run:
        Body.UnCrouch();
        if (FVector2D::Distance(Mine,Guard.Cover)<.6 || Now>=Guard.StepUntil)
        {
            const bool bThere=Now<Guard.StepUntil;
            Guard.Step=bThere ? E::Hide : E::Open;
            Guard.StepUntil=Now+FMath::FRandRange(.3,.8);
            // Something was in the way: a while without cover, before trying again.
            if (!bThere) Guard.CoverAt=Now+4;
            Guard.Way.Reset();
            return;
        }
        // Shooting on the way when the raider is close.
        if (Guard.bSees && FVector2D::Distance(Mine,Guard.Last)<14)
        {
            Face();
            Walk(Guard,Guard.Cover,Strafe*1.25f,Now,false);
            Shoot(Raider,Guard,Now);
        }
        else Walk(Guard,Guard.Cover,Rush,Now,true);
        return;
    case E::Hide:
        Body.Crouch();
        Face();
        // Back from the side step.
        if (FVector2D::Distance(Mine,Guard.Cover)>.4) Walk(Guard,Guard.Cover,Strafe,Now,false);
        if (Body.Ammo()*2<Body.Capacity()) Body.ServerReload_Implementation();
        if (Body.ReloadUntil>0) return;
        if (Guard.Plates>0 && Body.Armor<=50 && !Guard.bSees && Body.Clock()-Body.HurtAt>1.2)
        {
            Guard.PlateUntil=Now+PryorsRules::PlateSeconds;
            Body.Consuming=PryorsTrade::Plate;
            Body.ConsumeStart=Body.Clock();
            Body.ConsumeEnd=Body.ConsumeStart+PryorsRules::PlateSeconds;
            Body.ForceNetUpdate();
            return;
        }
        if (Now<Guard.StepUntil) return;
        // Seen by nobody for a while: go and look, one after the other, instead of waiting for ever.
        if (Now-Guard.SeenAt>4+3*int32(&Guard-List.GetData())) { Guard.Step=E::Open; Guard.CoverAt=Now+3; Guard.Way.Reset(); return; }
        Guard.Step=E::Peek;
        Guard.StepUntil=Now+FMath::FRandRange(1.6,2.8);
        Guard.FireAt=FMath::Max(Guard.FireAt,Now+.3);
        return;
    case E::Peek:
        Body.UnCrouch();
        Face();
        if (!Guard.bLow && FVector2D::Distance(Mine,Guard.Peek)>.4) Walk(Guard,Guard.Peek,Strafe,Now,false);
        if (Guard.bSees) Shoot(Raider,Guard,Now);
        if (Now<Guard.StepUntil && Body.Ammo()) return;
        // The raider went round it, or away: another place.
        if (Now>=Guard.CoverAt+3 && (Guard.bSees ? FVector2D::Distance(Mine,Guard.Last)<CoverClose : Now-Guard.SeenAt>6)) { Guard.Step=E::Open; Guard.CoverAt=0; Guard.Way.Reset(); return; }
        Guard.Step=E::Hide;
        Guard.StepUntil=Now+FMath::FRandRange(.7,1.5);
        return;
    default: break;
    }
    Body.UnCrouch();
    if (!Guard.bSees)
    {
        // Each one from another side.
        const FVector2D Way=(Guard.Last-Mine).GetSafeNormal(),Across(-Way.Y,Way.X);
        const double Far=FVector2D::Distance(Mine,Guard.Last);
        const FVector2D Goal=Far>8 ? Guard.Last+Across*(int32(&Guard-List.GetData())%2 ? 4. : -4.) : Guard.Last;
        if (Far<1.2) Body.AddActorWorldRotation(FRotator(0,Dt*110*Guard.Side,0));
        else Walk(Guard,Goal,Rush,Now,true);
        // As near as the shut doors allow: waiting there, ready.
        if (Guard.Way.IsEmpty() && Far>=1.2) Face();
        return;
    }
    Face();
    if (Now>=Guard.SideUntil)
    {
        Guard.SideUntil=Now+FMath::FRandRange(.7,1.3);
        Guard.Side=-Guard.Side;
        Guard.Way.Reset();
    }
    const FVector2D Way=(Guard.Last-Mine).GetSafeNormal(),Across(-Way.Y,Way.X);
    const double Far=FVector2D::Distance(Mine,Guard.Last);
    Walk(Guard,Mine+Across*(Guard.Side*2.)+Way*(Far>16 ? 1.5 : Far<6 ? -1.5 : 0.),Strafe,Now,false);
    Shoot(Raider,Guard,Now);
}

void FPryorsGuards::Patrol(UWorld& World,uint32 Posts,double Now,uint32 OpenDoors)
{
    if (Doors!=OpenDoors)
    {
        Doors=OpenDoors;
        Ground.Build(Kind,Doors);
        for (auto& Guard : List) Guard.Way.Reset();
    }
    for (int32 I=0;I<List.Num();++I)
    {
        auto& Guard=List[I];
        const bool bHere=Posts>>I&1;
        if (!bHere) { if (Guard.Body.IsValid()) Sleep(Guard); continue; }
        if (!Guard.Body.IsValid())
        {
            if (Now<NextWake) continue;
            Wake(World,I);
            NextWake=Now+.2;
        }
        else if (Guard.Body->OnFootNow()) Stroll(Guard,Now);
    }
}

void FPryorsGuards::Stroll(FGuard& Guard,double Now)
{
    using namespace PryorsGuardRules;
    if (Now<Guard.RestUntil)
    {
        // At the post, looking slowly from side to side over what it watches.
        auto& Body=*Guard.Body;
        const int32 Index=int32(&Guard-List.GetData());
        const FVector Way=Frame.TransformVectorNoScale(FVector(Watch(Kind,Index)-Metres(Body.GetActorLocation()),0));
        const FRotator Look(0,Way.Rotation().Yaw+38*FMath::Sin(Now*.7+Index*2),0);
        Body.SetActorRotation(FMath::RInterpConstantTo(Body.GetActorRotation(),Look,Body.GetWorld()->GetDeltaSeconds(),120));
        return;
    }
    const FVector2D Mine=Metres(Guard.Body->GetActorLocation());
    const auto Round=PryorsGuardRules::Round(Kind,int32(&Guard-List.GetData()));
    const FVector2D Post=Ground.At(Ground.Nearest(Round[Guard.Stop%Round.Num()]));
    if (FVector2D::Distance(Mine,Post)<.7)
    {
        Guard.Stop=(Guard.Stop+1)%Round.Num();
        Guard.RestUntil=Now+Rest;
        Guard.Way.Reset();
        return;
    }
    Walk(Guard,Post,PryorsGuardRules::Stroll,Now,true);
}

void FPryorsGuards::Search(PryorsRaidRules::FRaid& Raid,FGuard& Guard,bool bHidden,float Dt)
{
    using namespace PryorsGuardRules;
    auto& Body=*Guard.Body;
    const auto& H=PryorsNeighbourhoodPlan::Home[Kind];
    const FVector2D Mine=Metres(Body.GetActorLocation());
    if (bHidden && (Raid.bHatch || Raid.bGrate) && Approach.IsEmpty())
    {
        // Somebody is under the ground: wait beside an open way out, looking at it. There are two, and only one owner.
        const auto Hole=Raid.bHatch ? PryorsNeighbourhoodPlan::DoorsOf(H) : H.Grate;
        const FVector2D Mouth(Hole.X,Hole.Y),Step=Mouth+(Raid.bHatch ? FVector2D(0,2) : FVector2D(-1.5,0));
        FVector2D Wait=Whole.At(Whole.Nearest(Step));
        for (int32 I=0;I<8;++I)
        {
            const FVector2D Try=Step+FVector2D(-3.5,0).GetRotated(I*45);
            if (Whole.Straight(Whole.At(Whole.Nearest(Step)),Try)) { Wait=Try; break; }
        }
        if (FVector2D::Distance(Mine,Wait)>1) { Walk(Guard,Wait,Rush,Raid.Now,true); return; }
        const double Yaw=Frame.TransformVectorNoScale(FVector(Mouth-Mine,0)).Rotation().Yaw;
        Body.SetActorRotation(FMath::RInterpConstantTo(Body.GetActorRotation(),FRotator(0,Yaw,0),Dt,300));
        return;
    }
    if (Raid.Now<Guard.RestUntil) return;
    // First where the last warning came from, then every place worth a look.
    const auto Entry=PryorsNeighbourhoodPlan::DoorsOf(H);
    const FVector2D Stops[]={Clue,{Entry.X,Entry.Y+2},H.Data ? FVector2D(H.Data->Stops[0].X,H.Data->Stops[0].Y) : FVector2D(-22,-9.4-H.Back),{H.Grate.X-2,H.Grate.Y},
        H.Data ? FVector2D(H.Data->Stops[1].X,H.Data->Stops[1].Y) : FVector2D(6.5,23)};
    const FVector2D Goal=Whole.At(Whole.Nearest(Stops[Guard.Stop%UE_ARRAY_COUNT(Stops)]));
    if (FVector2D::Distance(Mine,Goal)<1)
    {
        ++Guard.Stop;
        Guard.RestUntil=Raid.Now+1.5;
        Guard.Way.Reset();
        return;
    }
    Walk(Guard,Goal,Rush,Raid.Now,true);
}

void FPryorsGuards::Unlock(PryorsRaidRules::FRaid& Raid,const FGuard& Guard) const
{
    using namespace PryorsNeighbourhoodPlan;
    if (Guard.Way.IsEmpty()) return;
    const FVector2D Mine=Metres(Guard.Body->GetActorLocation()),Next=Mine+(Guard.Way[0]-Mine).GetSafeNormal();
    FDoorway Doorway[MostDoors];
    const int32 Total=Doorways(Kind,Doorway);
    for (int32 I=0;I<Total;++I) if (FVector2D::Distance(Next,FVector2D(Doorway[I].X,Doorway[I].Y))<FMath::Max(1.,Doorway[I].Wide/2)) Raid.Doors|=1u<<I;
}

void FPryorsGuards::Walk(FGuard& Guard,const FVector2D& To,float Pace,double Now,bool bTurn)
{
    using namespace PryorsGuardRules;
    auto& Body=*Guard.Body;
    const FVector2D Mine=Metres(Body.GetActorLocation());
    if (Guard.bOwner)
    {
        // The squares end at the walls. Outside, straight on: along the lane, or to a raider who is out there too.
        const double Edge=PryorsNeighbourhoodPlan::Home[Kind].Deep/2-1;
        const bool bOut=Mine.Y>Edge,bThere=Outside(Kind,To)>0;
        if (!bOut) Approach.Reset();
        while (Approach.Num()>1 && FVector2D::Distance(Mine,Approach[0])<1) Approach.RemoveAt(0);
        if (bOut || (bThere && FVector2D::Distance(Mine,GateIn(Kind))<1.2))
        {
            const FVector2D Next=bThere ? (bOut ? To : GateOut(Kind)) : !Approach.IsEmpty() ? Approach[0] : FMath::Abs(Mine.X)>1.5 && Mine.Y>Edge+3 ? GateOut(Kind) : GateIn(Kind);
            const FVector Dir=Frame.TransformVectorNoScale(FVector(Next-Mine,0)).GetSafeNormal2D();
            Body.GetCharacterMovement()->MaxWalkSpeed=Pace;
            if (bTurn) Body.SetActorRotation(FMath::RInterpConstantTo(Body.GetActorRotation(),FRotator(0,Dir.Rotation().Yaw,0),Body.GetWorld()->GetDeltaSeconds(),540));
            Body.AddMovementInput(Dir,1,true);
            Guard.Way.Reset();
            return;
        }
        if (bThere) { Walk(Guard,GateIn(Kind),Pace,Now,bTurn); return; }
    }
    const auto& Floor=Guard.bOwner ? Whole : Ground;
    if (Guard.Way.IsEmpty() || Now>=Guard.WayAt)
    {
        if (FVector2D::Distance(Mine,Floor.At(Floor.Nearest(To)))<.7) return;
        Guard.Way=Floor.Way(Mine,To);
        Guard.WayAt=Now+1.5;
    }
    while (!Guard.Way.IsEmpty() && FVector2D::Distance(Mine,Guard.Way[0])<.35) Guard.Way.RemoveAt(0);
    if (Guard.Way.IsEmpty()) return;
    const FVector Way=Frame.TransformVectorNoScale(FVector(Guard.Way[0]-Mine,0)).GetSafeNormal2D();
    Body.GetCharacterMovement()->MaxWalkSpeed=Pace;
    if (bTurn) Body.SetActorRotation(FMath::RInterpConstantTo(Body.GetActorRotation(),FRotator(0,Way.Rotation().Yaw,0),Body.GetWorld()->GetDeltaSeconds(),Pace>200 ? 540 : 200));
    Body.AddMovementInput(Way,1,true);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsGuardsTest,"Pryors.Home.Guards",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsGuardsTest::RunTest(const FString&)
{
    using namespace PryorsGuardRules;
    using namespace PryorsNeighbourhoodPlan;
    for (int32 Phase=0;Phase<Homes;++Phase)
    {
        TestEqual(TEXT("One, two and three posts"),Posts(Phase),FMath::Min(Phase+1,3));
        FGround Plot;
        // The guards of the owner also walk through open doors.
        Plot.Build(Phase,Phase==Owner ? MAX_uint32 : 0);
        for (int32 I=0;I<Posts(Phase);++I)
        {
            const auto Stops=Round(Phase,I);
            for (int32 K=0;K<Stops.Num();++K)
            {
                const FVector2D From=Plot.At(Plot.Nearest(Stops[K])),To=Plot.At(Plot.Nearest(Stops[(K+1)%Stops.Num()]));
                const FString Which=FString::Printf(TEXT(" phase %d guard %d stop %d"),Phase+1,I,K);
                TestTrue(*(TEXT("Room to stand")+Which),FVector2D::Distance(From,Stops[K])<1);
                const auto Path=Plot.Way(From,To);
                TestTrue(*(TEXT("The round can be walked")+Which),!Path.IsEmpty() && FVector2D::Distance(Path.Last(),To)<.1);
                FVector2D Here=From;
                bool bFree=true;
                for (const auto& Corner : Path) { bFree&=Plot.Straight(Here,Corner) && Outside(Phase,Corner)<=0; Here=Corner; }
                TestTrue(*(TEXT("Never through anything, never out of the plot")+Which),bFree);
            }
        }
    }
    {
        // Behind a shut door, the way ends at the nearest place outside. Open, it goes in.
        FGround Shut,Free;
        Shut.Build(0,0);
        Free.Build(0,~0u);
        const FVector2D Post=GateIn(Phase1);
        const FVector2D Lounge=Home[Phase1].Data ? FVector2D(-3.8,-4.5) : FVector2D(-22,-9.4);
        TestTrue(TEXT("A shut house"),FVector2D::Distance(Shut.Way(Post,Lounge).Last(),Lounge)>1);
        TestTrue(TEXT("An open house"),FVector2D::Distance(Free.Way(Post,Lounge).Last(),Lounge)<1);
        const double Before=FPlatformTime::Seconds();
        for (int32 I=0;I<20;++I) Shut.Way(Post,Lounge);
        AddInfo(FString::Printf(TEXT("Worst way: %.2f ms"),(FPlatformTime::Seconds()-Before)*50));
    }
    for (int32 Phase=0;Phase<3;++Phase)
    {
        // Every yard post has something to hide behind from what it watches.
        FGround Plot;
        Plot.Build(Phase,0);
        for (int32 I=0;I<FMath::Min(Posts(Phase),2);++I) for (const auto& Stop : Round(Phase,I))
        {
            const auto Places=Plot.Shelter(Stop,Watch(Phase,I),{});
            bool bGood=!Places.IsEmpty();
            for (const auto& At : Places) bGood&=Plot.Free(At) && FVector2D::Distance(At,Stop)<=CoverNear;
            TestTrue(*FString::Printf(TEXT("Cover near phase %d guard %d at %.2f %.2f"),Phase+1,I,Stop.X,Stop.Y),bGood);
        }
    }
    TestTrue(TEXT("Shots close in on somebody who stands still"),PryorsGuardRules::Spread(3,0,false)<PryorsGuardRules::Spread(0,0,false) && PryorsGuardRules::Spread(3,640,true)>PryorsGuardRules::Spread(3,0,false));
    const FVector2D Ahead(0,1);
    TestTrue(TEXT("Sees 18 m ahead"),InView({0,0},Ahead,{0,17.9},false) && !InView({0,0},Ahead,{0,18.1},false));
    TestTrue(TEXT("Not behind, unless fighting"),!InView({0,0},Ahead,{0,-3},false) && InView({0,0},Ahead,{0,-3},true));
    TestTrue(TEXT("Crouched and far takes longer"),Doubt(15,true)>Doubt(15,false) && Doubt(15,false)>Doubt(3,false));
    {
        // The owner can only come back on a guard's warning once the gate is open.
        PryorsRaidRules::FRaid Raid;
        Raid.Begin(PryorsRaidRules::Trials[0]);
        Raid.Now=5;
        Raid.Warn(TEXT("A guard was hit"),TEXT("In the yard"),0,false,true,true);
        TestTrue(TEXT("Warned, but nobody returns"),Raid.Sent()==1 && Raid.CalledAt()<0 && Raid.OwnerIn()<0);
        Raid.Now=50;
        Raid.GateAt=40;
        TestTrue(TEXT("From the moment it opens"),Raid.CalledAt()==40 && Raid.OwnerIn()>0);
    }
    UWorld* World=UWorld::CreateWorld(EWorldType::Game,false);
    auto* Raider=World->SpawnActor<APryorsCharacter>();
    if (TestNotNull(TEXT("Raider"),Raider))
    {
        PryorsRaidRules::FRaid Raid;
        Raid.Begin(PryorsRaidRules::Trials[1]);
        FPryorsGuards Guards;
        Guards.Begin(1,FTransform::Identity);
        const double Edge=Home[1].Deep/2;
        const auto Stand=[&](double Away)
        {
            Raider->SetActorLocation(FVector(0,Edge+Away,1)*100);
            for (int32 I=0;I<6;++I) { Raid.Now+=.25; Guards.Tick(*World,Raid,*Raider,false,.05f); }
        };
        const auto Bodies=[&] { int32 Total=0; for (const auto& Each : Guards.List) Total+=Each.Body.IsValid() && !Each.Body->IsActorBeingDestroyed(); return Total; };
        Stand(60);
        TestEqual(TEXT("Nobody while no stranger is close"),Bodies(),0);
        Stand(30);
        TestEqual(TEXT("Both within 40 m"),Bodies(),2);
        if (Bodies()==2)
        {
            auto& Hit=*Guards.List[0].Body;
            TestTrue(TEXT("Against the raider, with the rifle"),Hit.East()!=Raider->East() && !Hit.bCompact && Hit.HP==100);
            TestTrue(TEXT("Every plate, and the weapon of each post"),Hit.Armor==100 && !Hit.DesignIndex() && Guards.List[1].Body->Armor==100 && Guards.List[1].Body->DesignIndex()==Weapon(1));
            Hit.HurtAt=Hit.Clock()+1;
            Stand(30);
            TestTrue(TEXT("Before the raid nothing hurts them"),Hit.ShieldUntil>Hit.Clock() && Guards.List[1].Body->ShieldUntil>Hit.Clock());
            TestTrue(TEXT("And they mind nobody in the street"),Raid.Sent()==0 && !Guards.List[0].bFight && !Guards.List[1].bFight);
            Raid.GateAt=0;
            Stand(30);
            TestTrue(TEXT("The open gate ends it"),Hit.ShieldUntil<=Hit.Clock() && !Guards.List[0].bFight);
            Hit.HP=40;
            Hit.Armor=25;
            Hit.HurtAt=Hit.Clock()+2;
            Stand(30);
            TestTrue(TEXT("A hit warns at once, and with the gate open the owner can start back"),Raid.Sent()==1 && Raid.OwnerIn()>0);
            TestTrue(TEXT("The other one is called"),Guards.List[0].bFight && Guards.List[1].bFight);
            auto& Dead=*Guards.List[1].Body;
            Dead.HP=0;
            TestTrue(TEXT("A guard falls"),Guards.Fell(Dead) && Dead.Out() && Guards.Down()==1);
            TestFalse(TEXT("The raider is not a guard"),Guards.Fell(*Raider));
            Raid.GateAt=-1;
            Stand(60);
            TestEqual(TEXT("They leave with the stranger"),Bodies(),0);
            Stand(30);
            TestTrue(TEXT("The dead stay dead and wounds stay"),Bodies()==1 && Guards.List[0].Body->HP==40 && Guards.List[0].Body->Armor==25);
        }
        Raid.GateAt=0;
        Stand(60);
        TestEqual(TEXT("With the gate open they stay"),Bodies(),1);
        Guards.Clear();
        TestEqual(TEXT("And leave with the raid"),Guards.List.Num(),0);
    }
    World->DestroyWorld(false);
    return true;
}
#endif
