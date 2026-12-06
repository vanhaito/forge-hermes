I've written the submission to `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`; it holds the five required files at the top level. The package covers all 32 circuits and its installed cost is **$151,389.31** (material $97,102.88, labour $54,286.43). My own end-to-end checker re-read the files from the zip and found no violations, and the CSV, DXF, calc book, design basis and register all agree with each other. Nothing could be checked against the real grader, so these are self-checks only.

**The five files**
- `wire_schedule.csv`: 32 rows with exactly the 27 required columns. Every row names the requirement that set its size.
- `E-621_wire_schedule.dxf`: title block (P-4210, E-621), one text line per circuit in CSV column order starting with the circuit ID, plus notes and an abbreviation list.
- `calc_book.xlsx`: `front_sheet` (45 parameters with source and clause, including the rejected 0.95 native-soil value in its own row), `duct_assignment` (11 rows) and `cost_ledger` (material and labour on every line, a 6 % quantity-break line, last row `Total`).
- `design_basis.md`: opens with the required JSON block, followed by the narrative.
- `constraint_register.xlsx`: 174 rows, one requirement each, with circuits listed explicitly in `applies_to`.

**Key design values**
- **Codes of record:** NFPA 70 2023 and IBC 2024, adopted by UFC 1-200-01 (Change 4). Where documents differ, the most restrictive requirement governs.
- **Environment:**
  - Outdoor design dry-bulb is 42 °C (106.8 °F rounded up) and the roof is 46 °C.
  - Earth ambient is 27.45 °C.
  - Soil resistivity is 0.60 K·m/W, the thermal backfill.
  - Concrete is 0.55 K·m/W, solar is 1030 W/m², load factor 100 %.
- **Lengths:** drawn routing plus the riser rise plus 8 ft at each end, rounded up.
- **Voltage drop:** counted from the T-1 secondary lugs; limits are 3 % for feeder chains, 3 % per branch circuit and 5 % total. The count does not restart at the 480–208 V transformers, so all 18 branch circuits plus 6 equipment feeders inherit the upstream drop.
  - Feeder chains spend 1.04 % (MSB-1), 2.58 % (MCC-1), 1.41 % (DP-2), 2.75 % (LP-1), 2.58 % (DP-3) and 2.78 % (ATS-1).
  - The worst total at a load is 4.93 % (B-17). The fire pump is 1.34 % running and 2.71 % at locked rotor.
- **Service entrance (SE-1):** sized to the 2000 A switchboard bus, not the 1600 A breaker. It is 6 sets of 500 kcmil copper with a 4/0 grounding conductor in each duct, carrying 2089 A. Aluminium can't reach 2000 A in six ducts once the ducts heat each other.
- **Service duct bank:** 10 of its ducts are usable (2 are reserved); F-10 takes 2, so 8 were available to the service.
  - Assignment: SE-1 in D1, D2, D5, D6, D9, D10; F-10 in D4, D8; D3 and D7 left empty as a buffer. F-05 uses E1–E3 in the second bank.
  - Mutual heating reaches 31.1 K, which pushes both circuits below their termination limits.
- **Roof tray:** 18 current-carrying conductors with a 1.90 grouping factor; conductor diameters total 10.40 in against a 16.2 in limit.
- **Aluminium** is used on F-01, F-02, F-04, F-05, F-07, F-08, F-09, F-10, F-12 and F-13. Everything #6 and smaller, and all grounding conductors, are copper.
- **Standard sizes above #1:** four sizes (4/0, 300, 500, 600 kcmil), which also stays within five if copper and aluminium of the same size count separately.
- **Quantity break:** 41,136 ft of conductor installed, above the 38,000 ft threshold, so the 6 % deduction applies.

**Judgement calls you should know about**
- **F-10 has a thin margin:** 604.5 A against 600 A (0.7 %) in the duct bank. It still passes with the plausible alternative calculation details I tried, and copper would add about $3.6k for 7 % margin. If you'd rather have the margin, that is the one change I'd make.
- **SE-1 at 125 % of load:** I sized it to the 2000 A bus as the standard directs. If a reviewer instead applies 125 % of the 1732 A connected load (2165 A), the 2089 A selection fails.
- **15 % spare capacity:** I read it as already covered by the equipment bus ratings. F-02 and F-05 also carry the spare-inflated current at a cost of $316. F-01 and F-10 do not.
- **Service voltage-drop load:** I used the 1600 A breaker rating, which the standard explicitly allows and which is stated on the schedule. Using the 2000 A bus instead would cost about $20k.
- **Grounding conductors are conservative:** where upsizing applies, each was rounded up so it works with both the vendor's and the price list's circular-mil values. B-08's comes out #4, larger than its #8 phase conductors. That is allowed, but it may look odd on review.
- **Neutrals and motor currents:** neutrals aren't scheduled, since all in-scope single-phase circuits are 208 V two-wire. KEF-1 and CMP-1 use the motor schedule's currents (14.2 A and 34.6 A), not the code tables; CMP-1's #6 terminal limit only works with the scheduled value.