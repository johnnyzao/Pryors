# Local interaction paths

Anchor a rigid frame to the visible opening at each sample. Put the origin at the rim centre, +Z outward and X/Y along its edges. For a deforming opening track the visible boundary and use a dedicated surface test. A parent socket may lag or miss deformation.

1. Define independent expected local positions and orientations against the action clock for approach, alignment, crossing, depth, release and clearance. Include the withdrawal path. Mark permitted contacts and side clearances.
2. For each probe transform world points with `local = transpose(R) * (world - origin)`, where R maps local axes to world. Use the same current reference for the pre-solve and final samples. Convert scale to cm first. Sample the expected path independently of the final pose.
3. Check palm, fingertips and extremities of the held object separately. Include changes in orientation and thickness. An offset grip requires converting the desired item transform back to the wrist before solving.
4. Run [trace validation](ik-validation.md) for each relevant probe and interval. For a released item check inbound motion and transfer separately from the empty hand's round trip. Inspect neighbouring frames and substeps against the visible geometry, especially for fast rotation, corners and curved paths. Keep [surface contact checks](contacts-ik.md) for sliding, separation and penetration.
