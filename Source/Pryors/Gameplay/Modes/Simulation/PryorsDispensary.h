#pragma once

#include "PryorsTownLootRules.h"

// Only the 30 by 27 m pharmacy in the TestZone. The till opens towards the staff aisle.
namespace PryorsDispensary
{
    inline const FVector Centre(10000.,12800.,0.);
    inline bool Inside(const FVector& Local)
    {
        const FVector Delta=Local-Centre;
        return FMath::Abs(Delta.X)<1500. && FMath::Abs(Delta.Y)<1350.;
    }

    // All exposed stock uses the pick-up meshes from the inventory. No decoy rows.
    inline const PryorsTownLoot::FSet* Goods(int Model,int Sequence)
    {
        using namespace PryorsTownLoot;
        static constexpr FSet Shelves[]={
            {{One(Medicine),One(Pills),One(Medicine),One(Syringe),One(Pills),One(Medicine),One(Pills),One(Syringe),
              One(Medicine),One(Perfume),One(Medicine),One(Pills),One(Medicine),One(Medicine),One(Perfume)}},
            {{One(Pills),One(Medicine),One(Perfume),One(Medicine),One(Pills),One(Syringe),One(Medicine),
              One(Perfume),One(Medicine),One(Pills),One(Medicine),One(Perfume),One(Medicine)}},
            {{One(Perfume),One(Medicine),One(Perfume),One(Pills),One(Perfume),One(Medicine),One(Perfume),
              One(Medicine),One(Pills),One(Syringe),One(Medicine),One(Perfume)}}
        };
        static constexpr FSet Windows[]={
            {{One(MedicKit),One(Perfume),One(Medicine),One(Pills),One(Perfume),One(Syringe),One(Medicine),One(Medicine)}},
            {{One(Medicine),One(MedicKit),One(Medicine),One(Perfume),One(Pills),One(Perfume),One(Perfume),One(Medicine)}}
        };
        static constexpr FSet Cabinets[]={
            {{One(MedicKit),One(Syringe),One(Pills),One(Medicine),One(Pills),One(Medicine),One(Syringe),One(Medicine),One(Pills),One(Medicine)}},
            {{One(Medicine),One(Pills),One(Medicine),One(Syringe),One(Medicine),One(MedicKit),One(Syringe),One(Pills),One(Medicine),One(Pills)}}
        };
        static constexpr FSet Counter[]={
            {{One(Medicine),One(Pills),One(Perfume),One(Medicine)}},
            {{One(Pills),One(Medicine),One(Syringe),One(MedicKit)}}
        };
        static constexpr FSet Till={{Some(Cash,200,600),One(Coins)}};
        static constexpr FSet Files={{One(Documents),One(Antibiotics),One(Surgical)}};
        static constexpr FSet PharmacyDrawers={{Some(Pills,2,5),One(Medicine),One(Surgical),One(Antibiotics),One(Adrenaline),One(Syringe)}};
        static constexpr FSet Cart={{One(MedicKit),One(Syringe),One(Adrenaline),Some(Pills,1,3),One(Regenerator)}};
        switch (Model)
        {
        case 0: return &PharmacyDrawers;
        case 9: return &Till;
        case 10: return &Shelves[Sequence%3];
        case 11: return &Windows[Sequence%2];
        case 15: return &Files;
        case 17: return &Cabinets[Sequence%2];
        case 18: return &Cart;
        case 36: return &Counter[Sequence%2];
        default: return nullptr;
        }
    }
}
