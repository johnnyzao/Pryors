#include "PryorsPlantationStations.h"
#include "GameFramework/GameModeBase.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "PryorsHomeAudio.h"
#include "PryorsHomeKeyRack.h"
#include "PryorsPlantationFloor.h"
#include "PryorsPlantationRules.h"
#include "PryorsPlantationStore.h"
#include "PryorsAdminMenu.h"
#include "PryorsHUDShapes.h"
#include "PryorsNeighbourhood.h"
#include "PryorsHouseRules.h"
#include "PryorsCarBench.h"
#include "PryorsHomeMode.h"
#include "PryorsPrompt.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "PryorsSfx.h"
#include "FieldSound.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace PryorsPlantation
{
    EPlant PlantStage(const State& Plantation,int Index)
    {
        const Pot& P=Plantation.Pots[Index];
        if (P.Dry) return EPlant::Dry;
        if (!P.Ready) return EPlant::Empty;
        const Time Left=P.Ready-Plantation.Now;
        if (Left<=0) return EPlant::Ready;
        if (Left<=GrowthSeconds(Plantation)*2/3) return EPlant::Young;
        return P.Harvests ? EPlant::Harvested : EPlant::Cutting;
    }

    FVector FStations::Hatch() { return PryorsNeighbourhood::Hatch(); }
    FTransform FStations::LiftAbove() { return PryorsNeighbourhood::LiftFrame(); }
    FVector FStations::Grate() { return PryorsNeighbourhood::Grate(); }
    FVector FStations::GrateStep() { return PryorsNeighbourhood::GrateStep(); }
    FVector FStations::Sign() { return PryorsNeighbourhood::Sign().GetLocation(); }
    FVector FStations::Gate() { return PryorsNeighbourhood::Gate(); }
    FVector FStations::GateBox() { return PryorsNeighbourhood::GateBox(); }
    FVector FStations::Desk() { return PryorsNeighbourhood::Desk(); }
    FVector FStations::Safe() { return PryorsNeighbourhood::Safe(); }
    FVector FStations::Lockers() { return PryorsNeighbourhood::Lockers(); }
    // Between the shelf and the locker, which change sides in the last look.
    FVector FStations::Ladder() const { return FVector(872,Look==5 ? 25. : -25.,0); }

    FVector FStations::Table(int Row) const
    {
        // Long axes run north/south. Leave a full shoulder boom between banks.
        const int Side=Row==0 ? 0 : Row==1 ? -1 : 1;
        const double Step=Look==3 ? 285. : Look==4 ? 320. : 305.;
        const double Shift=Look==2 ? Side*95. : Look==3 ? (Side ? 80. : -80.) :
            Look==4 ? -Side*70. : Look==5 ? (Side ? -90. : 90.) : 0.;
        return FVector(Side*Step,Shift,0);
    }

    FVector FStations::Plant(int Index) const { return Table(Index/4)+FVector(0,60.*(Index%4)-90.,80); }
    FVector FStations::Bench(int Index) const { return FVector((Look==2 || Look==4 ? -1. : 1.)*(Index ? 155. : -155.),550,0); }
    FVector FStations::Guns() const { return FVector(Look==4 ? 320. : Look==2 ? -245. : Look==5 ? 160. : 0.,-550,0); }
    FVector FStations::Shelf() const { return FVector(865,Look==5 ? -205. : 205.,0); }
    FVector FStations::Locker() const { return FVector(865,Look==5 ? 205. : -205.,0); }
    FVector FStations::Panel() const { return FVector(-878,310,0); }

    FFocus FStations::Find(const State& Plantation,FVector Position,FVector Direction,bool Inside,const FPryorsInteractionRay* Ray,const FFocus* Held) const
    {
        if (!Inside)
        {
            if (PryorsNeighbourhood::OwnsStreet() && FVector::Dist2D(Position,Sign())<=420 && FMath::Abs(Position.Z-Sign().Z)<200 &&
                (!Ray || Ray->Score(Sign(),FVector(10,300,75),PryorsNeighbourhood::Sign().GetRotation())<DBL_MAX))
                return {EStation::Sign,0,Sign()};
            for (int32 Number=1;Number<=PryorsHouseRules::StreetPlot;++Number)
            {
                if (!PryorsNeighbourhood::Vacant(Number-1)) continue;
                const FTransform Board=PryorsNeighbourhood::RentalSign(Number);
                const FVector Delta=Board.InverseTransformPosition(Position);
                if (Delta.Y>0 && Delta.Size2D()<=210 && FMath::Abs(Delta.Z)<150 &&
                    (!Ray || Ray->Score(Board.GetLocation(),FVector(92,10,33),Board.GetRotation())<DBL_MAX))
                    return {EStation::Gate,Number,Board.GetLocation()};
            }
            if (PryorsNeighbourhood::Vacant(PryorsNeighbourhood::ResidentIndex())) return {};
            // Inside the cabin its button is always at hand, wherever the player looks.
            if (APryorsLift::Aboard(LiftAbove(),Position)) return {EStation::Hatch,0,APryorsLift::Panel(LiftAbove())};
            if (FVector::Dist2D(Position,Grate())<=200 && FMath::Abs(Position.Z-Grate().Z)<185 &&
                (!Ray || Ray->Score(Grate(),FVector(55,55,15))<DBL_MAX))
                return {EStation::Grate,0,Grate()};
            FFocus Found;
            double Near=DBL_MAX;
            const FTransform Rack=PryorsNeighbourhood::KeyRack();
            if (PryorsHomeKeyRack::InReach(Rack,Position))
            {
                Near=Ray ? Ray->Score(Rack.GetLocation(),FVector(3,50,44),Rack.GetRotation()) :
                    FVector::Dist2D(Position,Rack.GetLocation());
                if (Near<DBL_MAX) Found={EStation::KeyRack,0,Rack.GetLocation()};
            }
            struct FHomeSpot { EStation Station; FVector At,Size; };
            for (const FHomeSpot& Spot : {FHomeSpot{EStation::GateBox,GateBox(),FVector(80,14,55)},
                FHomeSpot{EStation::Desk,Desk(),FMath::Abs(PryorsNeighbourhood::DeskFront().X)>.5 ? FVector(36,70,32) : FVector(70,36,32)},FHomeSpot{EStation::Safe,Safe(),FVector(24,28,26)},
                FHomeSpot{EStation::Lockers,Lockers(),FVector(140,30,94)}})
                if (FVector::Dist2D(Position,Spot.At)<=170 && FMath::Abs(Position.Z-Spot.At.Z)<150 &&
                    // From the side the piece looks at, never through the wall behind it.
                    (Spot.Station==EStation::GateBox ? Position.Y<Spot.At.Y :
                        Spot.Station==EStation::Lockers ? FVector::DotProduct(Position-Spot.At,PryorsNeighbourhood::LockerFront())>0 :
                        Spot.Station==EStation::Desk ? FVector::DotProduct(Position-Spot.At,PryorsNeighbourhood::DeskFront())>0 : FVector::DotProduct(Position-Spot.At,PryorsNeighbourhood::SafeFront())>0))
                {
                    const double Score=Ray ? Ray->Score(Spot.At,Spot.Size) : FVector::Dist2D(Position,Spot.At);
                    if (Score<Near) { Near=Score; Found={Spot.Station,0,Spot.At}; }
                }
            if (Near<DBL_MAX) return Found;
            FVector Target;
            if (Ray && PryorsCarBench::AtBench(Position,*Ray,Target)) return {EStation::Workshop,0,Target};
            // Doors last: furniture beside one keeps the key.
            const int32 Kind=PryorsNeighbourhood::Chosen();
            for (int32 I=0;I<FPryorsHomeDoors::Count(Kind);++I)
            {
                const auto Leaf=FPryorsHomeDoors::Aim(Kind,I,(Doors>>I&1)!=0);
                // An open leaf is also in reach from the other side of its doorway.
                const double Away=FMath::Min(FVector::Dist2D(Position,Leaf.At),FVector::Dist2D(Position,FPryorsHomeDoors::Aim(Kind,I,false).At));
                if (Away>190 || FMath::Abs(Position.Z-Leaf.At.Z)>=150) continue;
                const double Score=Ray ? Ray->Score(Leaf.At,Leaf.Size) : Away;
                if (Score<Near) { Near=Score; Found={EStation::Door,I,Leaf.At}; }
            }
            return Found;
        }
        if (APryorsLift::Aboard(LiftBelow(),Position)) return {EStation::Stairs,0,APryorsLift::Panel(LiftBelow())};
        Position-=Floor();
        FFocus Result;
        double Best=DBL_MAX;
        auto Offer=[&](EStation Station,int Index,FVector Target,double Reach)
        {
            if (Held && (Held->Station!=Station || Held->Index!=Index)) return;
            const FVector Delta=Target-Position;
            const double Distance=Delta.Size2D();
            if (Distance>Reach || FMath::Abs(Delta.Z)>120) return;
            const FVector Size=Station==EStation::Planter ? FVector(19,19,32) :
                Station==EStation::Processing ? FVector(52,36,35) : FVector(38,42,65);
            const double Score=Ray ? Ray->Score(Floor()+Target,Size) :
                Distance-62.*FVector::DotProduct(Direction,Delta.GetSafeNormal2D());
            if (Score<Best)
            {
                Best=Score;
                Result={Station,Index,Floor()+Target};
            }
        };
        Offer(EStation::Ladder,0,Ladder()+FVector(0,0,95),145);
        for (int I=0;I<PotCount(Plantation);++I) Offer(EStation::Planter,I,Plant(I)+FVector(0,0,24),155);
        for (int I=0;I<=Plantation.Upgrades[4];++I) Offer(EStation::Processing,I,Bench(I)+FVector(0,-37,95),165);
        Offer(EStation::Guns,0,Guns()+FVector(0,37,95),165);
        Offer(EStation::Shelf,0,Shelf()+FVector(-22,0,95),175);
        Offer(EStation::Locker,0,Locker()+FVector(-22,0,95),155);
        Offer(EStation::Panel,0,Panel()+FVector(11,0,95),155);
        return Result;
    }

    // Only a growing plant says something the scene does not show.
    static FString Remaining(FFocus Focus,const State& Plantation)
    {
        if (Focus.Station!=EStation::Planter) return {};
        const EPlant Stage=PlantStage(Plantation,Focus.Index);
        if (Stage==EPlant::Dry || Stage==EPlant::Empty || Stage==EPlant::Ready) return {};
        const int Seconds=int(Plantation.Pots[Focus.Index].Ready-Plantation.Now);
        return PryorsText::Show(TEXT("Ready in"))+FString::Printf(TEXT("  %02d:%02d"),Seconds/60,Seconds%60);
    }
}

