# Porto street facades

The player approved [Street](Street.png) and [Cellar](Cellar.png) on 28 December 2026. V3 uses the 539 scenery footprints in the River layout. The 22 reserved indices belong to gameplay. A dedicated replacement takes precedence over a scenery shell. The runtime list in facades.py also excludes lots whose gameplay systems remove their shell on world start. In particular lot 15 retains the original roof for the cafe, outside game.json reservations. Never add decorative plinths or vents across these entrances.

## Sources

The project owns the Blender 4.5.15 kit, built with the local Foz primitives. Run Blender in background with kit.py to regenerate Porto3.blend and kit.json. Each mesh faces local +Y. Units are metres. UV0 encodes the M_Street palette. Windows use 40 to 68 triangles and a single section. The rail uses 108 triangles, including three double-sided uprights per return. The position table limits boarded panes to one exposed window on each of 12 worn houses. Tiles 12 to 14 carry the matching intact sash and alternate repairs. Forecourt openings are indexed after the main survey and inherit the house palette without changing the existing choices. The high two bits of the blue channel select three pot arrangements for room 6. The lamp, door wear and oblique glass response were revised on 1 January 2027. The look is pending approval. The opening seed depends on the lot, side, bay and floor. There is no randomisation on load.

Run survey.py after terrain changes to sample both ends and the centre of each threshold. Omit a door where the step across it exceeds 24 cm or the ground is too high. Run python -B Tests/porto_facades.py from the root to check the source layout.

The project Town material instances project plaster at 3 m and roof tiles at 2 m. The base reuses the bridge texture inputs in a dedicated M_PortoGranite material with [Dock 07 stone](../../../../Shared/Materials/Dock07/stone/) at 80 cm, DirectX normal and linear ORM. Staggered 78 by 36 cm courses use filtered joints, lower contrast and per-block shading. No new texture set. The windows are opaque. Detail batches have no collision or shadows and stop drawing at 180 m. The stone and gables remain visible beyond that distance.

## Installation

Use the queued unattended Unreal editor with install.py only after the site installer has finished. The installer reads the current PortoGaia map. It matches remaining bodies and roof pairs, preserves gameplay actors and keeps the original pane batches hidden for compatibility with the site removal tools. It corrects reversed roof pitches and keeps the same solid roof slabs. It splits mixed access kerbs from plaster groups. Rerun after changing site replacements or rebuilding the map. A save is refused if the level changed on disk during the pass. The installer reuses saved meshes. Reimport changed mesh sources separately before updating the layout.

## Development integration, 28 December 2026

The original 539 scenery lots now include 16 dedicated sites (1, 15, 40, 41, 50, 154, 210, 261, 340, 356, 365, 402, 431, 492, 509 and 555). Five placeholders were already removed by the site installer. Eleven more are replaced on world start. V3 decorates the remaining 523. The other 22 original reservations are unchanged by this pass.

PortoGaia was saved over the 23:39 site installation and verified by a second unattended editor process at 23:56 UTC. The disk check confirmed one base, one cornice and one gable pair per eligible building, the site actor counts and the absence of a V3 plinth at the cafe. The saved level SHA-256 at verification was F06E5AC2D783B29074E05299DF6099EC753F2176B0EC549DCF35678F4C4CA663. Local evidence is in output/porto-v3-production (final.log, apply.log, reopen.log, totals.json and four final-after captures).

The map contains 291 new HISM batches with 27,595 instances including 22,505 windows, 1,003 doors and 1,119 balconies. The full detail set contains 1,337,864 triangles before distance and visibility culling. The level grew by 5,109,118 bytes and the 12 shared packages add 190,294 bytes. No new texture imports. These are storage and source geometry figures. Game frame times and multiplayer traversal were not measured in this pass.

## Ordinary openings, 31 December 2026

Remade at the player's request. The revised appearance is not approved.
The palette geometry described above remains in kit.json for layout, bounds
and cost comparisons. Run kit.py in background Blender to regenerate both
the survey kit and Joinery.blend. The two rows in Joinery.blend show the
two levels from joinery.py. The importer reads these same local coordinates
directly, without the display offsets. Keep the existing paths and pivots.

The saved level survey found these visible instances before replacement.
Counts are for loaded components, before runtime site removal and culling.

