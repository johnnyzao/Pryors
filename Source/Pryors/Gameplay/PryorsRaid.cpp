#include "PryorsRaid.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "PryorsKeys.h"
#include "PryorsNeighbourhood.h"
#include "PryorsHackGesture.h"
#include "PryorsNeighbourhoodSpots.h"
#include "PryorsOnline.h"
#include "PryorsSfx.h"
#include "FieldSound.h"
#include "PryorsHackAudio.h"
#include "PryorsHomeAudio.h"
#include "PryorsStore.h"

TArray<FPryorsRaid::FSpotAt> FPryorsRaid::Spots(const PryorsRaidRules::FRaid& State,const PryorsRaidLoot::FHaul& Taken)
{
    namespace Kit=PryorsHomeSecurity;
    using namespace PryorsNeighbourhoodPlan;
    TArray<FSpotAt> List;
    const int32 Kind=State.Kind;
    const FHome& H=Home[Kind];
    const auto Add=[&](ESpot Spot,int32 Index,double X,double Y,double Z) { List.Add({Spot,Index,FVector(X,Y,Z)}); };
    Add(ESpot::Gate,0,0,H.Deep/2+.19,1.26);
    const FPoint Box=BoxAt(Kind);
    Add(ESpot::Box,0,Box.X,Box.Y+.1,Box.Z+.2);
    const FPoint Mast=RemoteAt(Kind);
    if (State.Has(Kit::Remote)) Add(ESpot::Remote,0,Mast.X,Mast.Y,Mast.Z+.2);
    FDoorway Doors[MostDoors];
    const int32 Total=Doorways(Kind,Doors);
    for (int32 I=0;I<Total;++I) Add(ESpot::Door,I,Doors[I].X,Doors[I].Y,1.1);
    // The doors of the container are opened from outside. Then the lift waits at its back.
    const FSpot Entry=DoorsOf(H);
    const FVector Button=APryorsLift::Panel(PryorsNeighbourhood::LiftFrame(Kind))/100;
    if (State.bHatch) Add(ESpot::Hatch,0,Button.X,Button.Y,Button.Z); else Add(ESpot::Hatch,0,Entry.X,Entry.Y+.05,1.2);
    Add(ESpot::Grate,0,H.Grate.X,H.Grate.Y,.15);
    // The test plots have no devices under the ground.
    for (int32 I=0;I<3;++I) if (State.Has(Kit::Sensor,I)) { const FPoint P=SensorAt(Kind,I); Add(ESpot::Sensor,I,P.X,P.Y,P.Z+.07); }
    Add(ESpot::Power,0,H.Power.X,H.Power.Y-.1,1.35);
    const FPoint Unit=UnitAt(Kind,State.Set.Unit);
    Add(ESpot::Terminal,0,Unit.X,Unit.Y,Unit.Z+.37);
    if (State.Has(Kit::Battery)) Add(ESpot::Battery,0,Unit.X-(Unit.bAlongX ? 0 : .48),Unit.Y-(Unit.bAlongX ? .48 : 0),Unit.Z+.17);
    for (int32 I=0;I<3;++I) if (State.Has(Kit::Decoy,I)) { const FPoint P=DecoyAt(Kind,I); Add(ESpot::Decoy,I,P.X,P.Y,P.Z+.37); }
    for (int32 I=0;I<Taken.Places.Num();++I) if (const auto& P=Taken.Places[I]; !P.bBelow) Add(ESpot::Loot,I,P.At.X,P.At.Y,P.At.Z);
    for (const auto& Each : H.Set[0]) if (Each.Model==SmallSafe) Add(ESpot::Safe,0,Each.X+.2,Each.Y,Each.Up+.3);
    const FPoint Rack=RackAt(Kind);
    Add(ESpot::Key,0,Rack.X,Rack.Y-.08,Rack.Z);
    return List;
}

TArray<FPryorsRaid::FSpotAt> FPryorsRaid::Under(const PryorsRaidLoot::FHaul& Taken,const PryorsPlantation::FStations& Room,const FTransform& Plot)
{
    TArray<FSpotAt> List;
    const auto Add=[&](ESpot Spot,int32 Index,const FVector& At) { List.Add({Spot,Index,Plot.InverseTransformPosition(PryorsPlantation::FStations::Floor()+At)/100}); };
    Add(ESpot::Hatch,0,APryorsLift::Panel(PryorsPlantation::FStations::LiftBelow())-PryorsPlantation::FStations::Floor());
    Add(ESpot::Grate,0,Room.Ladder()+FVector(0,0,95));
    for (int32 I=0;I<PryorsPlantation::PotCount(Taken.Plantation);++I) Add(ESpot::Pot,I,Room.Plant(I)+FVector(0,0,24));
    for (int32 I=0;I<Taken.Places.Num();++I) if (Taken.Places[I].bBelow) Add(ESpot::Loot,I,Room.Shelf()+FVector(-22,0,95));
    return List;
}

FVector FPryorsRaid::Out(int32 Kind,bool bGrate)
{
    const auto& H=PryorsNeighbourhoodPlan::Home[Kind];
    return bGrate ? FVector(H.Grate.X-PryorsNeighbourhoodPlan::GrateStep,H.Grate.Y,0) : FVector(PryorsNeighbourhoodPlan::LiftStep(H).X,PryorsNeighbourhoodPlan::LiftStep(H).Y,PryorsNeighbourhoodPlan::ContainerFloor);
}

PryorsRaidRules::FWay FPryorsRaid::Main(const FSpotAt& At) const
{
    using namespace PryorsRaidRules;
    constexpr const TCHAR* Full=TEXT("No space in the backpack");
    // Every hack needs the terminal in the backpack.
    const auto Tooled=[this](const FWay& Way) -> FWay
    {
        return Way.How==EHow::Hack && !Haul.Has(PryorsFieldGrid::Terminal) ? FWay{EHow::Locked,0,TEXT("You need the terminal")} : Way;
    };
    switch (At.Spot)
    {
    case ESpot::Hatch: case ESpot::Grate:
        if (At.Spot==ESpot::Hatch ? Raid.bHatch : Raid.bGrate) return {EHow::Press,0,!bBelow ? TEXT("Go down") : At.Spot==ESpot::Hatch ? TEXT("Go up") : TEXT("Climb out")};
        return Tooled(Raid.Quietly(At.Spot,At.Index));
    case ESpot::Loot:
    {
        const auto& Place=Haul.Places[At.Index];
        if (Place.Items.IsEmpty()) return {};
        if (PryorsRaidLoot::Best(Place.Items,Haul.Pack,false,Haul.PackCells)==INDEX_NONE) return {EHow::Locked,0,Full};
        return {EHow::Hold,Place.Step*Place.Items.Num(),TEXT("Take what fits")};
    }
    case ESpot::Pot:
        if (!Haul.Ripe(At.Index)) return {};
        return Haul.CanHarvest() ? FWay{EHow::Hold,Haul.PlantStep,TEXT("Harvest")} : FWay{EHow::Locked,0,Full};
    case ESpot::Safe: return {EHow::Locked,0,TEXT("Only the owner opens the safe")};
    case ESpot::Key: return Raid.bKey ? FWay{} : FWay{EHow::Hold,PryorsRaidLoot::KeyHold,TEXT("Take the key copy")};
    case ESpot::Car:
        if (!Haul.Carries()) return {};
        return PryorsRaidLoot::Best(Haul.Pack,Haul.Boot,true)==INDEX_NONE ? FWay{EHow::Locked,0,TEXT("No space in the car")} :
            FWay{EHow::Hold,PryorsRaidLoot::CarHold,TEXT("Load the car")};
    default: return Tooled(Raid.Quietly(At.Spot,At.Index));
    }
}