using namespace PryorsPlantation;

bool FPryorsPlantationFloor::Contains(FVector Position) const
{
    const FVector P=Position-Layout.Floor();
    // The room, or the shaft of the lift behind its wall.
    return Room.IsValid() && ((FMath::Abs(P.X)<=900 && FMath::Abs(P.Y)<=600 && P.Z>=0 && P.Z<=350) ||
        (P.X<-900 && P.X>-1240 && FMath::Abs(P.Y)<=170 && P.Z>=-20 && P.Z<=500));
}

void FPryorsPlantationFloor::Transition(APryorsPlayerController& PC,float Dt)
{
    Passage=FMath::Max(0.f,Passage-Dt);
    if (Passage>0) return;
    auto* Player=PC.GetCharacter();
    if (Player)
    {
        if (bDescending)
        {
            bUnder=true;
            if (!Room.IsValid()) BuildRoom(*PC.GetWorld());
            Refresh(*PC.GetWorld(),Guest ? Guest->Plantation : GetStore(LocalWallet()).View());
            // The cabin is always at the level of the player.
            Above=APryorsLift::Find(*PC.GetWorld(),Guest ? Guest->Lift : Layout.LiftAbove());
            if (Above.IsValid()) { Above->ShowFloor(true); Above->Place(-APryorsLift::Cut,0); }
        }
        const FVector Feet=bDescending ? Layout.Floor()+Layout.Ladder()-FVector(95,0,0) : Guest ? Guest->Grate : Layout.GrateStep();
        const FVector Origin=Feet+FVector(0,0,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4);
        const FRotator Rotation(0,bDescending ? 180. : Guest ? Guest->Turn : 0.,0);
        Player->GetCharacterMovement()->StopMovementImmediately();
        if ((!bDescending || Room.IsValid()) && Player->TeleportTo(Origin,Rotation))
        {
            PC.SetControlRotation(FRotator(-6,Rotation.Yaw,0));
            if (PC.PlayerCameraManager) PC.PlayerCameraManager->SetGameCameraCutThisFrame();
        }
        else PC.CityNotice(TEXT("Blocked"),true);
    }
    PC.SetIgnoreMoveInput(false);
    PC.SetIgnoreLookInput(false);
    if (!Player || !Contains(Player->GetActorLocation())) { LeaveRoom(); Guest.Reset(); }
    if (PC.PlayerCameraManager) PC.PlayerCameraManager->StartCameraFade(1,0,.32f,FLinearColor::Black);
}

