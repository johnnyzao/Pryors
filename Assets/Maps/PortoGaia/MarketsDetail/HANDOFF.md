# Porto markets · fixed architecture

**Trial 2, 29 December 2026.** The active district profile now selects a separate playable Bolhão hall and its two fitted trims. The map coordinator owns the district scale, lighting, all level saves and native checks. No changes to the original market mesh packages, textures, signage, map or street sources were made by the market specialist. No purchases, Tripo or external geometry.

## Large Bolhão · current

- The active profile is 2.24 × 2.14 × 1.72 at local Y −10 m, with a 45 m floor. Retain the source pivot, the original rotation, both entrance axes at (0, ±9.15) and the two stair centrelines at X ±12.01 m. The floor is 69.44 × 38.31 m inside the walls, 2,660 m² plus a 1,172 m² ring gallery. Both stair ramps rise 6.192 m. The visible flights use 36 risers of 17.2 cm. Railing heights stay near 1.03 m. All figures in metres unless stated.
- Twenty open, full-size 3.00 × 1.69 m stalls, four shuttered islands with full blockers and eight fixed gallery bays use the existing material families. The 1.15 m low blockers allow standing sight lines. Closed kiosks interrupt the longitudinal view at alternate ends and the sides. The full portal axis remains exposed. Use the paired cross aisles at local Y ±2.70 and ±5.45 m and additional side routes at X ±3.47 and ±10.10 m for flanking. Both stair approaches and all 12 original route fixtures stay clear.
- Run [bolhao_large.py](Large/bolhao_large.py) and [author_large.py](Large/author_large.py) in sequence with Blender 4.5 in background, then [verify_large.py](Large/verify_large.py) and [inspect_fit.py](inspect_fit.py). The shared command is `blender -b --factory-startup -t 1 --python-exit-code 1 -P Assets/Maps/PortoGaia/MarketsDetail/Large/bolhao_large.py`. Each source uses relative maps. [The hall manifest](Large/bolhao_large.json) records the exact scale, 14 bindings, 24 local island centres and the eight local under-canopy light points for the district owner. [The trim manifest](Large/large_detail.json) replaces just the two Bolhão entries when this profile is active.
- The installer imports the new hall (155,188 source triangles and 109 UCX shapes) plus fronts (10,440 triangles) and trading (27,848 triangles) to `/Game/Pryors/Art/PortoGaia/MarketsDetail/Large`. The two Beira-Rio detail packages stay as before. The same leaf name `SM_Bolhao` preserves the central finish lookup. Placement replaces the host component mesh in place, enables BlockAll on that component and retains material overrides by slot. The four trim actors stay non-colliding. Verification rejects stale fits, missing hulls, changed mesh paths, missing material bindings and lost collision. The installer does not save the level.
- The large off-line test reports in `output/porto-marketsdetail-team29/` cover the reloaded Blender files, three FBX round trips, 4,021 route segments, no detached additions, physical UV area error below 0.07%, original marker access and a separate two-floor loot study. See `large_geometry.json`, `clearance_large.json`, `placement.json` and `api-v2-True.json`. StreetLinks records belonging to the four removed adjacent lots have no surviving supporting shells. The nearest surviving front and group points were 26.165 and 4.187 m from the trim bounds. Recheck after the central street bake.
- Remaining tasks for the central trial are native host collision and LODs, the material overrides, under-canopy lighting, both camera shoulders, visibility when crouched behind open and shuttered stalls, traversal from the two doors and upper ring, and frame cost. Screens under `output/porto-renew-29/team-03/` compare 12 (old footprint) to 10 (new hall) at matching camera height. 09 and 11 show loot in the separate two-floor study.
- The larger Beira-Rio, four simultaneous tables per market, two upstairs Bolhão markers and the corresponding authority changes are separate approval work in `output/porto-marketsdetail-team29/HANDOFF.md`. The installed Bolhão also fits the existing unmodified marker coordinates. Keep the existing Beira-Rio geometry and stock behaviour for this central trial.

