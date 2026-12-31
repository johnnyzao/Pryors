#include "PryorsElectronics.h"
#include "PryorsSceneryMesh.h"
#include "Heists/PryorsE1.h"
#include "PryorsMaps.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsFieldCache.h"
#include "PryorsGameMode.h"
#include "PryorsInteraction.h"
#include "PryorsTownLootRules.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/App.h"

namespace PryorsElectronics
{
    // Both ends of a transfer use the same local coordinates, including replicated displays.
    FTransform ShopTransform(const UWorld* World)
    {
        if (PryorsMaps::IsTwin(World))
            return FTransform(FRotator(0,-3.1814191533250313,0),FVector(37707.5,64514.5,4500));
        return FTransform(FPryorsBlock::Origin+Centre);
    }

    struct FProduct
    {
        uint8 Kind;
        const TCHAR* Mesh;
        double X,Y,Z,Yaw,Sx,Sy,Sz;
        FVector Foot(const FTransform& Shop,bool bE1) const
        {
            const FVector Local(X,Y,Z);
            return Shop.TransformPosition(bE1 ? PryorsE1::Fit(Local) : Local);
        }
    };
    struct FDisplay
    {
        int32 First,Count;
        double Facing;
    };
#include "ElectronicsProducts.inl"
    static_assert(UE_ARRAY_COUNT(Displays)<256);

    void Stock(APryorsGameMode& GM,APryorsFieldCache& Display)
    {
        const auto& Group=Displays[Display.ElectronicsDisplay-1];
        Display.Stock.Reset(Group.Count+1);
        for (int32 I=0;I<Group.Count;++I)
        {
            const FPryorsFieldItem Item{GM.AllocateFieldItem(),Products[Group.First+I].Kind,0,false};
            if (!PryorsFieldGrid::Insert(Display.Stock,Item))
                UE_LOG(LogTemp,Error,TEXT("ELECTRONICS stock overflow display=%d item=%d"),int(Display.ElectronicsDisplay),I);
        }
        // Keep the existing visit bonus in the phone cabinet.
        if (Display.ElectronicsDisplay==Phones)
        {
            FPryorsFieldItem Extra{GM.AllocateFieldItem(),PryorsFieldGrid::Firewall,0,false};
            Extra.Count=FMath::RandRange(3,5);
            if (!PryorsFieldGrid::Insert(Display.Stock,Extra))
                UE_LOG(LogTemp,Error,TEXT("ELECTRONICS phone cabinet overflow"));
        }
    }

    static bool InE1(const APryorsFieldCache& Display)
    {
        return PryorsMaps::IsTwin(Display.GetWorld()) &&
            FVector::DistSquared2D(Display.GetActorLocation(),PryorsE1::Floor(Display.GetWorld()).GetLocation())<FMath::Square(2000.);
    }

