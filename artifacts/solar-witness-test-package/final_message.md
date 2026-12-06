I've filed the package, logged three witness-test scheduling items on the case, recorded the batch determination there and closed the case. Three of the five arrays still in the batch need a witness test. Only Marden Falls can go to the System Operations Center (SOC) for release, and only after Standards Engineering signs its waiver.

The most important finding is Lockmere Middle. Its checklist shows four Torvane TE-180K inverters, which are on the current Certified Equipment List (CEL-2025-Q2). But a note from Evan Solberg on the commissioning wiki says the unit was replaced on site with a Selvix SV-720 after the checklist was submitted. The SV-720 is not on the current list, so Lockmere needs a witness test, even though its telemetry has been live since 06/17/2025.

Which arrays are in scope on 07/14/2025
- In: Cravenwood High, Darnwick Elementary, Holcott Library, Lockmere Middle, Marden Falls WRF. All are over 500 kW, so the witness-test procedure (ENG-PRC-014) applies.
- Out: Tresbay Community Center. The case record says it withdrew on 07/09/2025. That takes it out of this batch only; it doesn't close its application.

Carriage call for the inverter actually installed (CEL-2025-Q2, the edition in force on 07/14/2025)

| Array | Installed inverter | Call | Witness test |
|---|---|---|---|
| Cravenwood High | Solmery SM-215K-3P | Carried (list row 6) | Not needed; waiver goes to Standards Engineering |
| Darnwick Elementary | Arvexa PV-750 | Not carried; never on any edition | Required (scheduling item #47) |
| Holcott Library | Selvix SV-720 | Not carried; only on the superseded CEL-2024-Q4 | Required (#48) |
| Lockmere Middle | Selvix SV-720 (substituted) | Not carried | Required (#49) |
| Marden Falls WRF | Solmery SM-245K-3P | Carried (list row 7) | Not needed; waiver goes to Standards Engineering |

Being on the list only makes an array eligible for a waiver. No waiver is granted or denied anywhere in the package.

The witness-test package (Darnwick, Holcott, Lockmere)
- **Tests:** these follow ENG-PRC-014 §4.2, per IEEE 1547.1:
  - trip tests on the voltage and frequency protection, checked against the approved settings sheet, with a reconnect check after each trip;
  - an anti-islanding test, which must trip within 2 seconds;
  - checks that the ride-through settings are loaded and active.
  Lockmere's tests run through the DER breaker. Its June results came from the removed inverters and don't count.
- **Who:** the customer or its commissioning agent performs the tests and supplies the test plan, calibrated instruments and operators. An Alleniom witness engineer observes, records each result and signs the test record. The commissioning coordinator schedules at the earliest date both sides can make.
- **On file first:**
  - the checklist re-marked "witness test required";
  - the inverter's datasheet and certificate of conformance or factory test report;
  - a settings sheet issued by Distribution Protection Engineering;
  - the customer's test plan, accepted by the witness engineer;
  - instrument calibration certificates and named test personnel;
  - written scheduling confirmation.
- **Extra prerequisites:** Lockmere also needs a corrected checklist and an interconnection agreement change order for the substitution. Holcott needs its rating confirmed: the checklist says 510 kW but the SV-720 is rated 720 kW.

Arrays the SOC can be asked to release
- **Marden Falls WRF only:** its telemetry is live. It still needs Standards Engineering's signed waiver, which wasn't on file on 07/14/2025, so strictly nothing can be released that day.
- **Not releasable:**
  - Cravenwood: its remote terminal unit (RTU) isn't installed, so there's no live telemetry.
  - Lockmere: witness test still required.
  - Darnwick and Holcott: witness test required and no RTU yet.

Case tracking
- Scheduling items #47 (Darnwick), #48 (Holcott) and #49 (Lockmere) are linked to case #45. They're assigned to Evan Solberg as case owner, targeted at 08/15/2025, and left open.
- The project's workflow wouldn't let me move them to "To be scheduled", so they show as "New".
- I added the batch determination as a comment on #45, confirmed the three items match the three non-carried arrays in the package, and closed #45.

Assumptions and open items
- I took the installed inverter at Lockmere from Standards Engineering's wiki note rather than the checklist, because it is newer and describes what is actually on site.
- ENG-PRC-014 points to "DIS-01 Rev 4 §6" for the ride-through checks, but that section covers telemetry. Until Standards Engineering says otherwise, I used the settings sheet and IEEE 1547-2018 Category II as the pass/fail reference.
- Lockmere's June frequency trip settings (2.0-second clearing) fall outside the IEEE 1547-2018 adjustment ranges. Distribution Protection Engineering should confirm the settings for the new inverter before the test.
- The next list edition (CEL-2025-Q3) is planned for 07/31/2025. If it takes effect before Standards Engineering signs anything, every array has to be checked again.
- The Darnwick, Holcott and Marden Falls checklists carry no application ID, which the League response needs.
- Cravenwood, Darnwick and Holcott are waiting on RTUs but aren't on the equipment-allocation register (DER-EQP-COMPL).
- The package gives no test or energization dates, because nothing in the record supports any.

Files (I also saved a copy of the package in the local mirror of that folder):
- /DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx (in the document store)