PryorsRaidRules::FWay FPryorsRaid::Extra(const FSpotAt& At) const
{
    using namespace PryorsRaidRules;
    if (At.Spot==ESpot::Car) return {EHow::Hold,PryorsRaidLoot::CarHold,TEXT("Drive away")};
    return Raid.Second(At.Spot,At.Index);
}

void FPryorsRaid::Fell(APryorsCharacter& Body)
{
    if (Guards.Fell(Body)) return;
    Body.HP=100;
    bBeaten=bOn;
}

void FPryorsRaid::Start(APryorsPlayerController& PC,int32 Phase,int32 Late,int32 Box)
{
    using namespace PryorsRaidRules;
    auto* Player=PC.GetCharacter();
    if (!Player || PC.GetNetMode()!=NM_Standalone || PryorsOnline::On()) return;
    if (bOn) Stop(PC);
    Guards.Clear();
    Owner.Clear(*PC.GetWorld());
    *this=FPryorsRaid();
    bOn=true;
    auto Trial=Trials[FMath::Clamp(Phase,0,2)];
    Trial.Plot=PryorsNeighbourhood::TrialIndex(Trial.Plot);
    Raid.Begin(Trial,Late,Box);
    Haul.Begin(Raid.Kind);
    PryorsCity::FBase Saved;
    Haul.PackCells=PryorsTrade::PackCells(Saved.Load() ? Saved.Pack : 0);
    Frame=PryorsNeighbourhood::PlotFrame(Raid.Plot);
    UWorld& World=*PC.GetWorld();
    PryorsNeighbourhood::ShowRaid(World,Raid.Plot,true);
    Redraw(World);
    Guards.Begin(Raid.Kind,Frame);
    Owner.Begin(Raid.Kind,Raid.Plot,Frame);
    // With the kit of the player, rested and with full plates.
    if (auto* Runner=Cast<APryorsCharacter>(Player))
    {
        if (Runner->Ride) Runner->Dismount(true);
        PC.KeepKit(*Runner);
        Runner->HP=100;
        Runner->Armor=PryorsRules::PlateCapacity(Runner->PlateVest);
    }
    // On the lane, in front of the gate and out of what its devices notice.
    const FVector Feet=Frame.TransformPosition(FVector(-1,PryorsNeighbourhoodPlan::Home[Raid.Kind].Deep/2+14,0)*100);
    const FRotator Facing(0,Frame.Rotator().Yaw-90,0);
    Player->GetCharacterMovement()->StopMovementImmediately();
    Player->TeleportTo(Feet+FVector(0,0,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+30),Facing);
    PC.SetControlRotation(FRotator(-4,Facing.Yaw,0));
    if (PC.PlayerCameraManager) PC.PlayerCameraManager->SetGameCameraCutThisFrame();
}

void FPryorsRaid::Stop(APryorsPlayerController& PC)
{
    if (!bOn) return;
    CloseHack(PC);
    bOn=bFocus=false;
    if (GateSound.IsValid()) GateSound->Stop();
    DoneUntil=PC.GetWorld()->GetTimeSeconds()+14;
    DoneSeconds=Raid.Now;
    DoneWarnings=Raid.Sent();
    DoneFirst=Raid.First() ? Raid.First()->At : -1;
    // Only what left in the car counts.
    bDoneAway=bAway;
    bDoneKey=bAway && Raid.bKey;
    DoneMoney=bAway ? PryorsRaidLoot::Money(Haul.Pack)+PryorsRaidLoot::Money(Haul.Boot) : 0;
    DoneObjects=bAway ? PryorsRaidLoot::Objects(Haul.Pack)+PryorsRaidLoot::Objects(Haul.Boot) : 0;
    DoneBehind=Haul.Behind();
    bDoneBeaten=bBeaten;
    DoneGuards=Guards.Down();
    bDoneFree=Raid.GateAt<0 || Owner.bOwnGate;
    DoneOwner=Owner.State;
    Guards.Clear();
    Owner.Clear(*PC.GetWorld());
    if (auto* Runner=Cast<APryorsCharacter>(PC.GetPawn()))
    {
        Runner->SuspendMatchInput();
        Runner->HP=100;
        PC.TakeKitBack(*Runner);
    }
    PryorsNeighbourhood::ShowRaid(*PC.GetWorld(),Raid.Plot,false);
    if (auto* Player=PC.GetCharacter())
    {
        const FTransform Home=PryorsNeighbourhood::Start();
        Player->GetCharacterMovement()->StopMovementImmediately();
        Player->TeleportTo(Home.GetLocation()+FVector(0,0,130),Home.Rotator());
        PC.SetControlRotation(Home.Rotator());
        if (PC.PlayerCameraManager) PC.PlayerCameraManager->SetGameCameraCutThisFrame();
    }
}

void FPryorsRaid::Redraw(UWorld& World)
{
    // Only what changes the picture. The street is not drawn again for every second that passes.
    const uint32 State=HashCombine(HashCombine(Raid.Doors,Raid.WatchBroken),uint32(Raid.GateOpen())|uint32(Raid.bHatch)<<1|uint32(Raid.bGrate)<<2|uint32(Raid.Live())<<3|uint32(Raid.Dark())<<4|uint32(Raid.bKey)<<5|64u|Raid.Broken<<7|uint32(Raid.Shielded())<<10|uint32(Raid.Box.bAlarm)<<11|uint32(Raid.bRang)<<12);
    if (State==Drawn) return;
    Drawn=State;
    PryorsNeighbourhood::ShowRaidWork(World,Raid);
}

