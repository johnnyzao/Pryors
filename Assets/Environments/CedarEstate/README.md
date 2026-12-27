# Cedar Estate

A separate two-storey TestZone house for trying a purple key. The 36 × 21 m house sits at local (-5500, 13200, 0). The town origin is added once. A pedestrian crossing over the north barrier connects the forecourt to the track. Walk through the three arches on the south side. In the first visit a purple key is in the mailbox on the left when approaching the door. The entrance bookcase on the right holds a camera. The large safe is in the upstairs office. The garage uses the interior route.

## Geometry

- The centre hall is 10 × 20.6 m with a double-height opening. The galleries, 2.6 m cross passages and two connected reception rooms keep long sight lines. The 3.40 m staircase rises 3.60 m over 20 treads.
- See [the exterior build](Exterior/HANDOFF.md) and [the interior controls](Interior/CONTROL.md). The reference image and generation instructions are [Concept.png](Concept.png) and [Prompt.txt](Prompt.txt). The porch opening is filled by a separate working door in Unreal.
- The six finishes of each mesh reuse existing town textures. The exterior shader variants stay local to this package. Interior cabinetry and soft materials reuse the furniture sheets. No new texture dependency or paid geometry.
- [House reference](../../../Docs/Identity/Reference/home.jpg) governs domestic scale, sober finishes and signs of use. [Item reference](../../../Docs/Identity/Reference/item.jpg) governs identifiable, proportionate goods. Local inspiration includes [Quinta de Fiães in Avintes](https://www.jardinshistoricos.pt/ad/877) and [Villar d’Allen](https://visitporto.travel/pt-PT/poi/5cd04b51f979e000019b65be).

## Integration

Use the project queue, Development and a rendering editor with `-ExecutePythonScript` pointing to [import_estate.py](import_estate.py). It rebuilds the two static meshes, three detail levels each, and exterior finishes in `/Game/Pryors/Environments/CedarEstate`. Let the commandlet finish and check for `CEDAR IMPORT PASS`.

The interactive furniture is separate from the room mesh. Keep `CACHE` and `LAMPS` in [interior.py](Interior/interior.py) in lockstep with [CedarEstatePlan.inl](../../../Source/Pryors/Visuals/CedarEstatePlan.inl). There are 22 placements downstairs and 24 upstairs. The town stock tables supply household items. The cellar, garage lockers and bookcases have local variations. Refill requires all players to be outside the house and away from the searched fixture.

## Checks

From the repository root with the approved editor module and meshes available, run

```powershell
python -B Tests/cedar_layout.py
python -B Tools/RunTest.py -n 1 -- Tests/cedar_estate.py --development --port 18665
```

The layout test combines both sets of collision boxes with interactive furniture footprints. The game test checks a clean visit, locked door, pickup, traversal, stairs and search. It moves to set viewpoints for comparison and uses ordinary input for walking and interactions. Captures and the test log are under `output/CedarEstate/Play-*`.

For a manual visit run `Tools/Pryors.ps1 Live -TestZone -CedarEstate` from PowerShell or use `Pryors.CedarEstate` in a local TestZone console. The visit changes the starting viewpoint only. It leaves possession, the lock and furniture state alone.
