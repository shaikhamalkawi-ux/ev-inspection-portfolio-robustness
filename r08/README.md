# R08 — Localized Drift Certificates and Fault-Aware EV Charging Inspection

[Practical browser planner — Ghassan Malkawi and co-authors](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r08.html) · [R07 research benchmark](../r07/README.md) · [Domain-neutral exact toolkit](../toolkit/README.md).

This release adds two **actual retrospective portfolio decisions** from the existing chronological benchmark. China uses the first origin with a trained forecast (2020-03-23); Switzerland uses the first evaluable origin (2025-02-03). No outcome-based date selection was applied. The source tables give aggregate policy-origin outcomes, not individual EVSE scores or identities. The records in the editable demo/template are **synthetic practice data** and are not presented as real charger records.

## Results
- Jiaxing: 74 posts, five visits, cap two, Local 2 makes two substitutions relative to the reference; 17 → 32 of 193 eligible equipment-coded events, worst normalized retention 22.7% → 42.7%. Both activity measures improve.
- Switzerland: 205 eligible units, five visits, cap two (nonbinding in this panel); maximin changes three units, 7,462 → 3,854 of 22,630 eligible reported OutOfService slots; worst retention 20.6% → 35.8%. This alternative requires permission for three substitutions and balances service and risk rather than maximizing outage burden coverage.
- Both historical gates retain the reference in both examples. These outcomes do not measure actual repairs, future outcomes or avoided downtime.

## Spreadsheet mode
Open the application, enter rows directly, or import the first worksheet of an Excel .xlsx file (values only, no formulas) or comma/semicolon CSV using the provided template. Enter budget, group cap, replacement cap and activity tolerance. Mark reference and candidate lists. Risk values are required for both completed periods; up to two optional activity families can be supplied. Every supplied family must have nonnegative scores and a nonzero oracle. Budget is 1–15, up to 300 assets and files up to 5 MB. Legacy .xls is not supported. The calculator audits **the two user-selected lists**, not an automatic next-week optimizer. All imported data stay in the browser. The original R07.1 calculator and exact Python toolkit remain available.

The direct input calculator uses the exact grouped DP for each supplied family and gives historical and observed differences, the sharp local bound, and conditional lower gain. The plain-language conclusion checks the observed risk and activity trade-off only. It does not assert that historical drift bounds predict the future. The two empirical examples are aggregated and read-only; no individual records are invented.

## Reproduce
From the directory containing combined R07 exact origin CSVs, execute:
```sh
python extract_examples.py /path/to/exact_results /tmp/examples
```
Compare the generated JSON/CSV to the files in this directory. The original R07 code/results and release tag are unchanged.
To test with Node 20+ and xml-js 1.6.11 installed:
```sh
node r08/test_planner.js
```
Browser code and templates are in [docs/r08-files](../docs/r08-files). XML-JS is distributed under its included MIT license; original code and aggregate outputs use the repository's existing license. Third-party datasets keep their own terms. DOI publication is deferred until acceptance.