bool FPryorsRaid::Shot(const APryorsCharacter& Runner,const FVector& From,const FVector& To)
{
    using namespace PryorsNeighbourhoodPlan;
    const auto* PC=Cast<APlayerController>(Runner.GetController());
    if (!bOn || bBelow || !PC || !PC->IsLocalController()) return false;
    const FVector A=Frame.InverseTransformPosition(From),B=Frame.InverseTransformPosition(To);
    bool bAny=false;
    for (int32 I=0;I<2;++I)
    {
        // The body of the camera and 4 cm around it. The path already ends at the first wall.
        const FPoint P=CameraAt(Raid.Kind,I);
        const FBox Body(FVector(P.X-.115,P.Y-.04,P.Z-.04)*100,FVector(P.X+.115,P.Y+.4,P.Z+.18)*100);
        if (FMath::LineBoxIntersection(Body,A,B,B-A)) bAny|=Raid.Break(I);
    }
    FWatch List[MostWatches];
    const int32 Total=Watches(Raid.Kind,List);
    for (int32 I=0;I<Total;++I)
    {
        const FPoint& P=List[I].At;
        const FVector Way=P.bAlongX ? FVector(P.Way,0,0) : FVector(0,P.Way,0),Middle=FVector(P.X,P.Y,P.Z+.05)+Way*.17;
        // A little larger than it looks: one bullet has to be enough.
        const FVector Size=P.bAlongX ? FVector(.25,.13,.13) : FVector(.13,.25,.13);
        if (FMath::LineBoxIntersection(FBox((Middle-Size)*100,(Middle+Size)*100),A,B,B-A)) bAny|=Raid.BreakWatch(I);
    }
    return bAny;
}

// What the devices notice. A wall in between hides the player.
void FPryorsRaid::Look(APryorsPlayerController& PC,const FVector& Feet)
{
    using namespace PryorsRaidRules;
    using namespace PryorsNeighbourhoodPlan;
    const FVector Chest=Feet+FVector(0,0,1.1);
    FCollisionQueryParams Skip(SCENE_QUERY_STAT(PryorsRaidLook),false,PC.GetPawn());
    const auto Sees=[&](const FVector& Eye)
    {
        return !PC.GetWorld()->LineTraceTestByChannel(Frame.TransformPosition(Eye*100),Frame.TransformPosition(Chest*100),ECC_Visibility,Skip);
    };
    for (int32 I=0;I<3;++I)
    {
        if (!Raid.Has(Kit::Sensor,I)) continue;
        const FPoint P=SensorAt(Raid.Kind,I);
        // Clear of the wall it hangs on.
        const FVector Eye(P.X+(P.bAlongX ? P.Way*.35 : 0),P.Y+(P.bAlongX ? 0 : P.Way*.35),P.Z);
        if (FVector::Dist(Eye,Chest)<=SensorReach && Sees(Eye)) Raid.See(false,I);
    }
    for (int32 I=0;I<2;++I)
    {
        if (!Raid.Has(Kit::Camera,I) || Raid.Broken>>I&1) continue;
        const FPoint P=CameraAt(Raid.Kind,I);
        const FVector Eye(P.X,P.Y+.45,P.Z),Way=Chest-Eye;
        if (Way.Size()<=CameraReach && FVector::DotProduct(Way.GetSafeNormal2D(),FVector(0,1,0))>.5 && Sees(Eye)) Raid.See(true,I);
    }
    FWatch List[MostWatches];
    const int32 Total=Watches(Raid.Kind,List);
    for (int32 I=0;I<Total;++I)
    {
        const FPoint& P=List[I].At;
        const FVector Ahead=P.bAlongX ? FVector(P.Way,0,0) : FVector(0,P.Way,0),Eye=FVector(P.X,P.Y,P.Z)+Ahead*.4,Way=Chest-Eye;
        Raid.Watch(I,List[I].Over,Way.Size()<=WatchReach && FVector::DotProduct(Way.GetSafeNormal2D(),Ahead)>.5 && Sees(Eye),Raid.Now-LastLook);
    }
    LastLook=Raid.Now;
}

// Contact places need an arm's length. What has no cables is hacked without sight, from 8 m: the one closest to the middle of the view.
void FPryorsRaid::Pick(APryorsPlayerController& PC,const FVector& Feet)
{
    using namespace PryorsRaidRules;
    FVector Eye;
    FRotator Turn;
    PC.GetPlayerViewPoint(Eye,Turn);
    const FVector Way=Turn.Vector(),Chest=Frame.TransformPosition((Feet+FVector(0,0,1.1))*100);
    const FSpotAt Was=Focus;
    const bool bHad=bFocus;
    double Best=-1;
    bFocus=false;
    TArray<FSpotAt> List;
    const auto& PlantationFloor=PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()->PlantationFloor;
    const FTransform Lift=bBelow ? PryorsPlantation::FStations::LiftBelow() : PryorsNeighbourhood::LiftFrame(Raid.Kind)*Frame;
    const bool bAboard=PC.GetPawn() && PlantationFloor.Aboard(*PC.GetPawn(),Lift);
    if (bBelow) List=Under(Haul,PlantationFloor.Places(),Frame);
    else
    {
        List=Spots(Raid,Haul);
        if (bCar) List.Add({ESpot::Car,0,Boot});
    }
    for (const FSpotAt& Each : List)
    {
        const FWay Quiet=Main(Each),Loud=Extra(Each);
        if (Quiet.How==EHow::None && Loud.How==EHow::None) continue;
        // The button of the lift: from anywhere in the cabin, and only from there.
        if (Each.Spot==ESpot::Hatch && (bBelow || Raid.bHatch))
        {
            if (!bAboard) continue;
            Focus=Each;
            bFocus=true;
            break;
        }
        const bool bFar=Each.Spot==ESpot::Remote || Each.Spot==ESpot::Sensor;
        const FVector At=Frame.TransformPosition(Each.At*100);
        const double Away=FVector::Dist(At,Chest)/100, Flat=FVector::Dist2D(At,Chest)/100;
        const double Wide=Each.Spot==ESpot::Hatch || Each.Spot==ESpot::Grate ? 2.1 : Each.Spot==ESpot::Door || Each.Spot==ESpot::Loot ? 2.4 : 1.8;
        if (bFar ? Away>TerminalReach : Flat>Wide || Away>2.8) continue;
        double Score=FVector::DotProduct(Way,(At-Eye).GetSafeNormal());
        if (Score<(bFar ? .94 : .55)) continue;
        // What was already chosen keeps the focus over a neighbour almost as close.
        if (bHad && Was.Spot==Each.Spot && Was.Index==Each.Index) Score+=.03;
        if (Score<=Best) continue;
        Best=Score;
        Focus=Each;
        bFocus=true;
    }
    if (!bFocus || !bHad || Was.Spot!=Focus.Spot || Was.Index!=Focus.Index) Held=0;
}

