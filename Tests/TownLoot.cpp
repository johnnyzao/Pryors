// Prints every set of the TestZone town, one item per line. Checked by Tests/town_loot.py.
#include "../Source/Pryors/Gameplay/Modes/Simulation/PryorsTownLootRules.h"
#include <cstdio>

int main()
{
    using namespace PryorsTownLoot;
    // The purple key house uses a separate selection. Each visit puts one camera on either shelf.
    constexpr int HouseModels[]={4,3,5,2,0,1,7,5,0,2,1,0,7};
    for (int Visit=0;Visit<4;++Visit)
    {
        int Twins[8]={};
        for (const int Model:HouseModels)
        {
            const int Twin=Twins[Model]++;
            const auto* Set=PurpleHouseSet(Model,Visit+Twin);
            if (!Set || !Set->Picks[0].Kind) return 2;
            if (Model==5)
            {
                const bool ExpectedCamera=(Visit+Twin)%2==0;
                if ((Set->Picks[0].Kind==Camera)!=ExpectedCamera) return 3;
                for (int Slot=1;Slot<MostPicks;++Slot) if (Set->Picks[Slot].Kind==Camera) return 4;
            }
        }
    }
    for (int Model=0;Model<64;++Model)
    {
        const FTable* Table=Find(Model);
        if (!Table) continue;
        const int Count=Sets(*Table);
        if (!Count || At(Model,1,Count)!=At(Model,1,0) || At(Model,Count-1,1)!=At(Model,0,0)) return 1;
        for (int Turn=0;Turn<Count;++Turn)
            for (const FPick& Pick:At(Model,0,Turn)->Picks)
            {
                if (!Pick.Kind) break;
                std::printf("%d %d %d %d %d %d\n",Model,Turn,Pick.Kind,Pick.Low,Pick.High,Pick.Rarity);
            }
    }
}
