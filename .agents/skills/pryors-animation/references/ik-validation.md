# Interaction trace validation

From the project root with Python and NumPy, run:

```powershell
python -B .agents/skills/pryors-animation/scripts/test_interaction_trace.py
python -B .agents/skills/pryors-animation/scripts/interaction_trace.py output/<run>/probe.json
```

Supply one continuous [local probe](interaction-paths.md) per JSON file. Keep the case, probe, source frame mapping and budget rationale with the report. Use the action's geometry and a matched baseline to set limits before testing. These synthetic values only demonstrate the format.

```json
{
  "opening": [3, 2, 1, 0.5, 3],
  "limits": {"path_cm": 0.3, "ik_cm": 1, "speed_cm_s": 5, "accel_cm_s2": 30},
  "frames": [
    {"t":0,   "base":[0,0,4],  "actual":[0,0,4],  "goal":[0,0,4]},
    {"t":0.2, "base":[0,0,-4], "actual":[0,0,-4], "goal":[0,0,-4]},
    {"t":0.4, "base":[0,0,4],  "actual":[0,0,4],  "goal":[0,0,4]}
  ]
}
```

- Use strictly increasing seconds and XYZ cm. Capture every sample before IK and after the final blend at the same instant. For a verified unsolved clip use identical base and actual. Missing pre-solve data leaves correction unverified. Path error compares actual to goal. IK displacement compares actual to base. Speed and acceleration measure changes of that correction vector in target space using interval and midpoint times.
- For arm solves export these additional nonnegative scalars on every row with matching limits where applicable. Use `wrist_deg` for shortest pre/post wrist rotation, `elbow_cm` for elbow displacement, `reach_ratio` for shoulder-to-wrist distance divided by summed segment lengths and `orientation_deg` for final angular error against the goal. Record absent channels as unverified. Check absolute joint ranges separately.
- Optional `opening` specifies rectangular half-width, half-height, full rim thickness, probe radius and required centre depth in cm for one complete in/out cycle. The checker clips linear segments to a slab expanded by radius and shrinks both lateral clearances by radius. This conservative box approximation can flag near corners. Depth and rim excess must be zero. Omit for one-way travel and use a separate geometry check for those crossings. A path budget alone cannot certify clearance.
- Exit 0 means supplied checks passed, 1 means a limit failed, 2 means invalid input. Each metric gives peak, limit, worst index and first failing index (zero-based, null on success). Segment and derivative indices refer to the ending sample. A depth miss points to the deepest sample. Inspect the first failure and its neighbours before adjusting the base, layer order or weights.

Apply the [validation matrix](validation.md). Compare rest, torso lean and twist, independent target motion, compatible bodies, interruptions and recovery. Capture multiple consecutive cycles including seams as one continuous trace without opening checks, then check each complete passage separately. Compare the same phase across cycles for accumulated drift. Include blends and both shoulders. Repeat with correction disabled under matched conditions. Preserve existing mesh, anatomy, weapon, network and Unreal validation. This offline tool reads supplied traces only.
