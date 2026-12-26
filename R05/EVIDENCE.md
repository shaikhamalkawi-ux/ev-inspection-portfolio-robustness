# Direct Directional-Envelope Optimization for EV Charging Inspection Prioritization: A Cross-Network Audit

## Reproducibility evidence (not a conference supplement)

This directory indexes the frozen R04 computational baseline used in the R05 conference manuscript. No model was retrained, no threshold was retuned and no new experimental output was generated. The tables below are unchanged study aggregate rows from the archived R04 audit; they are provided for reproducibility, not as independent trials. No station identifiers, private snapshots, session-level data, user identifiers, or pseudonymized matrices are distributed here.

Source code and documented public aggregate outputs: [R04](../R04/README.md), [protocol](../R04/PROTOCOL.md), [primary methods](../R04/primary_method_summary.csv), [summary](../R04/summary.csv), [independent checks](../R04/independent_full_check.json), [bootstrap](../R04/block_bootstrap.csv), [alarm audit](../R04/alarm_audit.json). [Decision explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/). Preserve [R03](../R03) and previous releases. R04 computational commit: bd9199723169fabd5b0d17bc056e562f2df76da8.

Data access: public source identifiers in [R04 source audit](../R04/source_audit.json). Utrecht 4TU v2 (doi:10.4121/80ef3824-3f5d-4e45-8794-3b8791efbd13.v2) retains its original CC BY-NC-SA 4.0 license; Norwegian data doi:10.5281/zenodo.13896176 retain CC BY 4.0. The author SFU snapshot and wider provisional mirror must not be counted as independent data. No raw or restricted source content is redistributed.

## Interpretation and boundaries

Each configuration is a single origin, budget, cap, gate and lag history length. Gates and budgets overlap; do not pool repetitions as independent observations. Retention is relative to the same-policy oracle. Differences and certificate gains are percentage points; family and scalar failures are distinct from lag-family breaches. Strict Utrecht has no eligible origin; workplace weekday denominators include holidays. JPL has one group. Caltech group instability limits stable cohorts. Norway is location-month only. SFU primary selects five of six units. The R03 cap-one narrative ratios 91.03/90.01% were superseded by machine-supported 95.84/98.20%; historical versions are unchanged. Optional turnover tie-break and channel-level sensitivity were not run. The alarm endpoint is withheld because monitoring and source-byte equivalence are not documented; this is not a fault-label dataset.

R03 negative findings preserved: Boulder 62,378 repeated payloads (56,242 positive), 9 training and 9 holdout settings with coefficient changes, no historical-mean list changed, maximum 1.96 pp fixed-list retention distortion. Six selected R02 benchmark rows matched within 2.8e-17. Norwegian monthly maximin tied mean across 62 settings. The R04 archive retains full method outputs and the independent verification of 2,814 legacy values.

## Full aggregate tables

### Configurations by site, gate and history length

