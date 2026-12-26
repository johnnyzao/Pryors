---
name: pryors-car-skins
description: Design, review or install graphics, liveries, wraps and decals on approved cars. Includes drawings on individual body panels. Excludes plain workshop paint, geometry, clothing and weapons.
---

# PRYORS Car Skins

Read [PRYORS identity](../../../Docs/Identity/README.md) first. It decides the look, the words and the sound. This skill only says how to make it.

Apply the [root rules](../../../AGENTS.md) and [Previews](../../../Docs/Rules/Previews.md). In Codex, the authorisation for previews in those rules still comes first.

## What the player means by a skin

- **A drawing over the whole car**: both sides, bonnet, roof, front, rear and wheels, with trim and cabin to match. A new colour, a finish or two stripes is a paint job. The player refused five of those as "isso é pintura".
- **Simple and sober by default**: white, grey or muted tones, wheels included, as in Redhorn. The player refused eight full illustrations and every yellow, red or vivid tone. Go fuller only when the player asks, as with Breakout.
- **One strong idea that tells a story.** Read at 30 m by its big shapes, and with a few things to find up close. Breakout is a cell wall breaking apart with ink running down it: that is one sentence, and every part of the car says it.
- **The idea comes from the request and the car, not from the brand.** Breakout follows the PRYORS brand because the player asked for that. Do not reuse its wall, ink, crowbar, lettering or palette for another skin unless asked.
- The only name a skin may carry is PRYORS, and only when asked. If the player asks for the brand, it is the whole word PRYORS from `Assets/Interface/Brand/LogoDark.png` or `LogoLight.png`, never redrawn, never the Y alone.
- No real brands, teams, people or copied liveries. Few words, in English, and only if they earn their place.

## Agree the style first

**Never start drawing from a short request.** "Quero uma skin do Lambo" opens a conversation about style. The player refused a session that chose alone and went ahead: "devia propor estilos, ou debater comigo primeiro estilos, antes de avançar".

1. Look at the car and at the skins that exist, only by reading.
2. Propose three or four styles that are really different from each other in theme, technique and mood, not one idea in several colours. For each: a provisional name, the idea in one sentence, what goes on the sides, bonnet and rear, the main colours, and why it suits this car. Say which you would choose and why.
3. Stop and wait. Do not prepare the folder, generate pictures or draw in the meantime.
4. Debate. The player may choose, mix, refuse all or bring an idea or a picture. Refused styles do not come back under another name. If all are refused, ask what missed and propose others.
5. When the player has chosen, repeat the agreed direction in one or two lines and make **one** finished skin of it.

If the request already describes the style clearly, say how you understood it, raise any doubt that would change the drawing, and wait for the yes. Skip this step only when the player says to go ahead without debating.

## Path

1. **Look first.** Read the README of the car in `Assets/Vehicles/<Car>/`, see its approved picture and the skins that exist in `APryorsCar::Skins()`. Nothing in the car itself changes.
2. **Agree the style** with the player, as above. Nothing below starts before that.
3. **Prepare the folder**: `python -B .agents/skills/pryors-car-skins/scripts/start.py <car>`. It makes `output/car-skins-<car>/`, one per car, and prints the parts, materials and measures.
4. **Set the car up** once: zones, measures and frames, as in [Drawing](references/drawing.md). Look at the guide picture before drawing anything.
5. **Draw** in centimetres of the car. Illustrations come from `Tools/CodexImage.py`, with no further permission once the style is agreed. Letters, numbers and clean shapes are vector, on top.
6. **Review with your own eyes**: both sides, bonnet, roof, front, rear, three-quarter view, night and open doors. Correct what fails the list below, then look again.
7. **Show the page** and wait. Say what was not checked. The choice is the player's, and agreeing the style was not approving the skin.
8. **Only after a clear approval**, put it in the game without asking again: [Installing](references/installing.md). Apply only the corrections the player asked for, not your own leftovers.

Keep refused designs in a `discarded` folder, off the page.

## Before showing

- The idea is understood from the three-quarter view, where the player sees the car most. On Breakout the bent bars of the bonnet read well from above and only as stripes from there.
- The two sides are each composed for their own direction. Nothing is reversed, and nothing important falls on a wheel arch, handle, mirror, lamp or door gap.
- The rear is as worked as the sides. It is what other drivers see, and the part most easily left empty.
- Small text is either readable from a few metres or gone.
- Dark drawings keep light shapes, and light letters on light blocks have a dark edge.
- Steel looks like steel and not like pale paint or a black outline.
- Glass, lamps, tyres and plates stay clean.
- No seam jumps between panels, with doors shut and open.
- The picture follows the car. It does not look like a flat image pasted on.

## Closing

Say what is in the preview or the game, what the tests gave, and what nobody has seen in the game or measured. Price, rarity and how skins are earned are the player's decisions: do not invent them. No commit unless asked.
