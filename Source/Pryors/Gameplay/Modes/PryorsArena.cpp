#include "PryorsArena.h"
#include "PryorsAlpha.h"
#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsCombatKits.h"
#include "PryorsConnection.h"
#include "PryorsFleetMeshes.h"
#include "PryorsGameMode.h"
#include "PryorsFieldGrid.h"
#include "PryorsTownLootRules.h"
#include "PryorsFieldCache.h"
#include "PryorsValuables.h"
#include "PryorsFFACash.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "TimerManager.h"

bool PryorsArena::Active(const UWorld* World)
{
    return World && World->GetMapName().EndsWith(TEXT("FFA"));
}

bool PryorsArena::Protected(const APryorsCharacter& Runner)
{
    if (!Active(Runner.GetWorld())) return false;
    const auto* PC=Cast<APryorsPlayerController>(Runner.GetController());
    return (Runner.HasAuthority() && PC && !PC->ArenaLife.CanFight()) ||
        PryorsFFAScene::IsSafe(Runner.GetActorLocation());
}

void PryorsArena::StartRefills(UWorld& World)
{
    auto* GS=World.GetGameState<APryorsGameState>();
    if (!GS) return;
    FTimerHandle Timer;
    World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(GS,
        [GS,Due=TMap<TWeakObjectPtr<APryorsFieldCache>,double>()]() mutable
    {
        if (!GS->ArenaWinner.IsEmpty()) return;
        auto* W=GS->GetWorld();
        const double Now=W->GetTimeSeconds();
        for (TActorIterator<APryorsFieldCache> It(W);It;++It)
        {
            const auto* Single=Cast<APryorsJewelleryCase>(*It);
            if ((It->HeistSite>-2 && !(Single && Single->TableKind)) || It->FurnitureIndex!=INDEX_NONE || !It->HoldsLoot()) continue;
            const TWeakObjectPtr<APryorsFieldCache> Key(*It);
            if (!It->Stock.IsEmpty()) { Due.Remove(Key); continue; }
            double& Ready=Due.FindOrAdd(Key);
            if (!Ready) Ready=Now+20.;
            if (Now<Ready || It->OpeningBy.IsValid()) continue;
            bool Occupied=false;
            for (TActorIterator<APryorsCharacter> Player(W);Player;++Player)
                if (!Player->Out() && FVector::DistSquared(Player->GetActorLocation(),It->GetActorLocation())<350.*350.)
                { Occupied=true; break; }
            if (Occupied) continue;
            PryorsFFAScene::Refill(**It);
            Due.Remove(Key);
        }
    }),1.f,true);
}

int32 PryorsArena::BuyerAt(const APryorsCharacter& Runner)
{
    for (int32 I=0;I<UE_ARRAY_COUNT(PryorsFFAScene::Buyers);++I)
        if (FVector::Dist2D(Runner.GetActorLocation(),PryorsFFAScene::Buyers[I])<230) return I;
    return INDEX_NONE;
}

PryorsArena::EAction PryorsArena::Near(const APryorsCharacter& Runner)
{
    if (!Active(Runner.GetWorld()) || !Runner.OnFootNow()) return None;
    const FVector At=Runner.GetActorLocation();
    if (FMath::Abs(At.Z-100)>180) return None;
    if (FVector::Dist2D(At,PryorsFFAScene::Safe)<220) return Deposit;
    if (PryorsFFACash::Nearby(Runner)!=INDEX_NONE) return Collect;
    if (BuyerAt(Runner)!=INDEX_NONE) return Sell;
    if (!PryorsFFAScene::IsSafe(At)) return None;
    if (FVector::Dist2D(At,PryorsFFAScene::Counter)<320) return Kit;
    if (FVector::Dist2D(At,PryorsFFAScene::Car)<320) return Drive;
    if (FVector::Dist2D(At,PryorsFFAScene::Exit)<380) return Walk;
    return None;
}