void FPryorsRaid::OpenHack(APryorsPlayerController& PC)
{
    using namespace PryorsRaidRules;
    bHacking=true;
    HackFrame=GFrameCounter;
    Dial.Begin(FMath::Rand());
    NextDial=0;
    if (const auto* Old=Left.Find(FRaid::Key(Focus.Spot,Focus.Index)); Old && Raid.Now<Old->Key) Dial.Miss=Old->Value;
    Raid.Started(Focus.Spot,Focus.Index);
    if (auto* Runner=Cast<APryorsCharacter>(PC.GetPawn()))
    {
        Runner->SuspendMatchInput();
        // Only the box of the gate has a socket for the Terminal.
        if (Focus.Spot==ESpot::Box) PryorsHackGesture::Begin(*Runner,PryorsNeighbourhood::GateDevice(Raid.Kind)*Frame);
    }
    if (APawn* Pawn=PC.GetPawn(); Pawn && Pawn->InputEnabled())
    {
        Suspended=Pawn;
        Pawn->DisableInput(&PC);
    }
    PC.SetIgnoreMoveInput(true);
    PC.SetIgnoreLookInput(true);
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Tab);
}

void FPryorsRaid::CloseHack(APryorsPlayerController& PC)
{
    if (!bHacking) return;
    bHacking=false;
    bSpent=true;
    Held=0;
    if (auto* Runner=Cast<APryorsCharacter>(PC.GetPawn())) PryorsHackGesture::Finish(*Runner);
    PC.FlushPressedKeys();
    PC.SetIgnoreMoveInput(false);
    PC.SetIgnoreLookInput(false);
    if (Suspended.IsValid() && Suspended.Get()==PC.GetPawn()) Suspended->EnableInput(&PC);
    Suspended.Reset();
}

void FPryorsRaid::DropHack(APryorsPlayerController& PC)
{
    // Leaving does not erase the mistakes: they are remembered for a minute.
    // Those of a firewall already destroyed do not pass to the next one.
    Left.Add(PryorsRaidRules::FRaid::Key(Focus.Spot,Focus.Index),TPair<double,int32>(Raid.Now+PryorsRaidRules::LockSeconds,Dial.Won() ? 0 : Dial.Miss));
    CloseHack(PC);
}

void FPryorsRaid::TickHack(APryorsPlayerController& PC,float Dt)
{
    using namespace PryorsRaidRules;
    if (HackFrame==GFrameCounter) return;
    const int32 Key=FRaid::Key(Focus.Spot,Focus.Index);
    if (PC.WasInputKeyJustPressed(EKeys::Escape))
    {
        DropHack(PC);
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Back);
        return;
    }
    // The gate opened meanwhile, or the sensor lost its power: nothing is left to hack here.
    if (Raid.Quietly(Focus.Spot,Focus.Index).How!=EHow::Hack) { CloseHack(PC); return; }
    // The dial waits for the plug and for the hand on the keys.
    auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    if (Runner && PryorsHackGesture::Arriving(*Runner)) return;
    if (Raid.Now<NextDial) { Dial.Good=FMath::Max(0.f,Dial.Good-Dt*3); return; }
    if (Dial.Won()) Dial.Begin(FMath::Rand());
    const int32 Hit=Dial.Hit,Miss=Dial.Miss;
    const bool bPress=PryorsKeys::Pressed(&PC,EPryorsAction::Use);
    if (bPress && Runner) PryorsHackGesture::Tap(*Runner);
    Dial.Update(Dt,bPress);
    if (Dial.Lost())
    {
        Left.Remove(Key);
        Raid.Failed(Focus.Spot,Focus.Index);
        CloseHack(PC);
        if (Focus.Spot==ESpot::Box) FPryorsHomeAudio::Gate(*PC.GetWorld(),Frame.TransformPosition(Focus.At*100),FPryorsHomeAudio::EGate::Block);
        else PryorsHackAudio::Play(&PC,PryorsHackAudio::ECue::Miss);
        return;
    }
    if (!Dial.Won())
    {
        const bool bHit=Dial.Hit!=Hit, bBox=Focus.Spot==ESpot::Box;
        if (!bHit && Dial.Miss==Miss) return;
        FlashUntil=Raid.Now+.25;
        bFlashHit=bHit;
        using PryorsHackAudio::ECue;
        PryorsHackAudio::Play(&PC,bHit ? (bBox ? ECue::BoxHit : ECue::Hit) : bBox ? ECue::BoxMiss : ECue::Miss);
        return;
    }
    Left.Remove(Key);
    Raid.Finished(Focus.Spot,Focus.Index,false);
    PryorsHackAudio::Play(&PC,Focus.Spot==ESpot::Box ? PryorsHackAudio::ECue::Break : PryorsHackAudio::ECue::Hit);
    // The next firewall starts by itself.
    if (Focus.Spot==ESpot::Box && Raid.Shielded()) NextDial=Raid.Now+NextFirewall;
    else CloseHack(PC);
}

// The leaf runs in the last seconds of the opening, so the way is free exactly when the rules say so.
void FPryorsRaid::TickGate(UWorld& World)
{
    using namespace PryorsRaidRules;
    using PryorsNeighbourhood::EGateLamp;
    constexpr double Run=3.2;
    const double Share=Raid.GateAt<0 ? 0 : 1-(Raid.GateAt-Raid.Now)/Run;
    EGateLamp Lamp=EGateLamp::Shut;
    float Gone=0;
    if (Raid.GateAt>=0) Lamp=EGateLamp::Open;
    else if (Raid.IsLocked(ESpot::Box,0))
    {
        Lamp=EGateLamp::Blocked;
        Gone=float(1-(Raid.Locked[FRaid::Key(ESpot::Box,0)]-Raid.Now)/LockSeconds);
    }
    else if (Focus.Spot==ESpot::Box && bHacking) Lamp=Raid.Now<FlashUntil ? (bFlashHit ? EGateLamp::Hit : EGateLamp::Miss) : EGateLamp::Hacked;
    PryorsNeighbourhood::TickGate(Raid.Plot,Lamp,Share,Gone);
    const FVector Middle=Frame.TransformPosition(FVector(0,PryorsNeighbourhoodPlan::Home[Raid.Kind].Deep/2,1.2)*100);
    if (GateStep==0 && Share>0) { GateStep=1; if (Share<1) GateSound=FPryorsHomeAudio::Gate(World,Middle,FPryorsHomeAudio::EGate::Run); }
    if (GateStep==1 && Share>=1) { GateStep=2; if (GateSound.IsValid()) GateSound->Stop(); FPryorsHomeAudio::Gate(World,Middle,FPryorsHomeAudio::EGate::Stop); }
}

