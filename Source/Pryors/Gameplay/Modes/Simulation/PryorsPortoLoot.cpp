#include "PryorsPortoLoot.h"
#include "PryorsSceneryMesh.h"

#include "PryorsMaps.h"
#include "Heists/PryorsHouse.h"
#include "PryorsFieldGrid.h"
#include "PryorsPortoFinds.h"
#include "PryorsTownLootRules.h"
#include "PryorsValuables.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "CollisionShape.h"

#if !UE_BUILD_SHIPPING
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
namespace PortoLootTest
{
    void Start(UWorld& World,const TMap<FName,TArray<FVector>>& Sites);
    void Visit(UWorld& World,TMap<FName,TArray<FVector>>&& Sites,const FString& Directory);
}
namespace PortoAccessTest { void Start(UWorld& World); }
#endif

APryorsPortoTable::APryorsPortoTable()
{
    bReplicates=true;
    SetNetCullDistanceSquared(FMath::Square(7000.f));
    auto* Body=CreateDefaultSubobject<UBoxComponent>(TEXT("Body"));
    SetRootComponent(Body);
    Body->InitBoxExtent(FVector(40,67.5,38));
    Body->SetCollisionProfileName(TEXT("BlockAll"));
    Body->SetGenerateOverlapEvents(false);
    auto* Table=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("Table"));
    Table->SetupAttachment(Body);
    Table->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Table->SetRelativeLocation(FVector(0,0,-38));
    Table->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_Table.SM_Table")));
}

namespace PortoLoot
{
    // Test the footprint as well as the centre. This rejects narrow rails,
    // inclined surfaces and gaps between two pieces of furniture.
    static bool Support(UWorld& World,const FVector& Point,double Low,double High,
                        double Radius,double Height,FVector& Result)
    {
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PortoLootSupport),true);
        FHitResult Hit;
        auto Down=[&](FVector Start,FVector End)
        {
            return World.LineTraceSingleByChannel(Hit,Start,End,ECC_Pawn,Query)
                && Hit.ImpactNormal.Z>.995 && !Cast<APryorsJewelleryCase>(Hit.GetActor());
        };
        if (!Down(Point+FVector(0,0,High),Point+FVector(0,0,Low))) return false;
        Result=Hit.ImpactPoint;
        for (double X : {-Radius,Radius})
        for (double Y : {-Radius,Radius})
        {
            const FVector Edge=Result+FVector(X,Y,0);
            if (!Down(Edge+FVector(0,0,2),Edge-FVector(0,0,2)) ||
                FMath::Abs(Hit.ImpactPoint.Z-Result.Z)>.5) return false;
        }
        const auto Volume=FCollisionShape::MakeBox(FVector(Radius,Radius,Height*.5));
        if (World.OverlapBlockingTestByChannel(Result+FVector(0,0,Height*.5+1),
            FQuat::Identity,ECC_Pawn,Volume,Query)) return false;

        // Leave at least one unobstructed approach at standing height.
        for (int32 I=0;I<8;++I)
        {
            const FVector Foot=Result+FRotator(0,I*45.,0).Vector()*108.;
            if (!Down(Foot+FVector(0,0,12),Foot-FVector(0,0,138))) continue;
            const FVector Floor=Hit.ImpactPoint;
            if (Result.Z-Floor.Z<38.) continue;
            if (World.OverlapBlockingTestByChannel(Floor+FVector(0,0,96),FQuat::Identity,
                ECC_Pawn,FCollisionShape::MakeCapsule(40,92),Query)) continue;
            if (!World.LineTraceTestByChannel(Floor+FVector(0,0,155),Result+FVector(0,0,3),
                ECC_Visibility,Query)) return true;
        }
        return false;
    }
}

