#include "PryorsPortoLoot.h"

#include "Heists/PryorsHouse.h"
#include "PryorsFurnitureMeshes.h"
#include "PryorsGameMode.h"
#include "PryorsMaps.h"
#include "PryorsPortoItems.h"
#include "PryorsPortoSales.h"
#include "PryorsTownLootRules.h"
#include "CollisionShape.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Net/UnrealNetwork.h"

void APryorsPortoLock::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsPortoLock,AccessKind,COND_InitialOnly);
}

APryorsPortoDirectory::APryorsPortoDirectory()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Origin")));
}

void APryorsPortoDirectory::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsPortoDirectory,Stops,COND_InitialOnly);
}

bool UPryorsPortoLoot::Destination(const UWorld* World,uint8 Kind,FVector& Out)
{
    if (!PryorsMaps::IsTwin(World) || !PryorsPortoItems::IsCredential(Kind)) return false;
    auto* Registry=World->GetSubsystem<UPryorsPortoLoot>();
    if (!Registry) return false;
    auto& Known=Registry->RouteDirectory;
    if (!Known.IsValid())
    {
        TActorIterator<APryorsPortoDirectory> It(World);
        if (!It) return false;
        Known=*It;
    }
    const int32 Slot=Kind-PryorsPortoItems::First;
    if (!Known->Stops.IsValidIndex(Slot) || Known->Stops[Slot].IsZero()) return false;
    Out=Known->Stops[Slot];
    return true;
}

namespace PortoRouteStock
{
    namespace Goods=PryorsTownLoot;
    using namespace PryorsPortoItems;

    // Independent locked furniture beside an existing interior support. Host
    // codes refer to PortoSiteLoot, PortoExtraLoot and PortoLandmarkLoot.
    // No original safe, mission, alarm or landmark draw belongs to these locks.
    struct FStop
    {
        uint8 Key;
        const TCHAR* Host;
        int32 Model;
        uint8 Stock[3];
    };
    constexpr int32 Safe=7,Locker=14,File=15,Case=19,Crate=21;
    static constexpr FStop Stops[]={
        {R01,TEXT("C1"),Safe,{Goods::Cutlery}},
        {R02,TEXT("H1"),Safe,{Goods::Tobacco,Goods::Bottle}},
        {R03,TEXT("Site26"),Safe,{Goods::Camera}},
        {R04,TEXT("T1"),Safe,{Goods::Diamonds,Goods::Perfume}},
        {R05,TEXT("Site01"),Safe,{Goods::Laptop,Goods::Necklace}},
        {R06,TEXT("M1"),Safe,{Goods::Painting,Goods::Bottle}},
        {R07,TEXT("L1"),Safe,{Goods::Coins}},
        {R08,TEXT("A1"),Safe,{Goods::Painting,Goods::Statuette}},
        {R09,TEXT("E1"),Safe,{Goods::Coins}},
        {R10,TEXT("K3"),Safe,{Goods::Phone}},
        {B01,TEXT("Vilar"),Locker,{Goods::Radio,Goods::Bottle}},
        {B02,TEXT("PortoStock10"),Crate,{Goods::Laptop}},
        {B03,TEXT("C2"),Crate,{Goods::Documents,Goods::Bottle,Goods::Phone}},
        {B04,TEXT("Pawn"),Case,{Goods::Coins}},
        {B05,TEXT("D1"),Safe,{Goods::Ring}},
        {B06,TEXT("J1"),Safe,{Goods::Diamonds,Goods::Necklace}},
        {B07,TEXT("Warehouse"),Crate,{PryorsPortoSales::CargoKind,Goods::Server,Goods::Laptop}},
        {B08,TEXT("G1"),Locker,{Goods::Radio,Goods::Phone}},
        {C01,TEXT("PortoStock23"),Locker,{Goods::Phone}},
        {C02,TEXT("PortoStock23_2"),File,{Goods::Documents,Goods::Laptop}},
        {C03,TEXT("D2"),File,{Goods::Documents,Goods::Phone}},
        {C04,TEXT("PortoStock18"),Safe,{Goods::Documents,Goods::Bottle,Goods::Bottle}},
        {C05,TEXT("Fabric"),Locker,{Goods::Camera,Goods::Phone}},
        {C06,TEXT("PortoStock23_3"),Safe,{Goods::Painting,Goods::Statuette,Goods::Coins}}
    };
    static_assert(UE_ARRAY_COUNT(Stops)==KeyCount);
    static_assert([]{
        for (int32 I=0;I<KeyCount;++I)
            if (Stops[I].Key!=First+I || !Stops[I].Stock[0] || BayHeists::LooseSeconds(Stops[I].Model)<=0) return false;
        return true;
    }());

