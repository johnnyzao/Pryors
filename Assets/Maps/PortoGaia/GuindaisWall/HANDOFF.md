# Porto 16 · Guindais

Original reduced scenery for the north side of the Guindais stairs. The central
reservation is 26 × 4 m. The pivot is station 40 m from (99, -318) towards
(209, -396), 6.5 m north of the axis at Z 37.5 m. The projected terrain
corners range from Z 37.804 to 39.872 m. Foundations extend to Z 36.3 m.
No stairs, rail, road, vegetation, building or terrain changes are included.

The [bridge view](https://commons.wikimedia.org/wiki/File:City_wall_from_Ponte_Lu%C3%ADs_I,_Porto_(24378862818).jpg)
and [funicular view](https://www.flickr.com/photos/mgaylard/55246671436/)
show the square tower, pitched merlon caps and changing height.
The [walk](https://commons.wikimedia.org/wiki/File:Muralhas_Fernandinas_Se_2038.jpg)
and [long elevation](https://commons.wikimedia.org/wiki/File:Muralha_Fernandina-Porto.jpg)
show the stepped back, alternating stone widths and darker damp base.
References only. No photograph is sampled or distributed.

Rebuild with Blender 4.5 using `blender -b --python-exit-code 1 -P Assets/Maps/PortoGaia/GuindaisWall/build.py`.
The 25.88 × 3.88 × 13.86 m closed solids include both square towers, 56
pitched merlons and 12 rising stages. The Blender round trip checks 3 packed
maps, one metric UV set and two material slots. The FBX has 7,480 triangles.
The top walk is scenery, with no added climb or ground access.

Reuse [Dock 07 stone](../../../Shared/Materials/Dock07/stone/recipe.json),
project procedural granite prepared with VibeTextureDesigner 0.1.0 at 80 cm
per tile. No extra texture memory for new maps. The blend packs 1024² sRGB
base colour, OpenGL normal and linear ORM. Unreal reuses the bridge's imported
DirectX normal and ORM through the V3 granite graph. Ashlar.ush replaces only
the colour expression in a private duplicate. It adds 32 cm courses, varied
44–65 cm block widths, grain at joints and slope-dependent moisture. Caps
reuse bridge granite. The Blender file carries the grain, while the varied
courses require the native material.

Run Tests/porto16.py on the reserved Development project via RunTest.py with
`-ExecutePythonScript`. It builds the assets under
`/Game/Pryors/Art/PortoGaia/GuindaisWall`, stages only
`/Game/Pryors/Maps/Porto16/PortoGaia`, and compares floor traces and capsule
sweeps before and after repeated installation and reload. The single static
actor uses mesh collision for the actual parapet gaps and walk.
Central entry point after terrain is `Tools/porto16.py install()`. It does
not save the caller's world. Shared installation remains with central.

For joint validation, load the installer and the test by file under different
module names. Call installer.build() once in a rendering-capable editor with
editor services, installer.install() after terrain, then test.check_loaded(world)
after central reload. The check neither saves nor places anything. Do not
execute the standalone trial as `__main__` in the joint process.
For native views after central placement, run
`python Tools/RunTest.py -n 1 -- Tests/porto16_views.py root joint01 central`.
The default level is PortoGaia. PORTO16_REVIEW_LEVEL accepts a relative map
path such as Porto16/PortoGaia for the combined study. Use a fresh run label.
The benchmark records three views, 240 samples each, in output/porto16-native.