void FPryorsPlantationFloor::StartRide(APryorsPlayerController& PC,bool bDown)
{
    auto* Player=PC.GetCharacter();
    auto& World=*PC.GetWorld();
    Above=APryorsLift::Find(World,Guest ? Guest->Lift : Layout.LiftAbove());
    if (!Player || !Above.IsValid()) { PC.CityNotice(TEXT("Blocked"),true); if (bDown) Guest.Reset(); return; }
    // The room is ready before the cabin gets there, so nothing has to be hidden on the way.
    const double Began=FPlatformTime::Seconds();
    if (!Room.IsValid()) BuildRoom(World);
    if (!Room.IsValid() || !Below.IsValid()) { LeaveRoom(); Guest.Reset(); return; }
    Refresh(World,Guest ? Guest->Plantation : GetStore(LocalWallet()).View());
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LIFT down=%d ready in %.0f ms"),bDown,(FPlatformTime::Seconds()-Began)*1000);
    (bDown ? Below : Above)->Place(bDown ? APryorsLift::Travel-APryorsLift::Cut : -APryorsLift::Cut,0);
    // The cabin moves first and whoever stands in it follows in the same picture.
    if (auto* Mode=World.GetAuthGameMode()) Player->GetCharacterMovement()->PrimaryComponentTick.AddPrerequisite(Mode,Mode->PrimaryActorTick);
    bRideDown=bDown;
    bUnder=!bDown;
    Ride=0;
    Focus={};
    FPryorsHomeAudio::Lift(World,Player->GetActorLocation(),FPryorsHomeAudio::ELift::Button);
}

