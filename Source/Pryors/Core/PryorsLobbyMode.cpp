#include "PryorsLobbyMode.h"
#include "PryorsBlock.h"
#include "PryorsBout.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "../Commerce/PryorsPryorsBundle.h"
#include "PryorsFlatMap.h"
#include "PryorsFleetMeshes.h"
#include "PryorsGameState.h"
#include "PryorsGuild.h"
#include "PryorsLoading.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "PryorsPrompt.h"
#include "PryorsRoles.h"
#include "PryorsSfx.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Kismet/GameplayStatics.h"

void APryorsLobbyMode::Travel(UObject* Context)
{
    PryorsLoading::Going(PryorsLoading::EPlace::Pipas);
    // The same empty, lit level that My Base uses.
    UGameplayStatics::OpenLevel(Context,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("game=/Script/Pryors.PryorsLobbyMode"));
}

void APryorsLobbyMode::InitGameState()
{
    Super::InitGameState();
    auto* GS=GetGameState<APryorsGameState>();
    GS->bPeaceful=true;
    GS->bLobby=true;
    GS->Block=MakeShared<FPryorsBlock>();
    GS->Block->bLobby=GS->Block->bHome=GS->Block->Shop.bLab=true;
    // There is no case to carry here.
    GS->Bag=FVector(0,0,-1e6);
    const auto* Guild=GetGameInstance() ? GetGameInstance()->GetSubsystem<UPryorsGuild>() : nullptr;
    PryorsMatine::Build(*GetWorld(),Guild ? Guild->TravelName() : FString());
}

void APryorsLobbyMode::BeginPlay()
{
    Super::BeginPlay();
    TravelArt=PryorsFlatMap::PreloadArt();
    Games.Start(*GetWorld());
    Tables.Start(*GetWorld());
    // Its ways in lie along the width of the yard, which is Y in the world.
    GetWorld()->SpawnActor<APryorsBout>(PryorsMatine::Point(PryorsMatinePlan::Ring.X,PryorsMatinePlan::Ring.Y),
        FRotator(0,90-FMath::RadiansToDegrees(PryorsMatinePlan::Ring.Turn),0));
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOBBY ready"));
}

void APryorsLobbyMode::EndPlay(const EEndPlayReason::Type Reason)
{
    TravelArt.Reset();
    Games.Quit();
    Tables.Quit();
    Super::EndPlay(Reason);
}

void APryorsLobbyMode::Logout(AController* Exiting)
{
    if (auto* PC=Cast<APryorsPlayerController>(Exiting))
    {
        ReleasePlayer(*PC);
        Away.Remove(PC);
        Inside.Remove(PC);
    }
    Super::Logout(Exiting);
}

void APryorsLobbyMode::RestartPlayer(AController* Player)
{
    if (!Player || Player->IsPendingKillPending()) return;
    FTransform Feet=PryorsMatine::Start();
    Feet.AddToTranslation(FVector(0,0,100));
    RestartPlayerAtTransform(Player,Feet);
}

void APryorsLobbyMode::ResetRunner(APryorsCharacter* Player,bool bNewLife)
{
    Super::ResetRunner(Player,bNewLife);
    if (!Player) return;
    const FRotator Facing=PryorsMatine::Start().Rotator();
    Player->SetActorRotation(Facing);
    if (auto* PC=Player->GetController()) PC->SetControlRotation(Facing);
}

// Nobody dies here. Tick puts the player back, because this can run in the middle of a hit.
void APryorsLobbyMode::Eliminate(APryorsCharacter*,bool) { bFell=true; }
void APryorsLobbyMode::Fall(APryorsCharacter*) { bFell=true; }

namespace
{
    // Half of a bay: the largest car of the garage and 30 cm to spare, so a free bay takes any model.
    FVector2D BayRoom()
    {
        FVector Most=FVector::ZeroVector;
        for (const int32 Model:APryorsCar::GarageCars) Most=Most.ComponentMax(APryorsCar::FleetExtent(Model));
        return FVector2D(Most.X+30,Most.Y+30);
    }

