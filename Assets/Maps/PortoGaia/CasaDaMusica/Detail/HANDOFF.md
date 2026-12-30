# Casa da Música • Porto22

The player approved the first exterior and recital room on 29 December 2026, then requested substantially larger playing areas for team fights. The coordinator authorised the enlarged envelope and an accessible upper ring within the existing site. The previous larger single-level source set is backed up at `output/porto-detail-team29/music/grand/previous`. This delivery covers offline sources and validation. The first approved sources remain in `output/porto-detail-team29/music/approved`. The reference images are [the entrance](../../../../../Docs/Identity/Reference/PortoMusicFront.png) and [the recital hall](../../../../../Docs/Identity/Reference/PortoMusicHall.png). The central coordinator owns native installation, validation and the requested exterior and interior game captures.

## Installation contract

1. Build the shared landmark finishes. Import `detail_music` from this folder. Run `detail_music.build(ue)`. This saves only `SM_CasaDaMusicaHall` and `SM_MusicDetail` in `/Game/Pryors/Art/PortoGaia/CasaDaMusica/Detail`. Both packages use existing materials.
2. Run Districts placement first. Call `detail_music.place(ue)` before applying landmark material overrides. This switches the mesh of the existing `Porto22_CasaDaMusica` actor in place. Its transform, label and tags stay intact. The original slot order is Concrete, stone, steel, lamp, glass, pane. The original six package references are retained for the central finish mapping. The adapter preflights the single host and rejects duplicate actors.
3. The single tagged `PortoMusicDetail` actor uses that same live location, rotation and non-uniform scale. It has shadows, no collision and a 125 m draw limit. Repeating placement reuses it. The host owns the two entrances, stairs, enclosure, cover and all contact geometry, including the inclined returns. Keep collision enabled on Porto22.
4. Apply the central finishes, lighting and interior markers. Run `detail_music.verify(world)` against the loaded editor world now and after the central save and reopen. Compare the returned dictionary with `place`. The module never saves the level. It checks mesh paths, materials on the assets, triangles, collision count, relative alignment and the detail component. Host material overrides are left to LandmarkFinishes.


## Playable floors

Use the installed scale (2.00, 1.75, 1.32). The live Porto22 position and yaw come from Districts. No fitted pivot is embedded in the installer. This pass needs no additional land. The deck still measures 39.40 × 51.975 m, the top of the rake reaches 29.09 m above the actor pivot and the outermost folded glazing sits about 1.24 m inboard of the side edges of the deck. Move the square and approach as a unit if Districts changes location. Keep 12 external steps and both entrance corridors clear.

Both existing through routes, the four alternative table centres and the mission point are unchanged in `interior.json`. All coordinates use local metres before scaling and rotation. The public entry at Y −6.40 arrives at Z 1.86. Either 17-rise inner stair leads down to the recital hall at Z 0.025. The service exit at Y 10.60 is behind the retained instrument. The clear heights at the entrances are 3.359 and 3.465 m. No stock, objective or mission logic is emitted by these sources.

From either wing of the foyer two new 32-rise flights go up to Z 5.34 at Y 3.65. Each rises 4.594 m, with 14.355 cm rises and 31.05 cm treads between 3.25 m clear rails. A pair of bridges connects four lateral paths around a 13.68 × 20.72 m opening. Fixed low parapets, tall timber acoustic returns and baffled bridge ends offer cover while keeping two ways around the hall. The service pockets below the upper ring are closed. Native game checks should include contact at the last riser, aiming past the corner of each tall screen, stair camera shortening and two-player passing. The concrete railing and instrument case carry the blocking geometry. Small trim, lamp cables and fins remain visual details.

`lights.json` contains 18 local anchors. The ten lower lights are unchanged and eight serve the new upper floor. Each is 0.136 local m below a real diffuser. The central tool supplies the light actors. No additional decoration or purchased materials are required.

## Team movement and visibility

The estimates use the same 5 cm grid for the three layouts with a 42 cm player radius, 96 cm half height and all alternative table footprints occupied simultaneously. Count supported player centres on level floors only. Omit stairs, the raised platform and the upper void.

| Measure | Approved | Larger single floor | Upper ring |
| --- | ---: | ---: | ---: |
| Structural lower floor width × depth | 13.41 × 23.85 m | 20.32 × 28.98 m | 27.60 × 28.98 m |
| Foyer | 54.29 m² | 118.92 m² | 168.08 m² |
| Recital hall | 108.84 m² | 216.76 m² | 292.02 m² |
| Gallery | — | — | 525.11 m² |
| Total usable floor | 163.13 m² | 335.68 m² | 985.21 m² |