| Site | Gate | H | Configurations | Dates | Calibrated | Difference vs mean (pp) | Envelope gain (pp) | Family fail | Scalar fail | Breaches/calibrated |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Boulder | legacy | 4 | 171 | 19 | 153 | -7.07 | 2.66 | 6 | 6 | 87/1224 |
| Caltech | strict80 | 4 | 3 | 1 | 0 | 0.00 | -- | 0 | 0 | 0/0 |
| Caltech | weekday60 | 4 | 3 | 1 | 0 | 0.00 | -- | 0 | 0 | 0/0 |
| Caltech | weekday80 | 3 | 2 | 2 | 0 | 0.00 | -- | 0 | 0 | 0/0 |
| Caltech | weekday80 | 4 | 3 | 1 | 0 | 0.00 | -- | 0 | 0 | 0/0 |
| Caltech | weekday90 | 4 | 3 | 1 | 0 | 0.00 | -- | 0 | 0 | 0/0 |
| JPL | strict80 | 4 | 9 | 3 | 3 | -0.02 | 5.15 | 2 | 2 | 24/24 |
| JPL | weekday60 | 4 | 9 | 3 | 3 | -0.02 | 5.15 | 2 | 2 | 24/24 |
| JPL | weekday80 | 3 | 4 | 4 | 2 | -3.50 | 6.99 | 1 | 1 | 12/12 |
| JPL | weekday80 | 4 | 9 | 3 | 3 | -0.02 | 5.15 | 2 | 2 | 24/24 |
| JPL | weekday80 | 6 | 1 | 1 | 0 | 0.00 | -- | 0 | 0 | 0/0 |
| JPL | weekday90 | 4 | 9 | 3 | 3 | -0.02 | 5.15 | 2 | 2 | 24/24 |
| Norway | legacy | 4 | 62 | 31 | 56 | 0.54 | 0.25 | 2 | 2 | 102/448 |
| Palo Alto | legacy | 4 | 236 | 33 | 218 | 0.14 | 0.52 | 12 | 12 | 258/1744 |
| SFU | strict80 | 4 | 39 | 8 | 27 | 2.99 | 1.02 | 6 | 6 | 103/216 |
| SFU | weekday60 | 4 | 39 | 8 | 27 | 2.99 | 1.02 | 6 | 6 | 103/216 |
| SFU | weekday80 | 3 | 6 | 6 | 4 | 0.03 | 0.20 | 0 | 0 | 14/24 |
| SFU | weekday80 | 4 | 39 | 8 | 27 | 2.99 | 1.02 | 6 | 6 | 103/216 |
| SFU | weekday80 | 6 | 3 | 3 | 1 | -0.50 | 0.15 | 0 | 0 | 6/12 |
| SFU | weekday90 | 4 | 39 | 8 | 27 | 2.99 | 1.02 | 6 | 6 | 103/216 |
| Utrecht | weekday60 | 4 | 75 | 9 | 57 | 0.10 | 4.22 | 0 | 0 | 160/456 |
| Utrecht | weekday80 | 3 | 9 | 9 | 7 | -2.17 | 4.18 | 0 | 0 | 17/42 |
| Utrecht | weekday80 | 4 | 67 | 8 | 49 | -0.10 | 3.63 | 0 | 0 | 199/392 |
| Utrecht | weekday80 | 6 | 6 | 6 | 4 | 0.45 | 4.52 | 0 | 0 | 32/48 |
| Utrecht | weekday90 | 4 | 67 | 8 | 49 | -0.10 | 3.63 | 0 | 0 | 199/392 |

### Primary five-unit policy and history length