    // The car stands in the bay, or gets there within a second.
    bool ReachesBay(const APryorsCar& Car,const FTransform& Bay,const FVector2D& Room)
    {
        const FTransform Now=Car.GetActorTransform();
        const FVector Extent=Car.CollisionExtent();
        const FVector Way=FRotator(0,Now.Rotator().Yaw+Car.Slip,0).Vector()*Car.Speed;
        for (int32 Step=0;Step<=(FMath::Abs(Car.Speed)>20 ? 5 : 0);++Step)
            for (int32 Along=-3;Along<=3;++Along) for (int32 Side=-1;Side<=1;++Side)
            {
                const FVector Point=Now.TransformPosition(FVector(Extent.X*Along/3,Extent.Y*Side,0))+Way*(Step/5.);
                const FVector Local=Bay.InverseTransformPosition(Point);
                if (FMath::Abs(Local.X)<Room.X && FMath::Abs(Local.Y)<Room.Y) return true;
            }
        return false;
    }
}

bool APryorsLobbyMode::BayOccupied(int32 Index,const APryorsCar* Ignore) const
{
    if (Index<0 || Index>=PryorsMatinePlan::Bays) return true;
    static const FVector2D Room=BayRoom();
    const FTransform Place=PryorsMatine::Bay(Index);
    for (TActorIterator<APryorsCar> It(GetWorld());It;++It)
        if (*It!=Ignore && ReachesBay(**It,Place,Room)) return true;
    // Whoever or whatever else stands there. The box starts above the ground.
    constexpr double Low=12,High=210;
    TArray<FOverlapResult> Hits;
    GetWorld()->OverlapMultiByObjectType(Hits,Place.GetLocation()+FVector(0,0,(Low+High)/2),Place.GetRotation(),
        FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects),FCollisionShape::MakeBox(FVector(Room.X,Room.Y,(High-Low)/2)),
        FCollisionQueryParams(SCENE_QUERY_STAT(LobbyCarBay),false,Ignore));
    return Hits.ContainsByPredicate([](const FOverlapResult& Hit)
    {
        const UPrimitiveComponent* Part=Hit.GetComponent();
        return Cast<APryorsCharacter>(Hit.GetActor()) || (Part && Part->GetCollisionResponseToChannel(ECC_WorldDynamic)==ECR_Block);
    });
}

int32 APryorsLobbyMode::AvailableBay(const APryorsPlayerController& PC,APryorsCar* Ignore) const
{
    const TWeakObjectPtr<APryorsPlayerController> Key(const_cast<APryorsPlayerController*>(&PC));
    if (const int32* Own=ReservedBays.Find(Key); Own && !BayOccupied(*Own,Ignore)) return *Own;
    int32 Lent=INDEX_NONE;
    for (int32 Index=0;Index<PryorsMatinePlan::Bays;++Index)
    {
        if (BayOccupied(Index,Ignore)) continue;
        bool bHeld=false;
        for (const auto& Entry:ReservedBays) bHeld|=Entry.Key.IsValid() && Entry.Key!=Key && Entry.Value==Index;
        if (!bHeld) return Index;
        // Its owner drove away. Better than turning somebody down with an empty bay in sight.
        if (Lent==INDEX_NONE) Lent=Index;
    }
    return Lent;
}

APryorsCar* APryorsLobbyMode::OwnCar(const APryorsPlayerController& PC) const
{
    for (TActorIterator<APryorsCar> It(GetWorld());It;++It) if (It->GetOwner()==&PC) return *It;
    return nullptr;
}