void FPryorsPlantationFloor::TickRide(APryorsPlayerController& PC,float Dt)
{
    using L=APryorsLift;
    auto* Player=PC.GetCharacter();
    auto* From=(bUnder ? Below : Above).Get();
    const bool bRiding=Player && From && Below.IsValid() && Above.IsValid() && L::Aboard(FTransform(FVector(0,0,-8))*From->CabinAt(),Player->GetActorLocation());
    if (!bRiding)
    {
        // Taken out of the cabin by something else: it goes on standing where the player is.
        const bool bStays=Player && Contains(Player->GetActorLocation());
        Ride=-1;
        if (bStays && Below.IsValid()) { bUnder=true; Below->Place(0,1); if (Haze.IsValid()) Haze->SetVisibility(true); }
        else { LeaveRoom(); Guest.Reset(); }
        return;
    }
    const auto Ease=[](double T) { T=FMath::Clamp(T,0.,1.); return T*T*(3-2*T); };
    // A slow picture never makes the cabin jump.
    const float Before=Ride;
    Ride+=FMath::Min(Dt,.05f);
    using ESound=FPryorsHomeAudio::ELift;
    constexpr struct { float At; ESound Cue; } Sounds[]={{L::DoorSeconds,ESound::DoorsShut},{L::DoorSeconds+.1f,ESound::Start},
        {L::DoorSeconds+L::RideSeconds,ESound::Stop},{L::DoorSeconds+L::RideSeconds+.1f,ESound::DoorsOpen}};
    for (const auto& Each : Sounds) if (Before<Each.At && Ride>=Each.At) FPryorsHomeAudio::Lift(*PC.GetWorld(),Player->GetActorLocation(),Each.Cue);
    const double Gone=Ease((Ride-L::DoorSeconds)/L::RideSeconds),Depth=L::Travel*(bRideDown ? Gone : 1-Gone);
    const double Opened=Ride<L::DoorSeconds ? 1-Ease(Ride/L::DoorSeconds) : Ease((Ride-L::DoorSeconds-L::RideSeconds)/L::DoorSeconds);
    const FTransform Was=From->CabinAt();
    const bool bNow=Depth>L::Cut;
    Above->Place(-FMath::Min(Depth,L::Cut),bNow ? 0 : Opened);
    Below->Place(L::Travel-FMath::Max(Depth,L::Cut),bNow ? Opened : 0);
    for (auto* Each : {Above.Get(),Below.Get()}) Each->ShowFloor(bNow);
    if (bNow!=bUnder)
    {
        // Both ends look the same from in here, so the player only changes place in the world.
        bUnder=bNow;
        auto* To=(bNow ? Below : Above).Get();
        const FTransform Is=To->CabinAt();
        const FQuat Turn=Is.GetRotation()*Was.GetRotation().Inverse();
        auto* Move=Player->GetCharacterMovement();
        const FVector Speed=Turn.RotateVector(Move->Velocity);
        const FRotator Look=PC.GetControlRotation();
        const double Yaw=FRotator::NormalizeAxis(Turn.Rotator().Yaw);
        const bool bStood=Move->IsMovingOnGround();
        Player->SetActorLocationAndRotation(Is.TransformPosition(Was.InverseTransformPosition(Player->GetActorLocation())),
            Turn*Player->GetActorQuat(),false,nullptr,ETeleportType::TeleportPhysics);
        Move->Velocity=Speed;
        if (auto* Deck=Cast<UPrimitiveComponent>(To->Floor()); Deck && bStood) { Player->SetBase(Deck); Move->SaveBaseLocation(); }
        PC.SetControlRotation(FRotator(Look.Pitch,Look.Yaw+Yaw,Look.Roll));
        if (PC.PlayerCameraManager) PC.PlayerCameraManager->SetGameCameraCutThisFrame();
        if (Haze.IsValid()) Haze->SetVisibility(bNow);
    }
    if (Ride<2*L::DoorSeconds+L::RideSeconds) return;
    Ride=-1;
    if (!bUnder) { LeaveRoom(); Guest.Reset(); }
}

void FPryorsPlantationFloor::Pass(APryorsPlayerController& PC,bool bDown)
{
    bDescending=bDown;
    Passage=.24f;
    PC.SetIgnoreMoveInput(true);
    PC.SetIgnoreLookInput(true);
    if (auto* Player=PC.GetCharacter()) Player->GetCharacterMovement()->StopMovementImmediately();
    if (PC.PlayerCameraManager) PC.PlayerCameraManager->StartCameraFade(0,1,.2f,FLinearColor::Black,false,true);
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Latch);
    Focus={};
}

void FPryorsPlantationFloor::Visit(APryorsPlayerController& PC,const FGuest& Other,bool bByLadder)
{
    if (Passage>0 || Riding()) return;
    Guest=Other;
    if (bByLadder) Pass(PC,true); else StartRide(PC,true);
}

void FPryorsPlantationFloor::Climb(APryorsPlayerController& PC,bool bByLadder)
{
    if (Passage>0 || Riding() || !Visiting()) return;
    if (bByLadder) Pass(PC,false); else StartRide(PC,false);
}

