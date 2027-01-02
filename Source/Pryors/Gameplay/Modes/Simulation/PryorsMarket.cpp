#include "PryorsMarket.h"
#include "PryorsShopGlass.h"
#include "PryorsSceneryDetail.h"
#include "PryorsK1Plan.h"
#include "PryorsK2Plan.h"
#include "PryorsK3Plan.h"
#include "PryorsMaps.h"
#include "Heists/PryorsHouse.h"
#include "PryorsText.h"
#include "Components/TextRenderComponent.h"
#include "Components/PointLightComponent.h"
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
        TConstArrayView<FDisplay> Racks;
        explicit FPlan(bool bPorto,int32 Site=6) : Racks(Site==APryorsMarket::K3Site ? MakeArrayView(K3Displays) : Site==7 ? MakeArrayView(K2Displays) : bPorto ? MakeArrayView(K1Displays) : MakeArrayView(Displays))
        {
            int32 Instances[UE_ARRAY_COUNT(Products)]={};
            constexpr int32 FruitY[]={-86,-66,-46,-20,0,20,46,66,86};
            constexpr int32 Dry[]={0,1,2,4,5,6,7,9};
            constexpr int32 Cold[]={3,8,10,9};
            for (int32 I=0;I<Racks.Num();++I)
            {
                const auto& D=Racks[I];
                First.Add(Units.Num());
                const auto Place=[&](int32 P,int32 X,int32 Y,int32 Z)
                {
                    // The hall faces south. Vary labels a little within their own bin.
                    const double Facing=D.Yaw+(bPorto ? 0. : 180.);
                    const FVector Position=FVector(bPorto ? D.X : -D.X,bPorto ? D.Y : -D.Y,4)+FRotator(0,Facing,0).RotateVector(FVector(X,Y,Z));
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

    static const FPlan& Plan(const UWorld* World,int32 Site=6)
    {
        if (World && PryorsMaps::IsTwin(World))
        {
            if (Site==APryorsMarket::K3Site)
            {
                static const FPlan Ribeira(true,APryorsMarket::K3Site);
                return Ribeira;
            }
            static const FPlan Gaia(true,7);
            if (Site==7) return Gaia;
            static const FPlan Porto(true);
            return Porto;
        }
        static const FPlan Data(false);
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

FTransform APryorsMarket::HallPose(const UWorld* World,int32 Site)
{
    if (Site==K3Site && PryorsMaps::IsTwin(World))
        return FTransform(FRotator(0,-28.403832227,0),FVector(25964.7,-23702.2,1599.));
    if (Site==7 && World && PryorsMaps::IsTwin(World))
        return FTransform(FRotator(0,180,0),FVector(0,0,-3.5))*PryorsMaps::Site(World,7,FVector::ZeroVector);
    if (World && PryorsMaps::IsTwin(World))
        // The authored floor is 4 cm above the pivot. Keep 5 mm clear of the street.
        return FTransform(FVector(0,-80,-3.5))*PryorsMaps::Site(World,6,FVector::ZeroVector);
    return FTransform(Centre());
}

void APryorsMarket::Build(AActor& Owner,int32 Site)
{
    UWorld* World=Owner.GetWorld();
    if (World->GetNetMode()==NM_Client || (!PryorsMaps::IsTwin(World) && !World->GetMapName().EndsWith(TEXT("TestZone"))) || Find(World,Site)) return;
    const FTransform At=HallPose(World,Site);
    FActorSpawnParameters Params;
    if (Site!=K3Site && PryorsMaps::IsTwin(World)) Params.Owner=&Owner;
    Params.bDeferConstruction=true;
    if (auto* Market=World->SpawnActor<APryorsMarket>(At.GetLocation(),At.Rotator(),Params))
    {
        Market->MarketSite=Site;
        Market->FinishSpawning(At);
    }
}

APryorsMarket* APryorsMarket::Find(UWorld* World,int32 Site)
{
    for (TActorIterator<APryorsMarket> It(World);It;++It) if (It->MarketSite==Site) return *It;
    return nullptr;
}

void APryorsMarket::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsMarket,MarketSite,COND_InitialOnly);
    DOREPLIFETIME(APryorsMarket,Taken);
}

namespace
{
    void BuildPortoHall(APryorsMarket& Shop,int32 Site)
    {
        const bool bGaia=Site==7;
        const bool bK3=Site==APryorsMarket::K3Site;
        using namespace PryorsMarketPlan;
        const FString Root=TEXT("/Game/Pryors/Environments/Interiors/");
        const auto Batch=[&](const FString& Path,FName ComponentName=NAME_None)
        {
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
            if (!ensureMsgf(Mesh,TEXT("Market missing %s"),*Path)) return static_cast<UInstancedStaticMeshComponent*>(nullptr);
            auto* Part=NewObject<UInstancedStaticMeshComponent>(&Shop,ComponentName);
            Part->SetupAttachment(Shop.GetRootComponent());
            Part->SetStaticMesh(Mesh);
            Part->SetCollisionProfileName(TEXT("BlockAll"));
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            return Part;
        };
        // The floor is part of the shell. Both peers must resolve the same movement base.
        auto* Shell=Batch(Root+(bK3 ? TEXT("CornerMarket/SM_K3Hall.SM_K3Hall") : bGaia ? TEXT("CornerMarket/SM_K2Hall.SM_K2Hall") : TEXT("CornerMarket/SM_K1Hall.SM_K1Hall")),FName(TEXT("MarketHallFloor")));
        if (!Shell) return;
        Shell->SetNetAddressable();
        Shell->AddInstance(FTransform::Identity);
        Shell->RegisterComponent();
        UPryorsSceneryDetail::QueueBatch(*Shell);
        if (Shop.HasAuthority() && !bK3 && !bGaia)
            APryorsShopGlass::Install(*Shop.GetWorld(),EPryorsShopGlassPreset::K1Hall,Shop.GetActorTransform(),Site);
        const TCHAR* Models[]={TEXT("Bay"),TEXT("Cooler"),TEXT("Window"),TEXT("Fruit")};
        for (int32 I=0;I<DisplayCount;++I)
        {
            const FString Name=FString(TEXT("SM_Market"))+Models[I];
            auto* Part=Batch(Root+TEXT("CornerMarket/")+Name+TEXT(".")+Name);
            if (!Part) continue;
            for (const auto& D:Plan(Shop.GetWorld(),Site).Racks)
                if (D.Model==I) Part->AddInstance(FTransform(FRotator(0,D.Yaw,0),FVector(D.X,D.Y,4)));
            Part->RegisterComponent();
            UPryorsSceneryDetail::QueueBatch(*Part);
        }
        const auto Prop=[&](const TCHAR* Name,FVector At,double Yaw)
        {
            if (auto* Part=Batch(Root+Name+TEXT(".")+Name))
            {
                Part->AddInstance(FTransform(FRotator(0,Yaw,0),At));
                Part->RegisterComponent();
            }
        };
        if (bK3)
        {
            Prop(TEXT("SM_Counter"),{-410,155,4},0);
            Prop(TEXT("SM_CashRegister"),{-410,195,109},180);
            Prop(TEXT("SM_ATM"),{-732,313,4},180);
        }
        else if (bGaia)
        {
            Prop(TEXT("SM_Counter"),{-465,700,4},180);
            Prop(TEXT("SM_Counter"),{-840,700,4},180);
            Prop(TEXT("SM_CashRegister"),{-840,740,109},180);
            Prop(TEXT("SM_ATM"),{-1200,805,4},0);
            Prop(TEXT("SM_ATM"),{-1200,565,4},0);
        }
        else
        {
            Prop(TEXT("SM_Counter"),{-415,480,4},180);
            Prop(TEXT("SM_Counter"),{-815,480,4},180);
            Prop(TEXT("SM_CashRegister"),{-815,520,109},180);
            Prop(TEXT("SM_ATM"),{-1215,480,4},0);
        }
        if (Shop.GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
        auto* Text=NewObject<UTextRenderComponent>(&Shop);
        Text->SetupAttachment(Shop.GetRootComponent());
        Text->SetRelativeLocation(bK3 ? FVector(0,571,430) : bGaia ? FVector(0,1167.5,430) : FVector(-635,900,430));
        Text->SetRelativeRotation(FRotator(0,90,0));
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetTextRenderColor(FColor(243,227,195));
        Text->SetWorldSize(66);
        Text->RegisterComponent();
        PryorsText::Sign(*Text,TEXT("MARKET"));
        for (int32 X=-2;X<=(bK3 ? 1 : 2);++X)
            for (int32 Y=-1;Y<=1;++Y)
            {
                auto* Lamp=NewObject<UPointLightComponent>(&Shop);
                Lamp->SetupAttachment(Shop.GetRootComponent());
                Lamp->SetRelativeLocation(bK3 ? FVector(X*400+200,Y*350,395) : FVector(X*480,Y*540,395));
                Lamp->SetCastShadows(false);
                Lamp->SetAttenuationRadius(560.f);
                Lamp->SetIntensity(700.f);
                Lamp->SetLightColor(FLinearColor(1.f,.945f,.86f));
                Lamp->RegisterComponent();
            }
    }
}

void APryorsMarket::Restock()
{
    if (!HasAuthority()) return;
    Taken.Init(0,(Capacity(GetWorld(),MarketSite)+7)/8);
    RefreshStock();
    ForceNetUpdate();
}

void APryorsMarket::BeginPlay()
{
    Super::BeginPlay();
    using namespace PryorsMarketPlan;
    if (PryorsMaps::IsTwin(GetWorld()))
    {
        bAlwaysRelevant=true;
        SetActorTransform(HallPose(GetWorld(),MarketSite));
        BuildPortoHall(*this,MarketSite);
    }
    if (HasAuthority()) Taken.SetNumZeroed((Capacity(GetWorld(),MarketSite)+7)/8);
    UE_LOG(LogTemp,Display,TEXT("MARKET_HALL displays=%d products=%d stock=%d"),Plan(GetWorld(),MarketSite).Racks.Num(),
        int32(UE_ARRAY_COUNT(Products)),Capacity(GetWorld(),MarketSite));
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    TArray<FTransform> Transforms[UE_ARRAY_COUNT(Products)];
    for (const auto& Unit:Plan(GetWorld(),MarketSite).Units)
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
        UPryorsSceneryDetail::QueueBatch(*Batch);
        Goods.Add(Batch);
    }
    Applied.SetNumZeroed((Capacity(GetWorld(),MarketSite)+7)/8);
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
            if (!(Changed&(1<<Bit)) || Slot>=Capacity(GetWorld(),MarketSite)) continue;
            const auto& Unit=Plan(GetWorld(),MarketSite).Units[Slot];
            const bool Hidden=(Taken[Byte]&(1<<Bit))!=0;
            const FTransform Where(FRotator(0,Unit.Yaw,0),Unit.Foot,FVector(Hidden ? 0. : 1.));
            Goods[Unit.Product]->UpdateInstanceTransform(Unit.Instance,Where,false,true,true);
        }
        Applied[Byte]=Taken[Byte];
    }
}

