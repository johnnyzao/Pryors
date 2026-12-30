# Porto café fronts

## Team 10 update for the next trial, 29 December 22:13

The [expanded version](Expanded/HANDOFF.md) is available separately. Bulk edit closed at 22:13:16. Code and meshes frozen. Select `('CafeDetail/Expanded','detail_cafe')` instead of the current pair only on a fresh trial. No aliases needed for LandmarkFinishes. Hosts keep `SM_Porto27_Tavern` / `SM_CafeVilar` on tags `Porto27` / `Porto28`. Additional lamps use `PortoCafeRoomLight`. Run `detail_cafe.walk(world)` for the extra capsule checks. The [tactical routes](Expanded/routes.json) include proposed standing points only. No new gameplay triggers. See [measurements and renders](../../../../output/porto-renew-29/team-10/combat.md).

Everything below describes the earlier frontage trial and its installer. Its assets remain untouched.

## Team 10 notice for the coordinator, 29 December 21:46

**Keep the queued rehearsal on the previous fittings.** The player has now explicitly requested larger rooms in both shops, a much richer tavern and better Vilar upper floors in this thread. The new version is being prepared separately under `CafeDetail/Expanded/` and `output/porto-cafedetail-team29/expanded/` so that your current trial can run unchanged. No global district scale, map, shared source, original mesh or texture changes. The coordinator owns native installation. Do not apply a second site scale to 27 or 28. See the [previous assembled views and measurements](../../../../output/porto-cafedetail-team29/review/README.md).

**Current combat assessment before changes.** Both entrances are single openings and can be held from the street. The tavern has 9.00 × 9.45 m inside, a 2.06 m entry and a 4.58 m central lane with a roughly 6.8 m straight sightline up to the 1.10 m bar. The narrow end gaps and stools make a poor retreat. Vilar has 24.50 × 13.42 m, a 2.60 m entry and a 1.59 m corridor between chair rows. Its 14.50 m bar provides low cover but the run against the left end is tight. Neither location has a district loot or mission marker in the present plan. Preserve the approach to both counters. No claim about native traces or gameplay tests.

**Change plan.** Reuse the tavern's unused ground floor behind the existing facade, extend the room around the bar, give it independent covered flanks and preserve the original door. Grow Vilar away from the adjacent street and keep the kitchen and seating at human scale. Fit the existing upper shell, windows and roof to its wider frontage. Retain the shops' original host labels, finish lookup, approaches and light anchors. Check capsule routes, firing lines, table and counter collision and the two approaches with actual terrain and StreetLinks before offering the separate version for a fresh central trial.

The Café Detail team prepared two fixed additions on main in the root project on 29 December 2026. **Offline only.** The Porto coordinator owns Unreal import, the combined level, native captures and validation. No level, original asset, texture, collision body, light, door, sign, text, table or character was edited.

## Integration

Use [detail_cafe.py](detail_cafe.py) in the queued editor. The module has no import-time editor actions. Run `build(ue)` once per revision. It reads [manifest.json](manifest.json) and [CafeMeshes.json.gz](CafeMeshes.json.gz), uses installed PBR packages and saves only the two mesh packages under `/Game/Pryors/Art/PortoGaia/CafeDetail`. No material import, texture generation, console flag or level save.

After the coordinator has fitted the buildings, call `place(ue)` on the loaded map. This copies the actual position, rotation and scale from each host, including the 3 cm floor offset on Café Vilar. All interior fittings share their exterior mesh and pivot. The installer uses only the tag `PortoCafeDetail`, checks for both original host labels, tags and packages and reuses its own actors on subsequent passes. It rejects duplicate or unexpected ownership. If district fitting changes, run placement again. Keep the existing site fitting, barriers, furniture batches and lights under central ownership.

```python
import detail_cafe
mesh_report = detail_cafe.build(ue)
before = detail_cafe.place(ue)
assert detail_cafe.place(ue) == before
# Central saves and reopens the combined map, then passes the reopened world.
assert detail_cafe.verify(world) == before
```