FTransform PryorsArena::ShopStart(int32 Index)
{
    const FVector At=PryorsFFAScene::ShopSpawn+FVector((Index%4)*156-220,(Index/4)*155-140,103);
    return FTransform((PryorsFFAScene::Counter-FVector(At.X,At.Y,0)).Rotation(),At);
}

void PryorsArena::Step(APryorsGameMode& Game)
{
    if (!Game.GetWorld()->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty()) return;
    PryorsAlpha::Step(Game);
#if !UE_BUILD_SHIPPING
    if (FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("FFAProbe")))
    {
        extern void TestPryorsArena(APryorsGameMode&);
        TestPryorsArena(Game);
    }
#endif
    for (TActorIterator<APryorsPlayerController> It(Game.GetWorld());It;++It)
    {
        auto* P=Cast<APryorsCharacter>(It->GetPawn());
        if (!P) continue;
        if (auto* State=P->GetPlayerState<APryorsPlayerState>())
        {
            State->ArenaKills=P->KOs;
            State->ArenaDeaths=P->ArenaDeaths;
            State->ArenaDeposited=P->ArenaBank;
        }
        if (P->Out()) continue;
        const FVector At=P->GetActorLocation();
        if (It->ArenaLife.Phase()==PryorsFFA::EPhase::Shop)
        {
            P->ShieldUntil=P->Clock()+1.;
            if (!PryorsFFAScene::IsSafe(At) || At.Z<-300)
                P->TeleportTo(ShopStart(0).GetLocation(),ShopStart(0).Rotator());
        }
        else if (At.Z<-500 || FMath::Abs(At.X)>15800 || FMath::Abs(At.Y)>12800)
            Game.Eliminate(P);
    }
}

void APryorsPlayerController::ClientArenaKit_Implementation(int32 Selection)
{
    RoomKit=Selection;
    if (auto* GS=GetWorld()->GetGameState<APryorsGameState>(); GS && GS->Block)
        GS->Block->Shop.SetView(*this,FPryorsBlockShop::EView::Closed);
}