int32 APryorsMarket::Capacity(const UWorld* World,int32 Site)
{
    return PryorsMarketPlan::Plan(World,Site).Units.Num();
}

int32 APryorsMarket::Remaining() const
{
    int32 Count=Capacity(GetWorld(),MarketSite);
    for (uint8 Byte:Taken) Count-=FMath::CountBits(uint64(Byte));
    return Count;
}

FVector APryorsMarket::Focus(int32 Slot,const UWorld* World)
{
    using namespace PryorsMarketPlan;
    const int32 Site=SiteForSlot(Slot);
    Slot-=SlotBase(Site);
    const auto& Unit=Plan(World,Site).Units[Slot];
    return HallPose(World,Site).TransformPosition(Unit.Foot)+FVector(0,0,Products[Unit.Product].Size.Z*.5);
}

uint8 APryorsMarket::Kind(int32 Slot,const UWorld* World)
{
    const int32 Site=SiteForSlot(Slot);
    return PryorsFieldGrid::GroceryFirst+PryorsMarketPlan::Plan(World,Site).Units[Slot-SlotBase(Site)].Product;
}

bool APryorsMarket::CanReach(const APryorsCharacter& Runner,int32 Slot) const
{
    using namespace PryorsMarketPlan;
    if (Slot<0 || Slot>=Capacity(GetWorld(),MarketSite) || !Taken.IsValidIndex(Slot/8) || (Taken[Slot/8]&(1<<(Slot%8))) ||
        !Runner.OnFootNow() || Runner.HasCase() || Runner.Consuming || Runner.UseStart>0 ||
        Runner.UnlockEnd>Runner.Clock()) return false;
    const auto& Data=Plan(GetWorld(),MarketSite);
    const auto& D=Data.Racks[Data.Units[Slot].Display];
    const FTransform Pose=HallPose(GetWorld(),MarketSite);
    const bool bPorto=PryorsMaps::IsTwin(GetWorld());
    const FVector Offset=Pose.InverseTransformPosition(Runner.GetActorLocation());
    const FVector Front=Pose.TransformVectorNoScale(FRotator(0,D.Yaw+(bPorto ? 0. : 180.),0).Vector());
    // The rack itself is solid. Trace to its open face, never through glass or the back of a rack.
    const double Half=D.Model==Bay ? 27.5 : D.Model==Window ? 22.5 : 40.;
    const FVector At=Focus(Slot+SlotBase(MarketSite),GetWorld());
    const FVector Base=Pose.TransformPosition(FVector(D.X,D.Y,0)*(bPorto ? 1. : -1.));
    if ((Runner.GetActorLocation()-Base).Dot(Front)<Half || FMath::Abs(Offset.Z-100)>125 ||
        FVector::DistSquared(Runner.GetActorLocation(),At)>FMath::Square(185.)) return false;
    const FVector Face=At+Front*(Half+2.-(At-Base).Dot(Front));
    FCollisionQueryParams Trace(SCENE_QUERY_STAT(MarketReach),false,&Runner);
    return !GetWorld()->LineTraceTestByChannel(Runner.GetPawnViewLocation(),Face,ECC_Visibility,Trace);
}

