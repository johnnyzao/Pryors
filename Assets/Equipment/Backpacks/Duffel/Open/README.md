# Opening Duffel

Bag with a lid. Since 2026-12-27 the bag on the back stays closed while looting, and only the menu basement uses the open body (`Tools/Menu/build_menu_basement.py`). `build_open.py` cuts the lid of `../Duffel.blend` along the drawn zip, without changing the original. Closed, it is identical to `SM_Duffel`.

- `SM_Duffel_Open`: body with the mouth, the lining and the zip teeth.
- `SM_Duffel_Lid`: lid and handles, with the pivot at the fold on the pocket side. It opens 125° outwards, away from the back.

Rebuild, from the root: `blender -b --factory-startup --python-exit-code 1 -P Assets/Equipment/Backpacks/Duffel/Open/build_open.py`.

Import: `import_open.py` through the editor, with `-RenderOffscreen -ExecutePythonScript=`. It uses the materials in `/Game/Pryors/Equipment/Duffel`.