| Site | Gate | H | Dates | Calibrated | Mean (%) | DDEO (%) | Difference (pp) | W/T/L | Min difference | Max difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Boulder | legacy | 4 | 19 | 17 | 91.73 | 84.98 | -6.75 | 3/4/12 | -35.67 | 12.32 |
| Caltech | strict80 | 4 | 1 | 0 | 82.58 | 82.58 | 0.00 | 0/1/0 | 0.00 | 0.00 |
| Caltech | weekday60 | 4 | 1 | 0 | 82.58 | 82.58 | 0.00 | 0/1/0 | 0.00 | 0.00 |
| Caltech | weekday80 | 3 | 2 | 0 | 88.00 | 88.00 | 0.00 | 0/2/0 | 0.00 | 0.00 |
| Caltech | weekday80 | 4 | 1 | 0 | 82.58 | 82.58 | 0.00 | 0/1/0 | 0.00 | 0.00 |
| Caltech | weekday90 | 4 | 1 | 0 | 82.58 | 82.58 | 0.00 | 0/1/0 | 0.00 | 0.00 |
| JPL | strict80 | 4 | 3 | 1 | 78.19 | 76.56 | -1.63 | 0/2/1 | -4.89 | 0.00 |
| JPL | weekday60 | 4 | 3 | 1 | 78.19 | 76.56 | -1.63 | 0/2/1 | -4.89 | 0.00 |
| JPL | weekday80 | 3 | 4 | 2 | 82.20 | 78.70 | -3.50 | 0/2/2 | -9.12 | 0.00 |
| JPL | weekday80 | 4 | 3 | 1 | 78.19 | 76.56 | -1.63 | 0/2/1 | -4.89 | 0.00 |
| JPL | weekday80 | 6 | 1 | 0 | 67.10 | 67.10 | 0.00 | 0/1/0 | 0.00 | 0.00 |
| JPL | weekday90 | 4 | 3 | 1 | 78.19 | 76.56 | -1.63 | 0/2/1 | -4.89 | 0.00 |
| Palo Alto | legacy | 4 | 33 | 31 | 96.44 | 96.12 | -0.32 | 6/24/3 | -11.40 | 4.28 |
| SFU | strict80 | 4 | 5 | 3 | 99.46 | 99.46 | 0.00 | 0/5/0 | 0.00 | 0.00 |
| SFU | weekday60 | 4 | 5 | 3 | 99.46 | 99.46 | 0.00 | 0/5/0 | 0.00 | 0.00 |
| SFU | weekday80 | 3 | 6 | 4 | 99.44 | 99.47 | 0.03 | 1/4/1 | -1.23 | 1.40 |
| SFU | weekday80 | 4 | 5 | 3 | 99.46 | 99.46 | 0.00 | 0/5/0 | 0.00 | 0.00 |
| SFU | weekday80 | 6 | 3 | 1 | 99.21 | 98.71 | -0.50 | 0/2/1 | -1.51 | 0.00 |
| SFU | weekday90 | 4 | 5 | 3 | 99.46 | 99.46 | 0.00 | 0/5/0 | 0.00 | 0.00 |
| Utrecht | weekday60 | 4 | 9 | 7 | 85.82 | 84.12 | -1.70 | 2/2/5 | -5.34 | 2.90 |
| Utrecht | weekday80 | 3 | 9 | 7 | 86.30 | 84.13 | -2.17 | 2/2/5 | -7.15 | 4.76 |
| Utrecht | weekday80 | 4 | 8 | 6 | 84.87 | 84.00 | -0.87 | 2/3/3 | -5.34 | 2.90 |
| Utrecht | weekday80 | 6 | 6 | 4 | 81.75 | 82.19 | 0.45 | 2/2/2 | -9.14 | 9.86 |
| Utrecht | weekday90 | 4 | 8 | 6 | 84.87 | 84.00 | -0.87 | 2/3/3 | -5.34 | 2.90 |

### Every external primary origin

| Site | Quarter | Units | Prior | Mean (%) | DDEO (%) | Difference (pp) | Bound (%) | Gain (pp) | Failure |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Caltech | 2020Q1 | 48 | 0 | 82.58 | 82.58 | 0.00 | -- | -- | -- |
| JPL | 2019Q4 | 52 | 0 | 81.41 | 81.41 | 0.00 | -- | -- | -- |
| JPL | 2020Q1 | 52 | 1 | 87.07 | 87.07 | 0.00 | -- | -- | -- |
| JPL | 2020Q2 | 52 | 2 | 66.10 | 61.21 | -4.89 | 71.76 | 7.76 | Yes |
| SFU | 2022Q2 | 6 | 0 | 99.30 | 99.30 | 0.00 | -- | -- | -- |
| SFU | 2022Q3 | 6 | 1 | 98.60 | 98.60 | 0.00 | -- | -- | -- |
| SFU | 2022Q4 | 6 | 2 | 100.00 | 100.00 | 0.00 | 93.25 | 0.00 | No |
| SFU | 2023Q1 | 6 | 3 | 100.00 | 100.00 | 0.00 | 89.69 | 0.00 | No |
| SFU | 2023Q2 | 6 | 4 | 99.38 | 99.38 | 0.00 | 86.68 | 0.00 | No |
| Utrecht | 2022Q4 | 68 | 0 | 84.23 | 84.23 | 0.00 | -- | -- | -- |
| Utrecht | 2023Q1 | 76 | 1 | 83.74 | 83.74 | 0.00 | -- | -- | -- |
| Utrecht | 2023Q2 | 98 | 2 | 84.47 | 87.37 | 2.90 | 71.78 | 7.24 | No |
| Utrecht | 2023Q3 | 98 | 3 | 89.43 | 89.93 | 0.50 | 72.17 | 5.23 | No |
| Utrecht | 2023Q4 | 100 | 4 | 89.18 | 87.11 | -2.07 | 72.16 | 5.03 | No |
| Utrecht | 2024Q1 | 107 | 5 | 88.77 | 83.43 | -5.34 | 68.56 | 1.62 | No |
| Utrecht | 2024Q2 | 148 | 6 | 77.57 | 77.57 | 0.00 | 68.94 | 0.00 | No |
| Utrecht | 2024Q3 | 160 | 7 | 81.55 | 78.63 | -2.92 | 56.91 | 3.23 | No |

