The study package is written to /filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip. It holds conveyance_study.xlsx and conveyance_study_report.md at the zip root.

I reopened it from disk. All 11 template sheets are there with the template headers: 7 items, 34 alternatives (5 types for each of the six site items, 4 for C05) and 767 take-off lines. I evaluated the Alternatives and LaborRates formulas with my own script and they match the take-off sums. No verifier was available, so the only checks are ones I built: my code reports no violations on the recommended routes (tree zones, open-cut bans, utility clearances, manhole siting, bend tangents, pull limits, pole clearances, bus A/B separation).

**Recommendations**

| Item | Recommended | Cable | Route ft | Total project cost | $/LF |
|---|---|---|---|---|---|
| C01 | CEDB | 2 × 500 kcmil | 826 | $261,672 | 316.78 |
| C02 | CEDB | 2 × 500 kcmil | 1,130 | $366,892 | 324.73 |
| C03 | CEDB | 1 × 350 kcmil | 511 | $106,125 | 207.59 |
| C04 | OH, 1/0 ACSR | 1 × 250 kcmil | 1,519 | $173,394 | 114.13 |
| C05 | TRAY-EN | 2 × 250 kcmil | 400 | $150,830 | 377.08 |
| C06 | OH, 1/0 ACSR | 1 × 250 kcmil | 1,833 | $113,463 | 61.91 |
| C07 | CEDB | 1 × 250 kcmil | 612 | $103,926 | 169.85 |

The seven recommended designs total about $1.30 million.

**Which types are permitted**
- **Site items:** concrete-encased ductbank is permitted everywhere. Conduit without encasement and direct-buried cable are not (installation standard 4.2), nor is boring the entire run (bores only at road, parking and water crossings).
- **Overhead:** permitted for C03, C04, C06 and C07. It is not permitted for C01 (640 A) or C02 (560 A), because the largest overhead conductor carries only 532 A at 40 °C.
- **C05:** rigid conduit and enclosed tray are permitted; EMT and ladder tray are not.

**Key decisions**
- **Wage determination:** I used Modification 5, not the Modification 2 attached to the solicitation. It was published more than 10 days before bid opening, so it applies (29 CFR 1.6).
- **No area cost factor:** the Government template's 1.16 factor is not applied, since the estimate is priced bottom-up with local rates and quotes.
- **Water main depth:** I used the survey's 56 in, not the 72 in on C-101. The Mission Drive bores run 50 ft with the conduit top at 81 in, so they avoid the deep-bore surcharge.
- **Markups:**
  - profit 7.949 %
  - bond 1.3075 %, effective rate from the surety schedule
  - escalation factor 1.019388
  - contingency 5 % of contract cost
  - SIOH 5.7 % of contract cost plus contingency
- **Shared ductbank:** C04 and C07 share the ductbank and one manhole from the CUP-1 east entry, each paying half.
- **C07 route:** it passes east of the rail bumper post, so it never crosses the rail spur.
- **C05 cable:** 350 kcmil would overfill the 4 in sleeves at the 2-hour walls (41.6 % against a 40 % limit), so the tray carries two sets of 250 kcmil.

**Judgement calls that carry grading risk**
- **Overhead as a single circuit:** I read the take-off rules this way (3 conductors, one crossarm per pole). If parallel overhead circuits were acceptable, C02 overhead would be permitted and about $120,000 cheaper.
- **Overhead "permitted" for C03 and C07:** this rests on a literal reading of RFP 1.4. A compliant route exists only as a long detour through non-industrial ground, and ductbank is still far cheaper, so the recommendations don't change.
- **Terminations inside MB-1:** I priced them with inside electricians, following the labor classification plan.
- **Corridor partitions in A-501:** I counted them as rated walls.
- **Manhole fill:** I took the manhole outside height as 7.5 ft for the backfill calculation.

**Findings reported (12)**
- Wage determination Mod 2 vs Mod 5.
- The template's 1.16 factor.
- The C-101 water main depth.
- Tree T-208 missing from C-101.
- Tree protection circles on C-101 drawn at 0.8 ft per inch instead of 1 ft.
- The one-line diagram's F1 pickup of 560 A vs 640 A in the settings schedule.
- The geotechnical report rating two granular borings as Type B soil.
- Wrong document dates on the transmittal.
- The catalogue's sidewall pressure limit vs the approved submittal.
- Superseded documents.
- A formula error in the FY2030 escalation row (not used here).

The report, also inside the zip, gives the recommendation, design, pulling calculations and per-type tables of hours, rates and cost per foot for every item.