void UPryorsPortoLoot::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    if (World.GetNetMode()==NM_Client)
    {
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoRoutesCheck"))) PortoAccessTest::Start(World);
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoLootCheck"))) PortoLootTest::Start(World,{});
#endif
        return;
    }
    // SetTimerForNextTick can fire in the startup frame, before the editor
    // finishes collision for meshes loaded by other BeginPlay handlers.
    FTimerHandle StockTimer;
    World.GetTimerManager().SetTimer(StockTimer,this,&UPryorsPortoLoot::StockInteriors,.01f,false);
}

void UPryorsPortoLoot::StockInteriors()
{
    using namespace PryorsTownLoot;
    UWorld& World=*GetWorld();
    if (bStocked || World.GetNetMode()==NM_Client || !PryorsMaps::IsTwin(&World)) return;
    bStocked=true;
#if !UE_BUILD_SHIPPING
    FString Shots;
    const bool bCheck=FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoLootCheck"));
    const bool bVisit=FParse::Value(FCommandLine::Get(),TEXT("PryorsPortoLootShots="),Shots) && !Shots.IsEmpty();
    int32 ProbeKind=0;
    if (bCheck && FParse::Param(FCommandLine::Get(),TEXT("unattended")))
        FParse::Value(FCommandLine::Get(),TEXT("PryorsPortoLootKind="),ProbeKind);
#endif
    TMap<FName,TArray<FVector>> Sites;
    TArray<FVector> Occupied;
    TMap<FName,int32> Counts;
    auto Add=[&](const TCHAR* Code,const FTransform& Pose,FVector Local,uint8 Kind,
        [[maybe_unused]] int32 TableNumber=1,int32 SourceSite=0)
    {
        if (!PryorsPortoFinds::AvailableAt(Kind,SourceSite)) return;
        int32& Num=Counts.FindOrAdd(FName(Code));
        const double Radius=SourceSite ? 14. : Kind==MedicKit ? 18. : Kind==Camera ? 12. : Kind==Phone ? 9. : 7.;
        const double Height=SourceSite || Kind==Bottle ? 40. : Kind==Phone ? 6. : 26.;
        constexpr int32 Rings=2;
        for (int32 Ring=0;Ring<=Rings;++Ring)
        for (int32 Step=0;Step<FMath::Max(1,8*Ring);++Step)
        {
            const double Angle=Ring ? Step*45./Ring : 0.;
            const FVector Offset=FRotator(0,Angle,0).Vector()*(Ring*12.);
            const FVector Point=Pose.TransformPosition(Local+Offset);
            if (Occupied.ContainsByPredicate([&](FVector P){return FVector::DistSquared(P,Point)<FMath::Square(36.);})) continue;
            FVector Top;
            if (!PortoLoot::Support(World,Point,-10.,10.,Radius,Height,Top)) continue;
            if (Occupied.ContainsByPredicate([&](FVector P){return FVector::DistSquared(P,Top)<FMath::Square(36.);})) continue;
            if (!PryorsValuables::PlaceSingle(World,Top,Pose.Rotator().Yaw+(Num%2 ? -13. : 8.),Kind,SourceSite))
                return;
#if !UE_BUILD_SHIPPING
            if (SourceSite)
                UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT placed=%s number=%d kind=%d"),Code,TableNumber,int32(Kind));
#endif
            // The routes use only surfaces verified in this world, including
            // the individual tables of a multi-table landmark.
            const FName Target=TableNumber==1 ? FName(Code) : FName(*FString::Printf(TEXT("%s_%d"),Code,TableNumber));
            Sites.FindOrAdd(Target).Add(Top);
            Occupied.Add(Top);
            ++Num;
            return;
        }
    };
    struct FTablePlan
    {
        TArray<FTransform> Bays;
        TArray<uint8> Goods;
        int32 TableLimit=1;
        int32 Landmark=0;
    };
    TMap<FName,FTablePlan> Tables;
    auto AddTable=[&](const TCHAR* Code,const FTransform& Pose,FVector Local,uint8 Kind)
    {
        auto& Plan=Tables.FindOrAdd(FName(Code));
        Plan.Bays.Emplace(Pose.GetRotation(),Pose.TransformPosition(Local));
        if (Kind) Plan.Goods.Add(Kind);
    };
#include "PryorsPortoSiteLoot.inl"
#include "PryorsPortoExtraLoot.inl"
#include "PryorsPortoLandmarkLoot.inl"
    for (const auto& Entry:Tables)
    {
        Counts.FindOrAdd(Entry.Key);
        const auto& Plan=Entry.Value;
        int32 Placed=0;
        for (int32 BayIndex=0;BayIndex<Plan.Bays.Num();++BayIndex)
        {
            const FTransform& Bay=Plan.Bays[BayIndex];
            FHitResult Hit;
            const FVector P=Bay.GetLocation();
            if (!World.LineTraceSingleByChannel(Hit,P+FVector(0,0,20),P-FVector(0,0,20),ECC_Pawn) ||
                Hit.ImpactNormal.Z<.995) continue;
            const FVector Base=Hit.ImpactPoint;
            bool Level=true;
            for (double X : {-36.,36.})
            for (double Y : {-62.,62.})
            {
                const FVector Leg=Base+Bay.TransformVector(FVector(X,Y,0));
                if (!World.LineTraceSingleByChannel(Hit,Leg+FVector(0,0,2),Leg-FVector(0,0,2),ECC_Pawn)
                    || FMath::Abs(Hit.ImpactPoint.Z-Base.Z)>1.) Level=false;
            }
            if (!Level || World.OverlapBlockingTestByChannel(Base+FVector(0,0,61),Bay.GetRotation(),
                ECC_Pawn,FCollisionShape::MakeBox(FVector(46,74,59)))) continue;
            auto* Table=World.SpawnActor<APryorsPortoTable>(Base+FVector(0,0,38),Bay.Rotator());
            if (!Table) continue;
            const FTransform Top(Bay.GetRotation(),Base+FVector(0,0,76));
            const int32 Before=Occupied.Num();
            const int32 First=Plan.Landmark ? BayIndex*3 : 0;
            for (int32 I=0;I<3 && First+I<Plan.Goods.Num();++I)
                Add(*Entry.Key.ToString(),Top,FVector(I==1 ? -11 : 10,(I-1)*43,0),
                    Plan.Goods[First+I],Placed+1,Plan.Landmark);
            if (Occupied.Num()>Before)
            {
                ++Placed;
#if !UE_BUILD_SHIPPING
                UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT table=%s floor=%s yaw=%.2f number=%d items=%d"),
                    *Entry.Key.ToString(),*Base.ToString(),Bay.Rotator().Yaw,Placed,Occupied.Num()-Before);
#endif
                if (Placed>=Plan.TableLimit) break;
                continue;
            }
            Table->Destroy();
        }
    }
    StockRoutes(Sites);
    SeedKeys();
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoRoutesCheck"))) PortoAccessTest::Start(World);
    if (bCheck) PortoLootTest::Start(World,Sites);
    if (bVisit) PortoLootTest::Visit(World,MoveTemp(Sites),Shots);
    int32 Covered=0,Actual=0,ReplicatedTables=0;
    TSet<int32> StockIds;
    for (const auto& Entry:Counts)
    {
        Covered+=Entry.Value>0;
        UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT site=%s supports=%d"),*Entry.Key.ToString(),Entry.Value);
    }
    for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
    {
        if (!It->TableKind || !It->GetIsReplicated() || It->Stock.Num()!=1) continue;
        const auto& Item=It->Stock[0];
        if (Item.Kind!=It->TableKind || Item.Count!=1 || !Item.Id || !It->FindShown(Item.Id)) continue;
        StockIds.Add(Item.Id);
        ++Actual;
    }
    for (TActorIterator<APryorsPortoTable> It(&World);It;++It)
        if (It->GetIsReplicated()) ++ReplicatedTables;
    UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT tables=%d ids=%d"),ReplicatedTables,StockIds.Num());
    UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT covered=%d sites=%d supports=%d actual=%d"),Covered,Counts.Num(),Occupied.Num(),Actual);
#endif
}

#include "PryorsPortoKeys.inl"
