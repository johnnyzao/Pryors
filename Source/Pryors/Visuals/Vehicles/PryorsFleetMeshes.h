#pragma once

#include "CoreMinimal.h"

class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInterface;
struct FKoukiBuild;

struct FPryorsPanelSource
{
    TArray<FVector3f> Points;
    TArray<FIntVector> Faces;
    TBitArray<> Glazing;
    TBitArray<> Upholstery; // lets a shot through once it has entered by an open pane
    struct FSection { FName Slot; int32 End; };
    TArray<FSection> Sections;
    TArray<uint8> PaneBits;
    uint8 Pane(int32 Face) const { return PaneBits.IsValidIndex(Face) ? PaneBits[Face] : 0; }
    FBox Bounds{ForceInit};
    static constexpr int32 BatchSize=64;
    TArray<FBox> Batches;
    TSharedPtr<struct FPryorsTyreShape> Tyre; // wheels only
};

namespace PryorsFleetMeshes
{
    struct FGeometry : FPryorsPanelSource
    {

        TSharedPtr<FGeometry> Steering;
        TArray<TSharedPtr<FGeometry>> LowerLODs;
        FName Paint;
        FName BodyModel;
        FName Atlas; // Car whose own drawn texture this wears, or none.
        TArray<FVector3f> Normals;
        TArray<FVector2f> UVs; // FVC2, one per corner including UV seams
        TArray<float> WorkshopZones; // Per corner so the roof boundary can cross a triangle.
        TArray<FVector2f> SkinUVs; // the same corners on the skin sheet. Empty until a car of this model wears a skin
    };

    struct FPart
    {
        FName Name;
        FVector Offset;
        TSharedPtr<FGeometry> Geometry;
    };

    inline FName PaneSlot(uint8 Bit) { return FName(TEXT("CabinGlass"),int32(Bit)); }
    UMaterialInterface* WindowMaterial(bool Open=false);
    void ShowPanes(UStaticMeshComponent& Part,uint8 Broken);
    // Original proportions.
    bool Load(const TCHAR* Slug,const TCHAR* Paint,TArray<FPart>& Parts);
    // The drivable model, raised to the height of its class.
    bool PrepareGarageCar(int32 Variant);
    bool Prepare(int32 Variant,const TCHAR* Slug,const TCHAR* Paint);
    UStaticMesh* BuildSteering(int32 Variant,const TArray<FPart>& Parts);
    bool LoadRaised(int32 Variant,const TCHAR* Slug,const TCHAR* Paint,TArray<FPart>& Parts);
    UStaticMesh* BuildDentable(const FGeometry& Geometry,FName Skin=NAME_None,bool bFromPrepared=false);
    // Intact meshes are shared by every car of a model: never write to them.
    UStaticMesh* Build(const FGeometry& Geometry,const TArray<FVector3f>& Points,FName Skin=NAME_None);
    // Brings the places of <Slug>.fvs to the parts from LoadRaised. False leaves the car in its paint.
    bool LoadSurfaceMap(const TCHAR* Slug,const TArray<FPart>& Parts);
    bool LoadSkin(const TCHAR* Slug,FName Skin,const TArray<FPart>& Parts);
    UMaterialInterface* SkinMaterial(FName Skin);
    void ApplyWorkshopPaint(UStaticMeshComponent* Piece,const FKoukiBuild& Setup);
    // A dented car's own mesh: the finished buffers of the shared one with new positions, in buffer order.
    UStaticMesh* Separate(const UStaticMesh& Shared,const TArray<FVector3f>& Positions);
}
