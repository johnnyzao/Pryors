#pragma once

#include "CoreMinimal.h"

class UStaticMeshComponent;
class UStaticMesh;
struct FKoukiBuild;
namespace PryorsFleetMeshes { struct FPart; struct FGeometry; }

namespace PryorsKoukiParts
{
    // Null leaves the cached factory mesh untouched. Copies are strictly render data.
    TSharedPtr<PryorsFleetMeshes::FGeometry> Customize(const PryorsFleetMeshes::FPart& Part, const FKoukiBuild& Build);
    TSharedPtr<PryorsFleetMeshes::FGeometry> Fit(const PryorsFleetMeshes::FPart& Part,const FKoukiBuild& Build,int32 Model,bool Bay=false,bool Bare=false);
    UStaticMesh* BareWheel(const PryorsFleetMeshes::FGeometry& Source,const FKoukiBuild& Build,const FVector& Hub);
    void PoseBody(const FKoukiBuild& Build, FVector& Origin, FRotator& BodyAngle);
    void PoseWheel(UStaticMeshComponent& Wheel, const FKoukiBuild& Build, const FVector& Centre,
        double Pitch, double Yaw, bool Bare);
}
