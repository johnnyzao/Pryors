# Movement 14

Footsteps on stone, crushed stone and earth, the grounds of the neighbourhood in My Base. Approved by the player on 25 December 2026; do not change unasked. Asphalt and concrete keep [Movement 13](../Movement13/README.md) Hard, and so does the open land.

180 local mono 16-bit clips at 48 kHz: six cues, three floors (Stone, Gravel and Earth) and ten takes, at about -20 dB with their natural level differences and the same backpack layer as Movement 13. Cues, gains, pitch and take rules are those of Movement 13. Equip and backpack have no takes of their own here.

| Floor | Where |
| --- | --- |
| Stone | pavement beside the road and round the turning circle, setts in a plot |
| Gravel | lanes to the gates, also where they cross the pavement |
| Earth | turf and earth paths inside a plot |

The road, concrete slabs, the inside of a house and the basement sound Hard. `PryorsNeighbourhoodSteps.cpp` picks the ground from the street plan. The three floors are loaded only in My Base.

## Redo

1. The sources and the mix are in `output/bairro/piso/sons/bank` (local only): `mix.py`, then `check.py`.
2. Import with Tools/Audio/import_support.py and `-PryorsMovement14`, update the hashes in the inventory and run `python Tests/test_movement14_audio.py`. With `-PryorsVerifySupport` it only verifies.

## Provenance

ElevenLabs sound effects, eleven_text_to_sound_v3, prompt influence 0.5, 6 s takes, Creator plan, 280 credits. Confirm the rights of the plan before commercial distribution.