void APryorsLobbyMode::RequestCar(APryorsPlayerController& PC,int32 RequestedModel,int32 RequestedCoat,int32 RequestedSkin)
{
    if (!HasAuthority() || Away.Contains(&PC)) return;
    const TWeakObjectPtr<APryorsPlayerController> Key(&PC);
    const int32 Model=APryorsCar::IsCivilianCar(RequestedModel) ? RequestedModel : APryorsCar::DefaultCar;
    const int32 Coat=APryorsCar::Coats().IsValidIndex(RequestedCoat) ? RequestedCoat : 0;
    const int32 Skin=PryorsSC::WearableSkin(RequestedSkin,Model,PC.IsLocalController());
    PendingCars.Remove(Key);
    APryorsCar* Own=OwnCar(PC);
    if (Own && (Own->Driver || Own->Seats()>0 || Own->HasRemainingRiders()))
    {
        PC.CityNotice(TEXT("Your car is occupied"),true);
        return;
    }
    // A car standing in its own bay stays there, whoever is beside it.
    const int32* Held=ReservedBays.Find(Key);
    const bool bParked=Own && Held && Own->FleetIndex()==Model && FMath::Abs(Own->Speed)<1 &&
        FVector::Dist2D(Own->GetActorLocation(),PryorsMatine::Bay(*Held).GetLocation())<25 &&
        Own->GetActorRotation().Equals(PryorsMatine::Bay(*Held).Rotator(),3.);
    const int32 BayIndex=bParked ? *Held : AvailableBay(PC,Own);
    if (BayIndex==INDEX_NONE)
    {
        PC.CityNotice(TEXT("No free parking bay"),true);
        return;
    }
    if (!PryorsFleetMeshes::PrepareGarageCar(Model))
    {
        // Tick asks again, and the bay is chosen anew then. Nothing is held for a model that is still loading.
        PendingCars.Add(Key,FCarRequest{Model,Coat,Skin});
        return;
    }
    // One bay for each player. From here to the end nothing else runs, so two requests never see the same free bay.
    for (auto It=ReservedBays.CreateIterator();It;++It) if (It.Value()==BayIndex) It.RemoveCurrent();
    ReservedBays.Add(Key,BayIndex);
    const FTransform Place(PryorsMatine::Bay(BayIndex).GetRotation(),PryorsMatine::Bay(BayIndex).GetLocation()+FVector(0,0,73));
    const bool bNew=!Own;
    if (bNew)
    {
        FActorSpawnParameters Spawning;
        Spawning.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        Spawning.bDeferConstruction=true;
        Own=GetWorld()->SpawnActor<APryorsCar>(Place.GetLocation(),Place.Rotator(),Spawning);
        if (Own)
        {
            Own->SetOwner(&PC);
            Own->SetSkin(Skin);
            Own->FinishSpawning(Place);
        }
    }
    if (Own && !bParked)
    {
        // Stops it, puts it upright and closes it, wherever it was left.
        Own->SetGarageHome(Place.GetLocation());
        Own->Park();
    }
    if (!Own || !Own->SelectFleetCar(Model))
    {
        if (bNew)
        {
            if (Own) Own->Destroy();
            ReservedBays.Remove(Key);
        }
        PC.CityNotice(TEXT("Car delivery unavailable"),true);
        return;
    }
    Own->SetSkin(Skin); // a new car starts as the default model, which could not take one
    Own->SetCoat(Coat);
    PC.GarageVehicle=Own;
    PC.CityNotice(bParked ? TEXT("Your car is already here") : TEXT("Your car is ready"));
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOBBY car=%d bay=%d"),Model,BayIndex);
}

void APryorsLobbyMode::ReleasePlayer(APryorsPlayerController& PC)
{
    const TWeakObjectPtr<APryorsPlayerController> Key(&PC);
    if (APryorsCar* Own=OwnCar(PC))
    {
        // With friends still inside, the car goes when the last one gets out.
        Own->PlayerLeaving(&PC);
        if (Own->Seats()==0) Own->Destroy();
    }
    PC.GarageVehicle.Reset();
    ReservedBays.Remove(Key);
    PendingCars.Remove(Key);
}

void APryorsLobbyMode::Tick(float Dt)
{
    Super::Tick(Dt);
    TArray<TWeakObjectPtr<APryorsPlayerController>> Pending;
    Pending.Reserve(PendingCars.Num());
    for (const auto& Entry:PendingCars) Pending.Add(Entry.Key);
    for (const auto& Key:Pending)
    {
        auto* Requester=Key.Get();
        const FCarRequest* Request=PendingCars.Find(Key);
        if (Requester && Request)
        {
            const FCarRequest Copy=*Request;
            RequestCar(*Requester,Copy.Model,Copy.Coat,Copy.Skin);
        }
    }
    auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController());
    auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!Player) return;
    Games.Tick(*PC,Dt,Modal() || Away.Contains(PC) || PC->SettingsOpen());
    Tables.Tick(*PC,Dt);
    if (Storage.IsOpen())
    {
        Storage.Tick(*PC);
        // What goes to the city may have changed.
        if (!Storage.IsOpen()) PC->EquipLobby(*Player);
    }
    if (bFell || Player->GetActorLocation().Z<-500)
    {
        bFell=false;
        Tables.Leave(*PC,true);
        ResetRunner(Player,true);
        return;
    }
    // On foot or in a car, the map opens on every side.
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        auto* Each=Cast<APryorsPlayerController>(It->Get());
        const auto* Walker=Each ? Cast<APryorsCharacter>(Each->GetPawn()) : nullptr;
        if (!Walker || Away.Contains(Each)) continue;
        const double Room=Left(*Each);
        if (Room<0) { OpenMap(*Each); continue; }
        if (Room<PryorsMatinePlan::Margin) continue;
        const AActor* Mover=Walker->Ride ? static_cast<const AActor*>(Walker->Ride.Get()) : Walker;
        Inside.Add(Each,FInside{Mover->GetActorLocation(),Mover->GetActorRotation().Yaw});
    }
}