// The plants and the shelf change under the hands of the raider.
void FPryorsRaid::Refill(APryorsPlayerController& PC)
{
    if (bBelow) PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()->PlantationFloor.Show(Haul.Plantation);
}

void FPryorsRaid::Work(APryorsPlayerController& PC,float Dt)
{
    using namespace PryorsRaidRules;
    const bool bFirstPress=PryorsKeys::Pressed(&PC,EPryorsAction::Use);
    const bool bOtherPress=PryorsKeys::Pressed(&PC,EPryorsAction::Reload);
    const bool bOtherDown=PryorsKeys::Down(&PC,EPryorsAction::Reload);
    if (!bFocus) { bWorking=false; bSpent=false; Held=0; return; }
    if (bWorking && (Focus.Spot!=WorkSpot || Focus.Index!=WorkIndex)) { bWorking=false; Held=0; }
    if (bFirstPress)
    {
        bWorking=true;
        bSpent=false;
        bSecond=false;
        WorkSpot=Focus.Spot;
        WorkIndex=Focus.Index;
        Held=0;
    }
    else if (bOtherPress)
    {
        bWorking=true;
        bSpent=false;
        bSecond=true;
        WorkSpot=Focus.Spot;
        WorkIndex=Focus.Index;
        Held=0;
    }
    if (!bWorking)
    {
        if (!bOtherDown) bSpent=false;
        Held=0;
        return;
    }
    if (bSecond && !bOtherDown) { bWorking=false; bSpent=false; Held=0; return; }
    if (bSpent) return;
    const FWay Way=bSecond ? Extra(Focus) : Main(Focus);
    if (Way.How==EHow::None || Way.How==EHow::Locked) { bWorking=false; Held=0; return; }
    if (Way.How==EHow::Press)
    {
        bWorking=false;
        bSpent=true;
        auto& PlantationFloor=PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()->PlantationFloor;
        const bool bGrate=Focus.Spot==ESpot::Grate;
        if (bBelow) { PlantationFloor.Climb(PC,bGrate); return; }
        PlantationFloor.Visit(PC,{Haul.Plantation,PryorsNeighbourhood::LiftFrame(Raid.Kind)*Frame,Frame.TransformPosition(Out(Raid.Kind,true)*100),Frame.Rotator().Yaw},bGrate);
        return;
    }
    if (Way.How==EHow::Hack) { bWorking=false; OpenHack(PC); return; }
    if (Held==0) Raid.Started(Focus.Spot,Focus.Index);
    Held+=Dt;
    if (Focus.Spot==ESpot::Loot)
    {
        // One thing after another from a single press until the spot is empty or the player leaves.
        const float Step=Haul.Places[Focus.Index].Step;
        if (Held<Step) return;
        Held-=Step;
        uint8 MovedKind=0;
        if (Haul.Grab(Focus.Index,&MovedKind))
            FieldSound::OnLoot(PC,MovedKind,Frame.TransformPosition(Focus.At*100));
        else
        {
            bWorking=false;
            Held=0;
        }
        Refill(PC);
        return;
    }
    if (Held<Way.Seconds) return;
    if (Focus.Spot==ESpot::Pot || Focus.Spot==ESpot::Key || Focus.Spot==ESpot::Car)
    {
        bWorking=false;
        Held=0;
        bSpent=true;
        const FVector Contact=Frame.TransformPosition(Focus.At*100);
        if (Focus.Spot==ESpot::Pot)
        {
            if (Haul.Harvest(Focus.Index)) FieldSound::Play(PC,FieldSound::ECue::Harvest,Contact);
        }
        else if (Focus.Spot==ESpot::Key)
        {
            if (!Raid.bKey) FieldSound::Play(PC,FieldSound::ECue::Key,Contact);
            Raid.bKey=true;
        }
        else if (bSecond) { bAway=true; Stop(PC); return; }
        else if (Haul.Load()) FieldSound::Play(PC,FieldSound::ECue::Cargo,Contact);
        Refill(PC);
        return;
    }
    Raid.Finished(Focus.Spot,Focus.Index,bSecond);
    bWorking=false;
    Held=0;
    bSpent=true;
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Latch);
}

