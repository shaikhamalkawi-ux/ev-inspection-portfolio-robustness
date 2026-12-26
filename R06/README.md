# Fault-aware EV charging inspection prioritization (R06)
This release extends the retained seven-network R05 activity-only audit with a separate weekly benchmark of 441,077 Jiaxing charging transactions. No raw records or identifiers are redistributed. Primary label: source is_system_issue OR is_other_fault; broader is_abnormal is a sensitivity. System/pile flags are transaction termination codes, not confirmed physical faults.
- Dataset source/version: https://doi.org/10.6084/m9.figshare.28182251.v3
- Official original Dataset.zip: https://ndownloader.figshare.com/files/52886138
- Expected MD5: d2f43f19a3cfd5d364f97225e5f5d3ab
- Dependencies: Python 3.12, numpy, pandas, scipy, matplotlib. Download the original archive independently.
- Run `python code/r06.py Dataset.zip results` from R06; `python code/test_r06.py` runs independent enumeration tests.
- `results/summary.csv`: all 66 method/setting aggregates; `results/secondary_block.csv`: secondary block-resampling diagnostics; `PROTOCOL.md`: design fixed before the primary comparisons. The replay regenerates all per-week aggregate rows, not just the posted summary.
- `python code/secondary.py` regenerates secondary diagnostics and the budget plot (legacy figure additionally needs R05 source table in private release; optional R05 evidence is archived in repository).
- Interactive explorer: https://shaikhamalkawi-ux.github.io/ev-inspection-portfolio-robustness/r06.html
- 600 eligible origin/configuration pairs (100 each), 6,600 method-setting results; 10,545 MILP calls. Primary first five/2: energy 5.70% eligible coded fault share, balanced mean 23.33%, latest faults 33.23%; DDEO 29.00%. Both primary gates never switch. Calibrated absolute certificate exceedances 2/96, residual lower-bound exceedances 8/88. No physical failure prevention is claimed.
Original code follows the repository license. Dataset rights remain with source owners. Ghassan Malkawi and coauthors.