void FPryorsPlantationFloor::Interact(APryorsPlayerController& PC,Store& Plantation,Time Now)
{
    using EPage=FPryorsPlantationPanel::EPage;
    const auto& S=Plantation.View();
    switch (Focus.Station)
    {
    case EStation::Hatch:
    case EStation::Stairs:
    case EStation::Grate:
    case EStation::Ladder:
        if (Focus.Station==EStation::Grate || Focus.Station==EStation::Ladder) Pass(PC,Focus.Station==EStation::Grate);
        else StartRide(PC,Focus.Station==EStation::Hatch);
        break;
    case EStation::Planter:
    {
        const auto Stage=PlantStage(S,Focus.Index);
        if (Stage==EPlant::Cutting || Stage==EPlant::Young || Stage==EPlant::Harvested) return;
        const Action Op=Stage==EPlant::Dry ? Action::Clear : Stage==EPlant::Ready ? Action::Harvest : Action::Plant;
        if (Op==Action::Plant && !S.Depot.Cuttings) PC.CityNotice(TEXT("No cuttings"),true);
        else if (Op==Action::Harvest && S.Leaves>Rules.LeafCapacity-Rules.Crops[0].ManualYield)
            PC.CityNotice(TEXT("Leaf store full"),true);
        else if (Plantation.Execute(Now,{Op,Focus.Index},LocalWallet()))
            FieldSound::OnPlantation(PC,{Op,Focus.Index},Focus.Target);
        else PC.CityNotice(TEXT("Blocked"),true);
        break;
    }
    case EStation::Processing: Panel.Open(PC,EPage::Processing); break;
    case EStation::Guns: Panel.Open(PC,EPage::Weapons); break;
    case EStation::Shelf: Panel.Open(PC,EPage::Shelf); break;
    case EStation::Locker: Panel.Open(PC,EPage::Locker); break;
    case EStation::Panel: Panel.Open(PC,EPage::Upgrades); break;
    case EStation::Sign: PryorsStreetName::Open(PC); break;
    case EStation::Gate: Home.Open(PC,FPryorsHomePanel::EPage::Rent,Focus.Index); break;
    case EStation::Desk: Home.Open(PC,FPryorsHomePanel::EPage::House); break;
    case EStation::GateBox: Home.Open(PC,FPryorsHomePanel::EPage::Box); break;
    case EStation::Safe: Home.Open(PC,FPryorsHomePanel::EPage::Safe); break;
    case EStation::Lockers: Home.Open(PC,FPryorsHomePanel::EPage::Store); break;
    case EStation::KeyRack: Home.Open(PC,FPryorsHomePanel::EPage::KeyRack); break;
    case EStation::Workshop:
        // Without the car, the caption already says what is missing.
        if (PryorsCarBench::Nearest(PC) && !PryorsCarBench::Open(PC)) PC.CityNotice(TEXT("Blocked"),true);
        break;
    case EStation::Door:
        if (Leaves.Moving(Focus.Index)) break;
        if (Leaves.Use(PC,Focus.Index)) { Layout.Doors=Leaves.Open(); break; }
        PC.CityNotice(TEXT("Blocked"),true);
        break;
    default: break;
    }
}

