#include "PryorsFFACash.h"
#include "PryorsArena.h"
#include "PryorsAlpha.h"
#include "PryorsPracticeCargo.h"
#include "PryorsCashRules.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsLootGesture.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Net/UnrealNetwork.h"

namespace CashDeskSim
{
    void Draw(UInstancedStaticMeshComponent& Bricks,UInstancedStaticMeshComponent& Notes,const PryorsCashRules::Layout& Layout);
}

namespace
{
    constexpr int32 Buyers=UE_ARRAY_COUNT(PryorsFFAScene::Buyers);

    APryorsFFACash* FindPayment(const UWorld& World,int32 Buyer)
    {
        if (Buyer<0 || Buyer>=Buyers) return nullptr;
        for (TActorIterator<APryorsFFACash> It(&World);It;++It)
            if (It->GetActorLocation().Equals(PryorsFFACash::Point(Buyer))) return *It;
        return nullptr;
    }

    int32 RoomForCash(const APryorsPlayerController& PC,int32 Amount)
    {
        using namespace PryorsFieldGrid;
        auto Pack=PC.SeizablePack();
        int32 Id=MAX_int32-4;
        const auto NextId=[&Id]{ return Id++; };
        int32 Fits=0;
        while (Fits<Amount)
        {
            const int32 Count=FMath::Min(CashStack,Amount-Fits);
            if (!AddUnits(Pack,Cash,Count,false,NextId,PC.FieldPackCells())) break;
            Fits+=Count;
        }
        // A partly filled stack may still have room even with every cell occupied.
        for (const auto& Item:Pack)
            if (Item.Kind==Cash && !Item.bPersonal) Fits+=CashStack-Item.Count;
        return FMath::Min(Fits,Amount);
    }
}

APryorsFFACash::APryorsFFACash()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Payment"));
    Notes=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Bundles"));
    Bricks=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Stacks"));
    for (auto* Part:{Notes.Get(),Bricks.Get()})
    {
        Part->SetupAttachment(RootComponent);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
}

void APryorsFFACash::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsFFACash,Payment);
}

void APryorsFFACash::SetBalance(int32 Amount)
{
    if (!HasAuthority() || Amount<0) return;
    Payment=Amount;
    OnRep_Payment();
    ForceNetUpdate();
}

void APryorsFFACash::OnRep_Payment()
{
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    if (!Notes->GetStaticMesh())
        Notes->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack.SM_CashStack")));
    if (!Bricks->GetStaticMesh())
        Bricks->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick.SM_CashBrick")));
    PryorsCashRules::Layout Layout;
    Layout.Set(Payment);
    CashDeskSim::Draw(*Bricks,*Notes,Layout);
}

void APryorsFFACash::Collect_Implementation(APryorsCharacter* Runner)
{
    if (!Runner || GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    const uint8 Kind=PryorsFieldGrid::Cash;
    PryorsLootGesture::Play(*Runner,1,MakeArrayView(&Kind,1));
}

FVector PryorsFFACash::Point(int32 Buyer)
{
    return Buyer>=0 && Buyer<Buyers ? PryorsFFAScene::Buyers[Buyer]+FVector(-145,-470,78) : FVector::ZeroVector;
}

int32 PryorsFFACash::Balance(const UWorld& World,int32 Buyer)
{
    const auto* Table=FindPayment(World,Buyer);
    return Table ? Table->Balance() : 0;
}

FVector PryorsFFACash::Window(int32 Buyer)
{
    return PryorsFFAScene::Buyers[Buyer]+PryorsAlpha::CounterOffset+FVector(0,0,127);
}

void APryorsFFACash::Seller_Implementation(uint8 Cue)
{
    for (int32 I=0;I<Buyers;++I)
        if (GetActorLocation().Equals(PryorsFFACash::Point(I)))
            PryorsPracticeCargo::PlaySeller(*this,PryorsFFACash::Window(I),Cue,NextSellerLine);
}

APryorsFFACash* PryorsFFACash::Desk(UWorld& World,int32 Buyer)
{
    if (!PryorsArena::Active(&World) || World.GetNetMode()==NM_Client || Buyer<0 || Buyer>=Buyers) return nullptr;
    if (auto* Table=FindPayment(World,Buyer)) return Table;
    return World.SpawnActor<APryorsFFACash>(Point(Buyer),FRotator(0,180,0));
}

bool PryorsFFACash::Credit(UWorld& World,int32 Buyer,int32 Amount)
{
    if (!PryorsArena::Active(&World) || World.GetNetMode()==NM_Client || Buyer<0 || Buyer>=Buyers || Amount<=0) return false;
    auto* Table=Desk(World,Buyer);
    if (!Table || Table->Balance()>MAX_int32-Amount) return false;
    Table->SetBalance(Table->Balance()+Amount);
    return true;
}

int32 PryorsFFACash::Nearby(const APryorsCharacter& Runner)
{
    const UWorld* World=Runner.GetWorld();
    if (!PryorsArena::Active(World) || !Runner.OnFootNow()) return INDEX_NONE;
    for (int32 I=0;I<Buyers;++I)
    {
        const FVector Delta=Runner.GetActorLocation()-Point(I);
        if (Delta.X>=40 && Delta.X<=145 && FMath::Abs(Delta.Y)<=95 && FMath::Abs(Delta.Z)<=80 &&
            Balance(*World,I)>0) return I;
    }
    return INDEX_NONE;
}

bool PryorsFFACash::Take(APryorsPlayerController& PC,APryorsCharacter& Runner)
{
    if (!PC.HasAuthority() || PC.GetPawn()!=&Runner || !PC.ArenaLife.CanFight()) return false;
    const int32 Buyer=Nearby(Runner);
    if (Buyer==INDEX_NONE) return false;
    if (!PC.CanReachNow(Runner) || !PC.FieldReady() || Runner.HandsTaken() || !PryorsLootGesture::Stands(Runner) ||
        !Runner.GetCharacterMovement()->IsMovingOnGround()) return true;
    auto* Table=FindPayment(*PC.GetWorld(),Buyer);
    if (!Table) return false;
    const int32 Amount=RoomForCash(PC,PryorsCashRules::Take(Table->Balance()));
    if (!Amount)
    {
        PC.CityNotice(TEXT("No room for cash"),true);
        return true;
    }
    // The money leaves the table as the hand gets to it.
    PC.TakeAtContact(Runner,[&PC,Buyer]()
    {
        auto* Hand=Cast<APryorsCharacter>(PC.GetPawn());
        auto* Payment=Hand && PC.ArenaLife.CanFight() && Nearby(*Hand)==Buyer ? FindPayment(*PC.GetWorld(),Buyer) : nullptr;
        const int32 Taken=Payment ? RoomForCash(PC,PryorsCashRules::Take(Payment->Balance())) : 0;
        if (!Taken || !PC.GrantFieldCash(Taken)) return false;
        Payment->SetBalance(Payment->Balance()-Taken);
        return true;
    });
    Table->Collect(&Runner);
    return true;
}
