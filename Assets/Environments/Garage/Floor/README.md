# Floor of the open garage

Concrete slabs, 14 x 20 m, with oil marks and painted lines. Approved by the player on 25 December 2026. Imported as `Environments/Neighbourhood/SM_GarageFloor` by [import_floor.py](import_floor.py).

- 80 triangles, one level. Origin at the middle of the top face, edge 10 cm deep, +X inwards from the drive.
- UV0 is one slab, turned or mirrored from slab to slab. UV1 is the whole floor and reads `T_GarageFloorMarks`: R oil and rubber, G painted line, B broad tone.
- Colour, normal and ORM 1024 x 1024, marks 1024 x 1024 (linear). The normal source is OpenGL.
- `python make.py` paints the textures, `blender -b --factory-startup -P build.py` makes the mesh.
- One collision box in the asset. The game needs none: the ground of the plot blocks, and footsteps come from the plan.