void FPryorsPlantationFloor::Tick(APryorsPlayerController& PC,float Dt)
{
    if (!PC.IsLocalController() || PC.GetNetMode()!=NM_Standalone) return;
    UWorld& World=*PC.GetWorld();
    const bool bBare=PryorsNeighbourhood::Vacant(PryorsNeighbourhood::ResidentIndex());
    if (!bBare && !Entrance.IsValid())
    {
        BuildEntrance(World);
        Leaves.Begin();
    }
    if (!bBare) Leaves.Tick(World,Dt);
    Layout.Doors=Leaves.Open();
    const bool Pressed=bUse;
    bUse=false;
    if (Passage>0) { Transition(PC,Dt); return; }
    if (Riding())
    {
        TickRide(PC,Dt);
        for (const auto& Rotor : Rotors) if (Rotor.IsValid()) Rotor->AddLocalRotation(FRotator(330.f*Dt,0,0));
        return;
    }
    auto* Player=Cast<APryorsCharacter>(PC.GetPawn());
    if (Guest)
    {
        // Nothing of this player is down here: the raid says what can be done.
        Focus={};
        if (!Player || !Contains(Player->GetActorLocation())) { LeaveRoom(); Guest.Reset(); return; }
        Refresh(World,Guest->Plantation);
        for (const auto& Rotor : Rotors)
            if (Rotor.IsValid()) Rotor->AddLocalRotation(FRotator(330.f*Dt,0,0));
        return;
    }
    auto& Account=LocalWallet();
    auto& Plantation=GetStore(Account);
    const Time Now=FDateTime::UtcNow().ToUnixTimestamp();
    const bool Inside=Player && Contains(Player->GetActorLocation());
    if (!Inside && Room.IsValid()) LeaveRoom();
    if (Now!=LastRead && (!bReady || Inside || Pressed))
    {
        LastRead=Now;
        Report Summary{};
        bReady=Plantation.Open(Now,Summary);
        if (bReady && !bReported) { Panel.Returned(Summary); bReported=true; }
    }
    if (const TCHAR* Warning=StoreWarning(); FCString::Strcmp(Warning,Warned)!=0)
    {
        Warned=Warning;
        // The page of the plantation keeps the whole sentence for as long as the problem lasts.
        if (*Warning) PC.CityNotice(FCString::Strstr(Warning,TEXT("purchase")) ? TEXT("Plantation purchase pending / Check the vault balance") :
            FCString::Strstr(Warning,TEXT("another window")) ? TEXT("Plantation open in another window / Restart to reload") :
            TEXT("Plantation not saving / Production stopped"),false,true);
    }
    const bool Blocked=!Player || !Player->OnFootNow() || PC.SettingsOpen() ||
        PC.FieldOpen() || PC.Trading() || (PC.Admin && PC.Admin->bOpen);
    if (Blocked || (!bReady && !Inside))
    {
        if (Panel.IsOpen()) Panel.Close(PC);
        if (Home.IsOpen()) Home.Close(PC);
        if (Blocked) PryorsStreetName::Close();
        Focus={};
        return;
    }
    if (PryorsStreetName::IsOpen()) return;
    if (Home.IsOpen()) { Home.Tick(PC); return; }
    const FPryorsInteractionRay Ray(*Player);
    const auto Point=Layout.Find(Plantation.View(),Player->GetActorLocation(),PC.GetControlRotation().Vector().GetSafeNormal2D(),Inside,Panel.IsOpen() ? nullptr : &Ray,Panel.IsOpen() ? &Focus : nullptr);
    if (Panel.IsOpen())
    {
        // A teleport or a failed save also aborts a pending manual hold.
        if (!bReady || Focus.Station!=Point.Station || Focus.Index!=Point.Index) Panel.Close(PC);
        else Panel.Tick(PC,Plantation,Account,Now,Focus.Target);
    }
    else
    {
        Focus=Point;
        if (Focus.Station==EStation::Workshop && (PC.bShowMouseCursor || APryorsHomeMode::Raiding(&World) ||
            PryorsCarBench::BehindCar(World,Ray,Focus.Target))) Focus={};
        if (Focus.Station==EStation::GateBox && !PryorsNeighbourhood::Owned()) Focus={};
        if (Focus.Station==EStation::KeyRack && !PryorsNeighbourhood::CanUseKeyRack(*Player)) Focus={};
        if (Focus.Station==EStation::Gate && APryorsHomeMode::Raiding(&World)) Focus={};
        if (Pressed && (bReady || Focus.Station==EStation::Stairs || Focus.Station==EStation::Ladder)) Interact(PC,Plantation,Now);
    }
    if (Inside)
    {
        if (bReady) Refresh(World,Plantation.View());
        for (const auto& Rotor : Rotors)
            if (Rotor.IsValid()) Rotor->AddLocalRotation(FRotator(330.f*Dt,0,0));
    }
}

