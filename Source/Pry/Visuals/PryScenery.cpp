#include "PryScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"

APryScenery::APryScenery()
{
    Pieces=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Pieces"));
    SetRootComponent(Pieces);
    Pieces->SetMobility(EComponentMobility::Static);
    Pieces->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Pieces->SetGenerateOverlapEvents(false);
    Pieces->SetCanEverAffectNavigation(false);
    SetActorEnableCollision(false);
}
