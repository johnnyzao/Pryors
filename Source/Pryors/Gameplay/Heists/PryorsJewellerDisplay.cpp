#include "PryorsJewellerDisplay.h"
#include "PryorsSceneryMesh.h"

#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsInteraction.h"
#include "PryorsLegendaryJeweller.h"
#include "PryorsPortoJ1.h"
#include "PryorsRoles.h"
#include "PryorsHouse.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

APryorsJewellerDisplay::APryorsJewellerDisplay()
{
    bReplicates=true;
    SetNetCullDistanceSquared(FMath::Square(3600.f));
    SetNetDormancy(DORM_DormantAll);
    Piece=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("Piece"));
    SetRootComponent(Piece);
    Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Piece->SetGenerateOverlapEvents(false);
    Piece->SetCanEverAffectNavigation(false);
    Piece->SetCastShadow(false);
    Piece->SetCullDistance(2600.f);
}

APryorsJewellerDisplay* APryorsJewellerDisplay::Spawn(UWorld& World,FVector Position,float Yaw,float Scale,
    uint8 Kind,const TCHAR* MeshPath,float Reach)
{
    if (World.GetNetMode()==NM_Client ||
        (!World.GetMapName().EndsWith(TEXT("TestZone")) && !PortoJ1::Near(&World,Position)) ||
        !MeshPath || !*MeshPath || Scale<=0 || Reach<=0 || !PryorsFieldGrid::Valid(Kind)) return nullptr;

    FString Path(MeshPath);
    if (!Path.Contains(TEXT("."))) Path+=TEXT(".")+FPackageName::GetShortName(Path);
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
    if (!Mesh) return nullptr;
    // The fitted case parts share a pivot. Rebuilding the town must not replace an existing part.
    for (TActorIterator<APryorsJewellerDisplay> It(&World);It;++It)
        if (It->StockKind==Kind && It->Model==Mesh && It->GetActorLocation().Equals(Position,.1)) return *It;

    const FTransform At(FRotator(0,Yaw,0),Position,FVector(Scale));
    auto* Display=World.SpawnActorDeferred<APryorsJewellerDisplay>(StaticClass(),At,nullptr,nullptr,
        ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (Display)
    {
        Display->Model=Mesh;
        Display->StockKind=Kind;
        Display->UseDistance=Reach;
        Display->FinishSpawning(At);
    }
    return Display;
}

void APryorsJewellerDisplay::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsJewellerDisplay,Model,COND_InitialOnly);
    DOREPLIFETIME_CONDITION(APryorsJewellerDisplay,StockKind,COND_InitialOnly);
    DOREPLIFETIME_CONDITION(APryorsJewellerDisplay,UseDistance,COND_InitialOnly);
    DOREPLIFETIME(APryorsJewellerDisplay,bTaken);
}

void APryorsJewellerDisplay::BeginPlay()
{
    Super::BeginPlay();
    OnRep_Model();
}

void APryorsJewellerDisplay::OnRep_Model()
{
    Piece->SetStaticMesh(Model);
    OnRep_Taken();
}

void APryorsJewellerDisplay::OnRep_Taken()
{
    Piece->SetVisibility(!bTaken);
}

FVector APryorsJewellerDisplay::Focus() const
{
    return Piece->Bounds.Origin;
}

bool APryorsJewellerDisplay::CanReach(const APryorsCharacter& Runner) const
{
    if (bTaken || !Model || FVector::DistSquared(Runner.GetActorLocation(),Focus())>FMath::Square(UseDistance) ||
        !Runner.OnFootNow() || Runner.HasCase() || Runner.Consuming || Runner.UseStart>0 ||
        Runner.UnlockEnd>Runner.Clock()) return false;
    // The pawn's eye, independent of the shoulder camera, is authoritative even beside the shop window.
    return !GetWorld()->LineTraceTestByChannel(Runner.GetPawnViewLocation(),Focus(),ECC_Visibility,
        FCollisionQueryParams(SCENE_QUERY_STAT(JewellerReach),false,&Runner));
}

