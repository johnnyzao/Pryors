# Inventory

What the hands do in the inventory, approved by the player on 30 December 2026. Twenty gestures and 54 recordings, all in stereo, only for the player who does them. The files are `Inventory_Inv_*.wav` in the [stereo bank](../Stereo/README.md) and the packages are in `/Game/Pryors/Audio/Inventory`.

| Bank | Takes | Heard when |
|---|---|---|
| `Inv_Open`, `Inv_Close` | 3 each | The inventory opens and closes |
| `Inv_Grab` | 3 | An object starts to follow the pointer |
| `Inv_Weapon`, `Inv_Notes`, `Inv_Jewel`, `Inv_Gold`, `Inv_Pills`, `Inv_Cloth` | 3 each | An object of that kind is let go in a cell |
| `Inv_Drop` | 3 | Any other object is let go in a cell |
| `Inv_Swap` | 3 | Two objects trade places |
| `Inv_Pass` | 3 | An object changes place with one click |
| `Inv_Split` | 3 | A stack is split |
| `Inv_Card` | 3 | The card of an object opens with the right button |
| `Inv_Discard` | 3 | An object is thrown away |
| `Inv_Refused` | 1 | It does not fit |
| `Inv_LongGun`, `Inv_Pistol`, `Inv_VestOn`, `Inv_VestOff` | 2 each | A weapon or a vest is put on, or the vest comes off |

`InventoryCue`, `DropCue` and `WearCue` are in [PryorsFieldInventoryInput.cpp](../../../../Source/Pryors/UI/PryorsFieldInventoryInput.cpp). The gain is 0.2 and the same recording never plays twice in a row. The set keeps its own balance: only one offset was applied to bring the drop to the level of the old click.

## Change

After changing a file, run `Tools/Audio/import_stereo.py` with `-StereoPrefix=Inventory_`, update the hashes in the [inventory of sounds](../../../../Docs/Identity/Audio-Inventory.csv) and run `python Tests/test_stereo_audio.py`.

## Provenance

Montages of 30 December 2026, cut from small contacts of three free libraries (Kenney and Chequered Ink, both CC0, and a pill bottle by DiTroia, free for any use) and from the project's own ElevenLabs takes. No sample of another game was used.