The ticket core and organ screen obstruct direct standing rays between the doors and towards the objective. The 16.8 m lateral crossfire through the objective is open. A standing ray across the upper void spans 15.64 m. From the east balcony at [3.91, 0.54, 5.34], the parapet blocks the shot at the objective but leaves an 18.16 m diagonal across the hall. The bridges each have a 28.4 m open approach line near one side and protected returns on the other. The 14.5 cm camera probe across eight headings and both shoulders clears 12/16 full-length free-view and 16/16 aim positions at the objective. At the two front bridge corners this drops to 10/16 and 12/16. Check camera slide, shoulders, crossing fire and player contacts in Unreal.

## Camera suggestions for the district visit

Use local metres and relative pitch and yaw in degrees. The camera height corresponds to 1.72 m over the supporting floor. Recheck the exterior line if the city layout changes.

| View | X | Y | Z | Pitch | Yaw |
| --- | ---: | ---: | ---: | ---: | ---: |
| Entrance and crown | 13.70 | −25.72 | 1.303 | 13 | 127 |
| Organ, hall and cover | −1.87 | 1.784 | 1.328 | 5 | 63.2 |
| Gallery and stair | −5.40 | 4.36 | 6.643 | 1 | −65.3 |

## Geometry and materials

The white concrete, lift lines and edge returns, recessed frames, folded glazing courses, transom channels, cill flashings and restrained wear follow the existing shell. Daylight enters through the middle course. The concert room uses timber diffusers, acoustic reflectors, a built-in pipe case and service hatches. The ticket screen, rails and counter slabs are fixed architecture. No lettering or brand was added.

The approved PRYORS V3 exterior references are [Street.png](../../River/Facades/Street.png) and [Cellar.png](../../River/Facades/Cellar.png). The checks use natural light, sober colours, stone at believable scale, visible contact shadows and recessed glazing. These images guide the finish only. Construction references include [the white concrete](https://www.secil-group.com/pt/a-secil/o-que-fazemos/obras-de-referencia/casa-da-musica), [formwork](https://www.peri.pt/projectos/casa-da-musica.html) and [the facade engineers' account of corrugated glass](https://jfde.eu/index.php/jfde/article/download/344/269#page=3). No reference photo or external model was used as game content. The playable interior is a game layout inside the taller folded shell.

All maps are reused from the project. Blender references 18 relative colour, ORM and normal files from Town concrete, Dock07 stone, lamp, steel and glass, and Pharmacy wood. UV density compensates for the installed scale. The detail uses Landmark Formwork, Granite and Glazing, Dock07 lamp and steel, and the Pharmacy wood and tube. Its material response depends on the central shaders and lighting. Blender uses the source sheets, a clear pane and emissive troughs for inspection. The original Porto22 package and its source stay intact.

## Reproduction and checks

From the repository root with Blender 4.5.15 LTS and Python with NumPy installed, run

```powershell
blender -b --factory-startup -t 1 --python-exit-code 1 -P Assets/Maps/PortoGaia/CasaDaMusica/Detail/author_music.py
python -B Assets/Maps/PortoGaia/CasaDaMusica/Detail/verify_music.py
```


`author_music.py`, `hall_music.py`, `gallery_music.py` and `fit_music.py` derive the two sets of three visual levels from the original compressed source. All geometry uses centimetres, normals and UV0. The first 24 boxes preserve the original approach and deck. The remaining bodies describe the enclosure, stairs, floors and cover.

| Geometry | Near triangles | Mid | Far |
| --- | ---: | ---: | ---: |
| Hall | 7194 | 5394 | 4278 |
| Detail | 12108 | 7632 | 4426 |

The verifier found 429 simple axis-aligned boxes, 1265 and 1254 samples across the two public routes, 1599 exterior samples and 235 on the public approach. It also checked 1415, 1835 and 2186 samples on three upper circuits and another 508, 653 and 775 district-style sweeps on these circuits. The four 0.92 × 1.48 m alternatives, legs, side interaction space, objective, 18 light clearances, triangle winding and scaled UV areas were checked offline. The original through-route file remains compatible with existing marker generation. Upper circuit points come from `gallery_music.circuits()`.

Evidence is in `output/porto-detail-team29/music/grand` under `validated.json`, `protocol.json`, `overlap.txt`, `gallery_routes.json`, `areas.json` and `clearances.json`. The latter records an earlier planning snapshot, not an installed location. The exterior comparison uses the unmodified dressed Hush and a two-storey V3 facade at the measured size of lot 291 on a neutral plane. Neither appears in the delivered building. The Blender views illustrate scale and construction. They are separate from the requested central in-game captures. Only the coordinator writes the level and validates native physics, lighting, navigation, runtime stock and frame cost.
