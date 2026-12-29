#include "PryorsPortoLoot.h"

#include "PryorsMaps.h"
#include "PryorsTownLootRules.h"
#include "PryorsValuables.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "CollisionShape.h"

#if !UE_BUILD_SHIPPING
#include "Misc/CommandLine.h"
namespace PortoLootTest
{
    void Start(UWorld& World);
    void Visit(UWorld& World,TMap<FName,TArray<FVector>>&& Sites,const FString& Directory);
}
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
    auto* Table=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Table"));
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
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoLootCheck"))) PortoLootTest::Start(World);
#endif
    if (World.GetNetMode()==NM_Client) return;
    // Dedicated halls and the heist fixtures are created by different owners.
    World.GetTimerManager().SetTimerForNextTick(this,&UPryorsPortoLoot::StockInteriors);
}

void UPryorsPortoLoot::StockInteriors()
{
    using namespace PryorsTownLoot;
    UWorld& World=*GetWorld();
#if !UE_BUILD_SHIPPING
    FString Shots;
    const bool bVisit=FParse::Value(FCommandLine::Get(),TEXT("PryorsPortoLootShots="),Shots) && !Shots.IsEmpty();
    TMap<FName,TArray<FVector>> Sites;
#endif
    TArray<FVector> Occupied;
    TMap<FName,int32> Counts;
    auto Add=[&](const TCHAR* Code,const FTransform& Pose,FVector Local,uint8 Kind)
    {
        int32& Num=Counts.FindOrAdd(FName(Code));
        const double Radius=Kind==MedicKit ? 18. : Kind==Camera ? 12. : Kind==Phone ? 9. : 7.;
        const double Height=Kind==Bottle ? 40. : Kind==Phone ? 6. : 26.;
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
            PryorsValuables::PlaceSingle(World,Top,Pose.Rotator().Yaw+(Num%2 ? -13. : 8.),Kind);
#if !UE_BUILD_SHIPPING
            if (bVisit) Sites.FindOrAdd(FName(Code)).Add(Top);
#endif
            Occupied.Add(Top);
            ++Num;
            return;
        }
    };
    struct FTablePlan
    {
        TArray<FTransform> Bays;
        TArray<uint8> Goods;
    };
    TMap<FName,FTablePlan> Tables;
    auto AddTable=[&](const TCHAR* Code,const FTransform& Pose,FVector Local,uint8 Kind)
    {
        auto& Plan=Tables.FindOrAdd(FName(Code));
        Plan.Bays.Emplace(Pose.GetRotation(),Pose.TransformPosition(Local));
        Plan.Goods.Add(Kind);
    };
#include "PryorsPortoSiteLoot.inl"
#include "PryorsPortoExtraLoot.inl"
    for (const auto& Entry:Tables)
    {
        Counts.FindOrAdd(Entry.Key);
        const auto& Plan=Entry.Value;
        for (const FTransform& Bay:Plan.Bays)
        {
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
            for (int32 I=0;I<FMath::Min(3,Plan.Goods.Num());++I)
                Add(*Entry.Key.ToString(),Top,FVector(I==1 ? -11 : 10,(I-1)*43,0),Plan.Goods[I]);
            if (Occupied.Num()>Before) break;
            Table->Destroy();
        }
    }
#if !UE_BUILD_SHIPPING
    if (bVisit) PortoLootTest::Visit(World,MoveTemp(Sites),Shots);
    int32 Covered=0,Actual=0;
    for (const auto& Entry:Counts)
    {
        Covered+=Entry.Value>0;
        UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT site=%s supports=%d"),*Entry.Key.ToString(),Entry.Value);
    }
    for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
        if (It->TableKind && It->Stock.Num()==1 && It->Stock[0].Kind==It->TableKind) ++Actual;
    UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT covered=%d sites=%d supports=%d actual=%d"),Covered,Counts.Num(),Occupied.Num(),Actual);
#endif
}
