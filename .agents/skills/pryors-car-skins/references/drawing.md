# Drawing

## How it works

The two halves of a car share its texture, so a drawing there comes out reversed on one side. A skin therefore has a second sheet, with left and right apart. Each point of that sheet knows where it lies on the car in centimetres and fetches its colour from one of seven flat frames. That is why the art crosses doors and wings without a jump and stays on the part when it opens.

| Frame | What it is |
| --- | --- |
| `esquerda`, `direita` | Length and height. Text reads normally on both. The front is at negative u on the left and positive u on the right |
| `capo` | Bonnet, seen from in front of the car |
| `tejadilho` | Roof, seen from behind. It also paints the windscreen pillars |
| `frente`, `tras` | Width and height |
| `roda` | Wheel, centre at 0,0 |

The data names and the page are in Portuguese because `Tools/Atelier/CarBody/skin.py` reads them. Keep them.

## Set a car up

Work in `output/car-skins-<car>/`.

1. Write `zonas/<car>.json`. [tartan.json](../assets/zonas/tartan.json) is the example of an ordinary car. Leave the file of each new car there when its skin is closed. `pasta` is the folder name. Each entry gives a zone its materials and parts:
   - **Not every outside panel is `paint`.** On the Lambo the roof, the mirrors and the wing are other materials (`Bay182037`, `Bay192138`, `Bay141920`). Look at the plain car and find the material of each panel that is not white. Those panels go to `segunda` too, or they stay plain.
   - `corpo` is every `paint` face left over, and `segunda` is a second area of paint. Both are drawn on. So is `jantes`: use the blades of the wheel, not the tyre.
   - `friso` and `interior` only take one colour each.
   - `acima` cuts along a line [x, z], `fora` keeps what is further than that from the middle, `x` keeps a stretch of the length.
2. In the same file add `medidas` for everything that differs from the Tartan. Take them from what `start.py` printed. The defaults are `MEDIDAS` and `QUADROS` in `camada.py`:
   - `ombro`: pairs of [x, half width] of the paint. `topo`: height that divides roof from bonnet.
   - `capo_x`, `frente_x`, `tras_x`: where bonnet, front and rear begin.
   - `pecas_capo`, `pecas_espelho`, `espelho_y`: the parts that carry them.
   - `meio`, `meio_z`: for low cars, the strip seen from above, as [x, half width] and [x, height]. In front of `capo_x` it goes to the bonnet and behind it to the roof. Without them only the `Hood` part gets the bonnet drawing, and the engine lid is drawn from the side.
   - `asa`: material of a rear wing, which gets its own place on the sheet because it covers the lid below.
   - `quadros`: limits [u0, u1, v0, v1] in centimetres of any frame that is too small.
3. `python -B exportar.py <car> --desenho`, about 7 seconds. It stops if the mesh is not the one in the game. Read the zone counts: a zone with zero faces is a wrong name.
4. `python -B guia.py <pasta>-skins guide.png` and look. It prints the points outside each frame, which should be 0. The 2900 of the Tartan roof are corners by the mirrors that Breakout fills with flat ink. A piece in the wrong frame means a wrong measure. Note where the handles, arches, lamps and gaps are.
5. Copy the fonts from `assets/fonts` to `<pasta>-skins/fontes/`, and `assets/index.html` to `<pasta>-skins/`. Write `skins.json` there:

```json
{"carro": "Tartan Mulligan", "skins": [
  {"id": "atual", "nome": "Atual", "nota": "O branco que está no jogo", "friso": "#ad3b40", "interior": "#414d59", "jantesMetal": true},
  {"id": "breakout", "nome": "Breakout", "nota": "Uma frase sobre a ideia", "friso": "#0f0d0c", "interior": "#2c2926", "jantesMetal": true}]}
```

Known traps of other cars:

- **Low sports cars** have no roof line at the height of the Tartan, and the engine lid is behind the glass. Use `meio` and `asa`.
- **Wheels** differ: 26 cm of radius on the Tartan, 34 on the Lambo. Set `quadros.roda`.
- **Lambo**: the doors are scissors. Put `"portas": "tesoura"` at the top of `skins.json`. The top of its rear bumper lies almost flat and stretched the drawing of the sides: `prateleira` draws it with the rear.
- The Tartan and the Lambo have gone through the whole path, and their zones are in `assets/zonas/`. For another car, expect to correct measures on the first guide picture, and check with a pattern of 20 cm squares, one colour per frame, before drawing.

## Draw

`<pasta>-skins/fontes/skins.py` holds a function per skin and `SKINS = {"id": function}`. The function returns the drawing and `finish(g, colour, rough)`. [breakout.py](breakout.py) is a complete example of the technique, and [breakout-art.py](breakout-art.py) of the prompts. Take the method from them, not the look.

- `python -B desenho.py <pasta>-skins [skins]`, 8 to 25 seconds each, at most three at a time.
- Order: big shapes, illustrations, lettering, then wear. Wear never covers words.
- Illustrations: flat even background to cut out, one object or one panel per picture, no names of games, people or brands in the prompt. Photographic damage, cracks and metal come out far better generated than drawn.
- A sheet has about 4 points per centimetre, 3.6 on the Lambo. `exportar.py` prints it. Simplify fine drawings such as fingerprints.
- Something that grows must be born somewhere: a crack in a hole, an arch or an edge.
- Drips: nearly straight edge, thin threads, very uneven spacing and length. Equal curves look like cake icing.
- `mask` is a second drawing: red is wet paint, green is steel. Metal at full strength reflects the sky and loses its drawing, so keep it near half on large pieces.
- Wide marks fit on the doors. On the Tartan that is 22 to 83 cm high, with the handles from 83 to 89, and only 40 cm of letters on a wing. On its bonnet only -200 to -117 is seen. Measure your car.

## Page

Serve `output/car-skins-<car>` with an entry in `.claude/launch.json` and its own port, and open `/<pasta>-skins/`. It shows the current car beside the skin, day and night, every view and open doors. The player reads it in Portuguese.

`contacto(1)` in the console puts six views of skin 1 on one picture, `contacto(1, ["tras"])` one large, `contacto()` closes. It is for reviewing: also look at the page the way the player will, in the three-quarter view.
