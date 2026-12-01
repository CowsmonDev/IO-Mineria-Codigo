---
trigger: always_on
---

# Analysis Reference Date (`2025-08-26`)

- Adopted working date (decided 2026-11-19): `2025-08-26` (code default `REFERENCE_DATE` was updated accordingly).
- Running `prepare_input(analysis_date="2025-08-26")` with hierarchical clustering (Ward, `h=35`) reproduces the published Clementi-Salias PDF section 4.3 cluster profiles to two decimals: C1 (`n=98`, T 4339, 93.8% dropout), C4 (T 2484, 11.4%), C7 (T 1442, 0%), silhouette `0.407` vs published `0.40`. Only the PDF's silhouette-plot group sizes (`103/425/121/337/650/59/892`) differ.
- At `2025-08-26`, K-Means (`k=7`) maps nearly one-to-one onto hierarchical groups, and `J3` is the group that splits.
- Why `2026-10-01` was superseded: at `2026-10-01`, `deserto` becomes `1` for 2,513 of 2,587 students (days-since-last-final grows while the data window is fixed), causing the published 0%-dropout profile to drift to 100%. October records at `2026-10-01` are kept only as historical antecedents; earlier docs (`verificacion-fechas-r-python.md`, `criterios-del-trabajo.md`) that state reproducing the publication date is out of scope predate this finding.
- Raw data cutoff (found 2026-11-24): raw records run through `2024-08-20` (9,302 finals and 8,113 course records in 2024), not 2023. The analysis date only changes `deserto` because uniform shifts in day features are removed by standardization. Dropouts by date: `1,144` (`2023-12-31`), `1,262` (`2024-08-20`), `1,579` (`2025-08-26`). At `2024-08-20`, hierarchical sizes are `103/425/122/339/908/59/631` (close to the PDF silhouette-plot sizes). Sensitivity runs live in `output/date-2023-12-31` and `output/date-2024-08-20`.
