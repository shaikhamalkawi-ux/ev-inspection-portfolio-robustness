# Localized Drift Certificates and Fault-Aware EV Charging Inspection: A China–Switzerland Benchmark

This reproducibility release contains **original code and aggregate outcomes**, not third-party raw data, identifiers, or selected-unit lists. R06 and prior releases remain unchanged.

## Reproduce
Use Python 3.11+ and the pinned requirements. Linux libarchive is needed for 7z extraction. Swiss extraction requires approximately 4 GB disk space and several minutes to scan 1.824 billion source rows; processing may take longer depending on hardware.

1. Download the Jiaxing archive from Figshare v3: https://doi.org/10.6084/m9.figshare.28182251.v3 (required archive MD5 d2f43f19a3cfd5d364f97225e5f5d3ab). Place it in a private working directory as Jiaxing_Dataset.zip.
2. Run python code/download_swiss.py intake to fetch and validate the 12 monthly 2025 SwEVUL archives and January metadata from https://github.com/rudolphsanta/SwEVUL_dataset. Compare intake manifest against swiss_download_manifest.json. Follow the source license; do not publish ID-level files.
3. Run python code/swiss_aggregate.py intake results and python code/swiss_onset.py intake results. Generated NPZ and intermediate ID files are private.
4. Run python code/r07.py jiaxing intake/Jiaxing_Dataset.zip results and python code/r07.py swiss results/swiss_panel_private.npz results, then python code/replay_onset.py results.
5. Run python code/summarize.py results and python code/make_assets.py results figures (create figures directory first).
6. Run python code/test_r07.py and python code/make_app.py results r07.html, then node code/test_app.js r07.html.

## Reuse results without downloading raw data
results contains 10 setting-specific gzip CSV pairs (origins and calibration audit), plus summary.csv, setting_audit.csv, block.csv and intake summaries. All 10,140 policy-origin rows and all 788 planned setting-origin audit rows are represented. For exact regrouping of the supplied files, concatenate decompressed CSV files by source and suffix into the three input pairs expected by summarize.py; keep outputs in a separate directory. All policies use a common history-defined eligible cohort and identical evaluation weeks within a setting. Share = mean weekly eligible recorded risk share; weighted = exposure-weighted eligible share; full_weighted = exposure-weighted share of all observed units in archive/panel, not Swiss population. Normalized retention is relative to the same-budget family oracle. Noninferiority is the realized fraction of weeks all activity families are no more than 0.10 below the balanced mean, not a statistical test. Replacement = fraction of items replaced between adjacent evaluated lists; the local limit applies relative to the same-origin reference, not past action. The Swiss group cap is nonbinding: the chosen 240 IDs have 240 station groups.

Numbers are retrospective, not forecasts of real maintenance outcomes. Neither gate switches in any tested setting. Local drift is mathematically sharp conditional on actual drift being bounded; historical maximum estimates can be breached. Swiss outage durations and entries are status proxies, not confirmed faults, and Jiaxing outcomes are coded termination labels.

The code and original aggregate tables are released under CC0 1.0; source datasets retain their own terms. See PROTOCOL.md for the analysis specification. 
