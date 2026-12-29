# Porto street facades

The player approved [Street](Street.png) and [Cellar](Cellar.png) on 28 December 2026. V3 uses the 539 scenery footprints in the River layout. The 22 reserved indices belong to gameplay. A dedicated replacement takes precedence over a scenery shell. The runtime list in facades.py also excludes lots whose gameplay systems remove their shell on world start. In particular lot 15 retains the original roof for the cafe, outside game.json reservations. Never add decorative plinths or vents across these entrances.

## Sources

The project owns the Blender 4.5.15 kit, built with the local Foz primitives. Run Blender in background with kit.py to regenerate Porto3.blend and kit.json. Each mesh faces local +Y. Units are metres. UV0 encodes the M_Street palette. Windows use 40 to 68 triangles and a single section. The rail uses 108 triangles. The opening seed depends on the lot, side, bay and floor. There is no randomisation on load.

Run survey.py after terrain changes to sample both ends and the centre of each threshold. Omit a door where the step across it exceeds 24 cm or the ground is too high. Run python -B Tests/porto_facades.py from the root to check the source layout.

The project Town material instances project plaster at 3 m and roof tiles at 2 m. The base reuses the bridge texture inputs in a dedicated M_PortoGranite material with [Dock 07 stone](../../../../Shared/Materials/Dock07/stone/) at 80 cm, DirectX normal and linear ORM. Staggered 78 by 36 cm courses use filtered joints, lower contrast and per-block shading. No new texture set. The windows are opaque. Detail batches have no collision or shadows and stop drawing at 180 m. The stone and gables remain visible beyond that distance.

## Installation

Use the queued unattended Unreal editor with install.py only after the site installer has finished. The installer reads the current PortoGaia map. It matches remaining bodies and roof pairs, preserves gameplay actors and keeps the original pane batches hidden for compatibility with the site removal tools. It corrects reversed roof pitches and keeps the same solid roof slabs. It splits mixed access kerbs from plaster groups. Rerun after changing site replacements or rebuilding the map. A save is refused if the level changed on disk during the pass. The installer reuses saved meshes. Reimport changed mesh sources separately before updating the layout.

## Development integration, 28 December 2026

The original 539 scenery lots now include 16 dedicated sites (1, 15, 40, 41, 50, 154, 210, 261, 340, 356, 365, 402, 431, 492, 509 and 555). Five placeholders were already removed by the site installer. Eleven more are replaced on world start. V3 decorates the remaining 523. The other 22 original reservations are unchanged by this pass.

PortoGaia was saved over the 23:39 site installation and verified by a second unattended editor process at 23:56 UTC. The disk check confirmed one base, one cornice and one gable pair per eligible building, the site actor counts and the absence of a V3 plinth at the cafe. The saved level SHA-256 at verification was F06E5AC2D783B29074E05299DF6099EC753F2176B0EC549DCF35678F4C4CA663. Local evidence is in output/porto-v3-production (final.log, apply.log, reopen.log, totals.json and four final-after captures).

The map contains 291 new HISM batches with 27,595 instances including 22,505 windows, 1,003 doors and 1,119 balconies. The full detail set contains 1,337,864 triangles before distance and visibility culling. The level grew by 5,109,118 bytes and the 12 shared packages add 190,294 bytes. No new texture imports. These are storage and source geometry figures. Game frame times and multiplayer traversal were not measured in this pass.
