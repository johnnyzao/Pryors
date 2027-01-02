#pragma once

#include "PryorsFieldGrid.h"
#include "PryorsTradeRules.h"

namespace PryorsCombatKits
{
    struct FPair { int32 Primary, Sidearm; };
    struct FLoadout
    {
        int32 Primary=0;
        int32 Sidearm=1;
        uint8 PrimaryLevel=0;
        uint8 SidearmLevel=0;
    };
    // Keep existing indices stable when carrying a selection into a TestZone room.
    inline constexpr FPair Choices[]={{0,1},{4,1},{5,8},{7,8},{2,8},{6,8},{3,1},
                                      {10,9},{11,1},{12,8}};
    inline constexpr int32 Count=UE_ARRAY_COUNT(Choices);
    inline constexpr int32 Primaries[]={0,2,3,4,5,6,7,10,11,12};
    inline constexpr int32 Sidearms[]={1,8,9};
    inline constexpr int32 LevelCount=3;
    inline constexpr int32 CustomBase=1000;

    inline bool IsPrimaryPool(int32 Design)
    {
        for (const int32 Id : Primaries) if (Id==Design) return true;
        return false;
    }

    inline bool IsSidearmPool(int32 Design)
    {
        for (const int32 Id : Sidearms) if (Id==Design) return true;
        return false;
    }

    inline int32 Pack(const FLoadout& Loadout)
    {
        return CustomBase
            +((Loadout.Primary&0x1F)<<0)
            +((int32(Loadout.PrimaryLevel)&0x3)<<5)
            +((Loadout.Sidearm&0x1F)<<7)
            +((int32(Loadout.SidearmLevel)&0x3)<<12);
    }

    inline bool Decode(int32 Code,FLoadout& Out)
    {
        if (Code>=0 && Code<Count)
        {
            Out={Choices[Code].Primary,Choices[Code].Sidearm,0,0};
            return true;
        }
        if (Code<CustomBase) return false;
        const int32 Bits=Code-CustomBase;
        const int32 Primary=(Bits>>0)&0x1F;
        const uint8 PrimaryLevel=uint8((Bits>>5)&0x3);
        const int32 Sidearm=(Bits>>7)&0x1F;
        const uint8 SidearmLevel=uint8((Bits>>12)&0x3);
        if (!IsPrimaryPool(Primary) || !IsSidearmPool(Sidearm) ||
            PrimaryLevel>=LevelCount || SidearmLevel>=LevelCount) return false;
        Out={Primary,Sidearm,PrimaryLevel,SidearmLevel};
        return true;
    }

    inline bool Valid(int32 Code)
    {
        FLoadout Ignored;
        return Decode(Code,Ignored);
    }
    inline constexpr uint8 Supplies[]={PryorsTrade::MedicKit,PryorsTrade::Pills,PryorsTrade::Syringe,
        PryorsTrade::Adrenaline,PryorsTrade::Regenerator,PryorsTrade::Plate};
    inline int32 SupplyCount(uint8 Kind)
    {
        return PryorsFieldGrid::StackLimit(Kind)*(Kind==PryorsTrade::Plate ? 4 : 1);
    }

    inline int32 Reserve(int32 Design)
    {
        using namespace PryorsFieldGrid;
        const uint8 Kind=AmmoOf(Design);
        return BoxUnits(Kind)*(IsPistol(WeaponBase+Design) ? 2 : 3);
    }

    // Both input and the field inventory renderer use the same centred HUD coordinates.
    inline constexpr float Left=-345, Pitch=65, Width=690, Height=60;
    inline constexpr float ListHeight=Pitch*Count, PanelHeight=ListHeight+194;
    inline constexpr float Top=56-PanelHeight*.5f;
    inline float ViewScale(float W,float H)
    {
        return FMath::Min(W/1152.f,H/(PanelHeight+35.f));
    }
    // Team list of a room: the four teams, Solo and Continue.
    inline constexpr int32 TeamRows=6, ContinueRow=TeamRows-1;
    inline constexpr float TeamTop=(56-Pitch*TeamRows-12)*.5f;
    inline int32 Hit(FVector2D Point,bool Teams=false)
    {
        if (Point.X<Left || Point.X>=Left+Width) return INDEX_NONE;
        const float Start=Teams ? TeamTop : Top;
        for (int32 I=0;I<(Teams ? TeamRows : Count);++I)
            if (Point.Y>=Start+Pitch*I && Point.Y<Start+Pitch*I+Height) return I;
        return INDEX_NONE;
    }
}