## First trial archive

The original fit, triangle budgets and measurements below describe the first trial only. It remains selectable with the original scale and files. The active trial uses the large hall described above.

## Scope and fit

- **Bolhão, lot 229.** Two dressed arches with fluted piers, keystones, stone rosettes, iron returns and unlit lanterns. Eight double shop awnings use different projections over the existing windows. The lower vents, sash rails and latches remain flush with the facade. Inside, the existing cast columns support new curved spandrels on two levels. Each of the eight sales islands gains a fitted valance, frame bracing, a counter rail, sleeves and a ventilation grille. The shorter cloth edges clear the original scales and braids.
- **Beira-Rio, lot 81.** Two transoms, hooded entries and folded ironwork, a west stair canopy with framed side bays, ten quay vents and sixteen awnings covering the cafe frontage and parts of the back elevation. The six sales bars have bottle stops, corner guards, extraction grilles and alternating access panels. Three have built-in draught taps and drain trays. Six frames fit the twelve existing produce bins. The north, south and west doors remain open. The east side remains closed.
- The [district plan](../Districts/plan.py) scales the complete hosts, including the interiors. Local units are centimetres, +Y faces the Bolhão street and runs south at Beira-Rio. The central placement code applies the world scale once. The meshes share the original floor pivots. The Bolhão fit is 1.22 × 1.26 × 1.12 with a −40 cm local Y shift. Beira-Rio is 1.045 on every axis about the 810 cm grade. Rebuild if these scales change because UV0 accounts for the final physical scale.
- The initial check used the root map `Content/Pryors/Maps/PortoGaia.umap`, SHA-256 `2F73291DB570E6AE11826E1A11D1239AA56DFFBED506068E5A9A0AC8B5540988`, with `output/porto-renew-29/inventory.json` and the coordinator's current `baseline/market.png`. Both solid actors and all 864 Beira-Rio placements were present by mesh count. The dimensions come from the [Bolhão](../Bolhao/build.py) and [Beira-Rio](../Porto18/build.py) source geometry and the fitted placement. The runtime replacement list in [facades.py](../River/Facades/facades.py) excludes these lots from runtime shop replacement. Neither lot hosts StreetLinks details.

