# Porto 12 · Palácio da Bolsa

Original exterior for scenery lot 288, Rua de Passos Manuel. The real building stands at Praça do Infante D. Henrique. The player chose to carry the side architecture across the unseen rear. No playable interior. The front follows p0–p1, with the original approach bay kept clear. Local Blender coordinates are in metres, front at negative Y. The Unreal FBX import mirrors Y. The pivot at the centre of the lot is (83.1625, -717.7685, 45) m.

## Geometry and sources

Blender 4.5 source and packed GLB use project materials from Dock07, Town roof tile and Pharmacy wood. See model.py for projection scales and channel assignments. The Unreal bindings in unreal.json reuse existing project instances and need native comparison. Reference photography is not embedded as surface data. The front is based on [the square](https://commons.wikimedia.org/wiki/File:Oporto_-_Pal%C3%A1cio_da_Bolsa_no_Porto_-_20110425_112016.jpg) and portal photographs. Street View at Rua da Bolsa 80 (February 2022) shows the side openings and corner. The rear elevation is inferred. The approved Porto V3 Street and Cellar images govern the surrounding city.

Run prepare.py with Pillow before running Blender in background with model.py. Regeneration writes beside the scripts, including intermediate normal maps and a machine-local material manifest. The model uses a common UV scale per surface and 17 UCX boxes. The GLB is for source inspection, the FBX is the native import. Run python -B Tests/porto12_geometry.py from the root.

## Central installation

Use Tools/porto12.py as an imported module in the queued Unreal Development editor. Call import_model() once to save only the mesh package, then place() on the loaded PortoGaia world and verify(world) before saving. Repeat place() to test replacement. Neither place nor verify saves the level. Import requires the existing seven material assets. The standalone stage in Tests/porto12.py targets /Game/Pryors/Maps/Porto12/PortoGaia only. Central owns shared saves and the exclusion of lot 288 from future V3 passes. Keep lot 289 and the north exit intact.

Source bounds, hull limits and GLB checks are independent of Unreal. Native import, reloading, route checks, timing and near and distant images remain pending until the coordinated test.
