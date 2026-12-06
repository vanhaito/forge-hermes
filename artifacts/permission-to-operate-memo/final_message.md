I've drafted the memo and opened the work package. The answer to Lena is no: Permission to Operate cannot issue on 08/04/2025, and she should hold it.

**Why: the telemetry condition can't be met (TCS-02 §5).**
- **The RTU's power comes from behind the recloser.** The as-built equipment schedule (E-101 Rev C) shows the RTU on the POI pole fed only through a 5.5-hour UPS from the customer's own panel. That panel is fed from Corwyn's PV switchboard, so it is on the customer's side of the POI recloser.
- **The recloser stays open until Permission to Operate.** The ISA (§6.1) only allows it to be closed for the witness test, and the inverters can't keep the switchboard live with it open.
- **The RTU has been dark since the witness test.** The recloser was closed only from 08:10 to 15:35 on 07/08/2025. On the UPS alone, the RTU would have gone dark at about 21:05 that evening.
- **There is no way round it on 08/04/2025.** By then the recloser will have been open about 640 hours, so no telemetry could be live at the moment of issue. The ISA has no pre-PTO backfeed term, TCS-02 §5 has no interim provision, and the backlog-review directive rules out interim energization.
- **Lena's 07/08/2025 confirmation doesn't count.** It was given while the recloser was closed for the witness test and before Corwyn's 07/10 request. §5 needs the confirmation when PTO is requested and valid points at the moment of issue.
- **The per-inverter points have the same problem.** The inverters power their communications from their own ac output, so those points go stale whenever the recloser is open.
- **Lena can check this herself.** If the site is built as recorded, her SCADA display should show the Corwyn RTU points as communications-lost since the evening of 07/08.

**What has to be done before PTO, and by whom:**
1. **Corwyn Realty Partners, through Brantley Electric, at its cost:** re-feed the RTU from a supply that stays live with the recloser open. One option is a dedicated 120 V circuit from the office building, the way their monitoring cabinet is already fed. Keep at least 4 hours of UPS and document it.
2. **Corwyn, with Vexlar and SCADA/EMS Engineering:** make the per-inverter points valid with the recloser open. Nothing on the record yet solves this; the inverter data sheet shows no separate power input for the communications.
3. **Corwyn requests and DER Program Office Contracts consents:** a written change order. Capacity and point of interconnection don't change, so no withdrawal and reapplication is needed.
4. **Brantley Electric and the City of Wrenford:** permit coverage and an inspection of the new circuit before it is energized.
5. **SCADA/EMS Engineering (Marcus Deele):** specify the supply source, then re-verify the RTU on it with the recloser open.
6. **Commissioning (S. Rennick):** correct the checklist's telemetry line to "at the PTO request", file the records, and answer Corwyn's 07/10 letter in writing.
7. **SOC Shift Supervisor:** log the hold, and confirm §5 at the moment of issue with the recloser still open.

No new witness test is needed for the supply change.

**Can it be done before 08/04/2025?** Only if every party acts at once. There are 14 business days left (07/15 to 08/01), nothing on the record shows the work has started, and item 2 has no solution yet. The memo says the Office doesn't expect it and tells Lena to hold until the Office confirms in writing that items 1–6 are closed.

**Everything else is in order:**
- **ISA:** executed 09/12/2024, 700 kW, matching five 140 kW inverters as built.
- **Witness test:** passed on 07/08/2025 and signed by M. Halbrook, P.E.; I recomputed every trip time against its limit and all pass.
- **Inverter listing:** the Vexlar inverter is on the current Certified Equipment List, with a matching certificate of conformance.
- **City approval:** final approval given 07/02/2025.
- **Revenue meter:** set and tested on 07/08/2025.
- **Payments and holds:** no open payment, and the site is not on any hold or withdrawal list.

The memo also flags one check for the day of issue: the next equipment list edition is due 07/31/2025, so Commissioning should confirm the inverter is still listed. The four matters under separate review are listed as excluded and not reviewed.

**Assumptions to be aware of:**
- **The power finding rests on the as-built schedule.** If Lena's display shows the RTU still live, it has a supply the record doesn't show, and that would need documenting before the answer changes.
- **The UPS runtime can't be verified.** The schedule gives 5.5 hours but no load. On the only comparable data sheet on file, that equals about 25 W, or 4.4 hours at end of battery life.
- **No reviewing engineer is named on the record.** The memo has a blank signature block for the P.E.

**Work package:** #47 in DER Program Backlog Review, "Corwyn Office Complex PV (PXA-2023-0629): PTO requested for 08/04/2025 cannot issue - hold; RTU station supply depends on the POI recloser". It is a High-priority task, In progress, assigned to S. Rennick, running 07/14/2025 to 08/04/2025 (Corwyn's requested date, which the description says won't be met). Lena Kovalchuk and Marcus Deele are watchers. The description records the determination, both obstacles and the seven-item owner table including Corwyn's items. I read it back and it is the only Corwyn work package in the project.

Files are in /filesystem:
- Corwyn_PTO_Memo.docx (7 pages)