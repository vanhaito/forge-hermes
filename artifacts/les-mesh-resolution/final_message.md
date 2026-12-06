I've written the note: three pages, sent to Marguerite as a peer-review record for checklist item 4. Short version: item 4 cannot close on rev B. The report's plume resolution index of 7.5 is calculated on the wrong cell size, and on the right one our 5–10 band is not met. Nothing new was run; every figure comes from the files on the server dated through 10/09/2025.

**Where the index lands.** The report rests on the fine grid of the three-grid study. That grid refines the fire region two levels below the 0.5 m background, so the cells there are 0.125 m. The report divides by the 0.5 m background cell instead.
- **Plume length scale:** recomputed from the report's own inputs it is 3.74 m. The report prints 3.76 m, which is an arithmetic slip.
- **Index:** 3.74 m ÷ 0.125 m = 29.9 (30.1 with the printed 3.76 m). With site conditions it is 31.0.
- **Band:** not met. The index is well above 10, not below 5.
- **No existing grid is in band:** the fire region gives 15.0 on the coarse grid and 21.4 on the medium grid. Only the unrefined background cells land in the band.
- **Production mesh:** its own settings put the fire region at 0.125–0.25 m (index 15–31). The only run on it is a steady RANS (non-LES) solve, so it has no resolved-energy figure.

**What acceptance rests on.** QA Verification Standard rev 3 §5 accepts either the index in band (§5.1) or a resolved-energy fraction of at least 80 % (§5.2). With the band not met as written, acceptance rests on §5.2 alone: 84 % at one probe on one grid. The study file's "PASS on both criteria" is not supported. This needs two rulings from Marguerite:
- **R1:** does an index above 10 fail §5.1? The standard justifies the upper limit only by compute cost. An index of 31 means finer cells than the band asks for, not coarser. If she treats it as over-resolution, both criteria stand and R2 falls away. The note recommends this.
- **R2:** if the band stands as written, is §5.2 alone enough here? The standard expects both criteria for code-authority or life-safety work. This report backs public fire claims for occupied homes, and the client's counsel expects plaintiff's-expert scrutiny. If she rules it life-safety, item 4 needs a remesh and rerun.

**Where the 84 % was taken.** Not inside the region the reported index describes. The probe is on the plume axis 2.82 m above the source top, inside the 0.125 m fire-zone cells. The 7.5 describes the 0.5 m background cells, so the two figures don't describe the same cells. Two further gaps:
- The averaging window is not recorded. Averaged over 8–40 s it would cover about 28 puffing periods and pass the 10-period minimum; a snapshot at 40 s would not.
- The study does not record which of the six wind cases it ran.

**Ambient values.** They do not represent the site. The plume length scale used 1.204 kg/m³ and 293.15 K, which are sea-level 20 °C values. The site design ambient is 35–42 °C at about 750 m elevation (from the wind-load basis memo).
- Heat alone changes nothing, because density falls exactly as temperature rises.
- The lower pressure at elevation raises the length scale 3.6 %, to 3.88 m, and the index to 31.0. The verdict doesn't change.
- Putting in the site temperature while keeping 1.204 kg/m³ would move it the wrong way, to 3.64–3.67 m.

**Can item 4 close?** Not on rev B. Report §6 still offers the three-grid table as the evidence, the 7.5 uses the wrong cell, and the basis needs her ruling. What would settle it without new runs:
1. She records R1, and R2 if needed, against item 4.
2. Someone confirms from the existing fine-grid records that the 84 % is a time average over at least 10 puffing periods (11.5 s), which wind case was run, and the fire zone's dimensions. If the 84 % turns out to be a single-time value, item 4 can't close without at least new post-processing.
3. Rev C §6 states the basis in the body. That means the turbulence closure (no file on the server records it), cell count, 30.1 MW, 3.88 m, 0.125 m, 31.0 as above band, and 84 % with probe and window. The three-grid table moves to an appendix labelled "sensitivity study", and the 3.76 m / 7.5 / "PASS" entries are superseded.

If she holds the band as written and requires both criteria, no grid on file can close the item, and it becomes a scope and schedule decision.

The site pressure is my estimate: the met record has no pressure, so I used the U.S. Standard Atmosphere at the memo's "~750 m" (92.6 kPa). Anywhere from 600 to 800 m gives 3.85–3.89 m, so the conclusion holds either way.

The note has no issue date, only the record cut-off of 10/09/2025, and no signature block. I checked the layout only as extracted text, not visually.

File: /filesystem/CFDME-2025-041_resolution_note_revA.docx