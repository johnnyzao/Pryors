#include "PryorsMarket.h"
#include "PryorsMarketPlan.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsInteraction.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

namespace PryorsMarketPlan
{
    namespace Grid=PryorsFieldGrid;
    struct FProduct { const TCHAR* Mesh; FVector Size; };
    static const FProduct Products[]={
        {TEXT("Tea"),FVector(6.9,12,13.32)},
        {TEXT("Coffee"),FVector(8.7,11.6,18.3)},
        {TEXT("Rice"),FVector(9.3,15,21.8)},
        {TEXT("Milk"),FVector(9.7,9.7,23.5)},
        {TEXT("Oil"),FVector(9.6,9.6,26.8)},
        {TEXT("Beans"),FVector(9.04,9.04,12.53)},
        {TEXT("Pasta"),FVector(7,11,24.92)},
        {TEXT("Oats"),FVector(9,15,23.02)},
        {TEXT("Water"),FVector(8.7,8.7,25.9)},
        {TEXT("Red"),FVector(8.2,8.2,27.8)},
        {TEXT("Orange"),FVector(9.8,10.1,24.1)},
        {TEXT("Apple"),FVector(9.6,9.6,9.604)},
        {TEXT("Pear"),FVector(8.6,8.6,12.763)},
        {TEXT("Tangerine"),FVector(9.8,9.8,8.379)},
        {TEXT("Cabbage"),FVector(16.626,16.626,14.751)},
    };
    static_assert(UE_ARRAY_COUNT(Products)==Grid::GroceryLast-Grid::GroceryFirst+1);

    struct FUnit
    {
        FVector Foot;
        int32 Display,Product,Instance;
        double Yaw;
    };
    struct FPlan
    {
        TArray<FUnit> Units;
        TArray<int32> First;
        FPlan()
        {
            int32 Instances[UE_ARRAY_COUNT(Products)]={};
            constexpr int32 FruitY[]={-86,-66,-46,-20,0,20,46,66,86};
            constexpr int32 Dry[]={0,1,2,4,5,6,7,9};
            constexpr int32 Cold[]={3,8,10,9};
            for (int32 I=0;I<int32(UE_ARRAY_COUNT(Displays));++I)
            {
                const auto& D=Displays[I];
                First.Add(Units.Num());
                const auto Place=[&](int32 P,int32 X,int32 Y,int32 Z)
                {
                    // The hall faces south. Vary labels a little within their own bin.
                    const double Facing=D.Yaw+180.;
                    const FVector Position=FVector(-D.X,-D.Y,4)+FRotator(0,Facing,0).RotateVector(FVector(X,Y,Z));
                    const double Turn=((Units.Num()*13+I*3)%11-5)*(P>=11 ? 2. : .7);
                    Units.Add({Position,I,P,Instances[P]++,Facing+Turn});
                };
                if (D.Model==Fruit)
                {
                    for (int32 X : {22,0,-22})
                        for (int32 J=0;J<9;++J)
                            Place(11+(I+J/3)%4,X,FruitY[J],69);
                    continue;
                }
                const bool Chilled=D.Model==Cooler, Glass=D.Model==Window;
                for (int32 Tier=0;Tier<(Glass ? 2 : 4);++Tier)
                    for (int32 Depth=0;Depth<2;++Depth)
                        for (int32 J=0;J<8;++J)
                        {
                            const int32 Group=I+Tier*2+J/4;
                            const int32 P=Glass ? (I*3+Tier*2+J/4)%11 : Chilled ? Cold[Group%4] : Dry[Group%8];
                            const int32 X=Glass ? 11-21*Depth : Chilled ? 23-28*Depth : 14-23*Depth;
                            Place(P,X,-84+24*J,(Glass ? 60 : Chilled ? 33 : 14)+40*Tier);
                        }
            }
            First.Add(Units.Num());
        }
    };

    static const FPlan& Plan()
    {
        static const FPlan Data;
        return Data;
    }
}

FVector APryorsMarket::Centre()
{
    return FPryorsBlock::Origin+FVector(PryorsMarketPlan::CentreX,PryorsMarketPlan::CentreY,0);
}

