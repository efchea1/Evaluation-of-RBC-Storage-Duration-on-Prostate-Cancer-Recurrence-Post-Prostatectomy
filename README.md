# RBC Storage Duration and Prostate Cancer Recurrence After Prostatectomy

Does transfusing older stored blood during prostate cancer surgery lead to earlier cancer recurrence? A survival analysis in SAS (with a Python check) of 316 men from the Cleveland Clinic cohort studied by Cata et al. (*Mayo Clinic Proceedings* 2011; 86:120-127).

## The problem

Many men still need a blood transfusion around radical prostatectomy. Stored red blood cells change over time, and transfused blood can dampen the immune response, so older blood has been suspected of helping residual cancer return. Five-year recurrence-free survival after prostatectomy is 70-90%, so even a modest effect would matter.

**Question:** among men who received only donor (allogeneic) red cells, is blood stored longer linked to a shorter time to biochemical recurrence (a PSA of at least 0.4 ng/mL followed by another rise)?

**Data:** 316 men transfused during or within 30 days of surgery, grouped by the storage age of all their units: younger (≤13 days, n = 106), middle (13-18 days, n = 103) or older (≥18 days, n = 107). Of the original 865, men who received any of their own (autologous) blood, or units from more than one storage group, were excluded. 54 men had a recurrence.

## What I built

A SAS program (`SAS/Perioperative_Transfusion_of_Allogeneic_Projecr.sas`) that:

1. **Checks the event coding** before anything else (in this file `Censor = 1` means censored).
2. **Compares recurrence-free survival** across the three groups with Kaplan-Meier curves and a log-rank test.
3. **Adjusts for prognostic factors** with a Cox model: storage group, age, preoperative PSA (log scale) and biopsy Gleason group.
4. **Tests robustness**: a sensitivity model adding clinical T stage and number of units transfused, a trend test on storage age in days, and a proportional hazards check.

`Python/rbc_storage_reanalysis.py` reproduces every number below and draws the figure, so the results can be checked without SAS.

## Screenshots

![Kaplan-Meier recurrence-free survival by storage group, and adjusted hazard ratios](Figures/rbc_storage_km_forest.png)

**a.** Recurrence-free survival is nearly identical in the three groups (log-rank p = 0.98). Five-year recurrence-free survival is 75%, 71% and 76% for younger, middle and older blood.
**b.** After adjustment, men given middle- or older-age blood had the same recurrence risk as men given younger blood: hazard ratio 0.93 for both, with confidence intervals from about 0.5 to 1.8. Adding T stage and units transfused does not change this.

## What I found

| Comparison (vs younger blood) | Hazard ratio (95% CI) | p |
|---|---|---|
| Middle (13-18 days) | 0.93 (0.47-1.85) | 0.83 |
| Older (≥18 days) | 0.93 (0.48-1.79) | 0.82 |
| Trend, per 5 days of storage | 0.98 (0.79-1.22) | 0.84 |

Primary Cox model, n = 312 with complete data, 51 recurrences, adjusted for age, log₂ PSA and biopsy Gleason group. The known prognostic factors behave as expected: Gleason 7 (HR 3.0) and Gleason 8-10 (HR 10.4) vs 6 or lower, and PSA (HR 1.7 per doubling). Proportional hazards hold (all Schoenfeld tests p > 0.25).

**Conclusion:** in this cohort, storage age of transfused blood was not associated with earlier biochemical recurrence. The confidence intervals are wide, though: with 54 events the data cannot rule out a moderate effect in either direction (roughly halving or doubling the risk).

## What broke + the fix

A review of the code and README against the data (December 2026) found these problems. Because the data are in the repository, everything was re-run.

- **The reported results came from reversed event coding.** The README gave hazard ratios of 1.168 and 1.045 and a log-rank p of 0.7221. Those numbers come back exactly when recurrence and censoring are swapped, so they modelled time to *censoring*, not time to recurrence: the trap the course directions warn about (`Censor = 1` means censored here). The corrected results are above. The conclusion (no association) happens to survive, but every number changed.
- **Biopsy Gleason score was entered as a number (1, 2, 3)**, which forces the step from ≤6 to 7 to equal the step from 7 to 8-10. It is now categorical (here the two steps turn out similar, about 3× each, so the storage-group results barely move). PSA, which is strongly skewed, now enters on the log scale.
- **The forest plot labelled both groups "0".** The labels were built from the rounded estimate instead of the group name. The plot now uses PHREG's own hazard-ratio table.
- **No proportional hazards check, no sensitivity analysis.** Both are added (`ASSESS PH`; a model with T stage and units transfused).
- **The code only ran on one account.** It read `/home/u62189146/...`; it now uses `Data/Blood Storage.csv`. Options that hid the SAS log (`NONOTES`, `NOSOURCE`) and an invalid `PROC OPTIONS DATA=` step were removed.
- **The discussion went beyond the data.** It said other factors "such as genetic predispositions" matter more. The study did not measure those, so that sentence is gone, and "no association" now comes with its confidence interval.

## Running it

**SAS** (SAS OnDemand or SAS 9.4): upload the repository folder, set the repository folder (not `SAS/`) as the working directory, or edit the path in the `FILENAME` statement, and run `SAS/Perioperative_Transfusion_of_Allogeneic_Projecr.sas`.

**Python:**
```bash
pip install pandas numpy statsmodels lifelines matplotlib
python Python/rbc_storage_reanalysis.py
```

## Repository

| Path | Contents |
|---|---|
| `Data/Blood Storage.csv` | 316 patients, 20 variables (course dataset) |
| `Documents/` | Data dictionary and assignment directions |
| `SAS/Perioperative_Transfusion_of_Allogeneic_Projecr.sas` | Analysis program |
| `Python/rbc_storage_reanalysis.py` | Independent re-analysis and figure |
| `Figures/` | Figure shown above |

## Limitations

Retrospective, single-institution data; storage groups were defined after excluding men whose units spanned more than one group; residual confounding (for example by blood loss, which drives the number of units) is possible; and 54 events give limited power.

## Reference

Cata JP, et al. Blood storage duration and biochemical recurrence of cancer after radical prostatectomy. *Mayo Clin Proc.* 2011;86(2):120-127.

## License

This project is licensed under the Creative Commons Attribution-NonCommercial 4.0 International License. See the [LICENSE](LICENSE) file. The dataset is course material derived from Cata et al. (2011) and is included for teaching and reproducibility only.

© 2025 Emmanuel Fle Chea
