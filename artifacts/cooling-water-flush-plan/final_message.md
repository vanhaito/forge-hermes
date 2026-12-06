Those notifications are the leftover schedule searches finishing; none of them found a cheaper plan, so the package is unchanged. The last run ended at $42,537.50 before chemicals, worse than the $42,286.50 schedule the submission already uses. The submission still totals $48,980.52, and my checking script still finds no errors in it.

One of the notified runs, proc_4d06f2b3773a, exited with an error. Its first search completed and saved its result, which is the same cost as the schedule now in use. I stopped it during the next search when a bug was found, and later runs re-tried the configuration it never reached.

The deliverable is at:

/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip

**Main engineering decisions:**
- **Hydrostatic tests:** C3, C5, C6 and C7 are retested at 127.5 psig for 2 h, because their pressure charts are not on file.
- **Treatment:** all circuits use polysilicate, with tolyltriazole added where copper is present. The film is held 14 days, and each circuit keeps its passivation charge and is topped up at turnover.
- **Rinse water re-use:** six circuit-to-circuit rinse transfers (C5→C3→C4→C8→C2→C6→C7) plus trucking away C7's test water keep the sewer total at 498,604 gal. The cap is 500,000 gal.
- **Governing constraint:** that sewer cap binds for every circuit, with a margin of 0.002792.

**Cost breakdown:**

| Item | Cost |
|---|---|
| Skid rental | $8,320 |
| Crews (23 shifts) | $18,860 |
| Water | $5,287 |
| Effluent | $9,820 |
| Chemicals | $6,694 |
| **Total** | **$48,980.52** |

**Open judgement calls:**
- **Rinse water from copper and zinc circuits goes to sewer.** Only the spent cleaning solution from those circuits is trucked away. If the rinse water must also be trucked, cost rises by about $28,000.
- **Turnover fills run at reduced flow.** With the component bypasses removed, flushing flow would exceed the components' pressure-drop limits. I read the specification as requiring flushing velocity only during flush, cleaning and rinse.
- **Partial softening.** The closing part of each final rinse is drawn through the site softener. This keeps every circuit at or below 250 mg/L hardness within the softener's daily capacity.