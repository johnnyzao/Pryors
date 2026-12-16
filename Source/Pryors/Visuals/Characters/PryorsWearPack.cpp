#include "PryorsWearPack.h"
#include "PryorsWardrobe.h"
#include "Components/SkeletalMeshComponent.h"
#include "PryorsGame.h"

void PryorsWearPack::Apply(APryorsCharacter* Runner,uint8 Id)
{
    if (!IsValid(Runner) || Runner->GetNetMode()==NM_DedicatedServer) return;
    auto* Body=Runner->GetMesh();
    const auto Children=Body->GetAttachChildren();
    for (USceneComponent* Child : Children)
        if (IsValid(Child) && Child->ComponentHasTag(TEXT("PryorsWearPack"))) Child->DestroyComponent();
    if (Id) PryorsWardrobe::Attach(*Body,3,Id,true);
}
