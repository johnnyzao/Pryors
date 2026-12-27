# Plants of the open land

Pines, cork oaks, round trees, heath, broom and rushes around the street. Final set with tall thickets approved by the player on 25 December 2026. Imported as `Environments/Plants/SM_Land*`.

- `placement.json` is the approved layout. `table.py` turns it into `Source/Pryors/Visuals/PryorsNeighbourhoodField.inl`; run it again after any change to the layout.
- Drawn by `Sow` in [PryorsNeighbourhoodWorks.inl](../../../../Source/Pryors/Visuals/PryorsNeighbourhoodWorks.inl). A thicket hides a person and stops nobody.
- The grass between them is made in the game, `FNearGrass` in the same file: cells of 8 m, only within 48 m of the player.

## Cork oak bark

The four `SM_LandCork` meshes in `fbx/` use the branch bark on the lower trunk as well. This removes the straight horizontal cut between the red strip and the fork. At the fork the open trunk rim tapers inside the middle limb, and the bases of all three branches fit inside the trunk. The intermediate triangular sections share their vertices in space. Only the normals of the altered trunk and branch strips are recalculated. The atlas, leaf cards, material slots and collision remain unchanged. The source meshes before the repair are in `OriginalCork/`.

Run `blender --background --factory-startup --python-exit-code 1 --python Assets/Environments/Street/LandPlants/cork_bark.py` from the project root with Blender 4.5. The script checks the FBX data and the lower trunk UVs. Keep 626, 310, 52 and 22 triangles, screen sizes 1, 0.3, 0.09 and 0.035, and the original 72 × 72 × 190 cm collision box centred at (0, 0, 95) cm.
