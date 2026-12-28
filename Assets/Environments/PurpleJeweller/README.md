# PRYORS · Purple key jeweller

The player approved this TestZone shop on 27 December 2026. The upper street fronts are scenery. The ground floor is playable. The exterior takes its proportions, granite surrounds, iron balconies, ceramic tile and timber shopfront from Porto and Gaia. See [Rua das Flores](https://artsandculture.google.com/story/rua-das-flores-ii-materiais-e-formas/LQXBrQF-fLrFFA?hl=pt-PT) and [Ourivesaria Coutinho](https://www.comerciocomhistoria.gov.pt/listings/ourivesaria-coutinho-3594/). All geometry and decoration belong to this study or come from the project.

## How to visit

Start `Tools/Pryors.ps1 Live -TestZone -PurpleJeweller` from PowerShell after a Development build. This explicit review launch places the player in the street with a purple key. On a normal visit, bring the purple house key (143), also available in the K catalogue. The shop faces −Y, centred at (0, 13200, 0) in town coordinates. Take the stairs over the low wall at (0, 9750) and walk towards +Y. The shop measures 30 × 28.2 m, ten times the 9 × 9.4 m footprint of the first study. The entrance faces a central aisle between twelve display islands. Three arches open onto the workshop, service area and strong room.

- Aim at the door and press **E**. The server checks the key and opens the sliding door for everyone. The key stays with its holder. The legendary key (142) cannot open this door.
- Hold **E** to open each of the 24 glass counters on the floor and two more in the strong room. Transfer the items you want from the inventory. Each case contains four pieces. Removing one leaves the other three pieces and any stands.
- Aim at a single item from inside and tap **E**. All 36 pieces on the window plinths, 72 on the wall shelves and 15 on the worktops are individual pickups. The server checks reach, sight and capacity. These pickups remain absent until the world restarts.
- Four drawer chests, four lockers, four safes and two tills add 38 more stacks. Open containers refill only when the gallery and the six-metre margin around it are clear.

## Sources and checks

The [building concept](Concept.png) and [goods concept](Goods/Concept.png) were produced with GPT Image from the [building prompt](Prompt.txt) and [goods prompt](Goods/Prompt.txt). The [shell and door](Building/CONTROL.md) and [stock](Goods/CONTROL.md) include Blender sources, import scripts, surface records and fitting checks. The case is the existing [JewelryCounter](../Interiors/JewelryCounter/final/concept.png). The sign uses the in-game language setting.

The larger study reuses the first door leaf, shop glass and stock materials. It follows the proportions of the [Rua das Flores reference](https://www.jpn.up.pt/2015/08/03/porto-joia-rara-no-coracao-das-flores/). See [gallery](Gallery/HANDOFF.md) and [additional loose stock](Stock/README.md). Preserve the earlier sources for comparison. Import the original Building and Goods before Gallery and Stock.

Keep the centre in the [town plan](../../../Source/Pryors/Visuals/PryorsTestTownPlan.inl) and the [interactive pieces](../../../Source/Pryors/Gameplay/Modes/Simulation/PryorsPurpleJeweller.cpp) aligned. Run `Tests/testzone_town.py`, `Tests/town_loot.py` and `Tests/languages.py` after layout or stock changes. After importing and building, run the private visit from the project root.

```
python -B Tools/RunTest.py -n 1 -- Tests/testzone_purple_jeweller.py --development
```

The test writes its Unreal log and captures to a new directory under `output/PurpleJewellerXL/`. It checks the key and both leaves, all 40 containers, individual visibility after transfer, reach for each exposed item, wall collision and repeated attempts. It runs in a private standalone game.
