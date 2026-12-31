#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

// Shared art direction for the gallery, training room and both character views.
// The two game slots retain their existing rules, regardless of the model skin.
namespace WeaponDesigns
{
    struct FDesign
    {
        const TCHAR *Id, *Name, *Finish, *Trail;
        float Motion, Recovery, Zoom;
        FVector Centre, Tag;
        const TCHAR* Mesh=nullptr; // Imported art in its own folder; the older models keep the shared path.
        FString MeshPath() const { return Mesh ? FString(Mesh) : FString(TEXT("/Game/Pryors/Equipment/Weapons/Shared/SM_"))+Id; }
        // The fixed body and the removable piece of the reload, beside the art or baked into Estaleiro/Recarga.
        FString ReloadPath(const TCHAR* Suffix) const
        {
            return (Mesh ? FString(Mesh) : FString(TEXT("/Game/Pryors/Equipment/Weapons/Shared/Reload/SM_"))+Id)+Suffix;
        }
    };
    inline const FDesign Designs[]={
        // MK4-A: the pivot is the palm on the grip, so the model needs no centring offset.
        {TEXT("MK4A"),TEXT("MK4-A"),TEXT("Graphite and steel"),TEXT("light"),1.f,.17f,22,{0,0,0},{13,-2.074,10.795},
            TEXT("/Game/Pryors/Equipment/Weapons/MK4A/SM_MK4A")},
        // PX9-S: the pivot is the palm on the grip, as in the MK4-A.
        {TEXT("PX9S"),TEXT("PX9-S"),TEXT("Blackened steel"),TEXT("coral"),.83f,.15f,17,{0,0,0},{6,-2.25,4.5},
            TEXT("/Game/Pryors/Equipment/Weapons/PX9S/SM_PX9S")},
        // R-880: the pivot is the palm on the wrist of the stock.
        {TEXT("R880"),TEXT("R-880"),TEXT("Walnut and steel"),TEXT("foam"),.92f,.19f,24,{0,0,0},{12,-2.46,2.13},
            TEXT("/Game/Pryors/Equipment/Weapons/R880/SM_R880")},
        // AWX: the pivot is the palm on the grip, as in the MK4-A.
        {TEXT("AWX"),TEXT("AWX"),TEXT("Olive green"),TEXT("light"),1.28f,.27f,39,{0,0,0},{12,-2.3816,4.25},
            TEXT("/Game/Pryors/Equipment/Weapons/AWX/SM_AWX")},
        // KA-47: the pivot is on the grip axis; one centimetre forward keeps the hand off the magazine.
        {TEXT("KA47"),TEXT("KA-47"),TEXT("Wood and steel"),TEXT("ochre"),1.16f,.21f,21,{1,0,0},{7,-3,7.9},
            TEXT("/Game/Pryors/Equipment/Weapons/KA47/SM_KA47")},
        // MX7: the pivot is the palm on the grip, as in the MK4-A.
        {TEXT("MX7"),TEXT("MX7"),TEXT("Light alloy and black"),TEXT("light"),.72f,.13f,19,{0,0,0},{-1,-2.183,5.95},
            TEXT("/Game/Pryors/Equipment/Weapons/MX7/SM_MX7")},
        // GR-12: the pivot is the palm on the grip, as in the MK4-A.
        {TEXT("GR12"),TEXT("GR-12"),TEXT("Light alloy and black"),TEXT("light"),1.37f,.25f,18,{0,0,0},{6,-2.232,6.375},
            TEXT("/Game/Pryors/Equipment/Weapons/GR12/SM_GR12")},
        // VX-9: the pivot is on the grip axis, just under the trigger guard.
        {TEXT("VX9"),TEXT("VX-9"),TEXT("Gunmetal and black"),TEXT("light"),.78f,.14f,20,{0,0,0},{12,-2.3236,5.1},
            TEXT("/Game/Pryors/Equipment/Weapons/VX9/SM_VX9")},
        // Desert Hawk: the heavy pistol. The pivot is the palm on the grip, as in the PX9-S.
        {TEXT("DesertHawk"),TEXT("Desert Hawk"),TEXT("Brushed steel and rubber"),TEXT("coral"),1.2f,.24f,18,{0,0,0},{7,-2.581,4.45},
            TEXT("/Game/Pryors/Equipment/Weapons/DesertHawk/SM_DesertHawk")},
        // TestZone trials follow all persisted designs.
        {TEXT("R38"),TEXT("R-38"),TEXT("Walnut and steel"),TEXT("coral"),1.2f,.24f,18,{0,0,0},{0,0,0},
            TEXT("/Game/Pryors/Equipment/Weapons/R38/SM_R38")},
        {TEXT("T45"),TEXT("T-45"),TEXT("Walnut and steel"),TEXT("light"),.78f,.14f,20,{0,0,0},{0,0,0},
            TEXT("/Game/Pryors/Equipment/Weapons/T45/SM_T45")},
        {TEXT("LB6"),TEXT("LB-6"),TEXT("Olive green"),TEXT("light"),1.f,.17f,22,{0,0,0},{0,0,0},
            TEXT("/Game/Pryors/Equipment/Weapons/LB6/SM_LB6")},
        {TEXT("G200"),TEXT("G-200"),TEXT("Gunmetal and black"),TEXT("light"),1.16f,.21f,21,{0,0,0},{0,0,0},
            TEXT("/Game/Pryors/Equipment/Weapons/G200/SM_G200")}
    };
    // The same model ID identifies the mesh, textures, cards and saved accessory selection.
    inline const TCHAR* IdForName(const TCHAR* Name)
    {
        for (const FDesign& Design : Designs)
            if (FCString::Strcmp(Design.Name,Name)==0) return Design.Id;
        return Name;
    }
    inline constexpr int32 Count=UE_ARRAY_COUNT(Designs);
    // Stable public range for the economy, kits and shops. Trial IDs are local to admin equipment.
    inline constexpr int32 StandardCount=9;
    inline constexpr bool IsTrial(int32 Model) { return Model>=StandardCount && Model<Count; }
    inline constexpr bool IsPistol(int32 Model) { return Model==1 || Model==8 || Model==9; }
    inline const TCHAR* Tags[]={TEXT("No charm"),TEXT("Lighthouse"),TEXT("Tide")};
    // The model's transform relative to the HandGrip_R socket.
    inline FTransform ModelGrip(int32 Model)
    {
        const bool Compact=IsPistol(Model);
        const FRotator Grip=Compact ? FRotator(.97,2.88,-8.1) : FRotator(-16.28,11.49,-12.48);
        const FRotator Rest=Compact ? FRotator(0,0,-1) : FRotator(0,-4,1);
        const FQuat Orientation=Grip.Quaternion().Inverse()*Rest.Quaternion()*FRotator(0,90,0).Quaternion();
        return FTransform(Orientation,Orientation.RotateVector(Designs[Model].Centre));
    }
    // The body holds the MK4-A with its palm beside the grip, not sunk into it.
    inline FTransform BodyGrip(int32 Model)
    {
        FTransform Grip=ModelGrip(Model);
        if (Model==0) Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(0,-1.65,0)));
        // PX9-S: measured on the street body, the fingers close round the grip instead of through it.
        if (Model==1) Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(.8,-.4,1.6)));
        // Desert Hawk: measured on the street body. The hand sits further back on the deeper grip, with the index on the trigger.
        if (Model==8) Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(3.3,0,2.35)));
        // Local palm and trigger offsets measured from the approved field trial meshes.
        if (IsTrial(Model))
        {
            static const FVector Offset[]={{2.64,.44,3.05},{1.44,-.54,2.30},{1.95,-1.28,.05},{1.71,-1.16,1.35}};
            static_assert(UE_ARRAY_COUNT(Offset)==Count-StandardCount);
            Grip.AddToTranslation(Grip.GetRotation().RotateVector(Offset[Model-StandardCount]));
            if (!IsPistol(Model)) Grip.SetRotation(Grip.GetRotation()*FRotator(0,3.8,0).Quaternion());
        }
        // R-880: measured on the street body, with the same turn as the KA-47. The butt rests on the shoulder and
        // the hand goes to the stock on its own (StockGrip).
        if (Model==2)
        {
            Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(7,-4.5,1.5)));
            Grip.SetRotation(Grip.GetRotation()*FRotator(0,3.8,0).Quaternion());
        }
        // AWX: measured on the street body. The hand closes lower and further back on the grip, the index
        // reaches the trigger and the butt rests on the shoulder.
        if (Model==3) Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(4.4,-2.25,3.85)));
        // KA-47: measured on the street body. The hand comes down from the receiver to the grip, the forearm
        // clears the stock and the turn cancels the 3.8 degrees the barrel had off the line of aim.
        if (Model==4)
        {
            Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(1.4,-1.5,4.1)));
            Grip.SetRotation(Grip.GetRotation()*FRotator(0,3.8,0).Quaternion());
        }
        // MX7: measured on the street body, with the same turn as the KA-47.
        if (Model==5)
        {
            Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(2,-1,2.3)));
            Grip.SetRotation(Grip.GetRotation()*FRotator(0,3.8,0).Quaternion());
        }
        // GR-12: measured on the street body, with the same turn as the KA-47.
        if (Model==6)
        {
            Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(1.7,-1.6,2.8)));
            Grip.SetRotation(Grip.GetRotation()*FRotator(0,3.8,0).Quaternion());
        }
        // VX-9: measured on the street body. The fingers close round the grip instead of through it and the
        // turn cancels the same 3.8 degrees as on the KA-47.
        if (Model==7)
        {
            Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(.2,-1.1,1.3)));
            Grip.SetRotation(Grip.GetRotation()*FRotator(0,3.8,0).Quaternion());
        }
        return Grip;
    }
    // The R-880 has a straight stock instead of a pistol grip: the hand that holds it leans down 25 degrees and
    // closes round the wrist of the stock. False for the models the shared grip already fits.
    inline bool StockGrip(int32 Model,FTransform& Grip)
    {
        if (Model!=2) return false;
        Grip=ModelGrip(Model);
        Grip.AddToTranslation(Grip.GetRotation().RotateVector(FVector(1.75,-4.75,3.5)));
        Grip.SetRotation(Grip.GetRotation()*FRotator(25,3.8,0).Quaternion());
        return true;
    }
    inline void AttachModel(UStaticMeshComponent* Item,int32 Model,bool bBody=false)
    {
        const FTransform Grip=bBody ? BodyGrip(Model) : ModelGrip(Model);
        Item->SetRelativeLocationAndRotation(Grip.GetLocation(),Grip.GetRotation());
    }
    inline void SetTag(UStaticMeshComponent* Part,int32 Model,int32 Style)
    {
        if (IsTrial(Model)) Style=0; // No charm mount on the frozen trial bases.
        Part->SetRelativeLocation(Designs[Model].Tag);
        Part->SetStaticMesh(!Style ? nullptr : LoadObject<UStaticMesh>(nullptr,Style==1 ?
            TEXT("/Game/Pryors/Equipment/Weapons/Shared/SM_TagLighthouse") : TEXT("/Game/Pryors/Equipment/Weapons/Shared/SM_TagTide")));
    }
}