double APryorsLobbyMode::Left(const APryorsPlayerController& PC)
{
    const auto* Player=Cast<APryorsCharacter>(PC.GetPawn());
    if (!Player) return PryorsMatinePlan::Margin;
    const FVector Here=Player->Ride ? Player->Ride->GetActorLocation() : Player->GetActorLocation();
    return PryorsMatinePlan::Room(Here.Y/100,Here.X/100);
}

void APryorsLobbyMode::OpenMap(APryorsPlayerController& PC)
{
    auto* Player=Cast<APryorsCharacter>(PC.GetPawn());
    if (!Player || Away.Contains(&PC)) return;
    Away.Add(&PC);
    // Nobody goes on moving behind the map.
    if (APryorsCar* Car=Player->Ride)
    {
        if (Car->Driver==Player) Car->Stand(Car->GetActorLocation(),Car->GetActorRotation().Yaw);
    }
    else Player->GetCharacterMovement()->StopMovementImmediately();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOBBY map"));
    PC.ClientLobbyMap();
}

void APryorsLobbyMode::Return(APryorsPlayerController& PC)
{
    if (!Away.Remove(&PC)) return;
    auto* Player=Cast<APryorsCharacter>(PC.GetPawn());
    // Opened with the key, the player never left the yard and stays where they are.
    const FInside* Last=Inside.Find(&PC);
    if (!Player || !Last || Left(PC)>=PryorsMatinePlan::Margin) return;
    // Facing out, they would leave again at the next step.
    const FVector Ahead=Last->At+FRotator(0,Last->Yaw,0).Vector()*100;
    const bool bOut=PryorsMatinePlan::Room(Ahead.Y/100,Ahead.X/100)<PryorsMatinePlan::Room(Last->At.Y/100,Last->At.X/100);
    const double Yaw=FRotator::NormalizeAxis(Last->Yaw+(bOut ? 180 : 0));
    APryorsCar* Car=Player->Ride;
    if (Car && Car->Driver!=Player)
    {
        // The car belongs to whoever drives it. A passenger goes back on foot.
        Player->Dismount(true);
        Car=nullptr;
    }
    if (Car)
    {
        const FRotator Facing(0,Yaw,0);
        FVector Free=Last->At;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PipasCarReturn),false);
        Query.AddIgnoredActor(Car);
        Query.AddIgnoredActor(Player);
        const auto CarFits=[&](const FVector& At)
        {
            if (PryorsMatinePlan::Room(At.Y/100,At.X/100)<PryorsMatinePlan::Margin) return false;
            if (APryorsCar::IsParkingBlocked(*GetWorld(),Car->FleetIndex(),At,Query,Facing.Quaternion())) return false;
            return !GetWorld()->OverlapBlockingTestByChannel(At,Facing.Quaternion(),ECC_Pawn,
                FCollisionShape::MakeBox(Car->CollisionExtent()),Query);
        };
        bool bFound=CarFits(Free);
        // The car stayed in the yard while the flat map was open. If another
        // player took its saved bay, find a clear nearby place before moving it.
        for (int32 Ring=1;!bFound && Ring<=5;++Ring)
        {
            const double Radius=Ring*240.;
            for (int32 Side=0;Side<12 && !bFound;++Side)
            {
                const double Angle=Side*PI/6.;
                Free=Last->At+FVector(FMath::Cos(Angle)*Radius,FMath::Sin(Angle)*Radius,0);
                bFound=CarFits(Free);
            }
        }
        if (bFound) Car->Stand(Free,Yaw);
        else
        {
            const int32 Bay=AvailableBay(PC,Car);
            if (Bay!=INDEX_NONE)
            {
                const FTransform Place=PryorsMatine::Bay(Bay);
                Car->Stand(Place.GetLocation()+FVector(0,0,73),Place.Rotator().Yaw);
                ReservedBays.Add(&PC,Bay);
            }
            else
            {
                // No safe car-sized space is available. Leave the car where it
                // remained during the map and return its driver on foot below.
                Player->Dismount(true);
                Car=nullptr;
            }
        }
    }
    if (!Car)
    {
        Player->GetCharacterMovement()->StopMovementImmediately();
        const FRotator Facing(0,Yaw,0);
        const FVector Base(Last->At.X,Last->At.Y,PryorsMatine::Start().GetLocation().Z+100);
        FVector Free=Base;
        bool bFound=GetWorld()->FindTeleportSpot(Player,Free,Facing) &&
            PryorsMatinePlan::Room(Free.Y/100,Free.X/100)>=PryorsMatinePlan::Margin;
        // Another player may have occupied the saved position while this player
        // was looking at the map. Search nearby yard positions before resetting.
        for (int32 Ring=1;!bFound && Ring<=3;++Ring)
        {
            const double Radius=Ring*110.;
            for (int32 Side=0;Side<8 && !bFound;++Side)
            {
                const double Angle=Side*PI/4.;
                Free=Base+FVector(FMath::Cos(Angle)*Radius,FMath::Sin(Angle)*Radius,0);
                if (PryorsMatinePlan::Room(Free.Y/100,Free.X/100)<PryorsMatinePlan::Margin) continue;
                bFound=GetWorld()->FindTeleportSpot(Player,Free,Facing) &&
                    PryorsMatinePlan::Room(Free.Y/100,Free.X/100)>=PryorsMatinePlan::Margin;
            }
        }
        if (!bFound || !Player->TeleportTo(Free,Facing)) ResetRunner(Player);
    }
    PC.ClientSetRotation(FRotator(0,Yaw,0));
    Player->ForceNetUpdate();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOBBY back car=%d"),int32(Car!=nullptr));
}

