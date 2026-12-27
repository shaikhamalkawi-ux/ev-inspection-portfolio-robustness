# R09: historical-only automatic EV inspection recommendations
[Use the browser planner](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r09.html) | [R07 comparative benchmark](../r07/README.md) | [R08 retrospective examples](../r08/README.md)

## Quick start
Open the planner. Choose the 205-unit Swiss worksheet or a practice example; alternatively upload an .xlsx or CSV with asset, group, risk_w1–w3, activity1_w1–w3 and optional activity2_w1–w3. Week 1 is oldest. Choose an existing reference roster (reference=1) or the automatic balanced historical list. Enter the visit budget, group cap, maximum 0–2 replacements and tolerated normalized service loss. The app runs in your browser, with no upload to a server. Repeated status observations are **recorded unavailable time**, not verified physical failures. A positive predicted gain is not a guarantee of observed gain. The optional practice case is synthetic; Swiss case values are actually measured status-slot counts.

The exact enumeration uses the feasible group-limited oracle to normalize a 1:2:3 weighted average of the three completed weeks for each family; it optimizes risk subject to predicted activity tolerance and the replacement cap. It keeps the reference if no positive predicted risk improvement exists. Ties prefer fewer replacements then stable input labels. The application caps the supported input at 300 assets, 15 visits and 2 replacements. This planner is distinct from the R07 trained forecast and conditional drift certificate. The latter remains in the original benchmark and general toolkit.

## Reproduce the new Swiss study
Use Node.js 18+ and Python 3.11+ with pandas, NumPy and SciPy.
```sh
node r09/test_recommend.js
node r09/replay.js
python r09/verify_replay.py
```
The 12,240 rows in `swiss_weekly_research.csv.gz` contain 240 pseudonymized units, 51 complete weeks, activity (Occupied), risk (OutOfService) and known five-minute slots. Original EVSE/station identifiers are not redistributed; the panel has distinct groups. No test week is used to select a list. The first origin is 2025-02-03; two weeks fail the shared target-visibility evaluation criterion (see `excluded_origins.json`). A future visibility exclusion affects evaluation only, not the input list. Both historical references are constructed, not actual operator rosters. Aggregate outcomes are in `replay_results.csv`. Across 45 weeks for each reference, 90 exact local searches examined 12,215,960 candidate lists; independent sparse MILP objective and constraint checks agree within 1e-8. The balanced-reference share increases 33.5% to 34.3% (41/45 service-noninferior weeks), whereas the activity-only share increases 1.1% to 3.5% (29/45 service-noninferior weeks). These are descriptive held-out outcomes, not maintenance benefits or population estimates.

The public weekly data allow reconstruction of this R09 replay without private identifiers. The full, source-level intake can be independently rebuilt using the pinned manifest and original R07 routines. Install the system libarchive library (e.g. libarchive13 on Debian) before running the extractor. Download requires access to the original 2025 files; the ingestion processes over 1.8 billion raw rows, so allow substantial disk space/time. Keep the intake **private**, because its extracted metadata contains original source identifiers. From the repo root:
```sh
pip install pandas numpy scipy pyarrow
python r09/reextract_swiss.py /path/to/private-intake
python r09/prepare_swiss.py /path/to/private-intake r09
node r09/replay.js
python r09/verify_replay.py
```
Source: Santarromana et al., SwEVUL (v1.0), https://doi.org/10.5281/zenodo.23449383; underlying Swiss Federal Office of Energy (SFOE). See [DATA_LICENSE.md](DATA_LICENSE.md) for permitted noncommercial research use and attribution. The repository software retains its separate original license. This R09 release does not issue a new DOI.
