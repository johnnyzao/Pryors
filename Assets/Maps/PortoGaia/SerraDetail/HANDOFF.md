# Serra do Pilar · playable cloister

**Promoted to the main project for the next coordinated Porto rehearsal.** The player explicitly opened the courtyard for third-person fights, with space to move, real cover and at least two entrances and exits. This supersedes the earlier exterior-only brief. The original source in `Assets/Environments/SerraPilar` stays intact. The previous native rehearsal passed with the closed court. The open variant still requires native integration and validation by the coordinator. No Unreal invocation, level edit, compilation, commit, purchases or changes to the general plan were made here.

## Integration

Use this directory in a fresh editor session. The nine closed trial files are preserved in `output/porto-serradetail-team29/closed-trial-backup` and their checksums in `output/porto-serradetail-team29/closed-trial-manifest.json`. All 15 candidate files were checked byte for byte on promotion before updating this record. The playable court buffer digest starts with `e7bc580978dad32e`, the trim with `99b3158f96fa1f13`. Do not mix the former closed Orders package with the open shell. The public module, tags, scales, placement order and APIs remain the same for `Tools/porto_landmarks.py`.

* Call `detail_serra.build(ue)` in trial. It writes exactly three mesh packages in `/Game/Pryors/Art/PortoGaia/SerraDetail/`. The private mesh `SM_SerraPilar` keeps the public short name and first five original material slots for LandmarkFinishes, with three additional shared detail slots. It does not replace the original asset. Rebuild `SM_SerraOrders` to remove both sets of grilles, sills, central pipes and the old sealed inner court. `SM_SerraBelvedere` retains the terrace and guard detailing.
* Run existing Districts placement first. `detail_serra.place(ue)` reuses `Porto02_SerraPilar`, swaps only its mesh, preserves its transform, tags, material overrides and BlockAll profile. The two trim actors are still nonblocking. Eight local, non-shadowing 3950 K lights at the suspended iron lamps are labelled and tagged `PortoSerraLanterns`. Limit 19 m, fade 4.1 m, reach 5.42 m, 1550 lm each. Daylight and global exposure stay unchanged.
* `detail_serra.verify(world)` performs 52 native capsule sweeps in both directions, deck-support probes at intervals no greater than 40 cm, and 38 visibility checks using simple and complex traces. It checks all 84 box transforms, fitting count, lighting and materials, and returns stable JSON for the central save and reopen checks. The module never loads or saves a map. Also run `Districts/access.py`, `porto02.verify(world)` and the existing finish checks. These are native acceptance requirements. The tests below are offline.

## Space and route contract

Keep lot 295 at 42 × 27 m, pivot (200.436, 316.800, 32.928) m, yaw 180°, shell scale (1, 1, 1.30). No additional reservation or changes to neighbouring houses are needed. The 41.60 × 25.44 m terrace and four steps keep their original scale. The church portal itself stays closed. Two distinct openings lead straight into the cloister wing.

| Position | World coordinates in metres | Use |
| --- | --- | --- |
| South opening | (191.411, 326.990, 32.928) | Open passage to the main frontage and original stair |
| North opening | (191.411, 306.490, 32.928) | Open passage to the miradouro and both outside flanks |
| Fountain | (191.411, 316.800, 32.928) | Permanent centre cover, no pickup marker |
| Stair centre | (208.436, 328.84, 32.928) | South landing at the top tread |

The hall measures 16.50 × 16.50 m inside the exterior walls. Gross area 272.25 m². A 5 cm grid against the active simple hulls gives around 260.58 m² of bare floor and 211.48 m² of possible centre positions for a 42 cm radius capsule. These estimates exclude door tunnels and accessible exterior space. They do not predict the number of players. The previous shell offered zero playable interior.

Each passage has a 3.08 m structural aperture and at least 2.96 m between the dressed jamb feet. The arch facing either entrance leaves about 2.21 m clear between the widest shaft bases. The arcade radius is 5.35 m and the inner roof opening is 9.74 m across. Behind the arcade the two broad, continuous flanks pass on opposite sides of the centre. The lateral cross paths connect them to the fountain routes through open bays. Four 1.17 m screens interrupt crouched fire and four substantial piers provide tall cover. The stepped octagonal fountain breaks standing fire directly between the openings. The floor is the existing solid terrace with a 1.3 cm decorative pavement.

Both passages work in either direction. Two tested lanes through both doors and around opposite sides of the basin keep their centrelines at least 0.96 m apart for the entire crossing. Two 0.84 m diameter capsules can pass on those lines with at least 0.12 m between them, independent of relative speed. This clearance is a geometric lower bound. It excludes camera and weapon motion.

