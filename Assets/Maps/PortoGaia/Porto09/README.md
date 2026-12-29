# Porto 09 · Avenida dos Aliados and City Hall

This is an original, reduced exterior on scenery lot 422. It preserves the closed building function. The central session owns the shared map. The staging world is only a test and must stay outside the delivery.

## Study and scale

The approved photographic references are the [axis](https://commons.wikimedia.org/wiki/File:Avenida_dos_Aliados_com_a_C%C3%A2mara_Municipal_do_Porto.jpg), [approach](https://commons.wikimedia.org/wiki/File:Avenida_dos_Aliados.jpg) and [facade](https://commons.wikimedia.org/wiki/File:Edificio_da_Camara_Municipal_do_Porto.jpg). No pixels from the photographs are in the asset. Retain the grouped attic arches, round openings, four clocks, tall upper lantern and green copper dome. The V3 Street and Cellar views set the context for the stone plinths, glazing and projecting trim.

The building faces local +Y at 11.525 degrees yaw. Its pivot is at (-26.146, -714.341, 45) m. The outer envelope including the steps is 32.5 × 19.025 m with a 34.65 m finial. Seven rises of 10 cm connect the apron to the closed entrance. The approach runs from (-22, -701) to (-16, -660) m. Its paving narrows from 7.65 to 6.705 m. A transverse apron connects the off-axis approach to the stairs. The pavement, treads, parapets, columns and shell use box collisions. The window bars and door fittings have no collision or shadows and stop drawing at 85 m.

## Source and materials

Run Blender 4.5 in the project root with `blender -b --python-exit-code 1 -P Assets/Maps/PortoGaia/Porto09/build.py`. The output is an editable Blender scene and a clockwise, centimetre Geometry Script interchange with metric UV0. The archive retains one mesh section per material in each group. The local Blender swatches are for UV inspection. The engine is authoritative for colour, roughness and normal response.

Reuse Dock 07 stone (80 cm), lamp iron (1 m) and sidewalk (2 m) through the existing Porto bridge and V3 materials. See the [shared VTD recipes and licence](../../../Shared/Materials/README.md). Stone courses and joint shading come from M_PortoGranite. The copper cap uses the A1 patina, the doors Pharmacy wood and the window panes Arrival glass. The hands, bezels, coping stones and projecting sills are geometry. There are no new texture imports. Clocks are fixed architectural ornament. No lighting overrides or gameplay triggers.

## Installation

In queued Unreal Python, import `Tools/porto09.py` and call `import_models()` to regenerate the four packages under `/Game/Pryors/Art/PortoGaia/Porto09`. Call `place()` in the loaded world before V3. It replaces only the matched lot 422 body, both roof halves, the 72 legacy panes and any matching V3 detail. It checks the original instance positions and refuses partial inventories. It can be repeated and does not save. Rerun V3 through central coordination. Call `verify(world)` to check the steps, the barrier and pedestrian clearances.

Direct execution of the installer invokes `stage()`, which writes only the test map `/Game/Pryors/Maps/Porto09/PortoGaia` and dedicated assets. All log and image evidence for this run belongs in `output/Porto09/`.