void APryorsLobbyMode::CloseStorage(APryorsPlayerController& PC)
{
    if (!Storage.IsOpen()) return;
    if (Storage.BackToMei()) return;
    Storage.Close(PC);
    if (auto* Player=Cast<APryorsCharacter>(PC.GetPawn())) PC.EquipLobby(*Player);
}

int32 APryorsLobbyMode::Spot(const APryorsPlayerController& PC)
{
    using namespace PryorsMatinePlan;
    const auto* Player=Cast<APryorsCharacter>(PC.GetPawn());
    if (!Player || !Player->OnFootNow()) return INDEX_NONE;
    const FVector Here=Player->GetActorLocation(),View=PC.GetControlRotation().Vector().GetSafeNormal2D();
    int32 Best=INDEX_NONE;
    double Nearest=DBL_MAX;
    for (int32 I=0;I<Spots;++I)
    {
        const FUse Each=PryorsMatinePlan::Use(I);
        FVector Way=PryorsMatine::Point(Each.At.X,Each.At.Y)-Here;
        double Away=Way.Size2D()/100;
        if (I>=Roulette)
        {
            // Any free place around a table, looking at the table and not at the place.
            const FTable& Table=PryorsMatinePlan::Tables[I-Roulette];
            const FSpot Place=TablePlace(I-Roulette,{Here.Y/100,Here.X/100});
            Away=(PryorsMatine::Point(Place.X,Place.Y)-Here).Size2D()/100;
            Way=PryorsMatine::Point(Table.Frame.X,Table.Frame.Y)-Here;
        }
        if (Away>Each.Reach || Away>=Nearest || FVector::DotProduct(Way.GetSafeNormal2D(),View)<.45) continue;
        Nearest=Away;
        Best=I;
    }
    return Best;
}

