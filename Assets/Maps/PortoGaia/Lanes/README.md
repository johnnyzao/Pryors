# Porto side lanes

The survey fits short lengths of granite paving, kerbs, channels and capped
plinths along existing V3 walls. Each candidate has a continuous route
between the two mouths of the gap. It preserves the underlying slope and
the earlier gateway walls. The profiles cover different widths and grades.
Wide aprons have a central dropped section where length permits it.

On Rua das Flores, lots 450 and 451, the existing service bay interrupts
the opposite plinth. The raised strip returns to grade before the rear
gateway. There are three drain grates and no railings. The grates are the
only iron parts in the whole survey. Channels and grates are visual.
The stone surfaces and caps use blocking collision.

The approved study used the shared cube with the existing Porto granite,
bridge granite and painted iron materials. No new mesh or material is
required. See the [street reference](../../../../Docs/Identity/Reference/PortoStreets06.jpg)
and [facade study](../River/Facades/Street.png) for paving scale and wall rhythm.

## Reproduce the survey

Use desktop Python with NumPy and Shapely 2.2. Run before the editor pass.

    python -B Assets/Maps/PortoGaia/Lanes/plan_lanes.py --check
    python -B Assets/Maps/PortoGaia/Lanes/check_lanes.py

Omit `--check` to replace the compressed survey after reviewing the adjacent
plans. The planner uses metres. Saved positions, route samples and support
probes use centimetres. The cube dimensions are in metres, with angles
in degrees. The checks cover existing service bay clearances, solids,
surface heights, the nearest walk centreline and original grades.

## Install in the loaded level

Call `install_lanes.place(world)` once the other streets, forecourts,
shops and hillside links are present. Only actors tagged `PortoLanes`
are replaced. The caller owns the level save and reopen. Compare the
entire return value with `install_lanes.verify(world)` after reloading.
The accepted IDs in `output/porto-lanes/ids.json` correspond in order to
the native on-foot camera lines in `poses.txt`. Offline camera files list
all candidates until the installation writes the accepted subset.

The source contains 77 candidates. Report accepted totals separately.
Inspect both ends of Rua das Flores, the dumpster entry and exit, turns
at the retained gateway walls and the small changes of level at each
profile. Capsule sweeps do not establish camera or network behaviour.
