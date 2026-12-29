# Porto 17 | Tram 213

Ready for the central combined trial only. No map saved and no package imported here.
Add 17 to the central ORDER after the square surface and furniture. Use a queued Development background editor with -ExecutePythonScript (StaticMeshEditorSubsystem.import_lod required). In Tools/porto17.py call build() if MESH is absent, place() twice on the combined PortoGaia trial, then verify(world) after reopening. install() aliases place and imports on demand. Only the importer saves dedicated assets. No changes to V3, roads, landscape, C++ or other groups.

- Mesh /Game/Pryors/Art/PortoGaia/Tram213/SM_Tram213. Shared glass /Game/Pryors/Environments/Interiors/M_ShopGlass.
- Proposed north edge of Praça da Batalha, metres (310,-567.5,45.015). Length along X. Bounds X 301.30–318.70, Y -569.00 to -566.00, at least 3.5 m from the north edge. Clear of the two oak rows, 31 and 35. Keep the centre open. Pending combined clearance.
- One closed stationary street exhibit, 17.4 m track, 1.435 m inner gauge, two poles and contact wire. No driving or boarding. Car 9.92 m roof by 2.40 m body, 2.25 m wheelbase. Estimated 838 mm wheels and 3.42 m roof. Physical destination and number plates, no operator marks.
- Source observations: Carmo front, Rua do Ouro profile, Assunção running gear and Porto saloon photographs. The profile and indoor details inform the build, not a claim that every fitting is original. Approved square context in ../Squares/3-eye.jpg and 3-air.jpg.
- Original Blender geometry. Existing Dock07 VTD navy, lamp, gate, steel, rubber, light and paint reused as a 2048 trim atlas with colour adjustments, wood grain and signage. No shared source edits. Color sRGB, normal OpenGL flipped once by Unreal, ORM linear. Run python -B surface.py then blender -b --python-exit-code 1 -P build.py from this directory.
- Blender 4.5 FBX roundtrip passed with 11204 / 7036 / 3448 triangles, UV and slot checks, 559 ground samples at 45 m. Run blender -b --python-exit-code 1 -P Tests/porto17.py from root.
- Native checks pending: collision on both poles and four sides, perimeter sweeps, repeated placement, reload, rail contact, glass, sign direction, near and far daylight and performance. Suggested camera metres (302,-562,46.65) and (310,-541,46.65), facing the tram. No copy reserved.
