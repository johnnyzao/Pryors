# Porto squares

The player approved both views of each square on 28 December 2026. Street frontage and distant buildings provide context only.

| Site | Above | Player height |
|---|---|---|
| Praça da Ribeira | [Above](1-air.jpg) | [Street](1-eye.jpg) |
| Largo de São Domingos | [Above](2-air.jpg) | [Street](2-eye.jpg) |
| Praça da Batalha | [Above](3-air.jpg) | [Street](3-eye.jpg) |
| Largo Miguel Bombarda | [Above](4-air.jpg) | [Street](4-eye.jpg) |
| Largo de Santa Marinha | [Above](5-air.jpg) | [Street](5-eye.jpg) |
| Largo Joaquim Magalhães | [Above](6-air.jpg) | [Street](6-eye.jpg) |

Run Tools/porto_squares.py using the Unreal editor Python runner through Tools/RunTest.py after terrain changes. It clips River/terrain.json to the square footprints in River/layout.json. The script replaces only PortoSquares actors and their six meshes. Existing terrain remains the walking surface. Local +Y is north, reversed once on placement. The square actors survive a rebuild of PryorsGenerated scenery.

The studies use Dock07, Town and Pipas materials. The level reuses the installed Town, Ground and Farm finishes, Street furniture and Pipas V2 foliage. No new texture sets. Use the same positions and camera heights when comparing the reference pairs.
