# KA-47 · GETAWAY

The player approved the Collection study on 27 December 2026. [Concept](Concept.png) is the original artwork. The paint and film use the original KA-47 and the approved Stern sequence. The game loads the packages in `/Game/Pryors/Equipment/Weapons/KA47/Getaway`. It never loads a browser, a movie decoder or the second 3D scene.

## Finish

- `M_Getaway` uses the 2048 px sRGB BC7 sheet `T_Getaway`, the shared `T_KA47_Normal` and the linear `T_GetawayORM` (R ambient occlusion, G roughness, B metallic). It covers both `SM_KA47_Fixed` and the complete weapon when distant. The latter already includes the full magazine in its existing UV islands.
- `M_GetawayFilm` covers the separate magazine and the discarded copy. [Film.hlsl](Film.hlsl) maps the object-space arc to one opaque atlas cell. The rim uses the KA-47 base colour. There is one atlas lookup, with no object simulation or per-frame texture writes.
- `T_GetawayFilm` is a 2048 × 4096 sRGB BC7 atlas. Its 8 × 8 grid runs left to right from the top. Each cell has 240 × 488 active pixels with a repeated border of eight horizontal and twelve vertical pixels. Cell 0 is the approved still. Cells 1–30 are the forward exposures, 31–60 the opposite face, and 61–63 the countdown. The two sides share the same burn edge while the animated car faces the viewer correctly on either side.
- The scalar `Frame` is 30 minus the loaded rounds, clamped to 0–30. Freeze this value on the outgoing magazine. `ReloadPhase` is 1 at rest. The leader runs from 0.73 through 0.995 of the reload. `Strike` is the squared remaining fraction of a 142 ms pulse. `Glint` decays linearly over 334 ms at seating. The shader advances the perforations, rotates the countdown sector and sweeps a reflection along the film.

## Thin KA-47

Since 31 December 2026 the weapon is thinner ([shape](../Slim/shape.py)). The car on the stock was fitted again with [skins.py](../Slim/skins.py), which bends the approved sheets, and the film cuts 13% of each exposure at its ends instead of squeezing it. `bake.cjs` still paints the wide weapon: run `skins.py` on its two sheets afterwards.

## Reel

`SM_GetawayReel` attaches to the sling eye at **(-21.7, 0.02, -4.36) cm** in weapon space. +X points towards the muzzle and +Z upwards. The local origin is the upper chain pivot. The spool is centred 4.5 cm below it, with the discs facing ±Y at rest. The three links, five apertures on each disc and central spindle are modelled. The single vertex-colour material uses alpha for metal coverage. The four source levels contain 2156, 1292, 820 and 592 triangles. No collision or Nanite.

## Reproduction

The checked-in PNGs and four FBXs are sufficient for Unreal import. The artwork is separate from the frozen KA-47 source.

1. To repeat the optional offline bake, run `node Assets/Equipment/Weapons/KA47/Getaway/bake.cjs output/ka47-getaway` from the project root with Chrome and Playwright Core. Supply the approved Collection study folder if archived elsewhere. The baker uses its Three.js r180 environment, original projection shaders and the Stern scene. It renders all exposures, checks for 64 distinct cells and rasterises the body and full magazine into the unmodified KA-47 UV layout with twelve texels of dilation. GPU or browser revisions can change the last bits of the grain.
2. Run `blender -b -P Assets/Equipment/Weapons/KA47/Getaway/reel.py` from the root to rebuild the FBXs and editable Blender file in Blender 4.5.
3. Run [import_getaway.py](import_getaway.py) via `-ExecutePythonScript` on UnrealEditor-Cmd 5.9 in the project test queue with the Development module, `-RenderOffscreen -sm5` and the Static Mesh Editor subsystem. The importer checks the sheet dimensions, parameter names, reel bounds, material and level count. The decisive comparison is the rendered weapon at both profiles, zoomed in, through a burst and after a reload.

## SHA-256

| Input | SHA-256 |
| --- | --- |
| KA-47 base GLB | `a0b960f742a06e08f605f95a4d58276c8c08a716a5aad778c45b1e89ee5413da` |
| Concept | `51b81e7c858cebac3228eee503de45d5ceed5c48793db3935e69e777f322f422` |
| Collection Stern | `f38600520e6dec5cffab1a783f5cc5b6dcd24db3c2989f6bc8544d8bfa735893` |
| T_Getaway | `d06456e5b748cc4687c19ea921f9e5efe90299dd37a5250fc90d1b85666fc1f8` |
| T_GetawayORM | `ad821e3ce00f7dabadfa29039fadb12adf757af017ede2c2694bed2d5240ae7d` |
| T_GetawayFilm | `9836b69402ef106308e6fae615424daad5c823feadc6bb81a74a0f7323bc54d9` |

## Runtime and checks

In Collection, select KA-47 and use F to toggle between Original and GETAWAY. Hold Space or Fire to run the strip, use R or Reload to wind it back, and Enter to inspect. Drag and zoom remain available. The private K catalogue shares the same local selection. Tests never save a selection into the player's profile.

The owner uses the live magazine count. The replicated cosmetic flag travels with the appearance. Observers estimate progression from public firing and reload events, so a player arriving during a burst can start on a different frame. Beyond nine metres an idle remote KA-47 uses the painted whole model. The near view reuses the fixed body and both original magazine parts, with a separate non-colliding reel. The ejected magazine retains its last exposure. No second view, video decoder, physical projectile change or per-frame texture upload is involved.

Run all Development checks through Tools/RunTest.py with per-process output folders under output/.

- Menu with `-GalleryTest -GetawayTest -GalleryShots=<folder> -UseFixedTimeStep -FPS=30` verifies selection, both sides, a cancelled change, a tap, held fire, an empty magazine, the leader and Original. A fixed simulation step keeps screenshot times aligned with the menu's capped animation clock on a busy GPU.
- Standalone `TestZone?Admin?Parque?Profile=1?Kit` with `-PryorsAimPoseTest -GetawayPlayTest -AimShots=<folder>` alternates Original and GETAWAY, measures actual frame and GPU times at rest and during bursts, then empties and reloads a full magazine. Keep this run uncapped and in real time. Read the GETAWAY_PERF lines and record concurrent GPU load.
- Two loopback Development peers with `-GetawayNetTest` exercise an owner and a late observer. Use `TestZone?listen?Alpha?Admin?Parque?Profile=1?Kit` and `-MULTIHOME=127.0.0.1` for the host. Connect the client after GETAWAY_NET ready and wait for GETAWAY_NET PASS.
