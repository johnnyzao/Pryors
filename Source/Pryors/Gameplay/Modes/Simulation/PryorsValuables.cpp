#include "PryorsValuables.h"

#include "PryorsBlock.h"
#include "PryorsWatchmakerPlan.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "PryorsRoles.h"
#include "PryorsTownLootRules.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"

namespace PryorsValuables
{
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

    APryorsGameMode* Practice(UWorld* World)
    {
        if (!PryorsRoles::FreeRules(World)) return nullptr;
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        const auto* State=World->GetGameState<APryorsGameState>();
        if (!Game || Game->GetClass()!=APryorsGameMode::StaticClass() || !State || !State->Block ||
            State->Block->bHome || !State->Block->Shop.bLab || (World->GetNetMode()!=NM_Standalone && !State->bAlpha)) return nullptr;
        return Game;
    }

    void PlaceCase(APryorsGameMode& Game,const FVector& Local,float Yaw)
    {
        const FTransform Place(FRotator(0,Yaw,0),FPryorsBlock::Origin+Local);
        // The case stays, empty, after its pieces are taken or the room is rebuilt.
        for (TActorIterator<APryorsJewelleryCase> It(Game.GetWorld());It;++It)
            if (It->GetActorLocation().Equals(Place.GetLocation(),.1)) return;
        TArray<FPryorsFieldItem> Stock;
        for (const FValuable& Entry:Contents)
            if (!PryorsFieldGrid::Insert(Stock,FPryorsFieldItem{Game.AllocateFieldItem(),Entry.Kind,0,false}))
            {
                UE_LOG(LogTemp,Error,TEXT("PRYORS_TESTZONE invalid case item kind=%d"),Entry.Kind);
                return;
            }
        auto* Box=Game.GetWorld()->SpawnActorDeferred<APryorsJewelleryCase>(APryorsJewelleryCase::StaticClass(),Place,
            nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Box) return;
        Box->Stock=MoveTemp(Stock);
        Box->FinishSpawning(Place);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE valuables items=%d"),Box->Stock.Num());
    }
}

APryorsJewelleryCase::APryorsJewelleryCase()
{
    Kind=Crate;
    Title=TEXT("Valuables");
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
    Base->SetStaticMesh(CasePart(TEXT("Case")));
    bool bComplete=Base->GetStaticMesh()!=nullptr;
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender())
    {
        for (int32 I=0;I<ItemCount;++I)
        {
            // All four meshes share the centre of the base on the tabletop.
            auto* Jewel=NewObject<UStaticMeshComponent>(this);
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
    for (int32 I=0;I<ItemCount;++I)
        if (Jewels[I])
            Jewels[I]->SetVisibility(Items.ContainsByPredicate([I](const FPryorsShownItem& Item)
                { return Item.Id && Item.Kind==Contents[I].Kind; }));
}

void PryorsValuables::Build(AActor& Owner)
{
    if (auto* Game=Practice(Owner.GetWorld()))
    {
        PlaceCase(*Game,PryorsWatchmaker::JewelleryTable(),-90.f);
    }
}
