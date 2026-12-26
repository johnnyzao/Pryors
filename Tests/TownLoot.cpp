// Prints every set of the TestZone town, one item per line. Checked by Tests/town_loot.py.
#include "../Source/Pryors/Gameplay/Modes/Simulation/PryorsTownLootRules.h"
#include <cstdio>

int main()
{
    using namespace PryorsTownLoot;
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