    // The café has no general pickup table. Use its actual installed mesh,
    // with the stock points from CafeDetail/Expanded/routes.json.
    static TArray<FVector> Vilar(UWorld& World)
    {
        for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
        {
            if (!It->ActorHasTag(TEXT("Porto28"))) continue;
            const UStaticMesh* Mesh=It->GetStaticMeshComponent()->GetStaticMesh();
            if (!Mesh || Mesh->GetFName()!=FName(TEXT("SM_CafeVilar"))) continue;
            const FTransform& Pose=It->GetActorTransform();
            TArray<FVector> Points;
            if (Mesh->GetBoundingBox().Min.X<-2200)
                Points.Add(Pose.TransformPosition(FVector(-2170,1120,76)));
            Points.Add(Pose.TransformPosition(FVector(-151,1320,76)));
            Points.Add(Pose.TransformPosition(FVector(846,1102,76)));
            return Points;
        }
        return {};
    }

    // Look only beside the verified support, on its own floor and on the
    // same side of all walls. Allow for the closed mesh and an adult facing it.
    static bool Bay(UWorld& World,const FVector& Top,const FBox& Bounds,FTransform& Pose,FVector& Stand)
    {
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PortoLockBay),false);
        const FVector Half=Bounds.GetExtent(),Middle=Bounds.GetCenter();
        const auto Volume=FCollisionShape::MakeBox(Half+FVector(3,3,0));
        const auto Capsule=FCollisionShape::MakeCapsule(42,94);
        auto Floor=[&](FVector Point,double Drop,FVector& Result)
        {
            FHitResult Hit;
            if (!World.LineTraceSingleByChannel(Hit,Point+FVector(0,0,3),Point-FVector(0,0,Drop),
                ECC_Pawn,Query) || Hit.ImpactNormal.Z<.995 || Cast<APryorsFieldCache>(Hit.GetActor())) return false;
            Result=Hit.ImpactPoint;
            return true;
        };
        for (double Radius:{80.,115.,150.,185.,220.})
        for (int32 I=0;I<16;++I)
        {
            const double Angle=22.5*I;
            const FVector Side=FRotator(0,Angle,0).Vector();
            FVector Base;
            if (!Floor(Top+Side*Radius,134.,Base) || Top.Z-Base.Z<38.) continue;
            const FVector High(0,0,130);
            if (World.LineTraceTestByChannel(FVector(Top.X,Top.Y,Base.Z)+High,Base+High,ECC_Pawn,Query)) continue;
            for (double Turn:{0.,90.,-90.,180.})
            {
                const FRotator Facing(0,Angle+Turn,0);
                const FQuat Rotation=Facing.Quaternion();
                if (World.OverlapBlockingTestByChannel(Base+FVector(0,0,Half.Z+2),Rotation,ECC_Pawn,Volume,Query)) continue;
                bool bLevel=true;
                for (double X:{-Half.X,Half.X})
                for (double Y:{-Half.Y,Half.Y})
                {
                    FVector Leg;
                    if (!Floor(Base+Rotation.RotateVector(FVector(X,Y,0)),3.,Leg) ||
                        FMath::Abs(Leg.Z-Base.Z)>1.) bLevel=false;
                }
                if (!bLevel) continue;
                FVector Foot;
                if (!Floor(Base+Facing.Vector()*(Half.X+86),5.,Foot) || FMath::Abs(Foot.Z-Base.Z)>3.) continue;
                Stand=Foot+FVector(0,0,97);
                if (World.OverlapBlockingTestByChannel(Stand,FQuat::Identity,ECC_Pawn,Capsule,Query)) continue;
                const FVector Front=Base+Facing.Vector()*Half.X+FVector(0,0,Half.Z);
                const FVector Eye=Foot+FVector(0,0,155);
                if (World.LineTraceTestByChannel(Eye,Front,ECC_Visibility,Query) ||
                    World.LineTraceTestByChannel(Eye,Front,ECC_Pawn,Query)) continue;
                Pose=FTransform(Rotation,Base-Rotation.RotateVector(FVector(Middle.X,Middle.Y,Bounds.Min.Z)));
                return true;
            }
        }
        return false;
    }

    static APryorsPortoLock* Place(UWorld& World,const FStop& Stop,const TArray<FVector>& Tops)
    {
        const auto* Model=PryorsFurnitureMeshes::Find(Stop.Model);
        const auto* Mesh=Model ? PryorsFurnitureMeshes::Load(*Model,TEXT("")) : nullptr;
        if (!Mesh) return nullptr;
        for (const FVector& Top:Tops)
        {
            FTransform Pose;
            FVector Stand;
            if (!Bay(World,Top,Mesh->GetBoundingBox(),Pose,Stand)) continue;
            auto* Box=World.SpawnActorDeferred<APryorsPortoLock>(APryorsPortoLock::StaticClass(),Pose,
                nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
            if (!Box) return nullptr;
            Box->Approach=Stand;
            Box->AccessKind=Stop.Key;
            Box->Kind=Stop.Model==Crate ? APryorsFieldCache::Crate : APryorsFieldCache::Locker;
            Box->HeistSite=-2-Stop.Model;
            Box->Title=Find(Stop.Key)->Destination;
            Box->FinishSpawning(Pose);
            return Box;
        }
        return nullptr;
    }

    static bool Eligible(const APryorsFieldCache& Box)
    {
        const auto* Home=Cast<APryorsHouse>(Box.GetOwner());
        const int32 Site=Box.HeistSite, Index=Box.FurnitureIndex;
        if (!Home || Site<0 || Site>=BayHeists::SiteCount || Site!=Home->SiteId ||
            Home->SiteStatus || !Home->LootCycle || Home->OriginalUnits.IsEmpty() ||
            Index<0 || Index>=BayHeists::Containers(Site) || !Box.HoldsLoot() ||
            Box.FurnitureState || Box.OpeningUntil>0 || Home->Opening[Index].IsValid() ||
            Home->Cycle.Locks[Index].Open || (!Site && !Index)) return false;
        // Drawers, wardrobes, wall and freestanding safes, lockers, files and desks.
        switch (BayHeists::ModelAt(Site,Index))
        {
            case 0: case 2: case 6: case 7: case 8: case 14: case 15: case 16: case 17:
                return BayHeists::ContainerAt(Site,Index).Cells>0;
            default: return false;
        }
    }

    template<class T> void Shuffle(TArray<T>& Pool)
    {
        for (int32 I=Pool.Num()-1;I>0;--I) Pool.Swap(I,FMath::RandRange(0,I));
    }

}

