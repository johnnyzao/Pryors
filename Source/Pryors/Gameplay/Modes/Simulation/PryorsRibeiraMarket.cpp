#include "PryorsRibeiraMarket.h"
#include "PryorsMaps.h"
#include "PryorsMarket.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameModeBase.h"

namespace
{
    // Match the exact cube group from the pre-reservation version of River 356.
    // Once the saved level is refreshed, this group is absent on both peers.
    bool IsRibeiraPiece(const FVector& P,const FVector& S)
    {
        if (P.Equals(FVector(0,0,464.75),1.) && S.Equals(FVector(16,11,18.449),.01)) return true;
        if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y)-275)<1 && FMath::Abs(P.Z-1452.2)<1 &&
            S.Equals(FVector(FMath::Sqrt(5.5*5.5+1.3*1.3)+.3,16.35,.24),.01)) return true;
        if (!S.Equals(FVector(1.2,.12,1.85),.01) || FMath::Abs(FMath::Abs(P.Y)-551.1)>1) return false;
        const double Column=FMath::Abs(P.X);
        const int32 Floor=FMath::RoundToInt((P.Z-177.2)/335.);
        return (FMath::Abs(Column-200)<1 || FMath::Abs(Column-600)<1) && Floor>=0 && Floor<4 &&
            FMath::Abs(P.Z-177.2-335*Floor)<1;
    }
}

void UPryorsRibeiraMarket::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    if (!LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_K3Hall.SM_K3Hall")))
    {
        UE_LOG(LogTemp,Error,TEXT("K3 shell missing, retaining existing frontage"));
        return;
    }
    const FTransform Pose=APryorsMarket::HallPose(&World,APryorsMarket::K3Site);
    TMap<UHierarchicalInstancedStaticMeshComponent*,TArray<int32>> Matches;
    int32 Count=0;
    for (TActorIterator<APryorsScenery> It(&World);It;++It)
    {
        auto* Pieces=It->Pieces.Get();
        if (!Pieces || !Pieces->GetStaticMesh() || Pieces->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
        if (!Pieces->GetBounds().GetBox().ExpandBy(2000.).IsInside(Pose.GetLocation())) continue;
        for (int32 I=Pieces->GetInstanceCount()-1;I>=0;--I)
        {
            FTransform Item;
            if (!Pieces->GetInstanceTransform(I,Item,true)) continue;
            if (!IsRibeiraPiece(Pose.InverseTransformPosition(Item.GetLocation()),Item.GetScale3D())) continue;
            Matches.FindOrAdd(Pieces).Add(I);
            ++Count;
        }
    }
    if (Count!=0 && Count!=35)
    {
        UE_LOG(LogTemp,Error,TEXT("K3 unexpected frontage count %d, preserving it"),Count);
        return;
    }
    for (auto& Pair:Matches)
        if (!ensure(Pair.Key->RemoveInstances(Pair.Value))) return;
    if (auto* Mode=World.GetAuthGameMode()) APryorsMarket::Build(*Mode,APryorsMarket::K3Site);
    UE_LOG(LogTemp,Display,TEXT("K3 River 356 at %s removed=%d"),*Pose.GetLocation().ToString(),Count);
}