int32 APryorsMarket::Nearby(const APryorsCharacter& Runner)
{
    using namespace PryorsMarketPlan;
    const UWorld* World=Runner.GetWorld();
    int32 Site=6;
    if (PryorsMaps::IsTwin(World))
    {
        const FVector Location=Runner.GetActorLocation();
        if (FVector::DistSquared2D(Location,HallPose(World,K3Site).GetLocation())<FMath::Square(1250.)) Site=K3Site;
        else if (FVector::DistSquared2D(Location,HallPose(World,7).GetLocation())<FMath::Square(2400.)) Site=7;
    }
    const int32 Base=SlotBase(Site);
    const FTransform Pose=HallPose(World,Site);
    const FVector Offset=Pose.InverseTransformPosition(Runner.GetActorLocation());
    if (FMath::Abs(Offset.X)>1820 || FMath::Abs(Offset.Y)>1800) return INDEX_NONE;
    const auto* Market=Find(Runner.GetWorld(),Site);
    if (!Market) return INDEX_NONE;
    const FPryorsInteractionRay Ray(Runner);
    int32 Pick=INDEX_NONE;
    double Best=DBL_MAX;
    const auto& Data=Plan(World,Site);
    const double Sign=PryorsMaps::IsTwin(World) ? 1. : -1.;
    for (int32 I=0;I<Data.Racks.Num();++I)
    {
        const auto& D=Data.Racks[I];
        if (FVector::DistSquared2D(Offset,FVector(Sign*D.X,Sign*D.Y,0))>FMath::Square(300.)) continue;
        for (int32 Slot=Data.First[I];Slot<Data.First[I+1];++Slot)
        {
            const auto& Unit=Data.Units[Slot];
            if (FVector::DistSquared(Offset,Unit.Foot)>FMath::Square(213.)) continue;
            const double Score=Ray.Score(Focus(Base+Slot,World),Products[Unit.Product].Size*.5,Pose.GetRotation()*FRotator(0,Unit.Yaw,0).Quaternion());
            if (Score>=Best || !Market->CanReach(Runner,Slot)) continue;
            Pick=Base+Slot;
            Best=Score;
        }
    }
    return Pick;
}

