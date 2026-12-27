#include "PryorsJewellerAccess.h"

#include "PryorsBlock.h"
#include "PryorsFieldGrid.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsLegendaryJeweller.h"

void PryorsJewellerAccess::Build(AActor* Owner)
{
    UWorld* World=IsValid(Owner) ? Owner->GetWorld() : nullptr;
    if (!World) return;

    // Both positions are surface points, at the sill and on the stand beside the window.
    const FVector Centre=FPryorsBlock::Origin+PryorsLegendaryJeweller::Centre;
    const FVector Threshold=Centre+FVector(0,1238,4);
    const FVector Key=Centre+FVector(-159,1292,98);
    APryorsLegendaryEntrance::Create(*World,Threshold,FVector::ZeroVector,Key,90.f,200.f,288.f,false,
        PryorsFieldGrid::LegendaryHouseKey);
}
