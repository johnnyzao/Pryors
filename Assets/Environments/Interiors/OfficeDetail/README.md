# R2 bank detail pass

Open `/Game/Developers/Tiago/BankDecor12/DetailPortoLocalTestZone` in the Unreal editor. This is the reviewed development level. It does not replace the live bank or change gameplay. Its source was R2 map F976E830.

The level contains the upper gallery infill, 18 opal street lamp diffusers, revised indoor planting and 42 office and teller workstations. The screen is off. The diffuser is a visible emissive surface, not a local light source. The desk assembly uses one packed PBR set and three mesh levels of 552, 156 and 108 triangles. The meshes are decorative and rely on the existing desk collision.

## Rebuilding the workstation

In `final`, run `python -B maps.py` with NumPy and Pillow, then `blender -b --factory-startup --python-exit-code 1 -P build.py`. Check the result with the project decoration skill's `check_prop.py`. The normal map uses OpenGL orientation. Unreal flips the green channel on import.

The included map and imported assets are ready to inspect. The optional editor script `detail_level.py` updates and saves the development level only. Run on a clean copy. It reuses existing imported meshes. If rebuilding a missing level from scratch, supply the matching Aliados EN base R2 map separately.