void APryorsMarket::NearbyRacks(const APryorsCharacter& Runner,double MaxRange,TArray<FVector>& OutPoints,int32 SkipSlot)
{
    using namespace PryorsMarketPlan;
    const UWorld* World=Runner.GetWorld();
    int32 Site=6;
    if (PryorsMaps::IsTwin(World))
    {
        const FVector Location=Runner.GetActorLocation();
        if (FVector::DistSquared2D(Location,HallPose(World,K3Site).GetLocation())<FMath::Square(1250.+MaxRange)) Site=K3Site;
        else if (FVector::DistSquared2D(Location,HallPose(World,7).GetLocation())<FMath::Square(2400.+MaxRange)) Site=7;
    }
    const int32 Base=SlotBase(Site);
    const FTransform Pose=HallPose(World,Site);
    const FVector Offset=Pose.InverseTransformPosition(Runner.GetActorLocation());
    if (FMath::Abs(Offset.X)>1820.+MaxRange || FMath::Abs(Offset.Y)>1800.+MaxRange) return;
    const auto* Market=Find(Runner.GetWorld(),Site);
    if (!Market) return;
    const bool bPorto=PryorsMaps::IsTwin(World);
    const double Sign=bPorto ? 1. : -1.;
    const auto& Data=Plan(World,Site);
    const int32 LocalSkip=(SkipSlot!=INDEX_NONE && SiteForSlot(SkipSlot)==Site) ? SkipSlot-Base : INDEX_NONE;
    for (int32 I=0;I<Data.Racks.Num();++I)
    {
        if (LocalSkip!=INDEX_NONE && LocalSkip>=Data.First[I] && LocalSkip<Data.First[I+1]) continue;
        const auto& D=Data.Racks[I];
        if (FVector::DistSquared2D(Offset,FVector(Sign*D.X,Sign*D.Y,0))>FMath::Square(MaxRange+120.)) continue;
        const FVector Front=Pose.TransformVectorNoScale(FRotator(0,D.Yaw+(bPorto ? 0. : 180.),0).Vector());
        const double Half=D.Model==Bay ? 27.5 : D.Model==Window ? 22.5 : 40.;
        const FVector BasePos=Pose.TransformPosition(FVector(D.X,D.Y,0)*Sign);
        if ((Runner.GetActorLocation()-BasePos).Dot(Front)<Half) continue;
        bool bHasStock=false;
        for (int32 Slot=Data.First[I];Slot<Data.First[I+1];++Slot)
        {
            if (Market->Taken.IsValidIndex(Slot/8) && !(Market->Taken[Slot/8]&(1<<(Slot%8))))
            {
                bHasStock=true;
                break;
            }
        }
        if (!bHasStock) continue;
        const double Height=D.Model==Fruit ? 86. : D.Model==Window ? 90. : 112.;
        OutPoints.Add(BasePos+Front*(Half+4.)+FVector(0,0,Height));
    }
}

