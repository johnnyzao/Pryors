# Lot 253 · traditional tavern

The tavern replaces a four-storey scenery shell on Rua dos Clérigos. The origin is the centre of its street edge, with X from p1 to p0, Y into the building and Z up. The installation transform is in Tools/porto27.py. The door centre is at local X −420 cm. The opening is 206 cm wide with 238 cm of headroom over the +5 cm threshold. The pavement remains outside the building. Only the ground floor dining room is open. The rear and upper floors remain scenery. There is no shop interaction, new written sign, music or character.

## Sources

The project owns the original architecture, enamel wineglass relief, awning, window fittings, serving counter and UV layout. The [Casa Expresso street view](https://media.timeout.com/images/104089959/380/285/image.jpg) informed the coloured joinery, continuous balcony and stone surrounds. The [Adega Rio Douro room](https://media.timeout.com/images/103814421/380/285/image.jpg) informed the stone counter, dark ceiling beams, pendant shades and tabletop layout. Neither photograph is a texture. Compare with the local V3 [street](../River/Facades/Street.png) and [cellar](../River/Facades/Cellar.png) at player height.

Blender 4.5.15 uses the project CornerMarket workshop for convex construction and physical UV projection. The existing [Dock 07](../../../Shared/Materials/README.md) recipes supply the VTD stone at 80 cm, Poly Haven plastered_wall (CC0) at 300 cm, iron, white paint and steel at 100 cm, shutters at 200 cm, awning at 55 cm and opaque glass at 160 cm. CornerMarket provides 240 cm floor and 120 cm ceramic modules and Town supplies 200 cm roof tiles. The manifest lists the exact Unreal references and local colour multipliers. No new painted maps. The glass reuses the 1024 px Dock 07 base, OpenGL normal converted on import and linear ORM. Tints keep the recessed panes dark, the render ochre and the entrance joinery wine red. The glass and door leaves belong to the building and stay fixed.

Six existing house furniture tables, 27 kitchen stools and 40 amber bottles use three shared instance batches. The building holds collision for the walls, roof, counter and solid furniture, with its own oriented box per seat or table. The installer uses a 45 m cull distance for the furnishings. Four shaded pendants correspond to unshadowed 3600 K lights at 420 lm each, radius 460 cm. The three building levels switch at screen sizes 0.51 and 0.22. The distant level omits the dining room. Packages are isolated under /Game/Pryors/Maps/Porto27.

## Reproduction

Run from the root with a registered Bulk edit. Reserve a copy first. Use the same Blender command for build.py and check.py.

```
blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Porto27/build.py
blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Porto27/check.py
```

Use the queued Unreal Development editor with -NullRHI and -ExecutePythonScript pointing at import_tavern.py. No level is needed for asset import. Stage with Tools/porto27.py and PORTO27_MODE=stage only in the reserved copy. The native capture script uses the root Development project and a staged map until central integration. It writes one game run under output with the camera path, log, CSV and screenshots. Central integration owns the shared map.

```
python Tools/RunTest.py -n 1 -- Assets/Maps/PortoGaia/Porto27/capture.py
```

## Validation scope

The isolated editor staging and the original baseline used an archived Development module, SHA-256 5AC4BA6281485F16044A1E0C000A304AAD34BC761DBCEC46F623308C9D28C69D. This binary predates the current source checkout. The copy's object dependency manifest still names a removed header, so these captures do not certify a current-source build. The reserved copy was released before the game capture. The root capture records its own Development hash. Repeat the baseline on the same module and under matched conditions before interpreting timing differences.

Blender FBX round trip passed for all UV triangles and the roof hull at 15,448 / 10,336 / 5,420 triangles. The editor confirmed local bounds −1049 to +1049 cm across the street, 2 to 1995 cm inward, −56 to 1801 cm vertically, one roof convex and 48 boxes. Two installation passes and a map reload retained the 73 instances and four lights. The three 84 cm capsule routes to the counter and the furniture, wall and floor traces passed. See output/porto27-art/check.log and import2.log. The staging map is temporary.

