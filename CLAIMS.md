# Claims

Every sentence and number meant for the site or the email, with its evidence label and source. claims.json holds the same list in machine form.

## C1

On 203,412 FLORES-200 devtest lines over 201 classes, dividing OpenLID's posterior by its training prior moved macro F1 from 0.9273 (control) to 0.9299.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/lines, results/extension/metrics.json#/secondary/macro_sets/control/f1_201, results/extension/metrics.json#/secondary/macro_sets/corrected/f1_201, results/extension-validation.json, results/rerun.json#/matched
- Display values: 203,412, 200, 201, 0.9273, 0.9299

## C2

Delta macro F1 is +0.00264, 95% paired cluster bootstrap interval [0.00230, 0.00299], from 2000 resamples over 1012 sentence ids (seed 20261201).

- Label: separately implemented local validation
- Evidence: results/extension/metrics.json#/primary/delta_macro_f1_201, results/extension/metrics.json#/primary/ci95, results/extension/metrics.json#/n_boot, results/extension/metrics.json#/sentence_ids, results/extension-validation.json
- Display values: 0.00264, 95, 0.00230, 0.00299, 2000, 1012, 20261201

## C3

The sealed decision rule returns a tie: the interval lies inside plus or minus 0.005, and the target of Delta at least 0.005 with the interval above zero was missed.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/primary/outcome, PROTOCOL.md
- Display values: 0.005, 0.00299

## C4

Both precision floors were met: half-width 0.00035 (limit 0.0025) and 1383 discordant lines (minimum 50), 935 where only the corrected decision is right and 448 where only the control is right.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/primary/discordant_lines, results/extension/metrics.json#/primary/corrected_only_correct, results/extension/metrics.json#/primary/control_only_correct, results/extension/metrics.json#/primary/ci95, PROTOCOL.md
- Display values: 0.00035, 0.0025, 1383, 50, 935, 448

## C5

The control replays Table 1 within tolerance: macro F1 0.9273 against 0.927, macro FPR 0.0332 against 0.033 (percent), mean absolute per-class F1 difference from Appendix B 0.00007 over 201 classes.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/fidelity, BASELINE_FIDELITY.md
- Display values: 0.9273, 0.927, 0.0332, 0.033, 0.00007, 201, 1

## C6

Five permuted-prior placebos gave Delta from -0.00272 to -0.00006; none of 5 was positive and 4 of 5 intervals sat below zero.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/secondary/placebo
- Display values: 5, -0.00272, -0.00006, 4, 3

## C7

Half-strength correction gave Delta +0.00149, interval [0.00125, 0.00174], descriptive only.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/secondary/half_correction
- Display values: 0.00149, 0.00125, 0.00174, 0.5

## C8

Macro FPR over 201 classes went from 0.0332 (control) to 0.0320 (corrected), descriptive only.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/secondary/macro_sets/control/fpr_201, results/extension/metrics.json#/secondary/macro_sets/corrected/fpr_201
- Display values: 0.0332, 0.0320, 201

## C9

yue_Hant recall went from 3 to 6 of 1012 lines; mean recall over the 9 low-count confusion classes went from 0.2440 to 0.2565; false positives into arb_Arab plus zho_Hant fell from 3299 to 2540.

- Label: actual local execution
- Evidence: results/extension/metrics.json#/per_class/yue_Hant, results/extension/metrics.json#/mechanism/mean_recall_low_count_confusion_classes, results/extension/metrics.json#/mechanism/false_positives_into_arb_Arab_and_zho_Hant
- Display values: 3, 6, 1012, 9, 8, 0.2440, 0.2565, 3299, 2540

## C10

Of the summed per-class F1 change (0.531 over 201 classes), 0.515 came from the 190 classes outside the named groups, 0.012 from the 9 low-count classes and 0.004 from arb_Arab and zho_Hant; 80 classes rose, 56 fell and 65 did not change.

- Label: authored diagnostic
- Evidence: results/extension/metrics.json#/per_class, AMENDMENT-1.md
- Display values: 0.531, 201, 0.515, 190, 0.012, 9, 0.004, 80, 56, 65

## C11

arb_Arab recall fell from 599 to 467 of 1012 lines under the correction, descriptive only.

- Label: authored diagnostic
- Evidence: results/extension/metrics.json#/per_class/arb_Arab
- Display values: 599, 467, 1012

## C12

The stored mean F1 over the other classes covers 190 classes, not 192: control 0.9668, corrected 0.9695.

- Label: actual local execution
- Evidence: AMENDMENT-1.md, results/extension/metrics.json#/mechanism/mean_f1_other_192_classes
- Display values: 190, 192, 0.9668, 0.9695

## C13

A clean rerun on this laptop matched exactly, 0 differences over 17 fields; a rerun on a different CPU is unrun.

- Label: clean rerun
- Evidence: results/rerun.json#/matched, results/rerun.json#/differences
- Display values: 0, 17

## C14

The validator passed 24 of 24 checks and rejected 11 of 11 planted corruptions.

- Label: separately implemented local validation
- Evidence: results/extension-validation.json#/passed, results/extension-validation.json#/checks, results/extension-validation.json#/corruption_tests
- Display values: 24, 11

## C15

NLLB lid218e and CLD3 rows, the quantised model, a second test domain, a novelty search and a rerun on a different CPU are unrun.

- Label: unrun
- Evidence: PROTOCOL.md, CONTINUATION.md
- Display values: 218, 3
