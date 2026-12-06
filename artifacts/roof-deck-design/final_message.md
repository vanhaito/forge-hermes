I've swapped the submitted design for a slightly different zoning. It costs $16 more ($231,996 installed) but has more margin on the diaphragm checks. The new zip is at `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip`, all four files were regenerated, and my checks on the reopened files passed.

The new zoning has 3 zones and 14 rectangles, using 22 and 18 gage and 3 attachment patterns:

| Zone | Deck and fastening | Where | Area |
|---|---|---|---|
| Z01 | 22 ga, 36/9, 3 button punches per span | South edge between the grid A braced frames, west edge between the grid 1 frames, and a strip south of opening RO-1 | 4,896 sf |
| Z02 | 18 ga, 36/9, 5 screws per span | The four corners and the east strip next to the stiff grid 9 frames | 6,408 sf |
| Z03 | 18 ga, 36/7, 3 screws per span | Everything else, which is carrying drifts up to 104 psf or bordering an opening or the roof edge | 30,888 sf |

What changed against the limits (old design → new):

| Check | Old | New | Limit |
|---|---|---|---|
| Worst diaphragm shear, as a fraction of capacity | 0.92 (up to 0.95 with other ways of applying the torsion) | 0.87 (at most 0.88) | 1.0 |
| Collector force after doubling for overstrength | 50.4 kip | 49.0 kip | 58.0 kip |
| Chord force | 32.3 kip | 33.0 kip | 38.0 kip |
| Diaphragm deflection | 1.30 in | 1.30 in | 1.60 in |

- **Unchanged checks:** gravity (0.91 of capacity) and uplift (0.93) are the same. The diaphragm is still classed semi-rigid.
- **Governing scenario per zone:** these are now clear-cut except one exact tie. Z01 is governed by uplift (0.93 against 0.84 for anything else) and Z02 by the rooftop-unit drifts. Z03 ties exactly between the enclosure-drift and rooftop-unit-drift scenarios, both at 104.28 psf. I declared the enclosure-drift scenario (S02), which is what a first-highest pick would choose.
- **Search:** the other layouts I tried, with different fastening combinations and with unrestricted rectangle shapes, all came out between about $231,400 and $234,000. None of them was cheaper while keeping the same margins.

The design basis document now describes this zoning and reports these margins. The design-basis values, drift results, constraint register and the earlier judgement calls are unchanged. Those calls are: the conservative reading of drift at cell edges (about 4 %, roughly $9,000, of extra cost), cutting openings out of the zone rectangles, and seismic weight over the gross plan.

Files are in `output`:
- submission.zip
  - deck_design.xlsx
  - roof_deck_plan.dxf
  - constraint_register.xlsx
  - design_basis.md