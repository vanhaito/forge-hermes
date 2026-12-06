I've issued the superseding memo. It reverses the countersigned v1: Screen D passes, and the disposition is to advance without a study agreement.

The deliverable is /filesystem/exports/Bramwick_Commons_Screen_Memo.docx (11 pages). I built it with code, reopened it from disk and checked the content. It is numbered IS-BRAM-2025-07-14, v2, dated 07/14/2025.

Findings and calls:

1. **v1's minimum-load basis is wrong.** v1's 1.1 MW is the absolute minimum. On the AMI record it matches one 15-minute reading of 1,100 kW at 03:45 on Sunday 03/23/2025, an overnight interval. SRP-3 Rev 3 §4 says the absolute overnight minimum shall not be used. v1 also used partial months (06/24/2024–06/24/2025) and a 60-minute cadence, and gave no interval count or application number. At 60 minutes no value on the record falls below 2,025 kW, so v1's 1.1 MW can't be reproduced at its own stated cadence.

2. **Screen D recomputed as §4 requires:**
   - Data window: 07/01/2024–06/30/2025, the most recent 12 complete calendar months. All 35,040 intervals are present, with no gaps or bad values.
   - Intervals evaluated: 8,760 (15-minute intervals starting 10:00 through 15:45).
   - Exclusions: none. No outage, load transfer or switching on ALN-214 is recorded.
   - Daytime minimum: 2,400 kW (2.4 MW), interval starting 11:30 on Wednesday 02/12/2025.
   - Result: **PASS.** 1.8 MW ≤ 2.4 MW, a margin of 600 kW. No daytime interval in the 12 months fell below 1,800 kW.

3. **The call holds under every alternative I tested:**
   - Dropping the isolated 2,400 kW reading gives 2,418 kW.
   - Including intervals that start at 16:00 gives 2,400 kW.
   - Shifting the window one hour for daylight saving gives 2,400 kW.

4. **v1 (IS-BRAM-2025-06-25) is superseded in full.** §4 requires this when the recomputed value disagrees, and the procedure makes no exception for a countersigned memo. The memo includes the exact cross-reference text to add to v1's cover. I did not change v1 itself.

5. **Disposition: advance without study agreement.** Screen D was the only failed screen on record. This means:
   - Don't send the Study Agreement package, or withdraw it in writing if it has gone out.
   - Clear the failed-screen flag on ALN-214.
   - Release the hold on the application.
   - Notify the applicant in writing.

   Passing the screens doesn't approve interconnection. The usual 1–5 MW conditions still apply: a utility-owned recloser at the point of interconnection, a utility RTU with SCADA telemetry, and no permission to operate without live telemetry.

6. **Filing deadline:** five business days after 07/14/2025, so 07/21/2025.

Assumptions and open items:
- **Application number:** v1 doesn't give one, and Bramwick isn't in the 07/14/2025 active or on-hold queue exports. Those exports are incomplete (ten numbers on the abnormality hold list appear in neither), and no withdrawal notice is logged for Bramwick. I treated this as a gap in the exports, and the memo asks the DER Program Office to confirm the number and fix the export.
- **Screens A, B, C and E:** I did not re-evaluate them. v1 recorded Screen D as the only failure, and nothing in the 07/14/2025 records shows another one.
- **Capacity:** the 1.8 MW figure comes from v1; the application form itself wasn't in the files.
- **Signature:** I signed as "Reviewing Engineer of record, P.E." rather than putting a staff member's name on it. Meera Vellanki's acknowledgment of the supersession is listed as a routing step, not signed.
- **Records actions not done:** filing the memo, flagging v1 and notifying the applicant are listed in the memo as actions for Interconnection Studies and the DER Program Office; I did not carry them out.