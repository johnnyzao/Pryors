#include "PryorsPracticeCargo.h"
#include "PryorsAlpha.h"
#include "PryorsCashRules.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace PryorsPracticeCargo
{
    constexpr uint8 CrateKind=134, GoldKind=130;
    constexpr float RefillSeconds=30.f;
    enum EAction : uint8 { None, Take, Deliver, Collect };

    APryorsPracticeCargo* Find(const UWorld* World)
    {
        for (TActorIterator<APryorsPracticeCargo> It(World);It;++It) return *It;
        return nullptr;
    }

    static int32 Price(const FPryorsFieldItem& Item)
    {
        if (Item.bPersonal || Item.Cell>=PryorsFieldGrid::Capacity ||
            (Item.Kind!=CrateKind && Item.Kind!=GoldKind)) return 0;
        return PryorsFieldGrid::SaleValue(Item);
    }

    static int32 Total(const APryorsPlayerController& PC)
    {
        int32 Amount=0;
        for (const auto& Item:PC.SeizablePack()) Amount+=Price(Item);
        return Amount;
    }

    static bool Near(const APryorsCharacter& Runner,const FVector& Point)
    {
        const FVector Delta=Runner.GetActorLocation()-FPryorsBlock::Origin-Point;
        return FMath::Abs(Delta.X)<=115 && Delta.Y>=-185 && Delta.Y<=-40 && FMath::Abs(Delta.Z-90)<80;
    }

    static FVector NearestTable(const APryorsCharacter& Runner,int32 Payment)
    {
        const FVector Local=Runner.GetActorLocation()-FPryorsBlock::Origin;
        if (Payment>0 && Payment<=500) return BuyerPoint;
        return FVector::DistSquared2D(Local,BuyerPoint)<=FVector::DistSquared2D(Local,SecondPoint) ? BuyerPoint : SecondPoint;
    }

    static EAction Focus(const APryorsPlayerController& PC,const APryorsCharacter& Runner,
        const APryorsPracticeCargo& Post)
    {
        if (!PC.FieldReady() || PC.SaleStart>=0 || Runner.GetController()!=&PC || !Runner.OnFootNow() ||
            !Runner.GetCharacterMovement()->IsMovingOnGround() || Runner.HasCase() || Runner.HandsTaken()) return None;
        if (Post.bCrateReady && Near(Runner,SourcePoint)) return Take;
        // The window always wins inside its interaction area, even when carrying gold.
        if (PC.FencePoint(Runner)!=INDEX_NONE) return None;
        const FVector Offset=Runner.GetActorLocation()-FPryorsBlock::Origin-NearestTable(Runner,Post.Payment);
        if (FMath::Abs(Offset.Z-90)>=80 || Offset.SizeSquared2D()>180.*180. || Offset.X < -95) return None;
        if (Post.Payment>0) return Collect;
        return Total(PC)>0 ? Deliver : None;
    }

    void Tick(APryorsPlayerController& PC,APryorsCharacter& Runner)
    {
        auto* World=PC.GetWorld();
        const auto* State=World->GetGameState<APryorsGameState>();
        if (!PC.HasAuthority() || !State || !State->Block || State->Block->bHome ||
            !PryorsAlpha::Equips(World) || Find(World)) return;
        World->SpawnActor<APryorsPracticeCargo>(FPryorsBlock::Origin,FRotator::ZeroRotator);
    }

    bool TryUse(APryorsPlayerController& PC,const APryorsCharacter& Runner)
    {
        const auto* Post=Find(PC.GetWorld());
        if (!Post) return false;
        const EAction Action=Focus(PC,Runner,*Post);
        if (Action==None) return false;
        PC.ServerPracticeCargo(Action);
        return true;
    }

    bool Prompt(const APryorsPlayerController& PC,const APryorsCharacter& Runner,FVector& At,FString& Label)
    {
        const auto* Post=Find(PC.GetWorld());
        if (!Post) return false;
        const EAction Action=Focus(PC,Runner,*Post);
        if (Action==None) return false;
        At=FPryorsBlock::Origin+(Action==Take ? SourcePoint : NearestTable(Runner,Post->Payment))+FVector(0,0,100);
        if (Action==Take) Label=TEXT("Take cargo");
        else if (Action==Deliver) Label=FString::Printf(TEXT("Sell cargo   /   $%d"),Total(PC));
        else Label=FString::Printf(TEXT("Take cash   /   $%d"),Post->Payment);
        return true;
    }
}

