#pragma once

#include "PryorsWeaponDesigns.h"
#include "PryorsGetaway.h"
#include "PryorsZingut.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

// Parts that show the level of a weapon: 0 Standard, 1 Enhanced, 2 Masterwork.
// Damage, magazine and handling of each level live in PryorsFpsRules.h. Here is only what is seen and heard.
// Replicated levels also reach spectators outside the lab.
namespace PryorsWeaponLevels
{
    inline constexpr int32 Count=3;

    struct FParts
    {
        // SM_<Id>_L0 to _L2, each with its _Fixed, and the icons T_Hotbar_<Id>_L0 to _L2 are in the project.
        bool bReady=false;
        // The Masterwork brings the silencer: silenced shot, small flash and SilencerReach.
        bool bSilencer=false;
        // Bit of each level that brings its own _Piece. The others reload with the approved magazine.
        uint8 Magazines=0;
    };
    // One row for each weapon, in the order of WeaponDesigns::Designs.
    inline constexpr FParts Parts[]={
        {true,true,4},  // MK4-A
        {true,true,4},  // PX9-S
        {true,false,0}, // R-880
        {true,true,4},  // AWX
        {true,true,4},  // KA-47
        {true,true,4},  // MX7
        {true,false,3}, // GR-12
        {true,true,4},  // VX-9
        {true,true,0},  // Desert Hawk
        {true,false,0}, // R-38
        {true,true,4},  // T-45
        {true,false,4}, // LB-6
        {true,false,4}  // G-200
    };
    static_assert(UE_ARRAY_COUNT(Parts)==WeaponDesigns::Count);

    inline constexpr bool Has(int32 Weapon) { return Weapon>=0 && Weapon<WeaponDesigns::Count && Parts[Weapon].bReady; }

    inline bool Open(const UWorld* World)
    {
        if (!World) return false;
        const FString Name=World->GetMapName();
        return Name.EndsWith(TEXT("TestZone")) || Name.EndsWith(TEXT("FFA"));
    }

    // ZINGUT brings its own magazine and the film of GETAWAY is mapped to the approved one, so both keep the
    // approved model at every level. The sound still follows the level.
    inline constexpr bool KeepsModel(int32 Weapon,bool bZingut,bool bGetaway)
    {
        return (bZingut && Weapon==PryorsZingut::Design) || (bGetaway && Weapon==PryorsGetaway::Design);
    }

    // The level to draw, or INDEX_NONE for the approved model.
    inline int32 Shown(const UWorld* World,int32 Weapon,uint8 Level,bool bKeepsModel,bool bAdminSample=false)
    {
        return Has(Weapon) && !bKeepsModel && (bAdminSample || Open(World)) ? FMath::Min<int32>(Level,Count-1) : INDEX_NONE;
    }

    inline FString Path(int32 Weapon,int32 Level) { return WeaponDesigns::Designs[Weapon].MeshPath()+FString::Printf(TEXT("_L%d"),Level); }

    // Place of a level model in APryorsCharacter::LevelModels, which holds only the weapons that are ready.
    inline constexpr int32 Index(int32 Weapon,int32 Level)
    {
        if (!Has(Weapon) || Level<0) return INDEX_NONE;
        int32 Before=0;
        for (int32 N=0;N<Weapon;++N) Before+=Parts[N].bReady;
        return Before*Count+Level;
    }

    // The level a model of this weapon belongs to, or INDEX_NONE for the approved one.
    inline int32 LevelOf(int32 Weapon,const UStaticMesh* Mesh)
    {
        if (!Has(Weapon) || !Mesh) return INDEX_NONE;
        const FString Name=Mesh->GetName();
        for (int32 Level=0;Level<Count;++Level)
            if (Path(Weapon,Level).EndsWith(TEXT("/")+Name,ESearchCase::CaseSensitive)) return Level;
        return INDEX_NONE;
    }

    // The silencer follows the level and never the finish, so every copy is heard the same.
    inline constexpr bool Silenced(int32 Weapon,int32 Level) { return Has(Weapon) && Parts[Weapon].bSilencer && Level>=2; }
    inline bool Silencer(const UWorld* World,int32 Weapon,uint8 Level,bool bAdminSample=false) { return (bAdminSample || Open(World)) && Silenced(Weapon,Level); }

    // Its shot carries a tenth less than the open one, not the half of PryorsWeaponAudio::SilencedReach.
    inline constexpr float SilencerReach=13500.f;

    // The body and the magazine of the reload.
    inline FString ReloadPath(int32 Weapon,int32 Level,const TCHAR* Suffix)
    {
        const bool bPiece=FCString::Strcmp(Suffix,TEXT("_Piece"))==0;
        return Level==INDEX_NONE || (bPiece && !(Parts[Weapon].Magazines & (1<<Level))) ?
            WeaponDesigns::Designs[Weapon].ReloadPath(Suffix) : Path(Weapon,Level)+Suffix;
    }
}
