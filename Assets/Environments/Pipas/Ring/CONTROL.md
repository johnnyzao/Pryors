# Fight ring

Chosen by the player on 30 December 2026 from five pictures, `reference.png`. Look of the model approved the same day. In Pipas and in the TestZone.

On 1 January 2027 the player approved [the hill](../Hill/CONTROL.md) for Pipas. Move the whole ring to the hollow at −160 cm with its sand, lamps, collision, entrance and papers. Leave no duplicate in the yard. TestZone keeps the same model on the flat west plot.

- 940 x 942 cm, 163 cm above the ground, clear sand 742 cm across. Two ways in of about 2.6 m on the X axis.
- 24 904, 6 560 and 1 756 triangles. Limit 25 000: there is one ring, and 10 176 of them are the chain, which goes at the first change of level.
- Two 2048 sheets: `T_FightRing_*` and `T_FightRingFloor_*`, one quarter of the floor turned four times. The lamps are a mesh of their own that glows. There are no light sources.
- Twenty boxes stop players: sixteen tyres and four drums. The gaps under the chain are narrower than a person.

Order: `sheet.py`, `sheet.py floor`, `build.py` in Blender, `collision.py` on the .blend, `export_prop.py`, `import_prop.py`, then `floor_material.py`. The last one gives the sand the tone of the yard, breaks up its rim and warms the lamps. It has to run again after every import that creates the materials.

- `check_prop.py`: passes, except the size of LOD1 and LOD2, up to 1.7 cm smaller.
- `detail.py`: passes, except the gloss of the floor, .07 of .10. It is dry earth, with no polish to vary.

Inferred, not measured from a real piece: every size.