APryorsPracticeCargo::APryorsPracticeCargo()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("CargoPost"));
    Crate=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Crate"));
    Crate->SetupAttachment(RootComponent);
    Crate->SetRelativeLocation(PryorsPracticeCargo::SourcePoint);
    Crate->SetCollisionProfileName(TEXT("BlockAll"));
    Table=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Table"));
    Table->SetupAttachment(RootComponent);
    Table->SetRelativeLocationAndRotation(PryorsPracticeCargo::BuyerPoint,FRotator(0,90,0));
    Table->SetCollisionProfileName(TEXT("BlockAll"));
    SecondTable=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SecondTable"));
    SecondTable->SetupAttachment(RootComponent);
    SecondTable->SetRelativeLocation(PryorsPracticeCargo::SecondPoint);
    SecondTable->SetCollisionProfileName(TEXT("BlockAll"));
    Notes=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("PaymentBundles"));
    Notes->SetupAttachment(RootComponent);
    Notes->SetCanEverAffectNavigation(false);
    Notes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Bricks=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("PaymentBricks"));
    Bricks->SetupAttachment(RootComponent);
    Bricks->SetCanEverAffectNavigation(false);
    Bricks->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void APryorsPracticeCargo::BeginPlay()
{
    Super::BeginPlay();
    Crate->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_WoodCrate.SM_WoodCrate")));
    Table->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashTable.SM_CashTable")));
    SecondTable->SetStaticMesh(Table->GetStaticMesh());
    Bricks->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick.SM_CashBrick")));
    Notes->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack.SM_CashStack")));
    OnRep_Stock();
}

void APryorsPracticeCargo::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsPracticeCargo,bCrateReady);
    DOREPLIFETIME(APryorsPracticeCargo,Payment);
}

int32 APryorsPracticeCargo::BundleCount() const
{
    return Notes->GetInstanceCount()+5*Bricks->GetInstanceCount();
}

void APryorsPracticeCargo::OnRep_Stock()
{
    Crate->SetVisibility(bCrateReady);
    Crate->SetCollisionEnabled(bCrateReady ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    // Only the exact payment replicates. The first $50k fills 100 bundles, then
    // use larger denominations to keep the two tabletops readable at high values.
    using namespace PryorsCashRules;
    const int32 AmountOnTable=FMath::Max(Payment,0);
    const int32 Excess=FMath::Max(AmountOnTable-50000,0);
    const int32 Bundles=FMath::Min(2*Slots*5,(FMath::Min(AmountOnTable,50000)+499)/500+
        Excess/5000+(Excess%5000!=0));
    Notes->SetVisibility(Bundles>0);
    if (BundleCount()==Bundles) return;
    Notes->ClearInstances();
    Bricks->ClearInstances();
    TArray<FTransform> Loose,Full;
    Loose.Reserve(8);
    Full.Reserve(Bundles/5);
    for (int32 I=0;I<Bundles;++I)
    {
        const bool Right=(I%2)!=0;
        const int32 Index=I/2;
        const int32 TableCount=(Bundles+int32(!Right))/2;
        const bool Complete=Index/5<TableCount/5;
        if (Complete && Index%5) continue;
        const auto& Place=Spots[Index/5];
        const FVector Centre=Right ? PryorsPracticeCargo::SecondPoint : PryorsPracticeCargo::BuyerPoint;
        const FVector At=Centre+FVector(Right ? -Place.Y : -Place.X,Right ? Place.X : Place.Y,
            78.+Place.Z+Thickness*(Index%5));
        FRandomStream Jitter(18174+I);
        (Complete ? Full : Loose).Emplace(FRotator(0,(Right ? 0.f : 90.f)+Jitter.FRandRange(-.35f,.35f),0),At);
    }
    if (Full.Num()) Bricks->AddInstances(Full,false,false,false);
    if (Loose.Num()) Notes->AddInstances(Loose,false,false,false);
}

void APryorsPracticeCargo::SetStock(bool bAvailable,int32 Credits)
{
    if (!HasAuthority()) return;
    if (bCrateReady && !bAvailable)
        GetWorldTimerManager().SetTimer(RefillTimer,this,&APryorsPracticeCargo::Refill,PryorsPracticeCargo::RefillSeconds,false);
    bCrateReady=bAvailable;
    Payment=Credits;
    OnRep_Stock();
    ForceNetUpdate();
}

void APryorsPracticeCargo::Refill()
{
    SetStock(true,Payment);
}

void APryorsPlayerController::ServerPracticeCargo_Implementation(uint8 Action)
{
    using namespace PryorsPracticeCargo;
    const auto* Runner=Cast<APryorsCharacter>(GetPawn());
    auto* Post=PryorsPracticeCargo::Find(GetWorld());
    if (!Runner || !Post || FieldAuthorityMode || Action==None || Focus(*this,*Runner,*Post)!=Action) return;
    if (Action==Take)
    {
        if (!GrantHeistItem(CrateKind)) { CityNotice(TEXT("No room for cargo"),true); return; }
        Post->SetStock(false,Post->Payment);
    }
    else if (Action==Deliver)
    {
        const int32 Amount=Total(*this);
        FieldPack.RemoveAll([this](const FPryorsFieldItem& Item)
        {
            if (Price(Item)<=0) return false;
            for (int32& Key:FieldShortcuts) if (Key==Item.Id) Key=0;
            return true;
        });
        Post->SetStock(Post->bCrateReady,Amount);
        ForceNetUpdate();
    }
    else if (Action==Collect)
    {
        const int32 TakeAmount=FMath::Min(Post->Payment,PryorsFieldGrid::CashStack);
        if (!GrantFieldCash(TakeAmount)) { CityNotice(TEXT("No room for cash"),true); return; }
        Post->SetStock(Post->bCrateReady,Post->Payment-TakeAmount);
        CityNotice(TEXT("Cash in backpack"));
    }
}
