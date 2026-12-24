# Scenario-Robust Inspection Portfolios for EV Charging Infrastructure

**R01 research draft • IMACS 2027 prospective submission**

This project extends [the published NI-EA Dubai article](https://doi.org/10.3390/wevj17080411) from robust single-candidate rankings to budgeted, geographically diversified inspection portfolios. It tests the same mathematical decision rule on a second, independent city dataset of real charging events (Palo Alto).

## Reproduce
1. Python 3.10+; install `pip install -r requirements.txt`.
2. Run `python test_run.py` for 12 enumerated toy checks and infeasibility test.
3. Run `python run.py --cache cache --out results`. The official and parent files are downloaded and verified against SHA-256 before analysis.
4. Run `python build_outputs.py` after the experiment to regenerate plots, QA and the app data.

## Outputs
- `results/summary.csv`: worst-scenario and family-balanced retention; three methods; budgets and group caps.
- `results/scenario_results.csv`: all scenario-specific retention and matching constrained oracle.
- `results/dubai_held_family.csv`: source-family holdout.
- `results/portfolios.csv`: selected candidate IDs or station names and community/address groups.
- `results/palo_station_quarter_aggregates.csv`: aggregate activity, no user-level records.
- `docs/index.html`: interactive results explorer; no live data or deployment recommendation.

## Scope
Site inspection only in Dubai (rank utility, not observed demand); monitoring priority in Palo Alto (recorded session counts and energy, not counterfactual demand). Community/address caps are policy scenarios, not equity guarantees or grid constraints. Results are conditional on the finite scenarios and eligible cohorts. No claim of construction feasibility, capacity, revenue, or guaranteed future performance. See DATA_PROVENANCE.md.

Published parent source: [WEVJ companion repository](https://github.com/shaikhamalkawi-ux/WEVJ-Dubai-EV-Charging-Siting-Reproducibility), [Zenodo DOI](https://doi.org/10.5281/zenodo.22713999).

Original new code CC0; data retain their source terms. R01 is a draft, not an accepted paper or registered DOI. Proposed manuscript authorship requires author confirmation.

## Public interactive application

[Open EV Inspection Portfolio Explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/). Live application verified 25 December 2026: Dubai and Palo Alto temporal-holdout views. R01 generated 81 split-level summaries and 2,484 scenario-method results; 12 exhaustive toy cases and the infeasible-budget check passed. Results include negative holdout outcomes.