void APryorsPlayerController::ServerArenaDraw_Implementation(int32 Kit,int32 Car)
{
    using namespace PryorsArena;
    auto* World=GetWorld();
    auto* Game=World->GetAuthGameMode<APryorsGameMode>();
    auto* GS=World->GetGameState<APryorsGameState>();
    auto* P=Cast<APryorsCharacter>(GetPawn());
    if (!PryorsArena::Active(World) || !Game || !P || !GS || !GS->Block || !FieldReady()) return;
    if (!GS->ArenaWinner.IsEmpty() || P->Out() || ArenaLife.Phase()!=PryorsFFA::EPhase::Shop) return;
    const auto Spot=Near(*P);
    if (Spot!=PryorsArena::Kit && Spot!=PryorsArena::Drive) return;
    if (!PryorsCombatKits::Valid(Kit) || !APryorsCar::IsCivilianCar(Car) || !APryorsCar::IsFourWheeled(Car)) return;
    auto& Shop=GS->Block->Shop;
    if (!ApplyCombatKit(*P,Kit)) return;
    RoomKit=Kit;
    if (!ArenaLife.Select({RoomKit,Car},PryorsCombatKits::Count,true)) return;
    if (!PryorsFleetMeshes::PrepareGarageCar(Car))
    {
        if (!Shop.PendingCars.Contains(this))
        {
            Shop.PendingCars.Add(this,++Shop.NextOrder);
            World->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Kit,Car,World]
            {
                if (GetWorld()!=World) return;
                auto* State=World->GetGameState<APryorsGameState>();
                if (State && State->Block && State->Block->Shop.PendingCars.Remove(this))
                    ServerArenaDraw_Implementation(Kit,Car);
            }));
        }
        return;
    }
    const double Now=P->Clock();
    const bool bDeployed=ArenaLife.Deploy(Now,[&](PryorsFFA::FSelection Choice)
    {
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(FFASpawn),false,P);
        FVector Best;
        double BestScore=-1;
        for (const FVector& Floor:PryorsFFAScene::ArenaSpawns)
        {
            const FVector Point=Floor+FVector(0,0,73);
            if (APryorsCar::IsParkingBlocked(*World,Choice.Car,Point,Query)) continue;
            double Distance=12000;
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                if (*It!=P && !It->Out() && !Protected(**It))
                    Distance=FMath::Min(Distance,FVector::Dist2D(Point,It->GetActorLocation()));
            const double Score=Distance+FMath::FRandRange(0.f,600.f);
            if (Score>BestScore) { BestScore=Score; Best=Point; }
        }
        if (BestScore<0) return false;
        const FRotator Facing=FRotator::ZeroRotator;
        FActorSpawnParameters Params;
        Params.Owner=this;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Vehicle=World->SpawnActor<APryorsCar>(Best,Facing,Params);
        if (!Vehicle || !Vehicle->SelectFleetCar(Choice.Car))
        {
            if (Vehicle) Vehicle->Destroy();
            return false;
        }
        Vehicle->SetGarageHome(Best);
        Vehicle->ResetMotion();
        Vehicle->bEast=P->East();
        Best+=FVector(0,-Vehicle->CollisionExtent().Y-80,30);
        Shop.ClearDeliveredCars(*this);
        RoomKit=Choice.Kit;
        P->StartLife(Best,Facing);
        ResetTestZoneInventory(*P);
        P->ShieldUntil=P->Clock()+3.;
        SetControlRotation(Facing);
        ClientSetRotation(Facing,true);
        Shop.Fleet.Add(Vehicle);
        Shop.Deliveries.Add(Vehicle,this);
        P->ServerUseVehicle(Vehicle,Facing);
        CityNotice(TEXT("Kit ready"));
        ClientArenaKit(RoomKit);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_FFA draw_deployed kit=%d car=%d seated=%d at=%s"),RoomKit,Choice.Car,int32(P->Ride!=nullptr),*Best.ToCompactString());
        return true;
    });
    if (!bDeployed) CityNotice(TEXT("Spawn blocked"),true);
}