void UPryorsPortoLoot::StockRoutes(const TMap<FName,TArray<FVector>>& Sites)
{
    using namespace PryorsPortoItems;
    UWorld& World=*GetWorld();
    auto* Game=World.GetAuthGameMode<APryorsGameMode>();
    if (!Game || !PryorsMaps::IsTwin(&World)) return;
    auto* Directory=World.SpawnActor<APryorsPortoDirectory>();
    if (!Directory) return;
    RouteDirectory=Directory;
    Directory->Stops.Init(FVector_NetQuantize(FVector::ZeroVector),KeyCount);
    const auto Supply=[Game](APryorsPortoLock& Lock,uint8 Kind)
    {
        FPryorsFieldItem Unit{Game->AllocateFieldItem(),Kind,0,false};
        Unit.Rarity=PryorsFieldGrid::Describe(Kind).Rarity;
        return PryorsFieldGrid::Insert(Lock.Stock,Unit);
    };
    const auto Cafe=PortoRouteStock::Vilar(World);
    TMap<uint8,APryorsPortoLock*> Locks;
    for (const auto& Stop:PortoRouteStock::Stops)
    {
        const auto* Tops=Stop.Key==B01 ? &Cafe : Sites.Find(FName(Stop.Host));
        auto* Lock=Tops ? PortoRouteStock::Place(World,Stop,*Tops) : nullptr;
        if (!Lock)
        {
            UE_LOG(LogTemp,Warning,TEXT("PORTO_ACCESS unavailable=%s host=%s"),Find(Stop.Key)->Ref,Stop.Host);
            continue;
        }
        for (uint8 Kind:Stop.Stock)
            if (Kind && !Supply(*Lock,Kind)) break;
        if (Lock->Stock.IsEmpty()) { Lock->Destroy(); continue; }
        Directory->Stops[Stop.Key-First]=FVector_NetQuantize(Lock->GetActorLocation());
        Locks.Add(Stop.Key,Lock);
#if !UE_BUILD_SHIPPING
        UE_LOG(LogTemp,Display,TEXT("PORTO_ACCESS lock=%s host=%s at=%s stand=%s"),
            Find(Stop.Key)->Ref,Stop.Host,*Lock->GetActorLocation().ToString(),*Lock->Approach.ToString());
#endif
    }
    Directory->SetNetDormancy(DORM_DormantAll);
    TArray<APryorsFieldCache*> Furniture;
    for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
        if (PortoRouteStock::Eligible(**It)) Furniture.Add(*It);
    PortoRouteStock::Shuffle(Furniture);

    bool bCheck=false;
#if !UE_BUILD_SHIPPING
    bCheck=FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoRoutesCheck")) &&
        FParse::Param(FCommandLine::Get(),TEXT("unattended"));
#endif
    // Draw once per world. Goods retain their destinations, credentials do not
    // use the design sheet's suggested hiding place.
    TArray<uint8> Draw;
    for (const auto& Item:Items)
    {
        if (!bCheck && FMath::RandRange(0,99)>=Item.ChancePct) continue;
        if (IsCredential(Item.Kind))
        {
            if (Locks.Contains(Item.Kind)) Draw.Add(Item.Kind);
        }
        else if (auto* Source=Locks.FindRef(Item.Source)) Supply(*Source,Item.Kind);
    }
    PortoRouteStock::Shuffle(Draw);
    // The contest probe needs two independently accessible copies, never a fixed site.
    if (bCheck && Draw.Contains(R02)) Draw.Swap(0,Draw.IndexOfByKey(R02));
    TSet<int32> UsedSites;
    TMap<uint8,int32> Primary;
    TArray<APryorsPortoLock*> Earlier;
    const auto Hide=[&](uint8 Kind,int32 Skip,bool bFree)
    {
        // Prefer a new building. Never replace normal loot or put two route keys in one piece.
        for (int32 Pass=0;Pass<2;++Pass)
        for (int32 I=Furniture.Num()-1;I>=0;--I)
        {
            auto* Box=Furniture[I];
            const int32 Site=Box->HeistSite;
            if (Site==Skip || (!Pass && UsedSites.Contains(Site))) continue;
            if (bFree && (Site>=6 || Box->FurnitureIndex>=2)) continue;
            auto* Home=CastChecked<APryorsHouse>(Box->GetOwner());
            Box->FlushNetDormancy();
            if (!Home->AddEventLoot(Box->FurnitureIndex,Kind,1)) continue;
            Furniture.RemoveAtSwap(I);
            Box->ForceNetUpdate();
            UsedSites.Add(Site);
            return Site;
        }
        return int32(INDEX_NONE);
    };
    for (uint8 Kind:Draw)
    {
        // Only earlier, actually seeded keys can guard later keys. No self locks or cycles.
        const auto Chain=[&]()
        {
            PortoRouteStock::Shuffle(Earlier);
            for (int32 I=Earlier.Num()-1;I>=0;--I)
                if (Supply(*Earlier[I],Kind))
                {
                    Earlier.RemoveAtSwap(I);
                    return true;
                }
            return false;
        };
        const bool bContest=bCheck && Kind==R02;
        int32 Site=INDEX_NONE;
        if (bContest || FMath::RandRange(0,2)!=0 || !Chain())
        {
            Site=Hide(Kind,INDEX_NONE,bContest);
            if (Site==INDEX_NONE && !Chain()) continue;
        }
        if (bContest) Hide(Kind,Site,true);
        Primary.Add(Kind,Site);
        const auto& Stop=PortoRouteStock::Stops[Kind-First];
        if (Stop.Model==PortoRouteStock::Safe || Stop.Model==PortoRouteStock::Locker ||
            Stop.Model==PortoRouteStock::File) Earlier.Add(Locks.FindChecked(Kind));
    }
    for (const auto& Pair:Primary)
        if (!bCheck && FMath::RandRange(0,99)<10)
            Hide(Pair.Key,Pair.Value,bCheck);
    for (const auto& Pair:Locks) Pair.Value->SetNetDormancy(DORM_DormantAll);
}
