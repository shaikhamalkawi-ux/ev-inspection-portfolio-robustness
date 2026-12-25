# R03 – past-calibrated directional drift audit
Ghassan Malkawi · 25 December 2026. Continues R02 without overwriting its historical files. A retrospective next-period decision audit; no fault prediction or Dubai observed-demand claim.
## Reproduce from raw sources
Python 3.12.16; dependency versions in code/requirements.txt. Use a private cache outside the repo. Original source data are not bundled; the source downloader enforces fixed hashes, and will stop if the municipal endpoint changes. A matching archived Boulder CSV may be placed in cache. See code/DATA_R03.md for the source ledger and fallback.
```sh
python -m pip install -r R03/code/requirements.txt
python R03/code/r03.py --cache private_cache --out R03/results
python R03/code/r03.py --cache private_cache --out R03/results/monthly --monthly
python R03/code/verify_r03.py R03/results
python R03/code/verify_r03.py R03/results/monthly
python R03/code/verify_policy_rules.py R03/results
python R03/code/verify_policy_rules.py R03/results/monthly
python R03/code/test_r03_edges.py
python R03/code/audit_duplicates.py --cache private_cache --out R03/results
python R03/code/dup_sensitivity.py --cache private_cache --out R03/results
# The archived R02 reference summary is in the downloadable result archive.
python R03/code/reproduce_r02.py --cache private_cache --reference R03/results/r02_reference_summary.csv --out R03/results/r02_reproduction.csv
mkdir -p R03/manuscript R03/docs
python R03/code/build_outputs.py R03
cp docs/index.html R03/docs/index.html # when executing from the GitHub clone
node R03/code/test_app.cjs R03/docs
```
The app build creates r03_data.js; use the R03 index.html provided under the repository docs/ folder. For baseline R02 see the previous version and docs/r02.html. Results folder monthly uses periods YYYY-MM, quarterly uses YYYYQn, legacy field named quarter. 
## Evidence and main warning
Two municipal sources (Palo Alto and Boulder) support quarterly station-name-level analysis. Norway residential data support location-only monthly comparisons; source-documented coverage makes quarterly budgets infeasible. Exact duplicate Boulder source payloads materially reduce record counts. The mathematical directional bound is deterministic only conditional on admissible drift. Empirical drift calibration, based exclusively on prior eligible folds, may be violated. Neither robust selection nor switching is a guaranteed improvement. 
All result tables are derived aggregate decision outputs, not individual records. Original code CC0 1.0. Third-party data retain license and attribution (Palo Alto PDDL, Boulder CC0; Norway CC BY 4.0 verified by DataCite DOI metadata; cite source). Downloaded raw data contain identifiers: do not commit them.
## Links
- [Ghassan Malkawi — GitHub](https://github.com/shaikhamalkawi-ux/ev-inspection-portfolio-robustness)
- [Ghassan Malkawi — live R03 explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/)
- [Norway original dataset](https://doi.org/10.5281/zenodo.13896176)
