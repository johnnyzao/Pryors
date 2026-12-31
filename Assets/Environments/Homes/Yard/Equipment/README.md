# Second placement study

Local coordinates in centimetres, positive Unreal yaw in degrees. Floor pivots refer to the FBX exports. Use WallPair.fbx and WallPair_L1/2 for the individually aligned pair instead of the staggered Punctures study. The pair pivot is at the back. Do not apply a second rotation.

| Mesh | X | Y | Z | Yaw | Support |
| --- | ---: | ---: | ---: | ---: | --- |
| WallPair | -339.9 | -567 | 2.52 | 0 | Garage slab 2.50 |
| Steps | -318.55 | -862 | 2.52 | 90 | Garage slab 2.50 |
| Extinguisher | -266 | -238 | 2.52 | 0 | Garage slab 2.50 |
| Jack | -225 | -1064 | 2.52 | 0 | Garage slab 2.50 |
| Battery | -147 | -1065 | 2.52 | 180 | Garage slab 2.50 |
| CanA | -94 | -1068 | 2.52 | 0 | Garage slab 2.50 |
| CanB | -50 | -1068 | 2.52 | 0 | Garage slab 2.50 |
| Radio | 307 | -632 | 96.52 | -90 | Workbench top 96.50 |
| Rags | 280 | -673 | 96.52 | 90 | Workbench top 96.50 |
| Mower | -1452 | 926 | 0.02 | 15 | Lawn datum 0 |
| Scraps | -1738 | 1020 | 0.02 | 7 | Lawn datum 0 |

Use the fixed tool chest at (208, -1055, 2.5), yaw -90 and compressor at (300, -365, 2.5), yaw 0. No rack or vehicle. The chest envelope is X 133 to 283, Y -1094 to -1016. The nearest shelves start at X 292. The grill is at (-1640, 1100, 12), yaw 180. Food already on its grate is part of the existing model.

The wall is X -340. Both tyre backs are at -339.9. Their span is Y -634.4 to -499.6, leaving 9.6 cm to the side opening at -490. The ladder cap reaches X -339.475 beside the peeling plaster. The extinguisher clears the gate opening at X -220 by 29.26 cm. The central drive lane stays clear.

place.py reads the Second LOD0 material groups and adds existing garage equipment and grill from source FBX. New parts are tested by triangle BVH against the fixed meshes and one another. The ground test uses the slab at Z 2.50 and worktop at Z 96.50. The transparent panes, moving leaves, gate motion, collision proxies and distant neighbourhood are outside this Blender study. The garden uses a locally tinted grass surface and simplified posts. Verify lawn height, dynamic clearances and collision in Unreal before shipping. The FBX files contain legacy directory-only texture links. Explicit local textures are connected after import.
