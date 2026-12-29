# Porto interior pickups

The placement plan covers 19 interiors in the Porto heist catalogue and 16 separately installed buildings. The three outdoor ATMs, two waterfront sales counters and loading lanes have no interior. Scenery lots stay closed.

- [Site plan](../Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoSiteLoot.inl) uses local centimetres relative to the heist site. Eleven interiors have existing supports. The other eight each have three alternative bays for **one** [approved table](../Assets/Environments/Interiors/Table/README.md), 80 cm along local X, 135 along Y and 76 high. The three goods belong to the same table regardless of which bay fits.
- [Other buildings](../Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoExtraLoot.inl) use the installation transforms. Keep these coordinates in sync with building imports. The hotel coordinates include the floor height.
- [Runtime](../Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoLoot.cpp) runs once on the authority after world startup. It checks support, clearance, separation, a standing approach and an unobstructed view. If a location no longer fits, it skips the pickup. Each surviving object uses the existing replicated single-item transfer. Tables replicate independently of their contents.
- These items last for one world session. They do not refill on an individual heist reset, replace the contents of locked containers or add a new mission or alarm. Clothing, materials, player prompts and the interaction gesture are unchanged.

## Acceptance

Run from the root with a matching Development build. The last two tests also accept the path of a reserved copy's uproject.

1. Run `python -B Tests/porto_loot_plan.py` to check the catalogue, models, types and authored spacing. The current plan contains 120 candidate items. This count does not establish runtime coverage.
2. Run `python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_loot.py`. Check the 35 site counts, actual stock, one-unit transfer after repeated input and removal on the observing client.
3. Run `python -B Tools/RunTest.py -n 1 -- python -B Tests/porto_loot_visit.py`. Check the normal use query from at least one standing position per building. Inspect the native captures for object contact, interference with existing goods and navigation. The scripted approach is not a full traversal test.

Each engine run records its own module hash and logs under output. Validation remains pending until measured on the shared build.