    static void BuildDisplays(APryorsGameMode& GM,bool bE1)
    {
        // The breakable cabinets are standard town furniture. Group the remaining articles
        // by fixture, with one network actor per display and no tick per product.
        const FTransform Shop=bE1 ? PryorsE1::Floor(GM.GetWorld()) : ShopTransform(GM.GetWorld());
        int32 Total=0;
        for (int32 I=Phones; I<int32(UE_ARRAY_COUNT(Displays)); ++I)
        {
            const auto& Group=Displays[I];
            FVector At=FVector::ZeroVector;
            for (int32 J=0;J<Group.Count;++J) At+=Products[Group.First+J].Foot(Shop,bE1);
            const FTransform Place(Shop.GetRotation()*FRotator(0,Group.Facing,0).Quaternion(),At/Group.Count+FVector(0,0,10));
            auto* Box=GM.GetWorld()->SpawnActorDeferred<APryorsFieldCache>(APryorsFieldCache::StaticClass(),Place,
                nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
            if (!Box) continue;
            Box->ElectronicsDisplay=uint8(I+1);
            Box->Title=TEXT("Electronics");
            Box->Kind=APryorsFieldCache::Crate;
            Stock(GM,*Box);
            Total+=Box->Stock.Num();
            Box->FinishSpawning(Place);
        }
        UE_LOG(LogTemp,Display,TEXT("ELECTRONICS open stock=%d"),Total);
    }

    void Build(APryorsGameMode& GM) { BuildDisplays(GM,false); }
}

void PryorsE1::OpenDisplays(APryorsGameMode& GM) { PryorsElectronics::BuildDisplays(GM,true); }

void APryorsFieldCache::ShowElectronics()
{
    using namespace PryorsElectronics;
    if (IsProductDisplay()) Mesh->SetVisibility(false);
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    const bool bE1=InE1(*this);
    const FTransform Shop=bE1 ? PryorsE1::Floor(GetWorld()) : ShopTransform(GetWorld());
    const auto& Group=Displays[ElectronicsDisplay-1];
    if (ShownParts.Num()!=Group.Count) ShownParts.SetNum(Group.Count);
    for (int32 I=0;I<Group.Count;++I)
    {
        const auto& Product=Products[Group.First+I];
        auto& Part=ShownParts[I];
        const bool bHere=OnBoards.IsValidIndex(I) && OnBoards[I].Id && OnBoards[I].Kind==Product.Kind;
        if (!Part && bHere)
        {
            const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Electronics/SM_Product_%s.SM_Product_%s"),
                Product.Mesh,Product.Mesh);
            UStaticMesh* Model=LoadObject<UStaticMesh>(nullptr,*Path);
            if (!Model) continue;
            Part=NewObject<UPryorsSceneryMesh>(this);
            Part->SetupAttachment(Mesh);
            Part->SetAbsolute(true,true,true);
            Part->SetStaticMesh(Model);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetCullDistance(3450.f);
            Part->SetWorldTransform(FTransform(Shop.GetRotation()*FRotator(0,Product.Yaw,0).Quaternion(),Product.Foot(Shop,bE1),
                FVector(Product.Sx,Product.Sy,Product.Sz)));
            Part->RegisterComponent();
        }
        if (Part) Part->SetVisibility(bHere);
    }
}

FVector APryorsFieldCache::ProductCentre(int32 Id) const
{
    const int32 Index=PlaceOf(Id);
    return ShownParts.IsValidIndex(Index) && ShownParts[Index] ? ShownParts[Index]->Bounds.Origin : GetActorLocation();
}

bool APryorsFieldCache::ReachProduct(const APryorsCharacter& Runner,int32 Item) const
{
    using namespace PryorsElectronics;
    const bool bE1=InE1(*this);
    const FTransform Shop=bE1 ? PryorsE1::Floor(GetWorld()) : ShopTransform(GetWorld());
    const FVector Here=Runner.GetActorLocation(), Local=Shop.InverseTransformPosition(Here);
    if (FMath::Abs(Local.X)>(bE1 ? 1478 : 1178) || FMath::Abs(Local.Y)>(bE1 ? 978 : 1228) || Local.Z>300.) return false;
    const auto& Group=Displays[ElectronicsDisplay-1];
    const FVector Front=Shop.TransformVectorNoScale(FRotator(0,Group.Facing,0).Vector());
    const FVector Eye=Runner.GetPawnViewLocation();
    if (FVector::DotProduct(Here-GetActorLocation(),Front)<-12.) return false;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(ElectronicsReach),false,&Runner);
    for (int32 I=0;I<Group.Count;++I)
    {
        if (!OnBoards.IsValidIndex(I) || !OnBoards[I].Id || (Item && OnBoards[I].Id!=Item)) continue;
        const auto& Product=Products[Group.First+I];
        const FVector CentreOfItem=Product.Foot(Shop,bE1)+FVector(0,0,9);
        if (FVector::DistSquared(Here,CentreOfItem)>FMath::Square(180.)) continue;
        // The shelf's single solid box includes the space between boards. Trace to
        // the aisle side of its lip, so even the bottom row remains usable.
        const FVector Lip=CentreOfItem+Front*FMath::Min(48.,FMath::Max(0.,FVector::DotProduct(Eye-CentreOfItem,Front)));
        if (!GetWorld()->LineTraceTestByChannel(Eye,Lip,ECC_Visibility,Params)) return true;
    }
    return false;
}
