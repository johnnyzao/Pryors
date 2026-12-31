#include "PryorsValuables.h"
#include "PryorsSceneryMesh.h"

#include "PryorsBlock.h"
#include "PryorsWatchmakerPlan.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "PryorsRoles.h"
#include "PryorsTownLootRules.h"
#include "PryorsMarket.h"
#include "PryorsMaps.h"
#include "PryorsPortoFinds.h"
#include "PryorsValuablesPlan.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"

namespace PryorsValuables
{
    namespace Plan=PryorsValuablesPlan;
    namespace Loot=PryorsTownLoot;

    struct FValuable
    {
        uint8 Kind;
        const TCHAR* Part;
    };

    // ShelfSide orders these three slots as centre, left and right when facing the case.
    constexpr FValuable Contents[]={
        {PryorsTownLoot::Ring,TEXT("Ring")},
        {PryorsFieldGrid::Watch,TEXT("Watch")},
        {PryorsTownLoot::Necklace,TEXT("Necklace")}
    };
    constexpr int32 ItemCount=UE_ARRAY_COUNT(Contents);

    UStaticMesh* CasePart(const TCHAR* Part)
    {
        const FString Name=FString::Printf(TEXT("SM_Valuables_%s"),Part);
        const FString Package=TEXT("/Game/Pryors/Environments/Interiors/LegendaryValuables/")+Name;
        if (!FPackageName::DoesPackageExist(Package)) return nullptr;
        return LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".")+Name));
    }

    // Both peers use the same physical size, including for pieces with off-centre source pivots.
    double FindScale(uint8 Kind,const UStaticMesh& Mesh)
    {
        namespace Finds=PryorsPortoFinds;
        if (!Finds::Find(Kind) && Kind!=Loot::Documents) return 1.;
        double Size=0.;
        switch (Kind)
        {
        case Finds::Cup1987:
        case Finds::Cup2004: Size=30.; break; // Closed presentation case.
        case Finds::MasterRecording: Size=22.; break; // Closed master transport case.
        case Finds::MarketLedger: Size=23.; break;
        case Finds::FirstEdition: Size=21.; break;
        case Finds::RailTicket: Size=12.; break;
        case Finds::Accreditation: Size=11.; break;
        case Finds::StudioHeadphones: Size=20.; break;
        case Loot::Documents: Size=24.; break;
        default: return 1.;
        }
        return Size/FMath::Max(1.,Mesh.GetBoundingBox().GetSize().GetMax());
    }

    // Every kind on a surface has its own model. Missing content never becomes a generic pickup.
    UStaticMesh* TableModel(const Plan::FPlacement& Entry,FRotator& Facing,bool bSingle=false)
    {
        namespace Finds=PryorsPortoFinds;
        if (PryorsFieldGrid::IsGrocery(Entry.Kind)) return APryorsMarket::ProductMesh(Entry.Kind);
        const TCHAR* Path=nullptr;
        switch (Entry.Kind)
        {
        case Finds::Cup1987:
        case Finds::Cup2004:
        case Finds::MasterRecording: Path=TEXT("/Game/Pryors/Art/Menu/Basement/SM_StoreCase"); break;
        case Finds::StationWatch: Path=TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfWatch"); break;
        case Finds::MarketLedger: Path=TEXT("/Game/Pryors/Art/Arrival/SM_PassportClosed"); break;
        case Finds::FirstEdition: Path=TEXT("/Game/Pryors/Art/Arrival/SM_PassportClosed"); break;
        case Finds::Reserve: return APryorsMarket::ProductMesh(Loot::RedWine);
        case Finds::Accreditation: Path=TEXT("/Game/Pryors/Art/Arrival/SM_Ticket"); break;
        case Finds::RailTicket: Path=TEXT("/Game/Pryors/Environments/Farm/SM_JobCard"); break;
        case Finds::CoffeeTin: Path=TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Can"); break;
        case Finds::BinderStamp: Path=TEXT("/Game/Pryors/Art/Arrival/SM_Stamp"); break;
        case Finds::QuayVintage: Path=TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Rum"); break;
        case Finds::StudioHeadphones: Path=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_headphones"); break;
        case Loot::Documents: Path=TEXT("/Game/Pryors/Environments/Interiors/SM_RecordsCabinet_File"); break;
        case Loot::MedicKit: Path=TEXT("/Game/Pryors/Equipment/MedicKit/SM_MedicKit_Closed"); break;
        case Loot::Cash:
            Path=Entry.Count==PryorsFieldGrid::CashStack ? TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick") :
                TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack");
            break;
        case Loot::Phone: Path=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_phone"); break;
        case Loot::Laptop: Path=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_laptop"); break;
        case Loot::Console: Path=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_console"); break;
        case Loot::Camera: Path=TEXT("/Game/Pryors/Environments/Interiors/SM_HouseCamera"); break;
        case Loot::Bottle:
        {
            if (bSingle) return LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Wine"));
            // Use the shelf's position-based choice of five bottles.
            static const TCHAR* const Bottles[]={TEXT("Whisky"),TEXT("Wine"),TEXT("Rum"),TEXT("Gin"),TEXT("Flask")};
            const FVector At=FPryorsBlock::Origin+Entry.At;
            const int32 Place=FMath::RoundToInt32((At.X+At.Y)/19.)+2*FMath::RoundToInt32(At.Z/36.);
            return LoadObject<UStaticMesh>(nullptr,*FString::Printf(
                TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_%s"),Bottles[(Place%5+5)%5]));
        }
        case Loot::Tobacco: Path=TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Tin"); break;
        case Loot::Perfume: Path=TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Perfume"); break;
        case Loot::Medicine: Path=TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Carton"); break;
        case Loot::Watch: Path=TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerWatch"); break;
        case Loot::Ring: Path=TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerRing"); break;
        case Loot::Necklace: Path=TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerNecklace"); break;
        case Loot::Diamonds: Path=TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerDiamonds"); break;
        // The basement shelf models face +Y and have their origin in the centre.
        case Loot::Painting:
            Path=TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfLighthouse");
            Facing.Yaw-=90;
            Facing.Roll=-81; // The frame already leans nine degrees against the shelf wall.
            break;
        case Loot::Coins: Path=TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfCoins"); Facing.Yaw-=90; break;
        case Loot::Statuette: Path=TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfStatuette"); Facing.Yaw-=90; break;
        case Loot::GoldBar: Path=TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfGold"); Facing.Yaw-=90; break;
        case Loot::Violin: Path=TEXT("/Game/Pryors/Art/Menu/Basement/SM_ShelfViolin"); Facing.Yaw-=90; break;
        default: return nullptr;
        }
        return LoadObject<UStaticMesh>(nullptr,Path);
    }

    APryorsGameMode* Practice(UWorld* World)
    {
        if (!PryorsRoles::FreeRules(World)) return nullptr;
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        const auto* State=World->GetGameState<APryorsGameState>();
        if (!Game || Game->GetClass()!=APryorsGameMode::StaticClass() || !State || !State->Block ||
            State->Block->bHome || !State->Block->Shop.bLab || (World->GetNetMode()!=NM_Standalone && !State->bAlpha)) return nullptr;
        return Game;
    }

    // Keep occupied positions even after a pickup vanishes or the room is rebuilt.
    TArray<FVector> OccupiedTables(UWorld* World)
    {
        TArray<FVector> Occupied;
        for (TActorIterator<APryorsJewelleryCase> It(World);It;++It)
            Occupied.Add(It->PlanIndex>=0 && It->PlanIndex<int32(UE_ARRAY_COUNT(Plan::Items)) ?
                Plan::Items[It->PlanIndex].At : It->GetActorLocation()-FPryorsBlock::Origin);
        return Occupied;
    }

    void PlaceLoot(APryorsGameMode& Game,TArray<FVector>& Occupied,const FVector& Local,float Yaw,int32 Index=INDEX_NONE)
    {
        if (Occupied.ContainsByPredicate([&Local](const FVector& At){ return Local.Equals(At,.1); })) return;
        TArray<FPryorsFieldItem> Stock;
        const auto Add=[&](uint8 Kind,int32 Count)
        {
            FPryorsFieldItem Item{Game.AllocateFieldItem(),Kind,0,false};
            Item.Count=Count;
            if (Count>0 && Count<=PryorsFieldGrid::StackLimit(Kind) && PryorsFieldGrid::Insert(Stock,Item))
                return true;
            UE_LOG(LogTemp,Error,TEXT("PRYORS_TESTZONE invalid table item kind=%d count=%d"),Kind,Count);
            return false;
        };
        if (Index==INDEX_NONE)
        {
            for (const FValuable& Entry:Contents) if (!Add(Entry.Kind,1)) return;
        }
        else if (!Add(Plan::Items[Index].Kind,Plan::Items[Index].Count)) return;

        const FTransform Place(FRotator(0,Yaw,0),FPryorsBlock::Origin+Local);
        auto* Box=Game.GetWorld()->SpawnActorDeferred<APryorsJewelleryCase>(APryorsJewelleryCase::StaticClass(),Place,
            nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Box) return;
        Box->PlanIndex=Index;
        if (Index!=INDEX_NONE) Box->Title=PryorsFieldGrid::Describe(Plan::Items[Index].Kind).Name;
        Box->Stock=MoveTemp(Stock);
        Box->FinishSpawning(Place);
        Occupied.Add(Local);
        if (Index==INDEX_NONE)
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE valuables items=%d"),Box->Stock.Num());
    }
}

bool PryorsValuables::PlaceSingle(UWorld& World,FVector At,double Yaw,uint8 Kind,int32 SourceSite)
{
    auto* Game=World.GetAuthGameMode<APryorsGameMode>();
    if (!Game || !PryorsPortoFinds::AvailableAt(Kind,SourceSite) ||
        (SourceSite && !PryorsMaps::IsTwin(&World))) return false;
    FRotator Facing(0,Yaw,0);
    auto* Model=TableModel({Kind,At-FPryorsBlock::Origin,float(Yaw)},Facing,true);
    if (!Model) return false;
    const FVector Scale(FindScale(Kind,*Model));
    const FBox Bounds=Model->GetBoundingBox().TransformBy(FTransform(Facing,FVector::ZeroVector,Scale));
    FVector Foot=Bounds.GetCenter();
    Foot.Z=Bounds.Min.Z;
    const FTransform Place(Facing,At-Foot);
    auto* Box=World.SpawnActorDeferred<APryorsJewelleryCase>(APryorsJewelleryCase::StaticClass(),Place,
        nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (!Box) return false;
    Box->TableKind=Kind;
    Box->Title=PryorsFieldGrid::Describe(Kind).Name;
    if (const auto* Local=PryorsPortoFinds::Find(Kind))
    {
        const auto* Key=PryorsPortoKeys::ForSite(Local->Site);
        check(Key);
        Box->RequiredKey=Key->Kind;
        Box->Title=Key->LockedTitle;
    }
    if (!PryorsFieldGrid::Insert(Box->Stock,FPryorsFieldItem{Game->AllocateFieldItem(),Kind}))
    {
        Box->Destroy();
        return false;
    }
    Box->FinishSpawning(Place);
    return true;
}

APryorsJewelleryCase::APryorsJewelleryCase()
{
    Kind=Crate;
    Title=TEXT("Valuables");
}

void APryorsJewelleryCase::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsJewelleryCase,TableKind,COND_InitialOnly);
    DOREPLIFETIME_CONDITION(APryorsJewelleryCase,PlanIndex,COND_InitialOnly);
}

