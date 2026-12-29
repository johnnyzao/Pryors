# Street festival | Porto 33

Eastern Praça da Ribeira (-39, -201 m). Six stalls, six trestle tables with benches, three grills and five lines of pennants over the pedestrian aisle. The reference is the outdoor Fontainhas dining photograph chosen by the player (O Porto Encanta, 2017). Preserve the daylight square in ../Squares/1-eye.jpg, quay, trees, granite, existing furniture and open route. No additional trees, sounds, NPCs or light actors.

Run atlas.py in Python with NumPy and Pillow. The shared 2048 sheet uses 16 tiles from the Dock07 VTD canvas, steel and iron with original colour masks, fish graphic, checks, stripes and grill marks. OpenGL normals in Blender, green inverted by the Unreal texture. Run build.py with Blender 4.5 in background, then check.py against StreetFestival.blend. Combined visible geometry at the three levels is 31,193 / 9,018 / 3,792 triangles. Contact shapes are separate from the visible levels.

Tools/porto33.py owns the StreetFestival assets and Porto33 tag only. The coordinator imports build() once, calls place() after the squares and Porto35 and runs verify(world) after reopening. Do not write to the main level independently. Tests/porto33.py accepts a unique run name followed by views or close via Tools/RunTest.py -n 1. It defaults to the main map. Camera test uses the project 94 degree lens. The measurements describe full frames, not the incremental cost of the scene.

Native evidence under output/porto-central/batch-ut_xciax/shared.log (initial save and reopen), output/porto33/refine04/native.log (revised grills, counter plinths, 25 blocking contacts and five capsule crossings), output/porto33/main02/shots (detail), output/porto33/main03/shots (overview).
