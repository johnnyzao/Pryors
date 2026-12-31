#pragma once

#include "Components/StaticMeshComponent.h"
#include "PryorsSceneryMesh.generated.h"

// A world prop can share its mesh with inventory previews and held equipment.
UCLASS()
class UPryorsSceneryMesh : public UStaticMeshComponent
{
    GENERATED_BODY()
public:
    void OnRegister() override;
    FPrimitiveSceneProxy* CreateStaticMeshSceneProxy(Nanite::FMaterialAudit& Materials,bool bCreateNanite) override;
};
