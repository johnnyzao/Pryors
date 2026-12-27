#include "PryorsElectronics.h"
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
    struct FProduct
    {
        uint8 Kind;
        const TCHAR* Mesh;
        double X,Y,Z,Yaw,Sx,Sy,Sz;
        FVector Foot() const { return FPryorsBlock::Origin+Centre+FVector(X,Y,Z); }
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

    void Build(APryorsGameMode& GM)
    {
        // The breakable cabinets are standard town furniture. Group the remaining articles
        // by fixture, with one network actor per display and no tick per product.
        int32 Total=0;
        for (int32 I=Phones; I<int32(UE_ARRAY_COUNT(Displays)); ++I)
        {
            const auto& Group=Displays[I];
            FVector At=FVector::ZeroVector;
            for (int32 J=0;J<Group.Count;++J) At+=Products[Group.First+J].Foot();
            const FTransform Place(FRotator(0,Group.Facing,0),At/Group.Count+FVector(0,0,10));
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
}

void APryorsFieldCache::ShowElectronics()
{
    using namespace PryorsElectronics;
    if (IsProductDisplay()) Mesh->SetVisibility(false);
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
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
            Part=NewObject<UStaticMeshComponent>(this);
            Part->SetupAttachment(Mesh);
            Part->SetAbsolute(true,true,true);
            Part->SetStaticMesh(Model);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetCullDistance(3450.f);
            Part->SetWorldTransform(FTransform(FRotator(0,Product.Yaw,0),Product.Foot(),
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
    const FVector Here=Runner.GetActorLocation(), Local=Here-FPryorsBlock::Origin-Centre;
    if (FMath::Abs(Local.X)>1178 || FMath::Abs(Local.Y)>1228 || Local.Z>300.) return false;
    const auto& Group=Displays[ElectronicsDisplay-1];
    const FVector Front=FRotator(0,Group.Facing,0).Vector();
    const FVector Eye=Runner.GetPawnViewLocation();
    if (FVector::DotProduct(Here-GetActorLocation(),Front)<-12.) return false;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(ElectronicsReach),false,&Runner);
    for (int32 I=0;I<Group.Count;++I)
    {
        if (!OnBoards.IsValidIndex(I) || !OnBoards[I].Id || (Item && OnBoards[I].Id!=Item)) continue;
        const auto& Product=Products[Group.First+I];
        const FVector CentreOfItem=Product.Foot()+FVector(0,0,9);
        if (FVector::DistSquared(Here,CentreOfItem)>FMath::Square(180.)) continue;
        // The shelf's single solid box includes the space between boards. Trace to
        // the aisle side of its lip, so even the bottom row remains usable.
        const FVector Lip=CentreOfItem+Front*FMath::Min(48.,FMath::Max(0.,FVector::DotProduct(Eye-CentreOfItem,Front)));
        if (!GetWorld()->LineTraceTestByChannel(Eye,Lip,ECC_Visibility,Params)) return true;
    }
    return false;
}
