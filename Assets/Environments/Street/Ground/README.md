# Outdoor grounds and kerb

Road, verge, lane, concrete, setts, ground of each plot, open land and granite kerb. Approved by the player on 25 December 2026. Imported as `Environments/Ground/M_Ground_*`, `MI_Ground_Lot0` to `3` and `SM_Kerb_A` to `D`.

- Flat pieces are the engine cube with nine numbers for each instance, in metres: centre, size, how far the ground beside creeps in at each side, and 1 when the piece joins another. See `FSite::Floor` and `PiercedFloor` in the drawing of the street.
- `T_LandMix` says where the open land is dry, bare or under trees. `masks.mjs` and `masks.py` make it, and `frame.json` keeps its frame, in metres of the street.
- The worn earth of the first plot is in its picture, so its paths are not drawn again.
- Import: `import_ground.py`. Safe to repeat.