void APryorsJewelleryCase::BeginPlay()
{
    using namespace PryorsValuables;
    static_assert(UE_ARRAY_COUNT(Jewels)==ItemCount);
    // The real bounds are also the server's target for reach and line of sight.
    auto* Base=CastChecked<UStaticMeshComponent>(GetRootComponent());
    Base->EmptyOverrideMaterials();
    Base->SetCanEverAffectNavigation(false);
    Base->SetGenerateOverlapEvents(false);
    if (TableKind)
    {
        const FTransform Place=GetActorTransform();
        Super::BeginPlay();
        FRotator Facing=Place.Rotator();
        UStaticMesh* Model=TableModel({TableKind,Place.GetLocation()-FPryorsBlock::Origin,float(Facing.Yaw)},Facing,true);
        Base->SetStaticMesh(Model);
        Base->SetCullDistance(1800.f);
        const double Scale=Model ? FindScale(TableKind,*Model) : 1.;
        Base->SetWorldTransform(FTransform(Place.GetRotation(),Place.GetLocation(),FVector(Scale)));
        if (Model && (TableKind==PryorsPortoFinds::Cup1987 || TableKind==PryorsPortoFinds::Cup2004 ||
            TableKind==PryorsPortoFinds::MasterRecording))
        {
            // Both pieces of the existing transport case use its rear hinge as their origin.
            auto* Lid=NewObject<UPryorsSceneryMesh>(this);
            Lid->SetupAttachment(Base);
            Lid->SetCanEverAffectNavigation(false);
            Lid->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Lid->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Menu/Basement/SM_StoreLid")));
            Lid->SetRelativeLocation(FVector(0,0,11.5));
            Lid->SetCullDistance(1800.f);
            Lid->SetVisibility(Base->IsVisible());
            Lid->RegisterComponent();
        }
        return;
    }
    if (PlanIndex!=INDEX_NONE)
    {
        Super::BeginPlay();
        if (PlanIndex>=0 && PlanIndex<int32(UE_ARRAY_COUNT(Plan::Items)))
        {
            const auto& Entry=Plan::Items[PlanIndex];
            FRotator Facing(0,Entry.Yaw,0);
            if (auto* Model=TableModel(Entry,Facing))
            {
                Base->SetStaticMesh(Model);
                Base->SetCullDistance(1800.f);
                // Use the plan, not the replicated actor position, which already includes the pivot adjustment.
                const FBox Bounds=Model->GetBoundingBox().TransformBy(FTransform(Facing));
                FVector Foot=Bounds.GetCenter();
                Foot.Z=Bounds.Min.Z;
                // The tilted frame has empty corners. Use the actual bottom of its 848 FBX vertices when face up.
                if (Entry.Kind==Loot::Painting)
                    Foot=FRotator(0,Facing.Yaw,0).RotateVector(FVector(0,.3116,-3.222));
                Base->SetWorldTransform(FTransform(Facing,FPryorsBlock::Origin+Entry.At-Foot));
                return;
            }
        }
        UE_LOG(LogTemp,Error,TEXT("PRYORS_TESTZONE missing table item mesh index=%d"),PlanIndex);
        Base->SetStaticMesh(nullptr);
        SetActorHiddenInGame(true);
        if (HasAuthority()) SetBare(true);
        return;
    }
    Base->SetStaticMesh(CasePart(TEXT("Case")));
    bool bComplete=Base->GetStaticMesh()!=nullptr;
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender())
    {
        for (int32 I=0;I<ItemCount;++I)
        {
            // All four meshes share the centre of the base on the tabletop.
            auto* Jewel=NewObject<UPryorsSceneryMesh>(this);
            Jewel->SetupAttachment(Base);
            Jewel->SetStaticMesh(CasePart(Contents[I].Part));
            if (!Jewel->GetStaticMesh()) bComplete=false;
            Jewel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Jewel->SetGenerateOverlapEvents(false);
            Jewel->SetCanEverAffectNavigation(false);
            Jewel->SetCastShadow(false);
            Jewel->SetCullDistance(1800.f);
            Jewel->SetVisibility(false);
            Jewel->RegisterComponent();
            Jewels[I]=Jewel;
        }
    }
    Super::BeginPlay();
    // The generic crate scales its placeholder during BeginPlay. These meshes are in centimetres.
    Base->SetWorldScale3D(FVector::OneVector);
    if (!bComplete)
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_TESTZONE missing jewellery case mesh"));
        SetActorHiddenInGame(true);
        if (HasAuthority()) SetBare(true);
    }
}

