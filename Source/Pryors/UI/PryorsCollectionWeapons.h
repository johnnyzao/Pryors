#pragma once

#include "PryorsWeaponDesigns.h"

// The Collection can show a finish before its weapon enters the playable catalogue.
// Keep these visual references separate from combat, inventory and shop availability.
namespace PryorsCollectionWeapons
{
    constexpr int32 StandardCount=9;
    struct FAppearance
    {
        const TCHAR *Id, *Name, *Finish, *Mesh;
        FString MeshPath() const { return Mesh ? FString(Mesh) : FString(TEXT("/Game/Pryors/Equipment/Weapons/Shared/SM_"))+Id; }
    };
    inline constexpr FAppearance Trials[]={
        {TEXT("R38"),TEXT("R-38"),TEXT("Walnut and steel"),TEXT("/Game/Pryors/Equipment/Weapons/R38/SM_R38")},
        {TEXT("T45"),TEXT("T-45"),TEXT("Walnut and steel"),TEXT("/Game/Pryors/Equipment/Weapons/T45/SM_T45")},
        {TEXT("LB6"),TEXT("LB-6"),TEXT("Olive green"),TEXT("/Game/Pryors/Equipment/Weapons/LB6/SM_LB6")},
        {TEXT("G200"),TEXT("G-200"),TEXT("Gunmetal and black"),TEXT("/Game/Pryors/Equipment/Weapons/G200/SM_G200")}
    };
    constexpr int32 Count=StandardCount+UE_ARRAY_COUNT(Trials);
    static_assert(WeaponDesigns::Count>=StandardCount);
    inline FAppearance Appearance(int32 Design)
    {
        check(Design>=0 && Design<Count);
        if (Design>=StandardCount) return Trials[Design-StandardCount];
        const auto& Base=WeaponDesigns::Designs[Design];
        return {Base.Id,Base.Name,Base.Finish,Base.Mesh};
    }
}
