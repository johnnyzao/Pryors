# Civil helicopter

The player approved the original GPT image Helicopter.png and three equally spaced main blades. This is the Blender source, independent of the Unreal import. No external model, Tripo or Gemini generation. Scale is inferred from the side silhouette at 120 pixels per metre. In Blender, +X points forward, +Y left and +Z up. The origin lies on the ground under the main mast. The MainRotor and TailRotor empties hold the respective axes at (0, 0, 3.05) and (-5.691667, 0.31, 1.883333) metres. DoorLF, DoorRF, DoorLR and DoorRR are editable assemblies in closed position. Their inner returns and operating clearances have not been qualified for opening. The roof quarterlights are dark inserts.

## Reconstruction

Copy the family folder to an isolated subfolder of output in this project. With Python, NumPy, Pillow, SciPy and Blender 4.5, run these in that copy.

~~~powershell
python paint.py
blender -b --factory-startup --python-exit-code 1 -P build.py
blender -b --factory-startup --python-exit-code 1 -P audit.py
blender -b Helicopter.blend -P render.py -- front side rear top angle detail
~~~

Both the BLEND and GLB include all maps. The paint generator makes original enamel colour, OpenGL normal and ORM sheets at 4096 by 1024. Reuse the project original Dock07 rubber and steel VTD sets at 1 m. Project the aircraft-specific seams and exhaust wash from the side. The two sides share these details. End caps use plain regions. See CONTROL.md for location and coverage.

## Checks and limits

Both formats reopened with 67,964 triangles, 387 editable mesh objects, 11 materials, UVs and ground at 0. The main hub uses three exact 120 degree rotations. The audit derives an estimate from duplicated tip vertices after GLB export. Khronos glTF Validator returned zero errors and zero warnings. Unused tangent and UV messages refer to constant materials retained for future editing. The project validators confirmed three full PBR sets. The detail checker flags deliberately low variation on clean satin enamel, fine brushed steel and nearly black rubber. Keep shade from actual shape and light, with no directional shading painted into these surfaces. Gloss is controlled by enamel finish. Smooth glass, pale tip caps, unpatterned trim, composite blades, exhaust and recesses use scalar parameters. Seat upholstery is a plain high-roughness material.

The control renders under output/flight-concept compare the curved canopy, seams, tread contact, hub layout and tail profile with the approved PNG. Revision 2 exposed the buried forward intakes, added quarterlights and flattened the landing contacts. Revision 3 corrected tail blade winding, the exhaust opening and pedal supports. The archive also projects the residual side-on UV singularities onto clean enamel. Original and archive have identical geometry. No in-game, LOD, collision, occupant or network claim is made by this source audit.
The Unreal handoff uses the archived Blender file identified in SHA256SUMS. The archive corrects the UVs of 76 aft triangles at source. Running blender -b Helicopter.blend -P extra.py produces uv.json with no zero-area UV triangles.