void APryorsJewelleryCase::ShowContents(TConstArrayView<FPryorsShownItem> Items)
{
    using namespace PryorsValuables;
    if (TableKind || PlanIndex!=INDEX_NONE)
    {
        const bool bPresent=Items.ContainsByPredicate([](const FPryorsShownItem& Item){ return Item.Id!=0; });
        GetRootComponent()->SetVisibility(bPresent,true);
        // Expose already schedules replication. SetBare would call Expose again.
        if (HasAuthority()) bBare=!bPresent;
        return;
    }
    for (int32 I=0;I<ItemCount;++I)
        if (Jewels[I])
            Jewels[I]->SetVisibility(Items.ContainsByPredicate([I](const FPryorsShownItem& Item)
                { return Item.Id && Item.Kind==Contents[I].Kind; }));
}

void PryorsValuables::Build(AActor& Owner)
{
    if (auto* Game=Practice(Owner.GetWorld()))
    {
        auto Occupied=OccupiedTables(Owner.GetWorld());
        PlaceLoot(*Game,Occupied,PryorsWatchmaker::JewelleryTable(),-90.f);
    }
}

void PryorsValuables::BuildEstate(AActor& Owner)
{
    auto* Game=Practice(Owner.GetWorld());
    if (!Game) return;
    auto Occupied=OccupiedTables(Owner.GetWorld());
    PlaceLoot(*Game,Occupied,Plan::CaseAt,Plan::CaseYaw);
    for (int32 I=0;I<int32(UE_ARRAY_COUNT(Plan::Items));++I)
    {
        const auto& Entry=Plan::Items[I];
        PlaceLoot(*Game,Occupied,Entry.At,Entry.Yaw,I);
    }
}