UStaticMesh* APryorsMarket::ProductMesh(uint8 Kind)
{
    if (!PryorsFieldGrid::IsGrocery(Kind)) return nullptr;
    return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_MarketGoods_%s"),
        PryorsMarketPlan::Products[Kind-PryorsFieldGrid::GroceryFirst].Mesh));
}

APryorsMarket::APryorsMarket()
{
    bReplicates=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Market")));
}

void APryorsMarket::Build(AActor& Owner)
{
    UWorld* World=Owner.GetWorld();
    if (World->GetNetMode()==NM_Client || !World->GetMapName().EndsWith(TEXT("TestZone")) || Find(World)) return;
    World->SpawnActor<APryorsMarket>(Centre(),FRotator::ZeroRotator);
}

APryorsMarket* APryorsMarket::Find(UWorld* World)
{
    for (TActorIterator<APryorsMarket> It(World);It;++It) return *It;
    return nullptr;
}

void APryorsMarket::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsMarket,Taken);
}

void APryorsMarket::BeginPlay()
{
    Super::BeginPlay();
    using namespace PryorsMarketPlan;
    if (HasAuthority()) Taken.SetNumZeroed((Capacity()+7)/8);
    UE_LOG(LogTemp,Display,TEXT("MARKET_HALL displays=%d products=%d stock=%d"),int32(UE_ARRAY_COUNT(Displays)),
        int32(UE_ARRAY_COUNT(Products)),Capacity());
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    TArray<FTransform> Transforms[UE_ARRAY_COUNT(Products)];
    for (const auto& Unit:Plan().Units)
        Transforms[Unit.Product].Emplace(FRotator(0,Unit.Yaw,0),Unit.Foot);
    for (int32 P=0;P<int32(UE_ARRAY_COUNT(Products));++P)
    {
        const FString Name=FString(TEXT("SM_MarketGoods_"))+Products[P].Mesh;
        const FString Path=FString(TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/"))+Name+TEXT(".")+Name;
        auto* Batch=NewObject<UInstancedStaticMeshComponent>(this);
        Batch->SetupAttachment(GetRootComponent());
        Batch->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));
        Batch->SetCanEverAffectNavigation(false);
        Batch->SetGenerateOverlapEvents(false);
        Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Batch->SetCastShadow(false);
        Batch->SetCullDistances(2850,3400);
        Batch->AddInstances(Transforms[P],false,false,false);
        Batch->RegisterComponent();
        Goods.Add(Batch);
    }
    Applied.SetNumZeroed((Capacity()+7)/8);
    RefreshStock();
}

void APryorsMarket::RefreshStock()
{
    using namespace PryorsMarketPlan;
    if (Applied.Num()!=Taken.Num()) return;
    for (int32 Byte=0;Byte<Taken.Num();++Byte)
    {
        const uint8 Changed=Applied[Byte]^Taken[Byte];
        if (!Changed) continue;
        for (int32 Bit=0;Bit<8;++Bit)
        {
            const int32 Slot=Byte*8+Bit;
            if (!(Changed&(1<<Bit)) || Slot>=Capacity()) continue;
            const auto& Unit=Plan().Units[Slot];
            const bool Hidden=(Taken[Byte]&(1<<Bit))!=0;
            const FTransform Where(FRotator(0,Unit.Yaw,0),Unit.Foot,FVector(Hidden ? 0. : 1.));
            Goods[Unit.Product]->UpdateInstanceTransform(Unit.Instance,Where,false,true,true);
        }
        Applied[Byte]=Taken[Byte];
    }
}

int32 APryorsMarket::Capacity()
{
    return PryorsMarketPlan::Plan().Units.Num();
}

int32 APryorsMarket::Remaining() const
{
    int32 Count=Capacity();
    for (uint8 Byte:Taken) Count-=FMath::CountBits(uint64(Byte));
    return Count;
}

FVector APryorsMarket::Focus(int32 Slot)
{
    using namespace PryorsMarketPlan;
    const auto& Unit=Plan().Units[Slot];
    return Centre()+Unit.Foot+FVector(0,0,Products[Unit.Product].Size.Z*.5);
}