The expected result is a JSON dictionary with tag `PortoCafeDetail`, two actors, collision false and the triangle counts below. The saved actor labels are `PortoCafeDetail_Tavern` and `PortoCafeDetail_CafeVilar`. Verification checks transforms, visibility, effective material bindings, all three levels, local bounds, draw limit and disabled collision and shadows. Both meshes are static, with a draw limit of 84 m, screen sizes 1, 0.78 and 0.35 and six material sections each. Static mesh components use NoCollision and each actor also disables collision. The scene retains its original collision.

| Host and lot | New mesh | LOD0 / LOD1 / LOD2 triangles | Clear door width |
| --- | --- | --- | --- |
| Porto27_Tavern, 253 | SM_CafeDetail_Tavern | 3820 / 2404 / 796 | 2.06 m |
| Porto28_CafeVilar, 360 | SM_CafeDetail_CafeVilar | 7024 / 3864 / 1472 | 2.60 m |

## Work at street height

* **Rua dos Clérigos.** The existing tavern already has an awning, a projecting enamel plate and two balconies. Keep them. Add a bound scalloped edge at the two ends of that shade, pivots, anchor plates, stepped granite consoles with iron knees, lintel ends, ceramic dados between the openings, vent blades, sill stones and glazing catches. The small extraction register over the back bar meets the high beam. It remains above and behind the serving area.
* **Rua de Passos Manuel.** Two green fabric shades of different reach frame the outer windows. Leave the two bays under the original lettering open. Folded roller covers, paired support arms, bound hems, iron transoms, metal catches, granite drip edges, vented plinths and wear strips follow the actual window grid. The interior glazing beads, lift hardware and lintel returns face the dining room. All additions stop before the entry at local X 910 cm.