The [identity](../../../../Docs/Identity/README.md) calls for sober daytime Porto, granite, iron, plausible wear and clear routes. Compare [Street](../River/Facades/Street.png) and [Cellar](../River/Facades/Cellar.png) for the V3 family. These images guide the finish only. The [Bolhão restoration](https://nunovalentim.com/projecto/reabilitacao-do-mercado-do-bolhao/) informed the formal entrance paired with daily trading. The [Beira-Rio project](https://www.fa-arquitectos.pt/portfolio/mercado-beira-rio-gaia/) and [terraces](https://www.viveroporto.com/2017/09/mercado-beira-rio/) informed the riverside shelter. The new fittings are an interpretation at game scale.

## Central editor contract

The central [installer](../../../../Tools/porto_landmarks.py) already lists `detail_markets`. Use the queued Development editor with the static mesh editor subsystem.

1. `detail_markets.build(ue)` imports only this folder's four named FBX files into `/Game/Pryors/Art/PortoGaia/MarketsDetail` and saves those mesh packages. It binds existing materials by slot, disables Nanite and automatic collision, uses full precision UVs and requests three LODs at 100%, 54% and 24%. No material or texture imports.
2. Run `Districts/placement.place()` before `detail_markets.place(ue)`. The hosts must be `Porto10_Market` and `Porto18_BeiraRio` with `PortoDistrictFit` and the correct mesh, pivot, rotation and scale. The installer copies the actual fitted transforms. It adds only static mesh actors with `PortoMarketDetail` and `FozWorld`. Repeating placement reuses them. It never writes to the hosts. Collision stays disabled on all four additions. Exterior details cast shadows and cull at 145 m. The smaller interior details are shadowless and cull at 65 m.
3. Compare the returned dictionary to `detail_markets.verify(world)` before and after the central save and reload. The check is read-only. Run [district access](../Districts/access.py) after fitting. Older standalone route fixtures use the original unscaled world positions.

## Sources and offline evidence

Run from the root with Blender 4.5.15. The first command regenerates the sources and FBXs. The second and third only check the result.

```powershell
blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/MarketsDetail/author.py
blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/MarketsDetail/inspect_fit.py
python -B Assets/Maps/PortoGaia/MarketsDetail/check_offline.py --inventory output/porto-renew-29/inventory.json
```

Omit `--inventory` if the original snapshot is unavailable. The [recipe](architecture.py) and [authoring script](author.py) adapt the project market workshops. [BolhaoDetail.blend](BolhaoDetail.blend) and [BeiraRioDetail.blend](BeiraRioDetail.blend) keep separate vertex groups for the assemblies. [markets.json](markets.json) records the exact material bindings, projection sizes, bounds, groups and triangles.

| Mesh | Source triangles | Sections |
| --- | ---: | ---: |
| SM_BolhaoFronts | 10,440 | 7 |
| SM_BolhaoTrading | 16,040 | 5 |
| SM_BeiraRioFronts | 14,136 | 7 |
| SM_BeiraRioTrading | 5,004 | 5 |

Seven existing [CornerMarket](../../../Environments/CornerMarket/Architecture/manifest.json) materials reuse [Dock 07](../../../Shared/Materials/README.md) VibeTextureDesigner 0.1.0 maps. Canvas and green canvas use neutralised yarn at 55 cm. Granite and plinth use 80 cm. Enamel, fittings and painted iron use 100 cm. All are project materials. Blender reads relative 1024 px colour, OpenGL normal and linear ORM sources. The Unreal materials already handle the normal conversion. UV phase varies between assemblies. The exposed edges use steel, with painted braces and darker protected returns. No unique wear maps or new texture storage.

Evidence in `output/porto-marketsdetail-team29/`:

- `geometry.json` covers both reopened sources and four FBX round trips. Triangle counts, dimensions, vertex positions, manifold topology, continuous winding and physical UV area passed. After attaching ten transom rings and moving four awning ends away from the lamps, there were zero detached groups and zero overlaps between separate assemblies. The contact check uses the real shells and the measured envelopes of the instanced produce bins.
- At the final scale, conservative 84 × 84 × 210 cm swept boxes cleared the additions along twelve Bolhão routes and ten Beira-Rio routes, including four extra counter approaches and two service alleys. There were 2,288 and 1,257 segments respectively. This checks only new geometry.
- `placement.json` covers both shell poses, material package existence, runtime exclusions and nearest StreetLinks points. The closest group origins to the bounding rectangles were 5.275 m and 12.312 m. These are point distances.
- `module_test.py` and `api-test.json` exercise simulated editor imports, double placement and a reordered reload, with failures for stale host scales, duplicate tags, pose drift and collision. The simulated LOD counts do not measure Unreal reduction.
- Matched Blender construction checks cover street, hall, terrace and bar before and after, plus close views of the arch, counter, gallery, gate, fruit bay and west door. They use fixed diagnostic lighting. They omit some separate furniture and surrounding streets.

## Remaining native checks

Confirm materials after shader compilation, LOD stability, shadows, both camera shoulders, sight lines at the rails, movement through the fitted hall and stairs, and frame cost in the full city. The initial Bolhão capture shows a checker pattern on the original limestone. [LandmarkFinishes](../LandmarkFinishes/finishes.py) targets this slot separately. Check its override in the central trial. The original north Beira-Rio inscription appears partly obscured by its existing capitals in the Blender control. No letters or capitals were edited here. Verify this from the quay in Unreal. No game session, map save, build, commit or push was run by this specialist.
