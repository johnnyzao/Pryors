#include "PryWearPack.h"
#include "PryWardrobe.h"
#include "Components/SkeletalMeshComponent.h"
#include "PryGame.h"

void PryWearPack::Apply(APryCharacter* Runner,uint8 Id)
{
    if (!IsValid(Runner) || Runner->GetNetMode()==NM_DedicatedServer) return;
    auto* Body=Runner->GetMesh();
    const auto Children=Body->GetAttachChildren();
    for (USceneComponent* Child : Children)
        if (IsValid(Child) && Child->ComponentHasTag(TEXT("PryWearPack"))) Child->DestroyComponent();
    if (Id) PryWardrobe::Attach(*Body,3,Id,true);
}
