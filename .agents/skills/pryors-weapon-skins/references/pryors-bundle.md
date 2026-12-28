# PRYORS Bundle · full-wrap study

The player approved the second pass on 27 December 2026. The Mulligan's broken cell wall, running ink and full wordmark were requested for this set. Reuse the coverage method on other projects. The motif and branding remain specific to this commission.

The first pass covered the body, stock, handguard and magazine on most weapons. All 12 models with a separate grip zone had zero grip coverage. They looked unfinished from the bench even though their material bindings, UVs and normal maps passed. The R-880 has a wrist on the stock instead. The approved pass carries the pattern over the visible furniture and outer shells and retains the underlying material response.

## Plan coverage per model

Read the exact zone texture and the chart names in the approved base. Identify the visible parts in both profiles. Match each chart prefix up to the first slash exactly. One zone can hold several surfaces, and a single chart can span several zones. The [approved chart selection](pryors-charts.json) lists the additions to the first pass, without replacing the original masks.

| Model | Coverage to check |
| --- | --- |
| AWX | Only the grip pixels of the shared chassis need the second pass. Keep the scope glass and dials clear while painting the tube and mounts. |
| KA-47 and R-880 | Cover the receiver panels. Retain the ejection opening, bolt, fasteners, safety and trigger. Check the stock wrist on the R-880. |
| R-38 and Desert Hawk | Protect the inset screw inside the grip texture. Its head shares the chart with the grip. Preserve the checkering and wood grain. |
| T-45 | Check the rear grip and separate front grip. Selecting only the grip zone misses the front one. |
| G-200 | The feed pouch is the magazine. Carry paint across case, flap and straps. Retain the weave, folds and separate metal buckle. |
| LB-6 and MX7 | Paint the outside of the sight. Keep the lens, adjustment controls and openings clear. The LB-6 lettering sits on the flat stock because receiver ribs cut through it. |
| MK4-A, PX9-S, GR-12 and VX-9 | Follow the grip to its heel. Check frame, grip panels, stippling, magazine base and trigger guard individually. Keep the GR-12 moving handle and drum hardware clear. |

## Apply and verify

1. Freeze the first approved surfaces. Project from the two sides in weapon coordinates. Keep the existing scale at joins and avoid reversing letters. Use the complete approved logo only where requested.
2. Limit additions to bare texels in the selected zones and charts. Preserve the normal maps, ORM red channel, high-frequency surface detail, wear, dirt and roughness variation. Paint is nonmetallic. Restrict new edge padding to empty texels adjacent to the added coverage.
3. Count changed texels per intended part and check that previously approved surfaces and hardware are unchanged. Resolve a zero count by inspecting the chart and its visibility. A dark patch may already be part of the drawing.
4. Compare the original with both painted profiles in Blender and Unreal SM5. Check at hand distance, under grazing light and on the split reload parts. Inspect all four levels. Verify the actual model loaded in the Collection after exporting again. Toggle Original and PRYORS and reselect the model.

Approved comparisons in Unreal Development SM5 show [pistols and MX7](pryors-1.png), [rifles and R-880](pryors-2.png) and [drum, pouch and foregrip examples](pryors-3.png).