void APryorsMarket::Use(APryorsPlayerController& Player,int32 Slot)
{
    auto* Runner=Cast<APryorsCharacter>(Player.GetPawn());
    if (!HasAuthority() || !Runner || !Player.FieldReady() || !CanReach(*Runner,Slot)) return;
    if (!Player.CanReachNow(*Runner)) return;
    const uint8 Product=Kind(Slot+SlotBase(MarketSite),GetWorld());
    if (!Player.HasRoomFor(Product,1))
    {
        Player.CityNotice(TEXT("Backpack full"),true);
        return;
    }
    // The product leaves its place as the hand gets to it. Somebody else may have been quicker.
    Player.TakeAtContact(*Runner,[Shop=TWeakObjectPtr<APryorsMarket>(this),&Player,Slot,Product]()
    {
        auto* Market=Shop.Get();
        auto* Hand=Cast<APryorsCharacter>(Player.GetPawn());
        if (!Market || !Hand || !Player.FieldReady() || !Market->CanReach(*Hand,Slot)) return false;
        if (!Player.GrantHeistItem(Product,Market))
        {
            Player.CityNotice(TEXT("Backpack full"),true);
            return false;
        }
        if (auto* Store=Cast<APryorsHouse>(Market->GetOwner())) Store->Crime(*Hand,true);
        Market->Taken[Slot/8]|=1<<(Slot%8);
        Market->RefreshStock();
        Market->ForceNetUpdate();
        return true;
    });
    Runner->ShowLoot(Product);
}
