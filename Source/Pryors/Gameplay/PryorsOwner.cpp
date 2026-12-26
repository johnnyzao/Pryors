#include "PryorsOwner.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "Kismet/GameplayStatics.h"
#include "PryorsArc.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsFleetMeshes.h"
#include "PryorsGuards.h"
#include "PryorsMotorGears.h"
#include "PryorsNeighbourhood.h"
#include "PryorsRaidRules.h"
#include "PryorsSfx.h"

// Where the siren of a home stands, in metres of its plot.
static FVector Ridge(int32 Kind)
{
    const auto& H=PryorsNeighbourhoodPlan::Home[Kind];
    return H.Data ? FVector(H.Data->Siren.X,H.Data->Siren.Y,H.Data->Siren.Z) : FVector(-22,-15-H.Back,4);
}

float FPryorsOwner::SirenGain(double Outside,bool bUnder)
{
    return float(FMath::Pow(FMath::Clamp(1-Outside/SirenReach,0.,1.),1.5)*(bUnder ? .2 : 1));
}

void FPryorsOwner::Begin(int32 Kind,int32 PlotIndex,const FTransform& Frame)
{
    *this=FPryorsOwner();
    Home=Kind;
    Plot=Frame;
    Way.Build(PlotIndex,Kind,PryorsRaidRules::CarSeconds[PlotIndex]);
}

void FPryorsOwner::Clear(UWorld& World)
{
    for (auto* Sound : {Wail.Get(),Motor.Get()}) if (Sound) Sound->Stop();
    if (auto* Body=Car.Get()) Body->Destroy();
    Wail.Reset();
    Motor.Reset();
    Car.Reset();
}

void FPryorsOwner::Siren(UWorld& World,const PryorsRaidRules::FRaid& Raid,const FVector& Ears,bool bHidden)
{
    // Sounded from the phone, so it needs a house that still answers.
    const auto* First=Raid.First();
    const double Age=First ? Raid.Now-First->At-SirenAfter : -1;
    const FVector2D At(Plot.InverseTransformPosition(Ears)/100);
    const float Gain=Age>=0 && Age<SirenSeconds && Raid.Live() ? SirenGain(bHidden ? 0 : PryorsGuardRules::Outside(Home,At),bHidden) : 0;
    if (Gain<=0) { if (Wail.IsValid()) { Wail->Stop(); Wail.Reset(); } return; }
    if (!Wail.IsValid())
    {
        if (!PryorsSfx::CanPlay(&World)) return;
        auto* Wave=PryorsSfx::Load(TEXT("House_Siren"));
        if (!Wave) return;
        // On the roof of the first house.
        Wail=UGameplayStatics::SpawnSoundAtLocation(&World,Wave,Plot.TransformPosition(Ridge(Home)*100),FRotator::ZeroRotator,.001f,1,0,PryorsSfx::Direction(true));
    }
    if (Wail.IsValid()) Wail->SetVolumeMultiplier(FMath::Max(Gain*.5f,.001f));
    // The world stands in for the house, so the picture stays one for the whole siren.
    FPryorsArc::Emit(*World.GetWorldSettings(),EPryorsCue::Siren,Plot.TransformPosition(FVector(Ridge(Home).X,Ridge(Home).Y,0)*100),float(SirenReach+80)*100);
}

void FPryorsOwner::Tick(UWorld& World,PryorsRaidRules::FRaid& Raid,FPryorsGuards& Guards,const APryorsCharacter& Raider,bool bHidden,float Dt)
{
    using namespace PryorsRaidRules;
    const auto* PC=World.GetFirstPlayerController();
    Siren(World,Raid,PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : Raider.GetActorLocation(),bHidden);
    if (State==EState::Away)
    {
        const double Called=Raid.CalledAt();
        if (Called<0) return;
        const bool bModel=PryorsFleetMeshes::PrepareGarageCar(APryorsCar::LamboVariant);
        const double Late=Raid.Now-Called-RecallSeconds;
        // The model has had a minute to load. After five seconds more the owner comes anyway.
        if (Late<0 || (!bModel && Late<5)) return;
        State=EState::Driving;
        if (bModel) Car=PryorsNeighbourhood::StandCar(World,TEXT("OwnerCar"),APryorsCar::LamboVariant);
        if (Car.IsValid() && PryorsSfx::CanPlay(&World))
            if (auto* Wave=PryorsSfx::Load(TEXT("Auroch_Sturm_Torque")))
                Motor=UGameplayStatics::SpawnSoundAttached(Wave,Car->GetRootComponent(),NAME_None,FVector::ZeroVector,EAttachLocation::KeepRelativeOffset,true,.001f,1,0,PryorsSfx::Direction());
    }
    if (State==EState::Driving) Drive(World,Raid,Guards,Raider,bHidden,Dt);
    if (State==EState::Here && Guards.OwnerDown())
    {
        // Car and pistol were on loan.
        State=EState::Down;
        if (auto* Body=Car.Get()) Body->Destroy();
        Car.Reset();
    }
}

