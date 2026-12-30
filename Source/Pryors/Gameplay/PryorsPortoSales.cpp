#include "PryorsPortoSales.h"
#include "PryorsAlpha.h"
#include "Heists/Missions/HeistMissions.h"
#include "Heists/Missions/MissionRules.h"
#include "PryorsCashRules.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsMaps.h"
#include "PryorsNpcPose.h"
#include "PryorsRoles.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Net/UnrealNetwork.h"

namespace
{
    // Match the existing bundles and the two tables in Selling/selling.py.
    FVector Sill() { return PryorsAlpha::SalePoints[0]+PryorsAlpha::CounterOffset; }

    bool OnFoot(const APryorsCharacter& Runner)
    {
        return PryorsMaps::IsTwin(Runner.GetWorld()) && Runner.OnFootNow() && !Runner.Out() &&
            !Runner.Surrendered() && !Runner.InCustody() && !Runner.Downed() && !Runner.HasCase() &&
            !Runner.HandsTaken() && Runner.GetCharacterMovement()->IsMovingOnGround();
    }

    bool AtWindow(const FVector& Local)
    {
        return FMath::Abs(Local.Z-90)<80 && Local.X>=80 && Local.X<=250 &&
            FMath::Abs(Local.Y)<=PryorsAlpha::SaleRadius;
    }
}

void APryorsPortoSale::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsPortoSale,bCargo);
}

void APryorsPortoSale::BeginPlay()
{
    bCrateReady=false;
    Notes->SetRelativeLocation(-Sill());
    Bricks->SetRelativeLocation(-Sill());
    Super::BeginPlay();
    for (auto* Part : {Crate.Get(),Safe.Get(),Table.Get(),SecondTable.Get()})
    {
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetStaticMesh(nullptr);
    }
    PryorsNpcPose::SpawnReceiver(*this,FVector(0,0,127));
}

void PryorsPortoSales::Start(UWorld& World)
{
    if (!PryorsMaps::IsTwin(&World) || World.GetNetMode()==NM_Client) return;
    if (TActorIterator<APryorsPortoSale> Existing(&World); Existing) return;
    int32 Windows=0,Loads=0;
    for (TActorIterator<AStaticMeshActor> Truck(&World);Truck;++Truck)
    {
        if (!Truck->ActorHasTag(TEXT("PortoSelling"))) continue;
        const bool bCargo=Truck->ActorHasTag(TEXT("PortoSaleCargo"));
        if (!bCargo && !Truck->ActorHasTag(TEXT("PortoSaleWindow"))) continue;
        const FTransform Pose(FRotator(0,Truck->GetActorRotation().Yaw-90,0),Truck->GetActorLocation());
        auto* Stop=World.SpawnActorDeferred<APryorsPortoSale>(APryorsPortoSale::StaticClass(),Pose,
            nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Stop) continue;
        Stop->bCargo=bCargo;
        Stop->FinishSpawning(Pose);
        bCargo ? ++Loads : ++Windows;
    }
    UE_LOG(LogTemp,Display,TEXT("PORTO_SALES inventory=%d cargo=%d"),Windows,Loads);
}

APryorsPracticeCargo* PryorsPortoSales::Post(const APryorsCharacter& Runner)
{
    if (!PryorsMaps::IsTwin(Runner.GetWorld())) return PryorsPracticeCargo::Find(Runner.GetWorld());
    if (!OnFoot(Runner) || !PryorsRoles::CanRob(Runner)) return nullptr;
    for (TActorIterator<APryorsPortoSale> It(Runner.GetWorld());It;++It)
    {
        if (!AtWindow(It->GetActorTransform().InverseTransformPosition(Runner.GetActorLocation()))) continue;
        // The active freight job needs its original cargo ID in the specified van.
        if (It->bCargo)
        {
            const auto* PC=Runner.GetController();
            const auto* Board=PC ? PC->FindComponentByClass<UHeistMissions>() : nullptr;
            if (Board && Board->ActiveName()==UHeistMissions::MissionName(BayHeists::Missions::SpecialDelivery))
                return nullptr;
        }
        return *It;
    }
    return nullptr;
}

int32 PryorsPortoSales::PriceList(const APryorsCharacter& Runner)
{
    const auto* Stop=Cast<APryorsPortoSale>(Post(Runner));
    return Stop ? (Stop->bCargo ? Cargo : Inventory) : INDEX_NONE;
}

APryorsPortoSale* PryorsPortoSales::CashAt(const APryorsCharacter& Runner,FVector* At)
{
    if (!OnFoot(Runner)) return nullptr;
    for (TActorIterator<APryorsPortoSale> It(Runner.GetWorld());It;++It)
    {
        if (It->Payment<=0) continue;
        const auto& Pose=It->GetActorTransform();
        const FVector Local=Pose.InverseTransformPosition(Runner.GetActorLocation());
        if (Local.X<0 || AtWindow(Local) || FMath::Abs(Local.Z-90)>=80) continue;
        const FVector First=PryorsPracticeCargo::BuyerPoint-Sill();
        const FVector Second=PryorsPracticeCargo::SecondPoint-Sill();
        const FVector Table=It->Payment>500 &&
            FVector::DistSquared2D(Local,Second)<FVector::DistSquared2D(Local,First) ? Second : First;
        if (FVector::DistSquared2D(Local,Table)>180.*180.) continue;
        if (At) *At=Pose.TransformPosition(Table+FVector(0,0,82));
        return *It;
    }
    return nullptr;
}

void PryorsPortoSales::Collect(APryorsPlayerController& PC,APryorsCharacter& Runner,AActor* Target)
{
    FVector TableAt;
    auto* Stop=CashAt(Runner,&TableAt);
    if (!Stop || Stop!=Target || !PC.HasAuthority() || !PC.FieldReady() || PC.SaleStart>=0 ||
        PC.GetPawn()!=&Runner || !PC.CanReachNow(Runner)) return;
    const int32 Amount=PryorsCashRules::Take(Stop->Payment);
    if (!PC.HasRoomFor(PryorsFieldGrid::Cash,Amount))
    {
        PC.CityNotice(TEXT("No room for cash"),true);
        return;
    }
    PC.TakeAtContact(Runner,[&PC,Weak=TWeakObjectPtr<APryorsPortoSale>(Stop)]()
    {
        auto* Counter=Weak.Get();
        const auto* Hand=Cast<APryorsCharacter>(PC.GetPawn());
        if (!Counter || !Hand || PC.SaleStart>=0 || !PC.FieldReady() || CashAt(*Hand)!=Counter) return false;
        const int32 Taken=PryorsCashRules::Take(Counter->Payment);
        if (!Taken || !PC.GrantFieldCash(Taken)) return false;
        Counter->SetStock(false,Counter->Payment-Taken);
        PC.CityNotice(TEXT("Cash in backpack"));
        return true;
    });
    Stop->MulticastCollect(&Runner,Amount,TableAt);
}

bool PryorsPortoSales::Prompt(const APryorsCharacter& Runner,FVector& At,FString& Label)
{
    if (!PryorsMaps::IsTwin(Runner.GetWorld())) return false;
    if (const auto* Stop=Cast<APryorsPortoSale>(Post(Runner)))
    {
        At=Stop->GetActorLocation()+FVector(0,0,253);
        Label=Stop->bCargo ? TEXT("Special cargo") : TEXT("Sell loot");
        return true;
    }
    if (const auto* Stop=CashAt(Runner,&At))
    {
        Label=FString::Printf(TEXT("Take cash   /   $%d"),Stop->Payment);
        return true;
    }
    return false;
}
