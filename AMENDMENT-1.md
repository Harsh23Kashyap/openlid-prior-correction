# Amendment 1: class count of one secondary measure

Written 2026-12-01, after the sealed extension run (results/extension/). No sealed file was edited. There is no new run directory, because nothing was rerun and no prediction was recomputed.

- What is wrong: PROTOCOL.md (Secondary measures) names "mean F1 over the other 192 classes", and results/extension/metrics.json stores it as mechanism.mean_f1_other_192_classes. scripts/run_extension.py (line 62) leaves out the 9 low-count confusion classes and also arb_Arab and zho_Hant, so the stored mean covers 201 minus 11, that is 190 classes.
- Stored values, 190 classes: control 0.966759, corrected 0.969471 (difference 0.002712).
- The 192-class reading (every class except the 9 low-count ones), averaged after the run from the per-class F1 values in the same metrics.json, descriptive only: control 0.961731, corrected 0.964433 (difference 0.002702).
- Mean F1 over the 9 low-count confusion classes, from the same per-class values, descriptive only: control 0.192864, corrected 0.194198.
- Effect: none on the primary endpoint, the decision rule or the mechanism check, which do not use this measure. Later files should quote the stored figure as a 190-class mean.