void APryorsPlayerController::ServerArena_Implementation(int32 Action,int32 Selection)
{
    using namespace PryorsArena;
    auto* World=GetWorld();
    auto* Game=World->GetAuthGameMode<APryorsGameMode>();
    auto* GS=World->GetGameState<APryorsGameState>();
    auto* P=Cast<APryorsCharacter>(GetPawn());
    if (!PryorsArena::Active(World) || !Game || !P || !GS || !GS->Block || !FieldReady()) return;
    if (!GS->ArenaWinner.IsEmpty()) return;
    auto& Shop=GS->Block->Shop;
    const double Now=P->Clock();
    if (P->Out())
    {
        if (Now<P->ReturnAt || ArenaLife.Phase()!=PryorsFFA::EPhase::Dead) return;
        if (Action==Vendor)
        {
            auto* Start=Game->ChoosePlayerStart(this);
            if (!Start || !ArenaLife.VisitShop(Now)) return;
            RoomKit=INDEX_NONE;
            P->StartLife(Start->GetActorLocation(),Start->GetActorRotation());
            ResetTestZoneInventory(*P);
            SetControlRotation(Start->GetActorRotation());
            ClientSetRotation(Start->GetActorRotation(),true);
            ClientArenaKit(RoomKit);
            return;
        }
        if (Action!=Repeat) return;
    }
    else
    {
        if (Action!=Near(*P)) return;
        if (ArenaLife.CanFight())
        {
            using namespace PryorsFieldGrid;
            if (Action==Collect)
            {
                PryorsFFACash::Take(*this,*P);
                return;
            }
            return;
        }
        if (ArenaLife.Phase()!=PryorsFFA::EPhase::Shop) return;
        if (Action==Kit)
        {
            if (!PryorsCombatKits::Valid(Selection) || !ApplyCombatKit(*P,Selection)) return;
            RoomKit=Selection;
            ClientArenaKit(RoomKit);
            CityNotice(TEXT("Kit ready"));
            return;
        }
        if (Action!=Drive && Action!=Walk) return;
        if (RoomKit==INDEX_NONE) { CityNotice(TEXT("Choose a kit first"),true); return; }
        const int32 Model=Action==Drive ? Selection : INDEX_NONE;
        if (Action==Drive && !APryorsCar::IsCivilianCar(Model)) return;
        if (!ArenaLife.Select({RoomKit,Model},PryorsCombatKits::Count,APryorsCar::IsCivilianCar(Model))) return;
        if (Action==Drive && !PryorsFleetMeshes::PrepareGarageCar(Model))
        {
            if (!Shop.PendingCars.Contains(this))
            {
                Shop.PendingCars.Add(this,++Shop.NextOrder);
                World->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Model,World]
                {
                    if (GetWorld()!=World) return;
                    auto* State=World->GetGameState<APryorsGameState>();
                    if (State && State->Block && State->Block->Shop.PendingCars.Remove(this))
                        ServerArena_Implementation(PryorsArena::Drive,Model);
                }));
            }
            return;
        }
    }

    const bool bDeployed=ArenaLife.Deploy(Now,[&](PryorsFFA::FSelection Choice)
    {
        const bool bCar=Choice.Car!=INDEX_NONE;
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(FFASpawn),false,P);
        FVector Best;
        double BestScore=-1;
        for (const FVector& Floor:PryorsFFAScene::ArenaSpawns)
        {
            const FVector Spot=Floor+FVector(0,0,bCar ? 73 : 103);
            if (bCar ? APryorsCar::IsParkingBlocked(*World,Choice.Car,Spot,Query) :
                World->OverlapBlockingTestByChannel(Spot,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(44,95),Query)) continue;
            double Distance=12000;
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                if (*It!=P && !It->Out() && !Protected(**It))
                    Distance=FMath::Min(Distance,FVector::Dist2D(Spot,It->GetActorLocation()));
            const double Score=Distance+FMath::FRandRange(0.f,600.f);
            if (Score>BestScore) { BestScore=Score; Best=Spot; }
        }
        if (BestScore<0) return false;
        APryorsCar* Vehicle=nullptr;
        FRotator Facing=FRotator(0,(-Best).Rotation().Yaw,0);
        if (bCar)
        {
            Facing=FRotator::ZeroRotator;
            FActorSpawnParameters Params;
            Params.Owner=this;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Vehicle=World->SpawnActor<APryorsCar>(Best,Facing,Params);
            if (!Vehicle || !Vehicle->SelectFleetCar(Choice.Car))
            {
                if (Vehicle) Vehicle->Destroy();
                return false;
            }
            Vehicle->SetGarageHome(Best);
            Vehicle->ResetMotion();
            Vehicle->bEast=P->East();
            Best+=FVector(0,-Vehicle->CollisionExtent().Y-80,30);
        }
        Shop.ClearDeliveredCars(*this);
        RoomKit=Choice.Kit;
        P->StartLife(Best,Facing);
        ResetTestZoneInventory(*P);
        P->ShieldUntil=P->Clock()+3.;
        SetControlRotation(Facing);
        ClientSetRotation(Facing,true);
        if (Vehicle)
        {
            Shop.Fleet.Add(Vehicle);
            Shop.Deliveries.Add(Vehicle,this);
            P->ServerUseVehicle(Vehicle,Facing);
            CityNotice(TEXT("Car ready"));
        }
        ClientArenaKit(RoomKit);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_FFA deployed kit=%d car=%d seated=%d at=%s"),RoomKit,Choice.Car,int32(P->Ride!=nullptr),*Best.ToCompactString());
        return true;
    });
    if (!bDeployed) CityNotice(TEXT("Spawn blocked"),true);
}
