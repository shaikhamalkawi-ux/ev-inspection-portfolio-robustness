# R09 — Historical-only Automatic Inspection Recommendation

[Automatic inspection planner](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r09.html) · [Data, method and verification](r09/README.md). R08 stays available as an archived retrospective comparison.

---

# R08 — Practical Inspection Planner

[Use the simplified application](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r08.html) · [Actual China and Swiss worked examples, templates, and tests](r08/README.md). R08 extracts two chronological examples from the unchanged R07 benchmark and adds direct spreadsheet import; no new forecast-performance claim or DOI.

---

# R07.1 — Localized Drift Portfolio Toolkit (1.0.0)

[General-purpose calculator](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/local-drift.html) · [Python toolkit and synthetic examples](toolkit/README.md) · [R07 empirical benchmark](r07/README.md) · [Citation metadata](CITATION.cff)

The tooling release extends the R07 sharp localized bound to arbitrary compatible asset portfolios; the original eight-page manuscript and empirical evidence remain unchanged. It contains the exact grouped dynamic program, optional risk-first conditional optimization, three synthetic cross-domain examples, client-side calculator, and auditable tests. Third-party raw records and private IDs are not redistributed.

---

# R04 active release

[Direct directional-envelope optimization: chronological audit](R04/README.md) — new Caltech, JPL, SFU and Utrecht source analyses; conditional-envelope dominance is not realized performance dominance. [R04 explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/) · [R03 archived explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r03.html) · [R02 archived explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r02.html).

---

# R03 active release

[Past-calibrated directional drift audit](R03/README.md) — rolling quarter holdouts, documented duplicate source audit, Norwegian residential location sensitivity. [R03 explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r03.html) · [R02 archived explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r02.html). Previous R02 documentation follows.

# Drift-Audited Robust Inspection Portfolios for EV Charging Infrastructure

**R02 research draft • IMACS 2027 prospective submission**

This extends the published [Dubai NI-EA study](https://doi.org/10.3390/wevj17080411) and R01. It applies the same group-constrained maximin selection directly to real charging transactions in Palo Alto and Boulder, Colorado, with rolling temporal holdouts, alternate Dubai rank discount, and an exact directional retention-bound audit.

[Open the interactive R02 explorer](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/). The app compares both cities and both Dubai utilities; select the holdout window, budget, cap and method. Same-cap and unrestricted retention are distinct; the directional lower bound is retrospective, not a forecast.

## Reproduce
1. Python 3.10+; install `pip install -r requirements.txt`.
2. Run `python test_run.py` and `python test_r02.py` (12 original exhaustive small cases, 30 directional cases, infeasibility and signed-vector tests).
3. Run `python r02.py --cache cache --out results`. Official source files and the parent archive are retrieved and checked against fixed SHA-256 hashes. Hash mismatches stop execution. Use the original snapshot if the mutable portal changes.
4. Run `python build_r02.py` for independently recomputed rows, app data, transfer plot and QA.

## New R02 outputs
- `r02_summary.csv`: 402 split summaries, 73 feasible policies.
- `r02_scenarios.csv`: 6,786 scenario-method results, same-cap and unrestricted oracle.
- `r02_drift.csv`: 1,410 retrospective directional-envelope checks.
- `r02_cohorts.csv`, `r02_station_quarter_aggregates.csv`, `r02_skipped.csv`: source and cohort accounting, including training-only address grouping, address discrepancies, two infeasible policies.
- `r02_portfolios.csv`, `r02_transfer.csv`, `r02_qa.json`, `r02_metadata.json`: selected members, transfer differences, verification, provenance.
- R01 results remain available in the original files and Git history.

## Scope
The source data contain 259,415 Palo Alto records and 148,136 Boulder transactions (132,023 positive-energy records). Dubai uses inherited rank outputs, not demand. No raw session-level records republished. Training windows overlap; results are descriptive, not independent samples. No causal, demand-forecast, capacity, revenue, equity, or deployment claim. The new directional statistic gives an exact bound conditional on observed normalized scenario vectors and a common feasible set; a prospective drift budget must be justified separately.

Original code: CC0. Data retain source terms. [Parent archive](https://doi.org/10.5281/zenodo.22713999). This is a draft, not an accepted paper or registered DOI; authorship requires approval.