void FPryorsRaid::Tick(APryorsPlayerController& PC,float Dt,bool bBusy)
{
    auto* Player=PC.GetCharacter();
    if (!bOn) return;
    if (!Player) { CloseHack(PC); return; }
    Raid.Now+=Dt;
    const auto* Mode=PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>();
    if (!Mode) return;
    bBelow=Mode->PlantationFloor.Visiting();
    const FVector Feet=Frame.InverseTransformPosition(Player->GetActorLocation()-FVector(0,0,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()))/100;
    if (auto* Runner=Cast<APryorsCharacter>(Player))
    {
        Guards.Tick(*PC.GetWorld(),Raid,*Runner,bBelow,Dt);
        Owner.Tick(*PC.GetWorld(),Raid,Guards,*Runner,bBelow,Dt);
        if (bBeaten) { Stop(PC); return; }
        // A bullet takes the hands off the panel. The mistakes stay, as when leaving.
        if (bHacking && Runner->Clock()-Runner->HurtAt<.2) { PryorsHackGesture::Cancel(*Runner); DropHack(PC); }
    }
    if (Raid.Now>=NextLook)
    {
        NextLook=Raid.Now+.1;
        if (!bBelow) Look(PC,Feet); else LastLook=Raid.Now;
        if (!bCar) bCar=PryorsNeighbourhood::ShowRaidCar(*PC.GetWorld(),Raid,Boot);
    }
    if (bHacking) TickHack(PC,Dt);
    else if (bBusy) { bFocus=false; Held=0; }
    else
    {
        if (PryorsKeys::Pressed(&PC,EPryorsAction::Leave)) { Stop(PC); return; }
        Pick(PC,Feet);
        Work(PC,Dt);
        if (!bOn) return;
    }
    Redraw(*PC.GetWorld());
    TickGate(*PC.GetWorld());
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsRaidTest,"Pryors.Home.Raid",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsRaidTest::RunTest(const FString&)
{
    using namespace PryorsRaidRules;
    using namespace PryorsNeighbourhoodPlan;
    const auto Open=[](int32 Kind) { FRaid R; R.Begin(Trials[Kind]); R.Set=TrialDevices(Kind); return R; };
    const int32 Doors[]={Home[Phase1].Data==&FirstData ? 1 : 4,Home[Phase2].Data ? 3 : 5,Home[Phase3].Data==&FourthData ? 8 : Home[Phase3].Data ? 5 : 7};
    for (int32 Kind=0;Kind<3;++Kind)
    {
        const FRaid R=Open(Kind);
        PryorsCity::FBase Base;
        Base.House=Kind+1;
        Base.Security=R.Set;
        TestTrue(TEXT("A base a player could build"),Kit::Valid(Base) && Kit::Used(R.Set)==Kit::Slots(Kind+1));
        TestTrue(TEXT("The plot on the street has that phase"),int32(PryorsNeighbourhoodPlan::Drawn[R.Plot])==Kind);
        FDoorway List[MostDoors];
        TestEqual(TEXT("Doors to the outside"),Doorways(Kind,List),Doors[Kind]);
        PryorsRaidLoot::FHaul Goods;
        Goods.Begin(Kind);
        for (const auto& Each : FPryorsRaid::Spots(R,Goods))
            TestTrue(TEXT("Inside the plot"),Each.At.X>=Home[Kind].X0 && Each.At.X<=Home[Kind].X1 && Each.At.Y<=Home[Kind].Deep/2+.5 && Each.At.Y>=-Home[Kind].Deep/2);
    }
    {
        FRaid R=Open(0);
        TestTrue(TEXT("The keypad is hacked"),R.Quietly(ESpot::Gate,0).How==EHow::Hack && R.Quietly(ESpot::Door,0).How==EHow::Hack);
        R.Finished(ESpot::Gate,0,false);
        TestTrue(TEXT("One network opens all, and the gate takes four seconds"),!R.GateOpen() && R.Nets[HouseNet] && R.Nets[PlantNet]);
        R.Now=4;
        TestTrue(TEXT("Open gate"),R.GateOpen() && R.Quietly(ESpot::Door,0).Seconds==10 && !R.Sent());
        R.Finished(ESpot::Door,0,false);
        TestTrue(TEXT("One door only"),R.Doors==1);
        R.Finished(ESpot::Sensor,1,false);
        R.See(false,1);
        TestTrue(TEXT("Silenced"),!R.Sent());
        R.Now=35;
        TestTrue(TEXT("Silence is noticed after 30 seconds"),R.Sent()==1 && FMath::IsNearlyEqual(R.OwnerIn(),60+CarSeconds[4]-1));
        R.Now=95;
        R.See(false,1); R.See(false,1);
        TestTrue(TEXT("It wakes after 90 and warns once"),R.Sent()==2);
        R.Finished(ESpot::Terminal,0,false);
        R.Now=200;
        R.See(false,1); R.See(true,0);
        TestTrue(TEXT("Nobody is warned without the central unit"),R.Sent()==2);
    }
    {
        FRaid R=Open(0);
        R.Failed(ESpot::Door,0);
        TestTrue(TEXT("A failed hack warns and locks the network from every door"),R.Sent()==1 && R.Quietly(ESpot::Door,0).How==EHow::Locked && R.Quietly(ESpot::Gate,0).How==EHow::Hack);
        R.Now=60;
        TestTrue(TEXT("For one minute"),R.Quietly(ESpot::Door,0).How==EHow::Hack);
        R.Finished(ESpot::Sensor,1,false);
        R.Finished(ESpot::Power,0,false);
        TestTrue(TEXT("No power, no battery"),!R.Live() && R.Quietly(ESpot::Door,0).How==EHow::None && R.Second(ESpot::Door,0).How==EHow::None);
        R.Now=69;
        TestTrue(TEXT("Nothing yet"),R.Sent()==1);
        R.Now=70;
        TestTrue(TEXT("Warned ten seconds after the cut, and the silenced sensor never spoke"),R.Sent()==2);
        R.Now=100;
        TestTrue(TEXT("Still two"),R.Sent()==2);
        R.Now=360;
        TestTrue(TEXT("Lights back after five minutes"),R.Live() && !R.Dark());
    }
    {
        FRaid R=Open(1);
        TestTrue(TEXT("The gate opens by its remote"),R.Quietly(ESpot::Gate,0).How==EHow::None && R.Quietly(ESpot::Remote,0).How==EHow::Hack);
        for (const ESpot Spot : {ESpot::Gate,ESpot::Door,ESpot::Hatch,ESpot::Grate}) TestTrue(TEXT("Nothing is forced"),R.Second(Spot,1).How==EHow::None);
        R.Finished(ESpot::Decoy,2,true);
        TestTrue(TEXT("The cables give the fake one away"),R.bFake && R.Quietly(ESpot::Decoy,2).How==EHow::None && R.MarkedUntil<0);
        FRaid Other=Open(1);
        Other.Finished(ESpot::Decoy,2,false);
        TestTrue(TEXT("Marked for two minutes"),Other.MarkedUntil==120 && Other.Sent()==1 && Other.Last()->bPhoto && !Other.bUnitOff);
    }
    {
        FRaid R=Open(2);
        R.Finished(ESpot::Gate,0,false);
        TestTrue(TEXT("Separate networks"),R.Nets[GateNet] && !R.Nets[HouseNet] && R.Quietly(ESpot::Hatch,0).How==EHow::Hack);
        R.Finished(ESpot::Hatch,0,false);
        TestTrue(TEXT("Hatch and grate share one"),R.Quietly(ESpot::Grate,0).How==EHow::Hold && !R.bHatch && !R.Nets[HouseNet]);
        R.Finished(ESpot::Power,0,false);
        TestTrue(TEXT("The battery keeps it all on and warns at once"),R.Live() && R.Dark() && R.Sent()==1);
        R.Finished(ESpot::Battery,0,false);
        TestTrue(TEXT("Until it is unplugged"),!R.Live());
        FRaid Calm=Open(2);
        Calm.Finished(ESpot::Battery,0,false);
        TestTrue(TEXT("With power, unplugging it says nothing"),Calm.Live() && !Calm.Warnings.Num());
    }
    // The gate sensor hangs behind the wall. From outside there is a spot where the terminal reaches and the sensor does not.
    {
        const FPoint P=SensorAt(1,0);
        const double Away=FVector::Dist(FVector(P.X,P.Y,P.Z),FVector(1,Home[1].Deep/2+6.5,1.1));
        TestTrue(TEXT("Silenced before being noticed"),Away<TerminalReach && Away>SensorReach);
    }
    // Loot: what the house holds, what fits, and what stays.
    for (int32 Kind=0;Kind<3;++Kind)
    {
        using namespace PryorsRaidLoot;
        {
            FRaid Eyes;
            Eyes.Begin({Kind,0});
            Eyes.Set.Places[Kit::Camera]=3;
            Eyes.See(true,0);
            TestEqual(TEXT("A camera takes a photo"),Eyes.Warnings.Num(),1);
            TestTrue(TEXT("One bullet breaks it, once"),Eyes.Break(0) && !Eyes.Break(0));
            Eyes.Now=60;
            Eyes.See(true,0);
            TestEqual(TEXT("Broken, it sees nothing and warns nobody"),Eyes.Warnings.Num(),1);
            Eyes.See(true,1);
            TestEqual(TEXT("The other one still works"),Eyes.Warnings.Num(),2);
            TestTrue(TEXT("No hack for cameras"),Eyes.Quietly(ESpot::Camera,1).How==EHow::None);
        }
        {
            // The basic cameras: slow, and broken with one shot.
            const int32 Many[]={Doors[0]+3,Doors[1]+3,Doors[2]+3};
            FWatch List[MostWatches];
            const int32 Total=Watches(Kind,List);
            TestEqual(TEXT("Basic cameras of the house"),Total,Many[Kind]);
            for (int32 I=0;I<Total;++I)
            {
                const auto& P=List[I].At;
                TestTrue(TEXT("Inside the plot, over the doors"),P.X>Home[Kind].X0+1 && P.X<Home[Kind].X1-.5 && FMath::Abs(P.Y)<Home[Kind].Deep/2 && P.Z>2.58 && P.Z<Ceiling);
                for (int32 K=0;K<I;++K) TestTrue(TEXT("Never two in one place"),FMath::Abs(P.X-List[K].At.X)+FMath::Abs(P.Y-List[K].At.Y)>.5);
            }
            FRaid Eyes;
            Eyes.Begin({Kind,0});
            Eyes.Watch(0,EWatch::Door,true,3.9);
            TestEqual(TEXT("Whoever passes quickly is not in the photo"),Eyes.Warnings.Num(),0);
            Eyes.Watch(0,EWatch::Door,false,2);
            Eyes.Watch(0,EWatch::Door,true,1.9);
            TestEqual(TEXT("It starts to forget"),Eyes.Warnings.Num(),0);
            Eyes.Watch(0,EWatch::Door,true,.3);
            TestTrue(TEXT("Four seconds in view and the owner knows"),Eyes.Warnings.Num()==1 && Eyes.Warnings[0].bPhoto && Eyes.CalledAt()>=0);
            TestTrue(TEXT("One bullet breaks it, once"),Eyes.BreakWatch(1) && !Eyes.BreakWatch(1));
            Eyes.Watch(1,EWatch::Power,true,30);
            TestEqual(TEXT("Broken, it takes no photo"),Eyes.Warnings.Num(),1);
            Eyes.Finished(ESpot::Terminal,0,false);
            Eyes.Watch(2,EWatch::Power,true,30);
            TestEqual(TEXT("Nor without the central unit"),Eyes.Warnings.Num(),1);
        }
        FHaul Goods;
        Goods.Begin(Kind);
        float Seconds=0;
        int32 Cells=0,Coins=0;
        for (const auto& Each : Goods.Places)
        {
            if (!Each.bBelow) Seconds+=Each.Step*Each.Items.Num();
            Coins+=Money(Each.Items);
            for (const auto& Item : Each.Items)
            {
                const auto Shape=PryorsFieldGrid::Describe(Item.Kind);
                TestTrue(TEXT("An object of the game"),!Shape.Name.IsEmpty() && Item.Count<=PryorsFieldGrid::StackLimit(Item.Kind));
                Cells+=Shape.Width*Shape.Height;
            }
        }
        TestTrue(TEXT("The time studied for the house"),FMath::IsNearlyEqual(Seconds,HouseSeconds[Kind],.01f));
        TestTrue(TEXT("Only phase 3 needs more than a backpack"),(Cells>PryorsFieldGrid::Capacity)==(Kind==2));
        TestTrue(TEXT("The first thing taken is money"),Goods.Grab(0) && Goods.Pack.Last().Kind==PryorsFieldGrid::Cash);
        for (int32 I=0;I<Goods.Places.Num();++I) while (Goods.Grab(I)) {}
        for (int32 I=0;I<PryorsPlantation::PotCount(Goods.Plantation);++I) Goods.Harvest(I);
        TestTrue(TEXT("Something stays in phase 3 until the car is loaded"),(Goods.Behind()>0)==(Kind==2));
        TestTrue(TEXT("Into the car"),Goods.Load());
        TestTrue(TEXT("The tools never leave the raider and are not loot"),Goods.Has(PryorsFieldGrid::Terminal) &&
            !Goods.Boot.ContainsByPredicate([](const FPryorsFieldItem& Each) { return PryorsFieldGrid::IsHackTool(Each.Kind); }) && !Objects({Make(PryorsFieldGrid::Terminal)}));
        for (int32 I=0;I<Goods.Places.Num();++I) while (Goods.Grab(I)) {}
        for (int32 I=0;I<PryorsPlantation::PotCount(Goods.Plantation);++I) Goods.Harvest(I);
        TestEqual(TEXT("With the car nothing stays"),Goods.Behind(),0);
        TestEqual(TEXT("No money lost on the way"),Money(Goods.Pack)+Money(Goods.Boot),Coins);
        TestTrue(TEXT("A plant gives once"),!Goods.Harvest(0) && !Goods.Plantation.Bags);
        // Climbing out never ends inside a wall or a piece of the yard.
        for (const bool bGrate : {false,true})
        {
            const FVector Feet=FPryorsRaid::Out(Kind,bGrate);
            bool bFree=true;
            for (const auto& Yards : Home[Kind].Yard) for (const auto& T : Yards)
                bFree&=Feet.X<T.X0-.4 || Feet.X>T.X1+.4 || Feet.Y<T.Y0-.4 || Feet.Y>T.Y1+.4;
            for (const auto& Pieces : Home[Kind].Pieces) for (const auto& T : Pieces) bFree&=Feet.X<T.X0-.4 || Feet.X>T.X1+.4 || Feet.Y<T.Y0-.4 || Feet.Y>T.Y1+.4;
            for (const auto& W : Home[Kind].Walls) bFree&=Feet.X<W.X0-.4 || Feet.X>W.X1+.4 || Feet.Y<W.Y0-.4 || Feet.Y>W.Y1+.4;
            TestTrue(TEXT("Room to climb out"),bFree);
        }
        const PryorsPlantation::FStations Room;
        const FTransform Plot(FQuat(FVector::ZAxisVector,1),FVector(1000,-2000,700));
        const auto Below=FPryorsRaid::Under(Goods,Room,Plot);
        TestEqual(TEXT("Two ways out, the plants and the shelf"),Below.Num(),3+4*(Kind+1));
        TestTrue(TEXT("The room keeps its place in the world"),Plot.TransformPosition(Below[2].At*100).Equals(PryorsPlantation::FStations::Floor()+Room.Plant(0)+FVector(0,0,24),.1));
    }
    {
        FRaid Old;
        Old.Begin(Trials[2],2);
        Old.Set=TrialDevices(2);
        TestTrue(TEXT("Two weeks late: listed from outside, without the fake one"),Old.Listed(Kit::Keypad) && Old.Listed(Kit::Battery) && !Old.Listed(Kit::Decoy) && !Old.Listed(Kit::Remote));
        Old.GateAt=0;
        FRaid Newer;
        Newer.Begin(Trials[2],1);
        Newer.Set=TrialDevices(2);
        TestTrue(TEXT("Not after the gate, nor one week late"),!Old.Listed(Kit::Keypad) && !Newer.Listed(Kit::Keypad));
    }
    // The box beside the gate.
    for (int32 Kind=0;Kind<3;++Kind)
    {
        constexpr int32 Most[]={35,55,75};
        FRaid R;
        R.Begin(Trials[Kind],0,2);
        PryorsCity::FBase Base;
        Base.House=Kind+1;
        Base.Box=R.Box;
        TestTrue(TEXT("Full, with an alarm in one space"),R.Box.Firewalls==Most[Kind] && R.Box.bAlarm && PryorsGateBox::Valid(Base) && !PryorsGateBox::Room(Base,false));
        TestTrue(TEXT("Only the box opens the gate"),R.Quietly(ESpot::Gate,0).How==EHow::Locked && R.Quietly(ESpot::Remote,0).How==EHow::None &&
            R.Second(ESpot::Gate,0).How==EHow::None && R.Quietly(ESpot::Box,0).How==EHow::Hack);
        TestTrue(TEXT("Plain locks everywhere else"),R.Quietly(ESpot::Door,Kind==1 ? 1 : 0).Seconds==8 && R.Quietly(ESpot::Hatch,0).Seconds==8 && R.Quietly(ESpot::Grate,0).Seconds==8);
        R.Now=10;
        R.Started(ESpot::Box,0);
        TestTrue(TEXT("The alarm warns, but nobody returns before the first firewall falls"),R.Sent()==1 && R.CalledAt()<0);
        R.Now=13;
        R.Finished(ESpot::Box,0,false);
        TestTrue(TEXT("Now the owner can return"),R.CalledAt()==13 && R.Box.Firewalls==Most[Kind]-1 && R.GateAt<0);
        R.Started(ESpot::Box,0);
        R.Now=50;
        R.Started(ESpot::Box,0);
        TestTrue(TEXT("It warns once"),R.Sent()==1);
        R.Failed(ESpot::Box,0);
        TestTrue(TEXT("A failed hack warns, locks the box and gives nothing back"),R.Sent()==2 && R.Quietly(ESpot::Box,0).How==EHow::Locked && R.Box.Firewalls==Most[Kind]-1);
        R.Finished(ESpot::Box,0,false);
        TestTrue(TEXT("Nothing while it is locked"),R.Box.Firewalls==Most[Kind]-1);
        R.Now=110;
        while (R.Box.Firewalls>1) R.Finished(ESpot::Box,0,false);
        TestTrue(TEXT("The alarm lasts until the end"),R.Box.bAlarm && R.GateAt<0);
        R.Finished(ESpot::Box,0,false);
        TestTrue(TEXT("The last one opens the gate"),!R.Box.bAlarm && !R.Box.Firewalls && R.GateAt==110+GateSeconds && R.Nets[GateNet] && R.Quietly(ESpot::Box,0).How==EHow::None);
    }
    {
        FRaid R=Open(0);
        R.Box.bAlarm=true;
        TestTrue(TEXT("An alarm alone stops nobody"),!R.Shielded() && R.Quietly(ESpot::Box,0).How==EHow::None);
        // An empty box answers as a full one until it is hacked. Then one try opens the gate.
        FRaid Bare,Full;
        Bare.Begin(Trials[1]);
        Full.Begin(Trials[1],0,2);
        for (const ESpot Spot : {ESpot::Gate,ESpot::Box})
            TestTrue(TEXT("The same from outside"),Bare.Quietly(Spot,0).How==Full.Quietly(Spot,0).How && !FCString::Strcmp(Bare.Quietly(Spot,0).Verb,Full.Quietly(Spot,0).Verb));
        TestTrue(TEXT("No bought devices"),!Kit::Bought(Bare.Set) && Bare.Live());
        Bare.Started(ESpot::Box,0);
        Bare.Finished(ESpot::Box,0,false);
        TestTrue(TEXT("Empty, one try is enough"),Bare.GateAt==GateSeconds && !Bare.Box.Firewalls && !Bare.Sent() && !Bare.bSiren && Full.bSiren);
    }
    // The dial: a good hand wins, pressing without looking mostly fails and nobody wins without trying.
    using PryorsHack::FDial;
    constexpr float Dt=1/60.f;
    int32 Blind=0;
    for (int32 Seed=0;Seed<200;++Seed)
    {
        FDial Good,Idle,Wild;
        Good.Begin(Seed); Idle.Begin(Seed); Wild.Begin(Seed);
        FRandomStream Dice(Seed+1000);
        float Time=0;
        for (;Time<20 && !Good.Won() && !Good.Lost();Time+=Dt)
        {
            const float In=FMath::Frac(Good.Hand+Dt/FDial::Lap-Good.Start+1);
            Good.Update(Dt,In>.08f && In<.17f);
        }
        TestTrue(TEXT("Careful"),Good.Won() && !Good.Miss && Time>1 && Time<5);
        for (float T=0;T<20;T+=Dt) { Idle.Update(Dt,false); Wild.Update(Dt,Dice.FRand()<.03f); }
        TestTrue(TEXT("Waiting costs nothing"),!Idle.Won() && !Idle.Lost());
        TestTrue(TEXT("Every try ends"),Wild.Won()!=Wild.Lost());
        Blind+=Wild.Won();
    }
    TestTrue(TEXT("Without looking"),Blind<50);
    return true;
}
#endif