| Source | Window0 | Window1 | Window2 | Window3 | Window4 | Window5 | Door0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Street V3 shells | 1120 | 3829 | 2259 | 845 | 714 | 684 | 895 |
| StreetLinks PortoFronts | 284 | 737 | 775 | 652 | 47 | 39 | 0 |
| PortoStreetRelief | 0 | 4 | 0 | 2 | 0 | 0 | 0 |

All three use PortoV3/SM_Window0 through SM_Window5 or the indicated subset.
No separate Foz/SM_Street_Window mesh was found in the survey. Keep dedicated
assemblies such as SM_BolhaoFronts, SM_BeiraRioFronts and the Guindais
funicular doors separate. Do not place new openings or change collision.

The atlas uses procedural painted wood, hardware, opaque glass and interior
masks with existing Dock 07 granite. Run atlas.py in a fresh output folder
under the project with VTD tools on PYTHONPATH (layer_composite revision
cd2ed2f5855dc8ad30f9e803f1d6fb8758ac8a28). Use a 5 m UV square for maps
at 2048 px. Keep all five T_Opening PNGs together. Color and Room are sRGB, DX is
a DirectX normal and linear ORM packs occlusion, roughness and metalness.
The fourth pass of 31 December 2026 has nine window layouts and a separate
pair of balcony leaves with solid lower panels. Eight rooms share the same
texel density as the sashes. One additional colour sheet separates rooms
from glazing bars without reducing grain, hardware or panel resolution.
The five closed doors use seven paint colours and natural timber. Frames
use five colours. Shutters use three constructions and six colours.
Window2 carries its projecting rail below the glass at the close level.
The appearance is pending approval.
Glass stays opaque. Grazing angle and pane roughness modulate the sky tint.
Interior and door choices come from a 512 square point-sampled linear index
without mipmaps. Keep bays.json and T_OpeningIndex.png as a pair.

To redistribute after layout changes, run bays.py with the saved component
inventory in a fresh output directory. Each row contains actor label, mesh
path, count, visibility, overrides, materials, triangle counts and an array
of world transforms (centimetres, yaw in degrees, XYZ scale). The generator
matches V3, StreetLinks and the six downhill lights to their original lots.
It chooses one style, frame finish, shutter pair, door finish and wear level
per house, accounting for the five plaster families and nearby houses.
Room indices differ across checked neighbours and stacks. door-index.json
retains the earlier door designs by world position. Both levels read the
same position table. Row zero supplies bucket offsets. Red packs layout
and frame, green packs shutter kind, finish and wear, blue packs room
and door finish. Keep the table uncompressed, linear and point sampled.
Copy the pair back together. The importer refreshes all five textures.

Back up the packages and run opening_assets.py in the exclusive queued full
editor with -ExecutePythonScript and the Entry map. It requires the static
mesh editor subsystem and saves only packages. Existing batches override
slot 0 with M_Street. The single section uses slot 1 on both levels for
M_Opening, with per-house paint and fixed room and door selection. The layout
installer checks these levels on reuse. Run Tests/porto_joinery.py with
Python and again in a fresh editor to verify saved sections and bounds.

The third pass keeps the five door layouts and the bay index. A single
64 mm knob and a smaller plate replace the painted and modelled levers.
Door0 retains 48 and 42 triangles. Tile 22 uses spare space for the lintel.
Each face maps its two measured lengths at the same density. Keep that
patch separate from the tall jambs. Glass uses lower front specularity
and a neutral grazing tint over the five shaded interiors.

## Street level, 1 January 2027

The fourth opening set is unchanged. For 457 closed ordinary shells and
10 V3 cellars, keep the full-height painted cube. The 15 cm high granite
anchor sits below grade and retains its width and depth for StreetLinks.
The skyline pass still excludes the old downhill vents and no longer raises
the anchor. Lots 79 and 464 retain their mural settings. The dedicated
cellars and reserved or runtime replacements do not use this change.

Run `check_foundations.py` with the StreetLinks desktop dependencies after
changing terrain or layout. In `cellar-grade.json`, feet follow bay order
and sit 75 mm below the lowest triangle under the plinth. Corners start at
the local negative X, negative Y corner and run along positive X first.
For each side the signed bow in metres fits the terrain height minus the
linear corner interpolation against 4t(1-t) at 51 equally spaced points.
The plaster master uses these coefficients for the damp at street level.
Keep the existing 3 m plaster scale and the roof texture scale. The revised
appearance is pending approval.
