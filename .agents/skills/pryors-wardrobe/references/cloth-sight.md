# See the cloth without the game

Use this whenever skin shows through clothes, a garment looks cut or torn in a movement, or a new garment has to be judged in motion. It is for clothes what [Skeleton first](../../pryors-animation/references/skeleton-first.md) is for bones: plain pictures that show what fails. No Unreal, no textures, no light that hides a hole. The player asked on 2026-12-28 for it to stay in this skill, after it found the cause of the slits in Raven's Beginner top.

![Red circles mark the measured spot. Skin is orange, cloth is dark.](cloth-sight.jpg)

## Tools

Both read and write only the files you name. Keep those in `output/`.

- [cloth_body.py](../scripts/cloth_body.py), in Blender, turns a dressed character (open `.blend` or `--fbx`) into `body.npz`. `--poses match.npz` also writes the eight poses recorded in a match.
- [cloth_sight.py](../scripts/cloth_sight.py) measures (`scan`) and draws (`draw`). `test` is its self-check.

```bash
S=.agents/skills/pryors-wardrobe/scripts; O=output/<work>
blender -b --factory-startup --python-exit-code 1 -P $S/cloth_body.py -- $O/body.npz --fbx $O/<body>.fbx --poses $O/match.npz
python -B $S/cloth_sight.py scan $O/body.npz $O/match.npz --out $O/scan.json
python -B $S/cloth_sight.py draw $O/body.npz $O/match.npz $O/sheet.png --scan $O/scan.json --cloth-only
python -B $S/cloth_sight.py draw $O/body.npz $O/match.npz $O/compare.png --scan $O/scan.json --after $O/fixed.npz
```

The match poses are only standing, walking and running. The slits showed in bent backs and raised arms, so add the poses of the gesture in question: joint positions and quaternions in component space, through `moves()`, saved with `names`, `tags` and `M`. Use many movements, not only the one in the complaint. A long set can be split with `--every` and `--start`.

## Method

1. **Measure.** `scan` takes the skin that cloth covers completely at rest and reports where it stands outside the cloth, in which movement and by how much.
2. **Look.** `draw` goes to the worst spots by itself. The red circle marks the place, the camera stays the same before and after.
3. **Decide what it is.** The number alone is not proof.

| In the picture | Meaning |
| --- | --- |
| Orange inside dark cloth, and `CLOTH ONLY` is whole there | Skin comes through. Fix it |
| Orange, and `CLOTH ONLY` has an opening there | Armhole, collar or hem that stretched. Not a hole |
| Nothing orange in the circle | A fold or an edge seen from another side. Leave it |

4. **Fix the body or the garment, never one animation.** The same slit returns in the next gesture.
5. **Measure and draw again** in all movements, then on the reduced levels. A fix can open a hole elsewhere.

## The usual cause and its fix

Large skin triangles under the cloth follow other joints than the cloth above them. When the back bends, their middle comes out. This solved it on Raven:

- Change only skin points that cloth hides, and only near the spots found: full effect within 5 cm, nothing beyond 9. Changing all hidden skin opened new holes at the hems.
- Give each point the weights of the cloth straight above it and sink it up to 1 cm.
- Fade both to nothing over the last 2.5 cm before visible skin, so openings stay as they were.
- Cloth, visible skin, point count, joints, face shapes and normals do not change. At rest the character looks the same.

If the import moves points to the game skeleton, undo that step for the new weights before exporting, or the points land elsewhere. Measure again on the mesh that Unreal made, not only on the FBX.

## Limits

It does not see textures, hair, loose accessories, cloth over cloth or cloth cutting into visible skin. For pairs of crossing surfaces use [contacts.py](../scripts/contacts.py). It does not replace a look in the game.
