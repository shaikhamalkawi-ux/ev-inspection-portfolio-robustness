# Localized Drift Portfolio Toolkit

**Version 1.0.0 (R07.1)** — reusable software accompanying *Localized Drift Certificates and Fault-Aware EV Charging Inspection: A China–Switzerland Benchmark*.

[Interactive calculator](https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/local-drift.html) · [R07 empirical benchmark and aggregate results](../r07) · [Citation metadata](../CITATION.cff)

## Scope
For any fixed collection of items, partition them into disjoint groups, choose exactly **b** items, at most **c** per group, and permit at most **k** additions relative to a fixed feasible reference y. Items may represent valves, machinery, information-technology assets or charging equipment. Scores must be additive and nonnegative when oracle-normalized; direct signed-drift support accepts finite signed weights. The two periods must use the same eligible set and constraints. Code computes the exact combinatorial subtraction

**B(y,k;d) = max dᵀ(x−y), over feasible x with at most k additions**, where d is the historical normalized vector minus the current normalized vector.

It also computes unrestricted pair width and fixed-anchor bound. The grouped dynamic program does not enumerate portfolios. With group count G, budget b, radius k and group cap c, the count-state recurrence takes O(G b k c²) operations after sorting (plus witness storage; the value-only algorithm requires O(bk) state memory). Exact means discrete optimization subject to floating-point/solver tolerances. A retrospective bound is not a forecast, statistically calibrated uncertainty set, failure diagnosis or causal estimate.

## Use Python (no mandatory third-party dependencies)
From the toolkit directory, Python 3.10+:

    python -m localized_drift examples/water.json
    python -m localized_drift examples/manufacturing.json --output result.json
    python -m localized_drift examples/infrastructure_it.json
    python -m pip install .

Example data are **synthetic demonstrations only**. The Python API accepts arbitrary compatible data. For a simple two-period audit:

    import json
    from localized_drift import audit_case
    case = json.load(open("examples/water.json"))
    result = audit_case(case)
    print(result["local_bound"], result["supports"][case["k"]]["witness"])

Use Portfolio(ids, groups, budget, cap) and localized_supports(portfolio, signed_drift, anchor, max_k=k) for direct signed support or a restricted radius. For retrospective normalized pairs, audit accepts historical and current scores, anchor, candidate and radius. Each radius has an attaining witness; invalid lists, zero historical/current oracle, nonfinite inputs and cap or radius violations are rejected. The browser calculator supports up to 80 items and 15 visits and is entirely client-side. The Python library has no such artificial item/budget limits; memory/time depend on dimensions.

## Prospective certificate policy (optional)
For multi-family, finite-lag risk-first replacement with externally justified bounds, install the optional backend:

    python -m pip install '.[certificate]'

    from localized_drift import Portfolio, certified_select
    p = Portfolio(("a","b","c","d"), ("a","a","b","b"), 2, 1)
    history = [[[9,7,8,6],[8,7,8,6]], [[1,8,2,7],[2,9,2,8]]]
    q = [[0.02,0.02],[0.03,0.03]]
    answer = certified_select(p, history, q, ["a","c"], 1, tau=0.10)
    print(answer)

History uses family × lag × item arrays in item order, with last family representing risk. q must bound each unknown future local drift for the same reference and radius; numbers in this illustrative call are assumptions, **not calibrated**. The exact finite-lag disjunction uses at most H^F binary programs; default tuple limit 10,000 (explicit override supported). The reference fallback is justified only because its paired gain is exactly zero. A positive conditional result requires stated assumptions to hold; the routine does not provide prospective statistical guarantees or automatic calibration. For historical calibration code see the frozen R07 benchmark.

## Input contract
- JSON fields: ids, groups, budget, cap, k, historical, current, anchor, candidate. Optional description is informational.
- IDs unique, groups nonempty, both lists feasible and exactly budget items; candidate additions ≤ k.
- All scores finite, nonnegative and at least one positive feasible oracle per period.
- Output: unrestricted width, fixed-anchor bound, chosen local bound, all radius bounds plus attaining witnesses, historical/observed paired gains, realized drift, lower bound, and slack. Scores are normalized to the same-budget oracle separately in each period.
- Full retrospective bound cannot be known before current-period observations are available.

## Reproducibility and verification
From this directory:
    
    python -m unittest discover -s tests -v
    node tests/test_js.js

The lag solver test needs the optional SciPy backend. All synthetic examples and expected outputs are bundled. Verification also exhaustively compares 160 generated instances, 595 radius checks, 14,592 localized inequalities and 24 finite-lag optimizers (including positive synthetic switches). JavaScript/Python parity was checked on 160 generated and three fixed cases. Scripts are validation tests, not external applications or new empirical evidence. The empirical EV results remain unchanged from R07.

## Data and citation
The original code and author-generated aggregate files are CC0-1.0; third-party source data retain their own terms. All R07 aggregate results and original preprocessing are under ../r07. Historical datasets requiring separate access are not redistributed and software-only repeatability should not be equated with full source-data reconstruction. SwEVUL and Jiaxing acquisition instructions appear in R07; historical network archives require retrieving original source files. No selected-unit identifiers or private raw records are released.

Use the repository's root CITATION.cff and versioned release, or cite the fixed Git commit. Cite the underlying paper separately when published. The software archive is not a new article, and a DOI must resolve to a published record before being claimed.

## Version
R07.1 adds this toolkit, examples, verification and general calculator only; it does not alter the 8-page R07 paper, historical experimental results or earlier versions.
