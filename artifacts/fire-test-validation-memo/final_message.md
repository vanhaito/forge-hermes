Marguerite,

The memo is done: /app/files/output/CFDME-2025-041_E119_validation_memo_revA.docx (13 pages, addressed to you from me). The short answer for Bianca is no. The companion run misses our acceptance criterion, so it cannot carry a validation claim in the report or in Ocotillo's launch materials. I didn't change anything else on the server.

Assembly: the run's geometry (OAS-WUI-01_revC) is the assembly Ironwood certified, for every parameter in its §1.2 table:
- 50 mm leaves, 205 mm open-air cavity, 305 mm overall.
- Continuous 9-gauge (3.8 mm) galvanized truss-type ties at 600 mm o.c., with 25 mm embedment in each leaf.
- Siliceous aggregate.

That rests on the dimensions agreeing across revC, the drawing (OAS-WA-305mm-DW rev A), Red Butte §2 and Ironwood §1.2. It does not rest on a shared identifier, because the drawing and the model use different IDs. The revC file doesn't record the aggregate, so that item rests on the drawing and the test report. The run used revC: the mesh was built 07:14–10:26 on 10/09, and revD (the parapet version) wasn't saved until 16:00 that day. Panel size isn't part of Ironwood's table, so it doesn't affect the finding.

Governing criterion and S: the single-point criterion governs. That is a 181 °C rise, i.e. 202.0 °C from the 21.0 °C starting temperature. The run crosses it at 131 min, so the S = 131 min in the §7 stub stands. The average limit (160.0 °C) is crossed at 176 min; the first sample past it is at 177 min, but the crossing is 176 min.

Rollup, in the order our procedure requires:
- S = 131 min, D = 118 min, E = +13 min, u_val = ±8.77 min (±9 min to whole minutes).
- D is the certified value from Red Butte report RBFMT-25-0918 §5.3.
- The criterion is 10 % of D = 11.8 min. E exceeds it by 1.2 min and exceeds u_val by 4.23 min. That makes it a real model error, not scatter.
- The error is non-conservative: the model says the wall lasts longer than the specimen did.
- The largest prediction that would have cleared is 129.8 min (129 min in whole minutes; 130 min fails).

Bianca's 129 min: not admissible as D under §6 of our procedure. There is no reissued Red Butte report, no calibration certificate for the TC-6 correction and no statement that it supersedes 118 min. Red Butte's own calibration record was in force on the test date. Her file also leaves the average criterion unchanged at 163 min, even though TC-6 is one of the nine thermocouples in that average.

The two comparisons:

| | Test | Run |
|---|---|---|
| Minutes between the two criteria | 45 min | 45 min |
| Governing point above the nine-point mean at governance | about 85 °C | 91 °C |

- **What they say:** both criteria are 13 min late and the tie hot spot stands out from the field by about the same amount. So the steel ties are represented properly; the whole unexposed face simply heats too slowly.
- **Where the rework belongs:** in the bulk heat transfer through the wall, not in the ties, the tie mesh or D:
  - the concrete property treatment (the reference values are constants, which Modeling Standard §3.5 doesn't allow in fire cases);
  - radiation and convection across the cavity;
  - heat loss from the unexposed face.
- **Exposed face ruled out:** the run holds the exposed face at the furnace curve itself (it matches the standard E119 curve to within 0.05 °C), so the shortfall is inside the wall.
- **Started? No.** There is no re-run, item 5 is still open, and the only case-setup record on file is the Dry Wash aerospace set-up. The only change order touching the model is CO-002, a mesh refinement on two wildfire cases.

Rest of Phase 1:
- No validation claim can go in the report until the companion case is reworked, re-run and rolled up again. I recommend rework; the §5 decision is yours.
- The six wildfire cases use the same through-wall treatment and inherit the bias, so they shouldn't be relied on until then.
- The 10/27 Red Butte window is a confirmatory E119 test, not a wildfire test. Draft §4.2 says otherwise and needs correcting.

Wildfire claim: this exercise establishes nothing about it, and even a passing E119 comparison wouldn't. Closing the gap would take:
- a certified, wildfire-relevant test of this assembly;
- the same test on a wood-frame wall, for the "better than wood-frame" part of the claim;
- a comparison reported as S, D, E and u_val under our procedure, with a statement of which exposure it covers.

That test is outside the SOW.

Effect on the rating: if 129 min were ever properly reissued, it would clear Ironwood's 120 min threshold for a 2-hour rating by 9 min (118 min misses it by 2 min). Only Red Butte (by reissuing its report) and Ironwood (by issuing a new certification) can act on that. We can't, and neither can Ocotillo.

Stamp language: "CFD thermal analysis only. Fire-resistance rating certified separately by others."

Checklist: the memo lets you close item 6. Closing it settles the reporting form, not the finding. Items 2, 3, 4, 5, 7 and 9 stay open, and item 10 stays open on those and your §5 decision; 1 and 8 are already closed. On item 7, the timestamps support revC, but two things don't reconcile: the file hash in the mesh log doesn't match revC as filed, and the wall dimensions in the mesh log aren't revC's.

Paragraph for Bianca (also §13 of the memo):

"Bianca, thank you for sending the revised burn figures. The straight answer is no: the companion simulation cannot be described as "validated against the certified test" in the launch materials. Against the certified Red Butte result (report RBFMT-25-0918: 118 min, single-point criterion), the simulation predicts 131 min, an error of +13 min. Our acceptance limit is 10 % of the certified value, 11.8 min, and the combined uncertainty of the comparison is ±9 min; the error exceeds both. We cannot use the 129 min figure: a correction applied after the test can replace the certified value only if Red Butte reissues its report (as RBFMT-25-0918-R1) with the calibration certificate and a statement that the new value supersedes 118 min. The certified rating also remains Ironwood's 1-hour rating, and only Red Butte (by reissuing) and Ironwood (by issuing a new certification) can change it, so a 2-hour figure is not supportable today. Finally, an E119 result describes performance in a standard furnace test, not in a wildfire, so it cannot support a wildfire or "better than wood-frame" claim either way. We will follow up separately on what this means for the Phase 1 schedule."

Assumptions and gaps:
- I used the firm default uncertainties, because no study supports project-specific values; the tabulation in the memo should be filed to the QA folder before publication.
- The results file has no run ID, so S is cited to the file itself.
- The companion run's own setup isn't on file, so the rework scope comes from the data rather than from its settings.
- The test's mean at governance is Red Butte's "approximately 96 °C", so the 85 °C figure is approximate.
- I read the drawing pixel by pixel because no image viewer was available, and cross-checked the key dimensions against rendered text.