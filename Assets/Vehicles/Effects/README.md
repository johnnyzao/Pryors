# Natural tyre effects

The player approved Natural on 27 December 2026. The original comparison used the Kouki Touge. The game reads the displayed slip angle and speed, traces each rear tyre against the road and builds a local mesh independently of driving physics. Two-wheelers and bare rims do not emit rubber. No gameplay events or sound changes are required.

The original 512 × 256 RGBA mask is kept for comparison. The active T_DriftSurfaces atlas uses the approved study's seeded noise field. Its 256-pixel tiles hold asphalt, cobbles, dirt, sand, grass, cloud, solid debris and an empty guard tile. Alpha stores coverage and red selects the soft depth intersection for clouds only. The material compensates for linear blending before tone mapping. Earlier masks had no coverage for interrupted stone marks, different furrows or flattened turf.

Each rear wheel samples the ground independently. Mark widths in centimetres are 20.6, 20.3, 27.5, 33.5 and 29.5 respectively. Cloud lifetimes in seconds are 1.12, 0.72, 1.52, 1.13 and 0.51. Particles keep the surface sampled at birth. Earth, sand and turf also emit small ballistic fragments. The mixed comparison is a sequence of real contacts, not an extra material.

Use `-Surface Mixed` with the test below for staggered strips. Require both contact masks to reach 31 and at least one simultaneous split between the wheels. Use `-Surface Asphalt`, `Cobbles`, `Dirt`, `Sand` or `Grass` for uniform runs. The test strips are tagged. They verify the contact and render path independently of map coverage.

Run `python Tools/make_drift_material.py` with NumPy and Pillow to rebuild the masks. Run the same script with the Unreal Python commandlet and `-AllowCommandletRendering` to rebuild the texture and material under `/Game/Pryors/Effects/Drift`. Close only your own test processes before reimporting, as an open asset may be locked.

Run `python Tools/RunTest.py -n 1 -- Tests/DriftFX.ps1` in Development. Use `-Models 14` for the Kouki. Check the actual screenshots for two continuous marks visible through low smoke, soft contact with the ground, and no opaque horizontal edges. The automated checks verify emission and a non-empty image. They cannot establish that the material was visible. The curve handling verdict is independent and must be compared with the same model before the change.