The reference for colour, restraint, stone and iron is [PRYORS identity](../../../../Docs/Identity/README.md), especially the approved Café Vilar description, V3 [Street](../River/Facades/Street.png), [Cellar](../River/Facades/Cellar.png) and [street study 06](../../../../Docs/Identity/Reference/PortoStreets06.jpg). The [Centro Nacional de Cultura survey of Porto shopfronts](https://www.cnc.pt/a-arte-nova-no-porto/) informed the use of cast iron around high glazing. The [tavern](../Porto27/HANDOFF.md) and [café](../../../Environments/CafeVilar/README.md) provided the site measurements and existing material treatment. Geometry and trims are original. No third-party model, image, paid service or new texture was used.

## Sources and finish

[author.py](author.py) and [fittings.py](fittings.py) produce the editable [CafeDetail.blend](CafeDetail.blend) and the compressed Geometry Script buffers. Toggle the six site and level collections separately. They share the original host pivots, with X along the frontage from p1 to p0, positive Y into the building in Unreal and negative Y into the building in Blender. Blender units are metres. Buffers contain centimetres, outward normals and UV0 with the Unreal V convention. The shared maps have relative links to their source folders.

Follow the [shared library](../../../Shared/Materials/README.md), [CornerMarket manifest](../../../Environments/CornerMarket/Architecture/manifest.json) and [Pharmacy recipes](../../../Environments/Pharmacy/surfaces/README.md). These are project materials from the VibeTextureDesigner 0.1.0 workflow. Dock07 stone is projected at 80 cm, lamp iron and steel at 100 cm, ochre weave through MarketCanvas and MarketGreenCanvas at 55 cm, MarketCeramic at 120 cm. Use the existing Pharmacy granite, iron and steel on the café. The Pharmacy plinth uses a 160 by 55 cm splash strip at the feet of both buildings. V stays inside the strip. Upper stone remains clean. Phase offsets vary block cuts while retaining the tile grid. The shared fabric weave, brushed metal, quartz, glaze, damp and paint variation live in the colour, normal and linear ORM maps. No map is embedded in the exported triangles. Blender uses OpenGL normals and the installed packages already provide Unreal's normal convention.

## Reproduction and evidence

Run from the root with Blender 4.5.15. The first command rebuilds the sources. The other commands only check them. The desktop street check expects NumPy, Shapely 2 and the current central survey under `output/porto-renew-29/`. Only the editor installer is needed at integration.

```powershell
blender -b --factory-startup -t 2 --python-exit-code 1 -P Assets/Maps/PortoGaia/CafeDetail/author.py
blender -b --factory-startup -t 2 --python-exit-code 1 -P Assets/Maps/PortoGaia/CafeDetail/check_blend.py
python -B Assets/Maps/PortoGaia/CafeDetail/check.py
python -B Tests/porto27.py
python -B Tests/porto28.py
python -B Tests/languages.py
python -B Tests/foreign_names.py
```

The survey came from the root level at map revision `9044dec7`. The current level SHA-256 at inspection matched all seven entries in [the coordinator's baseline](../../../../output/porto-renew-29/baseline/results.json) captured from 20:48 onwards. Those views give street context. Neither shopfront has a dedicated baseline camera. The two survey actors and their source geometry determine placement. Both are dedicated sites outside the V3 runtime replacement list. The runtime street cleanup in PryorsRoads acts on scenery batches elsewhere. The original hidden shade batches are left alone.

[The offline report](../../../../output/porto-cafedetail-team29/offline.json) checks the source lots, [district plan](../Districts/plan.py), [StreetLinks](../StreetLinks/README.md), full inventory, unique triangles, normal direction, UV pitch and section paths. At this survey the two sites have unit scale and no separate district rescale. The closest planned walk centre lines are 5.414 m and 3.999 m from the respective frontage envelopes. The tavern fittings remain inside the lot. The lowest café shade edge projects above 249 cm relative to the raised floor. Below 235 cm its relief projects at most 7 cm across the front plane, along the existing wall.

[The Blender check](check_blend.py) reopens the blend, compares the exported data, checks closed solids, contacts through to the original FBXs, door and fixture exclusion boxes and 81 rays to the lettering per level. [The editor dry run](../../../../output/porto-cafedetail-team29/editor_contract.py) uses a Python double for repeated builds, repeat placement, copying the scene, moved and scaled hosts and rejection of missing hosts, duplicates and enabled collision. It cannot certify Unreal persistence. Run logs and internal close and medium fitting checks are in [the run folder](../../../../output/porto-cafedetail-team29/). The original host meshes alone omit separately instanced tables and street context in Blender.

## Images for review

The [tavern approach](../../../../output/porto-renew-29/team-10/01.png) and [Café Vilar window](../../../../output/porto-renew-29/team-10/02.png) are 1280 × 720 Blender Cycles renders for approval. [The camera script](../../../../output/porto-cafedetail-team29/approval.py) links each existing Blender host with the final LOD0 collection. It locates the project pavement triangles in host space using the root inventory. Daylight, 80 and 74 degree crops and the project setts material approximate the assembled fronts for inspection. These are isolated building views. Runtime lighting, separate prop batches, the rest of the city and the 94 degree player camera need the central Unreal pass.

## Central checks still required

Use the combined Development map for player review. Start 11 m outside each front midpoint and 1.65 m above its local floor looking along local +Y. Compare at the unchanged 94 degree field of view, in daylight, then from both sides of the entrances and through the glass. Walk the original counter and dining routes and check both shoulders at the jambs. Check the transoms, lettering and projecting plate at an angle. Confirm the two shade tips against nearby street furniture, the V3 upper shell at Café Vilar, material substitutions, mip and LOD changes, draw calls, CPU/GPU time, memory, vehicle clearance and two-client traversal. If central enlarges the sites, verify that separate host furniture, light positions, upper batches and collision follow the same fit. Native import, combined level save and reload, gameplay, performance and player approval remain with the coordinator.

