# Control sheet, open plot wall

Skill `pryors-3d-assets`, 25 December 2026. Written after the model, not before: the decisions were taken with the same method, but the sheet was missing. Source `../imagem/muro-1-conceito.jpg`. Real scale 5.32 x 0.70 x 3.0 m a bay, seen from 1 m to 60 m. Inferred: the back of the wall, the fixing plates. Captures `../shots/a-<view>-0.png`; `r` raking light, `t` no textures.

| Part in the image | Mesh or texture | Control view | Deviation and correction | Result |
|---|---|---|---|---|
| Low wall, off-white render | flat mesh, strip `wall` | Pormenor, De lado | first round had dark strokes and cut-out patches: float marks made faint, no dirt in them | ok |
| Coping with joints, drips below | mesh with bevel, strips `coping`, `edge` | Base das grades | none | ok |
| Pillar, overhanging flat cap | mesh, islands `front`, `back`, `side`, `cap` | Remate, Fenda | none | ok |
| Bars, two rails, slim post | mesh, six bar islands | Pormenor, Base das grades | rust patches half way up reduced | ok |
| Weld beads, bolts | texture | Chapa, Base das grades | plate came out black, noise error corrected | ok |
| Corner | mesh, 60 cm | Canto perto | none | ok |

## Imperfection map
| Mark | Place | Size | Seen at 100% | Layer |
|---|---|---|---|---|
| Two chips on a pillar edge | front right edge, about 1.0 m up in the image | 6 and 4 cm | yes | height, colour, grey mortar |
| Damp line | foot of wall and pillars | up to 20 cm | yes | colour |
| Drips | under coping and cap | 15 to 25 cm | yes | colour |
| Blotches of the render | everywhere | - | yes | **left out on purpose**, agreed with the player |
| Fine cracks, asked by the player, not in the image | pillars only | 45 to 55 cm | close only | height, colour |
| Rust at welds and foot of bars, agreed with the player | bars, post, rails | 1 to 5 cm | yes | colour, metal, roughness |

## Checks
- `verify.py` and `validate-materials.py`: three levels, three maps connected. `detail.py`: no LOW at any level. `check_prop.py`: all OK.
- Seen: from the street, close, along the wall, corner, top, inside, raking light, without textures, three levels, a whole run for repeats.
- The `.blend` was reopened by the FBX export. No earlier version of this wall exists to compare with.
- **Not run:** Khronos validator, not installed here. **Not seen:** Unreal.