void FPryorsPlantationFloor::Draw(AHUD& HUD,UCanvas& Canvas,APryorsPlayerController& PC)
{
    if (Passage>0 || (!Entrance.IsValid() && !PryorsNeighbourhood::Vacant(PryorsNeighbourhood::ResidentIndex()))) return;
    const auto& S=GetStore(LocalWallet()).View();
    if (bReady) Panel.Draw(HUD,Canvas,PC,S);
    Home.Draw(HUD,Canvas,PC);
    if (Panel.IsOpen() || Home.IsOpen()) return;
    using namespace PryorsHUDCanvas;
    const float Scale=FMath::Min(Canvas.SizeX/1152.f,Canvas.SizeY/684.f);
    const FHUDShapes Board{{{HUD,Canvas,Scale},nullptr}};
    if (Focus.Station==EStation::Sign && !PryorsStreetName::IsOpen())
        PryorsPrompt::Action(Board,PC,Focus.Target,PryorsKeys::Name(EPryorsAction::Use),TEXT("Rename"));
    if (bReady && Focus.Station==EStation::Workshop)
    {
        const bool bParked=PryorsCarBench::Nearest(PC)!=nullptr;
        PryorsPrompt::Action(Board,PC,Focus.Target,bParked ? PryorsKeys::Name(EPryorsAction::Use) : PryorsPrompt::Locked,
            bParked ? TEXT("Open workshop") : TEXT("Park your empty car first"));
    }
    if (bReady && Focus.Station==EStation::KeyRack)
        PryorsPrompt::Action(Board,PC,Focus.Target,PryorsKeys::Name(EPryorsAction::Use),TEXT("Key rack"));
    if (Focus.Station==EStation::Hatch || Focus.Station==EStation::Stairs)
        PryorsPrompt::Action(Board,PC,Focus.Target,PryorsKeys::Name(EPryorsAction::Use),Focus.Station==EStation::Hatch ? TEXT("Go down") : TEXT("Go up"));
    if (bReady && (Focus.Station==EStation::Gate || Focus.Station==EStation::Desk || Focus.Station==EStation::Safe ||
        Focus.Station==EStation::Lockers || Focus.Station==EStation::GateBox))
        PryorsPrompt::Action(Board,PC,Focus.Target+FVector(0,0,Focus.Station==EStation::Gate ? 52 : 0),PryorsKeys::Name(EPryorsAction::Use),
            Focus.Station==EStation::Gate ? (!PryorsNeighbourhood::RentalAvailable(Focus.Index) ? TEXT("Already housed") :
                Focus.Index==PryorsHouseRules::StreetPlot ? TEXT("Buy street") : TEXT("Rent plot")) : Focus.Station==EStation::Desk ? TEXT("House") :
            Focus.Station==EStation::GateBox ? TEXT("Gate box") : Focus.Station==EStation::Safe ? TEXT("Safe") : TEXT("Storage"));
    if (bReady && Focus.Station==EStation::Door && !Leaves.Moving(Focus.Index))
        PryorsPrompt::Action(Board,PC,Focus.Target,PryorsKeys::Name(EPryorsAction::Use),Leaves.Open()>>Focus.Index&1 ? TEXT("Close door") : TEXT("Open door"));
    if (!bReady || Focus.Station!=EStation::Planter) return;
    PryorsPrompt::Mark(PC,Focus.Target);
    FVector2D Screen;
    if (PC.ProjectWorldLocationToScreen(Focus.Target+FVector(0,0,3),Screen))
        Board.Ring(Screen.X/Scale,Screen.Y/Scale,7,PryorsInk::Bone,2);
    const FString Label=Remaining(Focus,S);
    if (Label.IsEmpty() || PryorsPrompt::Refused(PC)) return;
    const FHUDPen Pen=PryorsPrompt::Pen(Board);
    const FVector2D At=PryorsPrompt::Place(Pen,PC,Focus.Target,PryorsPrompt::Wide(Pen,Label,20)*.5f);
    PryorsPrompt::Ink(Pen,Label,At.X,At.Y+34,20,PryorsInk::Bone,0,1);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsBasementTest,"Pryors.Plantation.Basement",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsBasementTest::RunTest(const FString& Parameters)
{
    State S{};
    S.Now=10000;
    TestTrue(TEXT("Unused pot"),PlantStage(S,0)==EPlant::Empty);
    for (int Lights : {0,1})
    {
        S.Upgrades[1]=Lights;
        S.Pots[0]={0,S.Now+GrowthSeconds(S),false};
        TestTrue(TEXT("New cutting"),PlantStage(S,0)==EPlant::Cutting);
        S.Pots[0].Harvests=1;
        TestTrue(TEXT("Regrowth"),PlantStage(S,0)==EPlant::Harvested);
        S.Now+=GrowthSeconds(S)/2;
        TestTrue(TEXT("Young plant"),PlantStage(S,0)==EPlant::Young);
        S.Now=S.Pots[0].Ready;
        TestTrue(TEXT("Harvest boundary"),PlantStage(S,0)==EPlant::Ready);
        S.Pots[0]={Rules.Crops[0].HarvestLimit,0,true};
        TestTrue(TEXT("Dry pot is not empty"),PlantStage(S,0)==EPlant::Dry);
    }
    FStations Layout;
    const FVector Forward=FVector::ForwardVector;
    TestTrue(TEXT("Surface hatch"),Layout.Find(S,Layout.Hatch()+FVector(0,0,112),Forward,false).Station==EStation::Hatch);
    for (const auto& Lift : {Layout.LiftAbove(),Layout.LiftBelow()})
    {
        const bool bInside=Lift.GetLocation().Z<-500;
        const EStation Button=bInside ? EStation::Stairs : EStation::Hatch;
        TestTrue(TEXT("The button works from every corner of the cabin"),Layout.Find(S,Lift.TransformPosition(FVector(-300,130,96)),Forward,bInside).Station==Button &&
            Layout.Find(S,Lift.TransformPosition(FVector(-75,-130,96)),Forward,bInside).Station==Button);
        TestTrue(TEXT("Not from the doorway nor from outside"),Layout.Find(S,Lift.TransformPosition(FVector(-40,0,96)),Forward,bInside).Station!=Button &&
            Layout.Find(S,Lift.TransformPosition(FVector(80,0,96)),Forward,bInside).Station!=Button);
        TestTrue(TEXT("The plate is inside its own cabin"),FMath::Abs(Lift.InverseTransformPosition(APryorsLift::Panel(Lift)).Y)<146);
    }
    TestTrue(TEXT("At the change nothing of either landing is beside the glass"),APryorsLift::Cut>=214+16 && APryorsLift::Travel-APryorsLift::Cut+56>=262);
    TestTrue(TEXT("The lines of the shaft go on at the same step"),FMath::IsNearlyZero(FMath::Fmod(APryorsLift::Travel,90.)));
    TestTrue(TEXT("Surface grate"),Layout.Find(S,Layout.Grate()+FVector(0,0,96),Forward,false).Station==EStation::Grate);
    TestTrue(TEXT("Grate in reach after climbing out"),Layout.Find(S,Layout.GrateStep()+FVector(0,0,96),-Forward,false).Station==EStation::Grate);
    TestTrue(TEXT("Street sign belongs to the owner"),(Layout.Find(S,Layout.Sign()+PryorsNeighbourhood::Sign().GetRotation().GetForwardVector()*200-FVector(0,0,94),Forward,false).Station==EStation::Sign)==PryorsNeighbourhood::OwnsStreet());
    for (int32 Number=1;Number<=PryorsHouseRules::StreetPlot;++Number)
    {
        const FTransform Board=PryorsNeighbourhood::RentalSign(Number);
        const FVector Out=Board.GetUnitAxis(EAxis::Y);
        const auto Seen=Layout.Find(S,Board.GetLocation()+Out*110,-Out,false);
        TestTrue(TEXT("Only a vacant lot offers a lease from the lane"),
            (Seen.Station==EStation::Gate && Seen.Index==Number)==PryorsNeighbourhood::Vacant(Number-1));
        TestTrue(TEXT("No plate from inside the yard"),Layout.Find(S,Board.GetLocation()-Out*110,Out,false).Station!=EStation::Gate);
    }
    TestTrue(TEXT("Gate box from inside the yard, and not from the lane"),Layout.Find(S,Layout.GateBox()-FVector(0,90,0),FVector::RightVector,false).Station==EStation::GateBox &&
        Layout.Find(S,Layout.GateBox()+FVector(0,90,0),-FVector::RightVector,false).Station==EStation::None);
    TestTrue(TEXT("Computer"),Layout.Find(S,Layout.Desk()+PryorsNeighbourhood::DeskFront()*100,-PryorsNeighbourhood::DeskFront(),false).Station==EStation::Desk);
    const FVector SafeSide=PryorsNeighbourhood::SafeFront(), StorageSide=PryorsNeighbourhood::LockerFront();
    TestTrue(TEXT("Safe"),Layout.Find(S,Layout.Safe()+SafeSide*90+FVector(0,0,66),-SafeSide,false).Station==EStation::Safe);
    TestTrue(TEXT("Safe not reached through the wall"),Layout.Find(S,Layout.Safe()-SafeSide*90+FVector(0,0,66),SafeSide,false).Station!=EStation::Safe);
    const FVector Across=FVector::CrossProduct(StorageSide,FVector::UpVector);
    for (const double Side : {-35.,0.,35.})
        TestTrue(TEXT("Lockers"),Layout.Find(S,Layout.Lockers()+Across*Side+StorageSide*65,-StorageSide,false).Station==EStation::Lockers);
    TestTrue(TEXT("Lockers not reached through the wall"),Layout.Find(S,Layout.Lockers()-StorageSide*85,StorageSide,false).Station!=EStation::Lockers);
    TestTrue(TEXT("Nothing between the two entrances"),Layout.Find(S,FVector(0,0,96),Forward,false).Station==EStation::None);
    TestTrue(TEXT("No interaction across floors"),Layout.Find(S,Layout.Hatch()+FVector(0,0,112),Forward,true).Station==EStation::None);
    for (Layout.Look=1;Layout.Look<=5;++Layout.Look)
    {
        auto At=[&](FVector Point,FVector Facing)
        {
            return Layout.Find(S,Layout.Floor()+Point,Facing,true);
        };
        S.Upgrades[0]=0;
        S.Upgrades[4]=0;
        TestTrue(TEXT("Absent table"),At(Layout.Table(1)+FVector(90,0,96),-Forward).Station==EStation::None);
        TestTrue(TEXT("Absent bench"),At(Layout.Bench(1)+FVector(0,-110,96),Forward).Station==EStation::None);
        S.Upgrades[0]=Rules.UpgradeLevels[0];
        S.Upgrades[4]=1;
        TestTrue(TEXT("Ladder on arrival"),At(Layout.Ladder()+FVector(-95,0,96),Forward).Station==EStation::Ladder);
        for (int I=0;I<PotCount(S);++I)
            for (int Side : {-1,1})
            {
                const FFocus Pick=At(Layout.Plant(I)+FVector(90.*Side,0,16),Forward*(-double(Side)));
                TestTrue(TEXT("Select pot from either aisle"),Pick.Station==EStation::Planter && Pick.Index==I);
            }
        for (int I=0;I<2;++I)
        {
            const FFocus Pick=At(Layout.Bench(I)+FVector(0,-110,96),FVector::RightVector);
            TestTrue(TEXT("Select processing bench"),Pick.Station==EStation::Processing && Pick.Index==I);
        }
        TestTrue(TEXT("Weapons"),At(Layout.Guns()+FVector(0,110,96),-FVector::RightVector).Station==EStation::Guns);
        TestTrue(TEXT("Shelf"),At(Layout.Shelf()+FVector(-100,0,96),Forward).Station==EStation::Shelf);
        TestTrue(TEXT("Locker"),At(Layout.Locker()+FVector(-100,0,96),Forward).Station==EStation::Locker);
        TestTrue(TEXT("Upgrades"),At(Layout.Panel()+FVector(100,0,96),-Forward).Station==EStation::Panel);
    }
    return true;
}
#endif