The gates connect to different outdoor walks. They do not create a second stair down the cliff. The west exterior walk is 1.39 m at its pinch point. Prefer the 3.79 m eastern flank for two-way movement outside. The unobstructed south-west transition to the street still merits a native step-height test. Keep stock and objectives outside the gate centrelines, passages, fountain, parapet and tested flank paths. The original stock and mission handoffs excluded 02. A future side-wall pickup would need an assigned support and fresh access checks. No new item type or mission was introduced.

## Construction and appearance

`court_author.py` clips all three source Blender levels, keeping atlas UVs on the retained shell. It removes the solid tower foot inside the new room, the small inner cylinder and the sealed sections of both facades. `court.py` builds the larger ambulatory, portals, roof, dressed pilasters, seated mouldings, spouts, suspended lights, radial paving and collision volumes in local centimetres. The dressed outer string course still projects 3 cm beyond the quoin returns. The new contacts follow the same horizontal transform and vertical scaling as the visual asset. The previous single full-height cloister box is gone.

The Porto Natural identity, approved V3 `Assets/Maps/PortoGaia/River/Facades/Street.png`, its companion `Cellar.png` and `Docs/Identity/Reference/MorroPath.jpg` guide the restrained granite, lime plaster, iron, clay and unobstructed public walkway. The public [heritage record](https://imovel.patrimoniocultural.gov.pt/detalhes.php?code=74711) documents the circular cloister. A [courtyard photograph](https://www.flickr.com/photos/vribeiro/52803796559/) informed the octagonal stone bowl. For the paired shafts, pilasters and finials the exterior references were [J. C. V. Quintão, pp. 217–218](https://ler.letras.up.pt/uploads/ficheiros/16644.pdf#page=4) and the [Renaissance architecture inventory](https://wikimedia.pt/PortoRenascentista/index.php/Mosteiro_da_Serra_do_Pilar). The playable layout is an interpretation fitted to the measured lot.

Existing shared VTD Dock07 stone at 80 cm feeds the bridge granite and town ashlar. The lamp set at 100 cm supplies the neutral painted iron. The host retains its existing atlas, plaster, limestone, tiles and metal slots. No new texture source or external asset. Engine weathering, native lighting and the separate LandmarkFinishes overrides still need a native comparison.

The retained trim includes the belfry fittings, portal, drum and dressed corners. Guard fittings stop at 1.22 m below the 1.235 m coping. The drainage course leaves the full 5.20 m stair clear. Trim clearances beyond a 42 cm capsule remain at least 43 cm north, 44 cm south, 18 cm on side walks and 54 cm on the stair approaches. Current street triangles are 5.55–12.31 cm below the last tread. These checks use the measured survey, Districts and StreetLinks plan and terrain, independently of reference imagery.

| Mesh | LOD0 | LOD1 | LOD2 |
| --- | ---: | ---: | ---: |
| Private church with playable court | 24,040 | 16,752 | 6,652 |
| Orders | 8,924 | 4,370 | 902 |
| Belvedere | 6,898 | 3,840 | 752 |
| Total | 39,862 | 24,962 | 8,306 |

## Reproduce the offline tests

Run in this directory inside the project with Blender 4.5.15 and Python with NumPy. Only the first command regenerates mesh data.

```powershell
blender -b --factory-startup -t 1 --python-exit-code 1 -P build.py
blender -b --factory-startup -t 1 --python-exit-code 1 -P check_model.py
python -B check_serra.py
python -B check_court.py
python -B ../../../../output/porto-serradetail-team29/check_open_adapter.py --root-source
```

The [verification record](verification.json) covers the exact mesh buffers, perimeter, nine connected paths, centre separation, 19 shots and mock editor results. The independent checker sweeps a conservative rectangular prism through every path, checks projected triangles and rotated boxes, tests a wider 63 cm clearance radius, and compares sightlines against the simple hulls and all three rendered levels. All passed. The Blender round trip found zero detached parts and zero overlapping cornice faces at each level. The upper roof return sits 8 local cm above the ceiling to prevent a doubled surface in the gallery. The packed source round trips to both sets of buffers.

`output/porto-serradetail-team29/check_open_adapter.py` exercised repeat build, repeat placement, a reordered independent actor copy, rejection of missing contacts and displaced lamps, both shot representations and the older perimeter guards using a mock. It cannot certify Unreal collision cooking or serialization. Project language and foreign-name checks passed independently. The Blender inspection images live in `output/porto-serradetail-team29`. Compare `03-court.png` and `court-play.png` from the same 1.73 m viewpoint. The side walk, south exit and front entry are in `court-gallery.png`, `court-escape.png` and `court-door.png`. These isolated views use the actual shell and deck without street scenery.

Before release, run at least two players through simultaneous opposite entrances. Strafe along both sides of the basin, exchange crouched and standing fire over the screens and retreat through either side of the ambulatory. Check camera compression at 94° and both shoulders at 85°, projectile impact on the dressed edges, actual lamp intensity, possible spill through the masonry, and performance at the openings and central arch. Keep native results separate from the Blender stills.