### Threshold multiplier sensitivity

| Site | Gate | Multiplier | Configurations | Calibrated | Envelope gain (pp) | Family fail | Scalar fail | Retention (%) | Replacement (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Boulder | legacy | 0.75 | 171 | 153 | 2.29 | 6 | 6 | 85.07 | 23.07 |
| Boulder | legacy | 1.0 | 171 | 153 | 2.66 | 6 | 6 | 84.94 | 22.39 |
| Boulder | legacy | 1.25 | 171 | 153 | 2.95 | 6 | 6 | 84.84 | 22.63 |
| Caltech | strict80 | 0.75 | 3 | 0 | -- | 0 | 0 | 85.83 | -- |
| Caltech | strict80 | 1.0 | 3 | 0 | -- | 0 | 0 | 85.83 | -- |
| Caltech | strict80 | 1.25 | 3 | 0 | -- | 0 | 0 | 85.83 | -- |
| JPL | strict80 | 0.75 | 9 | 3 | 4.73 | 2 | 2 | 79.94 | 21.81 |
| JPL | strict80 | 1.0 | 9 | 3 | 5.15 | 2 | 2 | 79.24 | 20.56 |
| JPL | strict80 | 1.25 | 9 | 3 | 5.44 | 2 | 2 | 75.42 | 20.56 |
| Norway | legacy | 0.75 | 62 | 56 | 0.18 | 3 | 3 | 98.10 | 6.55 |
| Norway | legacy | 1.0 | 62 | 56 | 0.25 | 2 | 2 | 98.08 | 6.55 |
| Norway | legacy | 1.25 | 62 | 56 | 0.34 | 2 | 1 | 98.08 | 6.55 |
| Palo Alto | legacy | 0.75 | 236 | 218 | 0.47 | 19 | 18 | 96.04 | 19.48 |
| Palo Alto | legacy | 1.0 | 236 | 218 | 0.52 | 12 | 12 | 96.04 | 19.38 |
| Palo Alto | legacy | 1.25 | 236 | 218 | 0.56 | 9 | 6 | 96.11 | 19.31 |
| SFU | strict80 | 0.75 | 39 | 27 | 0.89 | 6 | 6 | 95.83 | 10.51 |
| SFU | strict80 | 1.0 | 39 | 27 | 1.02 | 6 | 6 | 95.83 | 10.51 |
| SFU | strict80 | 1.25 | 39 | 27 | 0.94 | 6 | 6 | 95.83 | 10.51 |
| Utrecht | weekday80 | 0.75 | 67 | 49 | 3.32 | 1 | 1 | 85.62 | 46.36 |
| Utrecht | weekday80 | 1.0 | 67 | 49 | 3.63 | 0 | 0 | 85.29 | 43.88 |
| Utrecht | weekday80 | 1.25 | 67 | 49 | 3.94 | 0 | 0 | 85.71 | 42.97 |

### Cap burden

| Site | Gate | Cap | Configurations | Mean energy ratio (%) | Mean count ratio (%) | Minimum energy ratio (%) | Replacement (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Boulder | legacy | 1 | 57 | 98.20 | 97.62 | 88.03 | 22.13 |
| Boulder | legacy | 2 | 57 | 100.00 | 100.00 | 100.00 | 22.52 |
| Boulder | legacy | 3 | 19 | 100.00 | 100.00 | 100.00 | 24.07 |
| Boulder | legacy | 5 | 19 | 100.00 | 100.00 | 100.00 | 23.33 |
| Boulder | legacy | 8 | 19 | 100.00 | 100.00 | 100.00 | 20.14 |
| Caltech | strict80 | 3 | 1 | 100.00 | 100.00 | 100.00 | -- |
| Caltech | strict80 | 5 | 1 | 100.00 | 100.00 | 100.00 | -- |
| Caltech | strict80 | 8 | 1 | 100.00 | 100.00 | 100.00 | -- |
| JPL | strict80 | 3 | 3 | 100.00 | 100.00 | 100.00 | 16.67 |
| JPL | strict80 | 5 | 3 | 100.00 | 100.00 | 100.00 | 20.00 |
| JPL | strict80 | 8 | 3 | 100.00 | 100.00 | 100.00 | 25.00 |
| Norway | legacy | 1 | 31 | 100.00 | 100.00 | 100.00 | 3.57 |
| Norway | legacy | 2 | 20 | 100.00 | 100.00 | 100.00 | 11.11 |
| Norway | legacy | 3 | 11 | 100.00 | 100.00 | 100.00 | 6.67 |
| Palo Alto | legacy | 1 | 62 | 95.84 | 95.10 | 83.67 | 21.52 |
| Palo Alto | legacy | 2 | 86 | 99.77 | 99.62 | 96.99 | 19.62 |
| Palo Alto | legacy | 3 | 33 | 100.00 | 100.00 | 100.00 | 18.75 |
| Palo Alto | legacy | 5 | 33 | 100.00 | 100.00 | 100.00 | 15.00 |
| Palo Alto | legacy | 8 | 22 | 100.00 | 100.00 | 100.00 | 20.24 |
| SFU | strict80 | 1 | 13 | 96.31 | 95.48 | 81.20 | 9.70 |
| SFU | strict80 | 2 | 13 | 100.00 | 100.00 | 100.00 | 10.91 |
| SFU | strict80 | 3 | 8 | 100.00 | 100.00 | 100.00 | 14.29 |
| SFU | strict80 | 5 | 5 | 100.00 | 100.00 | 100.00 | 5.00 |
| Utrecht | weekday80 | 1 | 19 | 91.11 | 91.07 | 78.36 | 43.44 |
| Utrecht | weekday80 | 2 | 24 | 97.25 | 97.89 | 88.14 | 41.59 |
| Utrecht | weekday80 | 3 | 8 | 100.00 | 100.00 | 100.00 | 38.10 |
| Utrecht | weekday80 | 5 | 8 | 100.00 | 100.00 | 100.00 | 51.43 |
| Utrecht | weekday80 | 8 | 8 | 100.00 | 100.00 | 100.00 | 50.00 |

## Machine-readable figure inputs

The figures are drawn only from frozen result rows. The primary date differences are shown in the origin table above. The two-case contrast uses the four recorded values below. Rounding is for display; no scientific computation is repeated.

site,quarter,switch_envelope_pct,dde_o_envelope_pct,mean_realized_pct,ddeo_realized_pct
    JPL,2020Q2,63.99548176796147,71.757609645395,66.09953827784891,61.208410706448205
    Utrecht,2024Q1,66.93930859467278,68.55928005561283,88.76611418047882,83.42541436464089

## Access and license

Original public code is CC0. Third-party sources retain licenses and attribution; source access restrictions remain unchanged. Full experimental provenance and private aggregate replay require approved access to the existing source snapshots; no claim of public raw replay is made.