bool APryorsLobbyMode::Use(APryorsPlayerController& PC,int32 Model,int32 Coat,int32 Skin)
{
    using namespace PryorsMatinePlan;
    const int32 Found=Spot(PC);
    if (Found==INDEX_NONE) return false;
    switch (Found)
    {
    case Shop:
        Storage.Open(PC,FPryorsHomePanel::EPage::Mei);
        break;
    case Popcorn:
        Games.Play(PC,Found); break;
    case Cans: Storage.Open(PC,FPryorsHomePanel::EPage::Store); break;
    case Police:
        PryorsRoles::SetEnlisted(!PryorsRoles::Enlisted());
        PC.CityNotice(PryorsRoles::Enlisted() ? TEXT("Police / On duty the next time you go to the city.") :
            TEXT("Police / You are no longer on the list."));
        break;
    case Garage: RequestCar(PC,Model,Coat,Skin); break;
    case Roulette: case Blackjack: Tables.Join(PC,Found-Roulette); break;
    case Fights: break;
    default: PC.CityNotice(TEXT("Group / Nobody else is here yet.")); break;
    }
    // Closed counters and an empty group have no physical action.
    if ((Found==Cans || Found==Police) && PryorsSfx::CanPlay(GetWorld()))
    {
        static int32 NextTake[Spots]={};
        const int32 Take=NextTake[Found]+1;
        NextTake[Found]=Take%3;
        const FString Name=FString::Printf(TEXT("Cave_Store%s%d_World"),Found==Cans ? TEXT("Latch") : TEXT("Stamp"),Take);
        const FUse Desk=PryorsMatinePlan::Use(Found);
        const FVector At=PryorsMatine::Point(Desk.At.X,Desk.At.Y,1.);
        if (auto* Wave=PryorsSfx::Load(*Name))
            UGameplayStatics::PlaySoundAtLocation(&PC,Wave,At,FRotator::ZeroRotator,.24f,1.f,0.f,PryorsSfx::Direction());
    }
    return true;
}

void APryorsPlayerController::ServerLobbyUse_Implementation(int32 Model,int32 Coat,int32 Skin)
{
    if (auto* Lobby=GetWorld()->GetAuthGameMode<APryorsLobbyMode>()) Lobby->Use(*this,Model,Coat,Skin);
}

void APryorsPlayerController::ServerLobbyLeave_Implementation()
{
    if (auto* Lobby=GetWorld()->GetAuthGameMode<APryorsLobbyMode>()) Lobby->OpenMap(*this);
}

void APryorsPlayerController::ServerLobbyReturn_Implementation()
{
    if (auto* Lobby=GetWorld()->GetAuthGameMode<APryorsLobbyMode>()) Lobby->Return(*this);
}

void APryorsPlayerController::ClientLobbyMap_Implementation() { PryorsFlatMap::Open(*this); }

void APryorsLobbyMode::Draw(AHUD& HUD,UCanvas& Canvas,const PryorsHUDCanvas::FHUDText& Board,const APryorsPlayerController& PC) const
{
    using namespace PryorsMatinePlan;
    if (Storage.IsOpen()) { Storage.Draw(HUD,Canvas,PC); return; }
    if (Tables.Seated()) { Tables.Draw(HUD,Canvas,PC); return; }
    const int32 Found=Spot(PC);
    if (Found!=INDEX_NONE)
    {
        const FUse Place=PryorsMatinePlan::Use(Found);
        if (Found>=Roulette)
        {
            // Over the edge of the table, on the side of the player.
            const FVector Here=PC.GetPawn()->GetActorLocation();
            const FTable& Table=PryorsMatinePlan::Tables[Found-Roulette];
            const FSpot Nearest=TablePlace(Found-Roulette,{Here.Y/100,Here.X/100});
            const FVector Stand=PryorsMatine::Point(Nearest.X,Nearest.Y);
            const FVector Side=PryorsMatine::Point(-FMath::Sin(Table.Frame.Turn),FMath::Cos(Table.Frame.Turn))/100;
            const double Across=FVector::DotProduct(Stand-PryorsMatine::Point(Table.Frame.X,Table.Frame.Y),Side);
            // To the right of the body, which would hide it.
            const FVector Aside=FRotationMatrix(FRotator(0,PC.GetControlRotation().Yaw,0)).GetUnitAxis(EAxis::Y);
            const FVector Edge=Stand-Side*FMath::Sign(Across)*34+Aside*48+FVector(0,0,Place.High*100);
            // Nobody fights in the yard yet, so that table has nothing to take.
            if (Found==Fights) PryorsPrompt::Action(Board,PC,Edge,PryorsPrompt::Locked,TEXT("No fights yet"));
            else PryorsPrompt::Action(Board,PC,Edge,Found==Roulette ? TEXT("Roulette") : TEXT("Blackjack"));
            return;
        }
        const FString What=Found==Cans ? TEXT("Open your film can") :
            Found==Police ? (PryorsRoles::Enlisted() ? TEXT("Leave the police list") : TEXT("Join the police next time")) :
            Found==Garage ? TEXT("Call your car") : Found==Group ? TEXT("Look for a group") : Games.Caption(Found);
        PryorsPrompt::Action(Board,PC,PryorsMatine::Point(Place.At.X,Place.At.Y,Place.High),What);
    }
}
