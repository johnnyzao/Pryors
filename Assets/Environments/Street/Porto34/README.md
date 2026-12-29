# Quay heron

One static wall relief in Porto, Gaia scenery lot 79. The reserved outer corner is p0, with the wing along p0–p3 and beak along p0–p1. The granite projects 4.5 cm on each side. The two legs stand over the sloping pavement. The solid building remains responsible for blocking movement, with no second collision volume around the relief. No interaction, light, animation or sound.

## Rebuild

From the repository root, run the following in a registered edit. Keep the approved GPT Image Concept.png as the source. The photo-like lighting and wall are not texture inputs.

```powershell
$d = 'Assets/Environments/Street/Porto34'
python -B "$d/sheet.py"
blender -b --factory-startup --python-exit-code 1 -P "$d/build.py"
python -B .agents/skills/pryors-decor/scripts/check_prop.py $d
blender -b "$d/QuayHeron.blend" --python-exit-code 1 -P .agents/skills/pryors-decor/scripts/export_prop.py
```

The dedicated 1024 sheet derives from the project Dock07 VTD steel and rubber inputs and SteelProps wood. The shape-specific corrugation, marine paint, rust and colour masks are generated in sheet.py. BaseColor is sRGB, normal is OpenGL, linear ORM stores occlusion, roughness and metallic. The decoration importer flips green once. Use PRYORS_PROP set to the absolute folder with the standard queued import_prop.py importer. The importer keeps existing materials, so update textures explicitly if revising the sheet.

## Placement

Run install.py after the facade installer from a queued Unreal editor test. It stages the actor without saving by default. Saving requires an exclusive map reservation, PORTO34_SAVE=1 and PORTO34_LOCK set to the confirmed map modification time in nanoseconds followed by a colon and its lowercase SHA-256. The script rechecks the fingerprint before saving. Keep the Porto34 tag unique. Never replace the shared map with a test copy.

Reopen in Development, check the corner, vent clearance, foot height and both views, and compare the same walk and frame sample before and after. Source geometry and material checks alone do not prove the actor is in the saved map.
