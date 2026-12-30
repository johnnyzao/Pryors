# Felgueiras pier and lantern detail

**29 December 2026 · Player approved the two Blender views and requested integration in Porto.** Offline checks passed in the main project. The Porto coordinator received the approval and owns the shared identity entry, Unreal import, placement, map save, reload, game checks and native captures for the player. This delivery adds source files only. It leaves the original Porto25 mesh, its 39 convex hulls, the map and all shared materials intact.

## Scope and fit

[Porto25](../Felgueiras/HANDOFF.md) remains the sole solid pier. The additional geometry follows its crest pivot at (645.1113, −483.1847, 2.2) m, yaw −36.833°, unit scale. Local +X points seaward and +Y faces the high right wall. The two sides of the tower remain open. The landward door stays closed. No traffic, cover, gameplay, sound, text, navigation, shore, light or water actors are added.

* **Breakwater** adds a segmented drip course, coping straps, paired wall ties, seven scuppers with sea outlets, six rail-side drains, braced railing joints and pitched granite courses turning round the head. The lower blocks cross local −2.25 m. A second fit pass reduced variation at the waterline and tapered the edge returns inside the original bounds. All new vertices fit between local −22 and 58 m, within ±5.59 m across the pier.
* **Lantern** adds the portal arch and key, vent, sill, storm fittings, tread nosings, shutter fixings, hold-downs, lightning conductor, twelve gallery knees, iron drips and seams on the existing dome. No new lamp or beam. The original tower tip stays at 14.54 m.
* The same [identity](../../../../Docs/Identity/README.md#world) rules apply to both assemblies. Preserve real scale, subdued material colours, wear at the splash line, joint edges and fixings, and the approved Porto25 wall, rail and tower silhouette. The approved local control views are `output/porto25/near-1798559582980596000/near.png`, `far-1798559627261140700/far.png` and `side-1798559682062213200/side.png` under that same folder. The original [Pier 2](https://commons.wikimedia.org/wiki/File:Felgueiras_Lighthouse_and_Pier_2.JPG), [Pan 1](https://commons.wikimedia.org/wiki/File:Felgueiras_Lighthouse_and_Pier_Pan_1.JPG) and [Pan 5](https://commons.wikimedia.org/wiki/File:Felgueiras_Lighthouse_and_Pier_Pan_5.JPG) references by JotaCartas stay with the approved host. No photo or third-party geometry was imported.

## Editor contract

Load [detail_foz.py](detail_foz.py) by file path. It reads [Foz.json](Foz.json) and the authored [mesh buffers](FozMeshes.json.gz) next to it. The data is in centimetres, with normals and metric UV0. The winding conversion happens once at import. No dependency on an output folder or other teams' new packages.

1. Call `detail_foz.build(ue)` once per source revision. Only the two static mesh packages under `/Game/Pryors/Art/PortoGaia/FozDetail` are written. No material import.
2. On the loaded Porto world with the original `Porto25` installed, call `expected = detail_foz.place(ue)`. A second call updates the same two actors. Both use tags `PortoFozDetail` and `FozWorld`. Static mesh components and actors have collision disabled. Only the lantern casts additional shadows. The landmark finish override for the original paving remains separate.
3. After the central save and reload compare `detail_foz.verify(world) == expected`. Verification checks exact ownership, world, pose, assets, materials, bounds, counts, visibility, shadow and collision state and cull distances. It returns JSON-compatible data without object identifiers. A missing, moved or duplicate host, a foreign label or a duplicate detail must stop the pass. There is no level save or deletion in this module.

| Mesh | Near triangles | Medium | Far | Screen sizes | Cull |
| --- | ---: | ---: | ---: | --- | ---: |
| SM_FozBreakwater | 12,900 | 7,040 | 2,168 | 1 / .98 / .52 | 155 m |
| SM_FozLantern | 6,480 | 3,588 | 1,948 | 1 / .46 / .21 | 175 m |

Each mesh has four material sections. The two assemblies use three [Dock 07](../../../Shared/Materials/README.md) VTD 0.1.0 families, 1024², authored in this project. The [Blender source](FozDetail.blend) references shared base colour, OpenGL normal and linear ORM by relative path. The game uses existing material packages. Granite uses `M_Bridge_Granite` with its world-height spray response and 0.8 m tile. The damp courses reuse Porto25's `MI_Town_Stone_garage` with a tinted stone proxy in Blender. Iron uses the 1 m lamp set through `M_Bridge_Iron` for painted castings and joint wear. Clamp faces, edges and nuts use the 1 m steel set through PortoD2's `M_Bridge_steel`. The bridge materials already use DirectX normals. No new texture, shader, paid operation, Tripo or external download.

## Reproduce the offline checks

Run in the project root with Blender 4.5.15 LTS and desktop Python with NumPy. The first command regenerates the source, manifest and mesh buffers. To inspect an existing delivery start at the second command. Omit `--light-test` to skip the matched technical frames.

```powershell
blender -b --factory-startup -t 3 --python-exit-code 1 -P Assets/Maps/PortoGaia/FozDetail/build_foz.py
blender -b --factory-startup -t 3 --python-exit-code 1 -P Assets/Maps/PortoGaia/FozDetail/inspect_foz.py -- --light-test
python -B Assets/Maps/PortoGaia/FozDetail/check_foz.py
python -B output/porto-fozdetail-team29/test_adapter.py
```

* The original map at survey time had SHA-256 `2f73291db570e6ae11826e1a11d1239aa56dffbed506068e5a9a0ac8b5540988`, matching the seven root captures under `output/porto-renew-29/baseline` from 20:48 onwards. Those cameras cover other streets. Placement comes from the current `inventory.json`, the installed pier reference and the original source. Only RiverGround0 and the wave sheet overlap its horizontal bounds. The current doors log and `PryorsWater.cpp` confirm the active beach and water at −5 cm. The offline survey check expects this pre-integration map revision. Refresh its inventory and baseline together when repeating it after map changes.
* The current [district plan](../Districts/plan.py) leaves site 25 fixed. Separate 2D bounds for [StreetLinks](../StreetLinks/README.md) groups, fronts and paths clear the reserved pier rectangle by at least 90.325, 78.142 and 148.483 m respectively. Checking both axes avoids confusing the far bank with an adjacent wall.
* All six reopened meshes match the serialized positions, normals, triangles and UVs. No loose assembly, non-manifold edge, zero-area triangle or inverted normal was found. All twelve shared map hashes passed. The six standard pier sweeps and three return segments round the seaward side passed at all three levels against the new triangles using a conservative 84 × 84 × 192 cm swept box. The checks cover added geometry. Full movement and cover still depend on the original level and gameplay.
* Run evidence lives under `output/porto-fozdetail-team29/`. See `offline.json`, `contacts.json`, `adapter.json` and `fit/` for the final eight matched Blender controls and cross-light checks. The technical fit scene mirrors the UE frame for a right-handed camera and omits the surrounding environment. The fake editor test ran two builds, repeated placement, reordered newly instantiated actors and seven rejection cases. These checks do not establish native import, lighting or performance. The source occupies 587,301 bytes and compressed geometry 743,007 bytes.
* Central validation should repeat [porto25.verify(world)](../../../../Tools/porto25.py) after reopen for the floor, rail, wall, closed door and approaches. Check both shoulders around the head, ramp transition, daylight water contact, LOD changes, grazing-angle flicker and missing material warnings. Compare the same native near, far and side cameras before and after the combined save. Check draw calls, CPU, GPU and memory in Development.

## Approval images

The player approved the [approach](../../../../output/porto-renew-29/team-08/01.png) and [entrance](../../../../output/porto-renew-29/team-08/02.png) on 29 December 2026. Preserve the existing pier and tower volumes, drip courses, wall ties, drainage, braced handrail, arched surround, closed red door, corbels and lantern fittings. Show the player the corresponding views in the integrated game after validation. The positions below convert the approved Blender cameras into world coordinates using the original Porto25 transform. Keep the game field of view.

| View | X, Y, Z in cm | Pitch, yaw, roll in degrees |
| --- | --- | --- |
| Approach | 67061.44, −50359.83, 385 | 12.81, −33.75, 0 |
| Entrance | 68182.36, −50843.30, 375 | 3, −56.52, 0 |

The two requested 1280 × 800 stills in `output/porto-renew-29/team-08/` show the approach and the door in Blender Cycles, CPU, one thread, five samples with denoising. Both use the complete original pier and lighthouse with the new detail. The [approved view](../../../../output/porto25/near-1798559582980596000/near.png) informed the check of the side wall, stonework, red joinery and closed entrance. The local script `output/porto-fozdetail-team29/approval.py` restores the source red tint over the gate tile in memory for the render. It reads the surveyed water slab, uses the sea colour and wave directions of `Tools/porto_water.ush` in a static Blender material and uses daylight from the Blender sky. The images use no game interface and no reconstructed streets. Native light, water motion, shaders and framing still require the coordinator's game captures.
