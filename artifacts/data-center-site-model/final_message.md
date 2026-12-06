I've written `submission/model.ifc` (IFC4 STEP). By my own checks the design meets all binding requirements in both the Phase-1-only state and at full build-out. There was no oracle and no IFC library here, so nothing was graded or run through ifcopenshell. Instead I wrote a strict STEP reader of my own, re-read the delivered file with it, rebuilt the model from the file and re-ran all 197 checks: all pass, and the file matches the design exactly.

Deliverable: `/app/files/frontier__DCBim__p6_002/submission/model.ifc` (11,225 bytes; the starting stub is backed up in `/tmp/work`)

**Layout** (metres; site 320 × 280; road entrance on the south frontage)

| Building | Phase | Footprint (x by y) | Height / storeys |
|---|---|---|---|
| DH_P1 data hall | 1 | 90–170 by 19–77 (4,640 m²) | 9.6 m / 2, GFA 9,280 |
| DH_P2 data hall (northern area) | 2 | 95–172 by 192–252 (4,620 m²) | 9.6 m / 2, GFA 9,240 |
| SUB substation | 1 | 192–300 by 172–185 (1,404 m²) | 5.4 m / 1 |
| GEN generator yard | 1 | 272–297 by 238–260 (550 m²) | 3.5 m / 1 |
| CTP cooling plant | 1 | 200–240 by 238–260 (880 m²) | 4.5 m / 1 |
| BRM berm | 1 | 186–193 by 189–261.5 (507.5 m²) | 5.4 m |
| RET retention basin | 1 | 190–290 by 19–43 (2,400 m²) | 0, built below grade |

- **Road:** one 7 m road, Phase 1. It enters at (180, 0), runs north through the corridor between the wetlands, then east along y = 266. Total length 371 m.
- **Medium-voltage lines:**
  - Utility feed (Phase 1) from the power entry point (320, 195) to the substation.
  - Data-hall-1 feed (Phase 1), allowed to cross the eastern wetland.
  - Data-hall-2 feed (Phase 2).
  - Each line ends 0.9–1.0 m from the structure it serves and touches no footprint. All three meet within 2 m of each other at the substation.
- **Screening:** the long substation shields the generator yard and cooling plant from R2 to the south. The berm shields them from R1 to the west. Both are Phase 1, so Phase 1 does not rely on the second hall.

**Results against the brief** (Phase 1 / full build-out)

- **Noise (5.1, limit 42.35 dB):** R1 36.6 / 37.1 dB; R2 38.4 / 38.4 dB. If only the generator yard's barrier were credited it would still be 42.0 dB.
- **Generator screening (5.2, A.2):** none of 2,646 sight lines per receptor reaches the yard; screens clear each line by at least 2.3 m.
- **Cost caps:**
  - Phase 1 (7.1): 192.7 + 0.3 × 371 = 304.0, against 314.
  - Total (6.4): 337.3 + 0.3 × 371 = 448.6, against 473 (reference cost is 454.7).
- **Cable length vs distance served (6.2):** 192.7 m of cable against the longest centroid-to-centroid distance of 174.6 m.
- **Generator separation (Schedule B, 28 m):** nearest occupied building is the cooling plant at 32 m.
- **Fire access (Schedule C, 18 m):** every building is 4.5–12 m from the road centreline.
- **Setbacks (2.3, 18 m):** 19–28 m. The basin and berm are also kept inside 18 m even though they are exempt.
- **Wetlands (8 m):** buildings are at least 12 m away; the road is 20 m away.
- **Site coverage (2.5):** 13.5% against 15.1%.
- **Stormwater (4.2):** basin is 2,400 m² against 1,803 m² required, counting the berm as hard surface to be safe.
- **Heights and floor areas:** both halls have 2 storeys at 4.8 m floor-to-floor, so floor area exceeds 7,200 m². Tallest building is 9.6 m, under 13.8 m.

**Decisions and assumptions**
- **Clauses treated as not applying:** 2.1, 2.4, 4.3, 4.5, 6.1, 7.2, 8.2, and the Schedule B classes H-2 and H-3. None of the conditions they depend on exists on this site.
- **Two halls in total:** I read the Phase-2 hall's program count of 2 as the total at full build-out, matching "two data halls" in the brief.
- **Building IDs:** each building uses its program ID (DH_P1, DH_P2, SUB and so on), and the power entry point is the node "POI" in the connectivity graph.
- **Following the example file:** every building has storeys and a floor-area value consistent with its footprint.
- **Departures from the example file:**
  - Footprints use the polyline form the contract text names; the example's closing point creates a zero-length edge.
  - The network data is stored as text, as the contract specifies, rather than as a label.

**Remaining risks**
- Clause 6.2 says total cable length must be at least the longest distance served, and I built to that. If the grader instead required each line to be at least the centroid-to-centroid distance of what it connects, this design fails that check. Meeting it would not fit within the Phase-1 cap of 314 with this layout.
- I could not tessellate the solids with the grader's software here. The file uses the same conventions as the example, so this should be low risk.

Scratch work and the checking scripts are in `/tmp/work`; `checklist.md` there traces every requirement to its clause.