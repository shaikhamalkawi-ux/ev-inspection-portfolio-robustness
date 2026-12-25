# R04: Direct directional-envelope optimization (DDEO)
**Ghassan Malkawi, 26 December 2026**. This is a chronological audit of recorded EV charging activity, not a claim of prevented faults, downtime, inspection effectiveness or actual future demand.
- Exact finite-lag optimization with independent family-specific lag selection, conditional historical maximum drift threshold, same-policy oracle, and nine budget/cap combinations (where feasible).
- Seven source archives/sites/location series, 598,313 raw records including the SFU author snapshot; 522,109 positive valid. 913 evaluated configurations including correlated sensitivity settings, 10,956 method rows, 720 calibrated; DDEO provides stronger estimated envelope than switch in 402. No claim of improved realized performance. JPL (-1.63 pp), SFU (0), Utrecht weekday gate (-0.87 pp) versus mean at five uncapped units; Caltech fallback only. 
- R03 remains archived; 2,814 legacy method values reproduced to < 4.45e-16 error; 22 real exhaustive/MILP cross-checks and 225 synthetic prechecks. Independent full replay verifies 10,043 lists, 7,302 directional distances, 20,086 exact family inequalities.
- SFU alarm audit provisional: 17,820 alarms; 6,646 canonical session ID matches corroborated on station, port and time, 10,240 unique interval matches. Continuous monitoring and official byte verification absent; alarm portfolio endpoint withheld.
## Run
Python 3.12, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0, matplotlib. Source files and pseudonymized decision matrices are intentionally not published. Obtain exact source archives with permission from the source links below and verify hashes in adapters.py. Use R03 aggregate files for archived-source replay (see R03 repo). With a private release layout R04/raw, R04/legacy/R03/results, R04/results, R04/code:
python code/adapters.py --raw raw --out results
python code/engine.py --root .
python code/alarm_audit.py --raw raw --out results
python code/verify.py --root .
python code/summarize.py --root .
Executable scripts originally developed in the private release layout. All public tables are derived policy summaries; no raw rows, personal or station identifiers, or restricted source matrices.
## Data
- Palo Alto and Boulder municipal source archives, original R03 lineage.
- Norway DOI 10.5281/zenodo.13896176 (location/month).
- ACN https://ev.caltech.edu/dataset (Caltech and JPL, shared provider).
- Utrecht DOI 10.4121/80ef3824-3f5d-4e45-8794-3b8791efbd13.v2, CC BY-NC-SA 4.0; attribution to SmoothEMS met GridShield consortium, no original rows redistributed.
- SFU descriptor DOI 10.1109/IEEEDATA.2024.3471469; official data DOI 10.7910/DVN/UV7XCY and 10.21227/ya1w-m583; author snapshot utilization-only; wider mirror exploratory. 
- See protocol for exact frozen design and limitations; R03 source code remains unchanged.
Public original code CC0; no license grant over third-party data.