APryorsJewellerDisplay* APryorsJewellerDisplay::Nearby(const APryorsCharacter& Runner)
{
    // Avoid visiting every item each HUD frame elsewhere in the TestZone.
    const FVector Shop=PryorsMaps::IsTwin(Runner.GetWorld()) ? PortoJ1::Pose(Runner.GetWorld()).GetLocation() :
        FPryorsBlock::Origin+PryorsLegendaryJeweller::Centre;
    const FVector Here=Runner.GetActorLocation();
    if (FVector::DistSquared2D(Here,Shop)>FMath::Square(3000.)) return nullptr;
    const FPryorsInteractionRay Ray(Runner);
    APryorsJewellerDisplay* Best=nullptr;
    double Score=DBL_MAX;
    for (TActorIterator<APryorsJewellerDisplay> It(Runner.GetWorld());It;++It)
    {
        if (It->bTaken || !It->Model || FVector::DistSquared(Here,It->Focus())>FMath::Square(It->UseDistance)) continue;
        const FVector Half=It->Model->GetBoundingBox().GetExtent()*It->GetActorScale3D().GetAbs();
        const double Hit=Ray.Score(It->Focus(),Half.ComponentMax(FVector(9,9,10)),It->GetActorQuat());
        if (Hit>=Score || !It->CanReach(Runner)) continue;
        if (Runner.GetWorld()->LineTraceTestByChannel(Ray.Origin,It->Focus(),ECC_Visibility,
            FCollisionQueryParams(SCENE_QUERY_STAT(JewellerView),false,&Runner))) continue;
        Score=Hit;
        Best=*It;
    }
    return Best;
}

void APryorsJewellerDisplay::Use(APryorsPlayerController& Player)
{
    auto* Runner=Cast<APryorsCharacter>(Player.GetPawn());
    if (!HasAuthority() || !Runner || !Player.FieldReady() || !CanReach(*Runner)) return;
    if (!Player.CanReachNow(*Runner)) return;
    const bool bPorto=PryorsMaps::IsTwin(GetWorld());
    if (bPorto && !PryorsRoles::CanRob(*Runner)) return;
    // Cash uses the same all-or-nothing backpack transfer as a stack of banknotes.
    static const FName Brick(TEXT("SM_CashBrick"));
    const int32 Units=StockKind!=PryorsFieldGrid::Cash ? 1 : Model->GetFName()==Brick ? 1500 : 500;
    if (!Player.HasRoomFor(StockKind,Units))
    {
        Player.CityNotice(TEXT("Backpack full"),true);
        return;
    }
    // The piece leaves its place as the hand gets to it. Somebody else may have been quicker.
    Player.TakeAtContact(*Runner,[Display=TWeakObjectPtr<APryorsJewellerDisplay>(this),&Player,Units,bPorto]()
    {
        auto* Piece=Display.Get();
        auto* Hand=Cast<APryorsCharacter>(Player.GetPawn());
        if (!Piece || !Hand || !Player.FieldReady() || !Piece->CanReach(*Hand)) return false;
        if (!(Piece->StockKind==PryorsFieldGrid::Cash ? Player.GrantFieldCash(Units) : Player.GrantHeistItem(Piece->StockKind)))
        {
            Player.CityNotice(TEXT("Backpack full"),true);
            return false;
        }
        if (bPorto)
            for (TActorIterator<APryorsHouse> It(Piece->GetWorld());It;++It)
                if (It->SiteId==32) { It->Crime(*Hand,true); break; }
        Piece->SetTaken(true);
        Piece->GetWorldTimerManager().SetTimer(Piece->Restock,Piece,&APryorsJewellerDisplay::CheckVisitors,2.f,true);
        return true;
    });
    Runner->ShowLoot(StockKind);
}

void APryorsJewellerDisplay::SetTaken(bool bCollected)
{
    FlushNetDormancy();
    bTaken=bCollected;
    OnRep_Taken();
    ForceNetUpdate();
}

void APryorsJewellerDisplay::CheckVisitors()
{
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        const auto* PC=It->Get();
        if (!PC) continue;
        const APawn* Visitor=PC->GetPawn();
        if (!Visitor) continue;
        // A trip to the opposite end of the gallery is still the same visit.
        const FVector Here=Visitor->GetActorLocation();
        const FVector Local=PryorsMaps::IsTwin(GetWorld()) ?
            PortoJ1::Pose(GetWorld()).InverseTransformPosition(Here)+PryorsLegendaryJeweller::Centre :
            Here-FPryorsBlock::Origin;
        if (PryorsLegendaryJeweller::OnPlot(Local) ||
            FVector::DistSquared2D(Here,GetActorLocation())<=FMath::Square(2000.)) return;
    }
    GetWorldTimerManager().ClearTimer(Restock);
    SetTaken(false);
}