void FPryorsOwner::Drive(UWorld& World,PryorsRaidRules::FRaid& Raid,FPryorsGuards& Guards,const APryorsCharacter& Raider,bool bHidden,float Dt)
{
    const double Before=Far,Pace=Dt>0 ? (Way.Metres(Clock+Dt)-Way.Metres(Clock))/Dt : 0;
    const FVector Here=Way.Place(Far),Ahead=(Way.Place(Far+3)-Way.Place(Far-3)).GetSafeNormal();
    // Never over the raider: it brakes, and the owner gets out there if nobody makes way.
    const FVector To=Plot.InverseTransformPosition(Raider.GetActorLocation())/100-Here;
    const double Front=To | Ahead;
    const bool bBlocked=!bHidden && Front>-2 && Front<5+Pace*.9 && FMath::Abs(To.Z)<4 && (To-Ahead*Front).Size2D()<2.2;
    Rate=FMath::FInterpConstantTo(Rate,bBlocked ? 0 : 1,Dt,bBlocked ? 2.5f : 1);
    Clock+=Dt*Rate;
    Held=Rate<=0 ? Held+Dt : 0;
    Far=Way.Metres(Clock);
    if (auto* Body=Car.Get())
    {
        const auto Ground=[&](double Metres)
        {
            const FVector At=Plot.TransformPosition(Way.Place(Metres)*100);
            FHitResult Hit;
            const FCollisionQueryParams Rules(SCENE_QUERY_STAT(PryorsOwnerCar),false,Body);
            return World.LineTraceSingleByObjectType(Hit,At+FVector(0,0,150),At-FVector(0,0,300),FCollisionObjectQueryParams(ECC_WorldStatic),Rules) ? Hit.ImpactPoint : At;
        };
        const FVector Rear=Ground(FMath::Max(0.,Far-1.3)),Nose=Ground(Far+1.3);
        const FVector Dir=(Nose-Rear).IsNearlyZero(1) ? Plot.TransformVectorNoScale(Ahead) : Nose-Rear;
        Body->SetActorTransform(FTransform(Dir.Rotation(),(Rear+Nose)/2),false,nullptr,ETeleportType::TeleportPhysics);
        const double Speed=Dt>0 ? (Far-Before)/Dt : 0, Away=FVector::Dist(Body->GetActorLocation(),Raider.GetActorLocation());
        if (Motor.IsValid())
        {
            const float Near=bHidden ? 0 : float(FMath::Clamp(1.5-Away/10000,0.,1.)/FMath::Sqrt(1+FMath::Square(Away/2450)));
            Motor->SetVolumeMultiplier(FMath::Max(PryorsVehicleLevel*.5f*Near,.001f));
            Motor->SetPitchMultiplier(float(FMath::Clamp(.7+Speed/60,.7,1.4)));
        }
        if (!bHidden && Speed>2) FPryorsArc::Emit(*Body,EPryorsCue::Car,Body->GetActorLocation(),9000);
    }
    if (Clock<Way.Seconds() && Held<2) return;
    State=EState::Here;
    if (Motor.IsValid()) { Motor->FadeOut(.4f,0); Motor.Reset(); }
    // Out by the left door, and then on foot along what is left of the way.
    const FVector Left(Ahead.Y,-Ahead.X,0);
    TArray<FVector2D> Walk;
    for (int32 I=0;I<Way.Points.Num();++I) if (Way.Along[I]>Far+4) Walk.Add(FVector2D(Way.Points[I]));
    if (Raid.GateAt<0)
    {
        Raid.GateAt=Raid.Now+PryorsRaidRules::GateSeconds;
        bOwnGate=true;
    }
    Guards.Arrive(World,Way.Place(Far)+Left*1.7,Ahead,Walk);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsOwnerTest,"Pryors.Home.Owner",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsOwnerTest::RunTest(const FString&)
{
    using namespace PryorsRaidRules;
    using namespace PryorsNeighbourhoodPlan;
    for (int32 Index=0;Index<Plots;++Index) for (int32 Kind=0;Kind<3;++Kind)
    {
        FPryorsOwnerDrive Way;
        Way.Build(Index,Kind,CarSeconds[Index]);
        const FString Which=FString::Printf(TEXT(" plot %d phase %d"),Index+1,Kind+1);
        TestTrue(*(TEXT("The measured time")+Which),FMath::IsNearlyEqual(Way.Seconds(),CarSeconds[Index],.01));
        const FVector Last=Way.Points.Last();
        TestTrue(*(TEXT("Stops before the gate, on its own ground")+Which),FMath::IsNearlyEqual(Last.Y,Home[Kind].Deep/2+FPryorsOwnerDrive::Short,.01) && FMath::Abs(Last.Z)<.3);
        double Fast=0,Before=-1;
        bool bOnRoad=true,bForward=true;
        for (double T=0;T<=Way.Seconds();T+=.05)
        {
            const double Far=Way.Metres(T);
            bForward&=Far>=Before-1e-6;
            if (Before>=0) Fast=FMath::Max(Fast,(Far-Before)/.05);
            Before=Far;
            // Along the lane, half a car on each side stays on it.
            const FVector At=Way.Place(Far);
            if (Far>Way.Along.Last()-LaneLong+25) bOnRoad&=FMath::Abs(At.X)+1.05<=LaneWide/2;
        }
        TestTrue(*(TEXT("Always forward, on the lane, under 200 km/h")+Which),bForward && bOnRoad && Fast<56);
        if (!Kind) AddInfo(FString::Printf(TEXT("Plot %d: %.0f m, top %.0f km/h"),Index+1,Way.Along.Last(),Fast*3.6));
    }
    TestTrue(TEXT("Full at the walls, gone at 300 m"),FPryorsOwner::SirenGain(0,false)==1 && FPryorsOwner::SirenGain(300,false)==0 && FPryorsOwner::SirenGain(299,false)>0);
    TestTrue(TEXT("Fainter far away and underground"),FPryorsOwner::SirenGain(50,false)>FPryorsOwner::SirenGain(200,false) && FPryorsOwner::SirenGain(0,true)<.5f);
    {
        const auto* Wave=LoadObject<USoundWave>(nullptr,TEXT("/Game/Pryors/Audio/House/House_Siren.House_Siren"));
        TestTrue(TEXT("The siren repeats"),Wave && Wave->bLooping);
    }

    UWorld* World=UWorld::CreateWorld(EWorldType::Game,false);
    auto* Raider=World->SpawnActor<APryorsCharacter>();
    if (TestNotNull(TEXT("Raider"),Raider))
    {
        FRaid Raid;
        Raid.Begin(Trials[1]);
        FPryorsGuards Guards;
        Guards.Begin(1,FTransform::Identity);
        FPryorsOwner Owner;
        Owner.Begin(1,Raid.Plot,FTransform::Identity);
        Raider->SetActorLocation(FVector(20,-20,1)*100);
        const auto Pass=[&](double Seconds,float Step=.1f)
        {
            for (double T=0;T<Seconds;T+=Step) { Raid.Now+=Step; Owner.Tick(*World,Raid,Guards,*Raider,true,Step); }
        };
        using E=FPryorsOwner::EState;
        Pass(100);
        TestTrue(TEXT("Nobody calls, nobody comes"),Owner.State==E::Away);
        Raid.Warn(TEXT("Movement"),TEXT("At the gate"));
        Pass(59);
        TestTrue(TEXT("A minute to return"),Owner.State==E::Away);
        // Up to five seconds more while the car loads.
        Pass(7);
        TestTrue(TEXT("On the street"),Owner.State==E::Driving && !Raid.GateOpen());
        Pass(CarSeconds[Raid.Plot]+1);
        TestTrue(TEXT("At the gate, and it opens"),Owner.State==E::Here && Owner.bOwnGate && Raid.GateAt>=0);
        auto* Found=Guards.List.FindByPredicate([](const FPryorsGuards::FGuard& Each) { return Each.bOwner; });
        if (TestTrue(TEXT("The owner is here with the pistol"),Found && Found->Body.IsValid() && Found->Body->bCompact))
        {
            Found->Body->HP=0;
            TestTrue(TEXT("The owner falls, and is not a guard"),Guards.Fell(*Found->Body) && Guards.OwnerDown() && Guards.Down()==0);
        }
        Pass(1);
        TestTrue(TEXT("Down"),Owner.State==E::Down);
        int32 Cars=0;
        for (TActorIterator<AActor> It(World);It;++It) Cars+=It->ActorHasTag(TEXT("OwnerCar")) && !It->IsActorBeingDestroyed();
        TestEqual(TEXT("The car on loan goes with its driver"),Cars,0);
        Raid.Warn(TEXT("Broken lock"),TEXT("House door"));
        Pass(120);
        TestTrue(TEXT("Once for each raid"),Owner.State==E::Down && Guards.List.Num()==3);
        Owner.Clear(*World);
        Guards.Clear();
    }
    World->DestroyWorld(false);
    return true;
}
#endif
