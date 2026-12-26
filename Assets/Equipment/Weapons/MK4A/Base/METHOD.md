# Weapon base: method

Record of the MK4-A. For another weapon use the skill `pryors-weapons`, which carries the live method and scripts.

Goal: replace the Nanite fallback the game draws in SM5 with a clean mesh of 12–15k triangles, its own UV for skins and 2048 sheets.
Pilot: MK4-A, approved by the user on 26 December 2026 and imported in the game the same day (`Assets/Equipment/Weapons/MK4A/HANDOFF.md`, section 12).

`method/` serves every weapon. `<WEAPON>/` keeps what only that weapon has: `<weapon>.py` (pieces in cm), `paint.py` (hand-drawn relief), `src/` (copies of the sources).

## Steps

1. **Read the HD.** Copy the .blend to `src/`, run `src/dump.py` (npz in weapon space: cm, muzzle +X, Z up, origin in the palm), then `views.py` + `grid.py` for pictures with a centimetre ruler and `depth.py` to measure.
2. **Bake the HD colour once** (`bake_colour.py`) and look at it. Tripo paints details that are not in its relief: magazine channels, grip panel, screw heads.
3. **Describe the pieces** in `<weapon>.py` with `Kit`: `plate`, `box`, `turn`, `rail`, `loft`. One description gives the four levels, the UV and the part numbers. `Probe` reads sections from the HD for organic shapes (grip, neck).
4. **Build:** `blender -b --factory-startup -P method/make.py -- MK4A mk4a`. Use `NOPACK=1` while modelling. `LO`, `HI`, `STEPS` narrow the search for the sheet scale.
5. **Check:** `check.py` (UV overlap, normals, lighter levels), `check_sides.py` (pieces inside out, against the HD), `check_backs.py` (backs seen from 14 sides).
6. **Bake:** `bake.py` at 4096 (relief, corner shade, pointiness), about 3 to 5 minutes.
7. **Paint:** `python method/textures.py MK4A paint` → BaseColor, Normal (OpenGL), NormalDX, ORM, Zones, Mask at 2048. 40 s.
8. **Test skin:** `python method/skin.py MK4A ../../Assets/Interface/Brand/LogoDark.png`. The game word always comes whole from the official logo, never from a font; where it would not be readable, leave it out (the engraving on the body is too small, so it only says the weapon name and calibre). Keep at least 0.4 cm between the word and any edge or lever. Run `export.py` after the last texture change: the `.glb` and `final.blend` carry copies of the sheets.
9. **Export:** `export.py` (FBX per level for the whole weapon, body and magazine; .glb; `final.blend`).
10. **Import after approval:** `Base/import_base.py` of the MK4-A, by command in a separate project with copies of the assets under the same `/Game` path, then copy the files. Keep the sheet name `T_<W>_RM`: the store finish `M_TideFinish` looks for it. `read_MK4A.py` reads back what was saved. The test skin stays out of the game.
11. **Compare:** `dump_game.py` reads the mesh the game draws today; `beauty.py` and `unreal_lab.py` photograph both with the same light; `board.py` joins the pictures.

**MK4-A: mesh and UV frozen since 26 December 2026** (`uv.json` md5 64ab3c3a2ad706bf00c896816b3da53d, `levels.npz` md5 cd6ffbafb24769eafb689559ce8fd97a).

After the user approves, **the UV is frozen**: do not run `make.py` with packing again for that weapon. Every skin depends on it.

## Numbers of the MK4-A

| | Today | New |
|---|---|---|
| Triangles drawn (body + magazine) | 12 502 + 1 726 | 13 611 + 316 |
| Lighter levels | none | 6 483 · 2 695 · 469 |
| Sheets | 3 × 4096 | 3 × 2048 (+ Zones and Mask for making skins) |
| Pixels per cm | not measured | 24.4 |

Sheet used 84 %, 234 islands. Bounds of the body differ from today's mesh by at most 0.08 cm, and the magazine by 0.13 cm below the cut (today's cut also keeps a 1 mm band of scraps from the well, dropped here); the pivot and the magazine cut (z = 3.15) are the same.
Shared islands, on purpose: rail side walls, handguard inner shell, bolts, pins, screws and safety levers.

## Materials

| | Colour | Roughness | Metal |
|---|---|---|---|
| Painted aluminium | 0.031 | 0.50 | 0 |
| Steel | 0.15 | 0.36 | 1 |
| Polymer | 0.017 | 0.66 | 0 |
| Rubber | 0.011 | 0.86 | 0 |

Wear follows the convex edges of the clean mesh, broken by noise that lives in the weapon, so it has no seams. Chips and scratches come from the HD colour. Corner shade is only in ORM.R, never in the colour.
Zones: every steel piece (sights, levers, pins, screws, barrel) is `metal`, wherever it sits.
Lighter levels have no vents or slots: the sheet is painted dark under them, and the packer keeps those holes free.

## What failed

- **Cleaning too much:** the first version kept only drawn relief and lost chips, scratches, rings and engravings. The user asked for the detail back. The HD colour holds that detail; `textures.py` now takes only its fine part (band pass of the brightness: under 0.32 cm for chips, up to 1.6 cm for stains), so the painted light stays out. Per part, `c['hd']` sets how much, `c['hdr']` how much relief. On rails and barrel it is low, because the HD smears there.
- **Generated text** on the HD is garbage. It is masked out and `engrave` writes clean words.
- **HD relief straight onto the clean mesh:** steel looked melted. The generated relief is wavy. It is now used only where it is good; the rest is geometry or drawn in `paint.py`.
- **Open skins turned inside out:** the upper receiver agreed with its own normals and passed every check, but was seen from inside. `check_sides.py` exists because of this.
- **Strips thinner than a pixel** were packed on top of other islands. The packer now marks their edges.
- **Mirrored islands:** words would read backwards on one side. `make.py` turns them.
- **Chamfer wider than a short edge** folded the face. `inset` closes the edge.
- **Finding the grip panel automatically** took the whole grip. Its outline is now given by hand, as fractions of the island.
- **`-ExecutePythonScript` closes Unreal** when the script returns, before the pictures. Use `-ExecCmds="py <file>"` (see `MK4A/lab.sh`).
- **Lightest level in loose pieces:** a small piece that joins two others (tube nut, magazine stub, trigger guard) must exist down to level 3.
- **Six Blender renders at once** fill an 8 GB card and take longer than two at a time.
- **Git Bash changes `/Game/...` into a disk path.** Give Unreal paths without the first slash.

## Not tested

- Frame time, and each level change at a distance in a match.
- From the front, inside the handguard, a gap of a few millimetres shows the back of a face. Level 3 has small openings seen from below and from the front; it is meant for a few pixels on screen.