uint8 APryorsMarket::Kind(int32 Slot)
{
    return PryorsFieldGrid::GroceryFirst+PryorsMarketPlan::Plan().Units[Slot].Product;
}

bool APryorsMarket::CanReach(const APryorsCharacter& Runner,int32 Slot) const
{
    using namespace PryorsMarketPlan;
    if (!GetWorld()->GetMapName().EndsWith(TEXT("TestZone")) || Slot<0 || Slot>=Capacity() || !Taken.IsValidIndex(Slot/8) || (Taken[Slot/8]&(1<<(Slot%8))) ||
        !Runner.OnFootNow() || Runner.HasCase() || Runner.Consuming || Runner.UseStart>0 ||
        Runner.UnlockEnd>Runner.Clock()) return false;
    const auto& D=Displays[Plan().Units[Slot].Display];
    const FVector Offset=Runner.GetActorLocation()-Centre();
    const FVector Front=FRotator(0,D.Yaw+180.,0).Vector();
    // The rack itself is solid. Trace to its open face, never through glass or the back of a rack.
    const double Half=D.Model==Bay ? 27.5 : D.Model==Window ? 22.5 : 40.;
    const FVector At=Focus(Slot);
    const FVector Base=Centre()-FVector(D.X,D.Y,0);
    if ((Runner.GetActorLocation()-Base).Dot(Front)<Half || FMath::Abs(Offset.Z-100)>125 ||
        FVector::DistSquared(Runner.GetActorLocation(),At)>FMath::Square(185.)) return false;
    const FVector Face=At+Front*(Half+2.-(At-Base).Dot(Front));
    FCollisionQueryParams Trace(SCENE_QUERY_STAT(MarketReach),false,&Runner);
    return !GetWorld()->LineTraceTestByChannel(Runner.GetPawnViewLocation(),Face,ECC_Visibility,Trace);
}

int32 APryorsMarket::Nearby(const APryorsCharacter& Runner)
{
    using namespace PryorsMarketPlan;
    const FVector Offset=Runner.GetActorLocation()-Centre();
    if (FMath::Abs(Offset.X)>1820 || FMath::Abs(Offset.Y)>1800) return INDEX_NONE;
    const auto* Market=Find(Runner.GetWorld());
    if (!Market) return INDEX_NONE;
    const FPryorsInteractionRay Ray(Runner);
    int32 Pick=INDEX_NONE;
    double Best=DBL_MAX;
    const auto& Data=Plan();
    for (int32 I=0;I<int32(UE_ARRAY_COUNT(Displays));++I)
    {
        const auto& D=Displays[I];
        if (FVector::DistSquared2D(Offset,FVector(-D.X,-D.Y,0))>FMath::Square(300.)) continue;
        for (int32 Slot=Data.First[I];Slot<Data.First[I+1];++Slot)
        {
            const auto& Unit=Data.Units[Slot];
            if (FVector::DistSquared(Offset,Unit.Foot)>FMath::Square(213.)) continue;
            const double Score=Ray.Score(Focus(Slot),Products[Unit.Product].Size*.5,FRotator(0,Unit.Yaw,0).Quaternion());
            if (Score>=Best || !Market->CanReach(Runner,Slot)) continue;
            Pick=Slot;
            Best=Score;
        }
    }
    return Pick;
}

void APryorsMarket::Use(APryorsPlayerController& Player,int32 Slot)
{
    auto* Runner=Cast<APryorsCharacter>(Player.GetPawn());
    if (!HasAuthority() || !Runner || !Player.FieldReady() || !CanReach(*Runner,Slot)) return;
    if (!Player.CanPickUpNow()) return;
    if (!Player.GrantHeistItem(Kind(Slot)))
    {
        Player.CityNotice(TEXT("Backpack full"),true);
        return;
    }
    Player.RecordPickup();
    Taken[Slot/8]|=1<<(Slot%8);
    RefreshStock();
    ForceNetUpdate();
}
