# Findings

Paper: An Open Dataset and Model for Language Identification (Burchell, Birch, Bogoychev and Heafield, ACL 2023). The released OpenLID model was trained on lines sampled in proportion to p_l^0.3. The question: on FLORES-200 devtest, does dividing the model's posterior by that training prior change macro F1, and do the changes land in the known confusion groups (yue_Hant read as zho_Hant, 8 Arabic dialects read as arb_Arab)?

## Primary result: a tie, and the target was missed

- Over 201 classes and 203,412 devtest lines (1012 sentence ids), the prior-corrected decision moved macro F1 from 0.9273 (control) to 0.9299. Delta is +0.00264, with a 95% paired cluster bootstrap interval of [0.00230, 0.00299] (2000 resamples over the 1012 ids, seed 20261201). Label: actual local execution, checked by separately implemented local validation and a clean rerun.
- The interval excludes zero, but it lies inside the tie margin of plus or minus 0.005, so the sealed decision rule returns "tie". The pre-stated target was Delta of at least 0.005 with the interval above zero. The upper end, 0.00299, is under 0.005.
- Both precision floors were met. The interval half-width is 0.00035 (limit 0.0025). There are 1383 discordant lines (minimum 50): on 935 only the corrected decision is right, on 448 only the control is right.

## Control

- The control is the raw argmax of the same posterior on the same 203,412 lines, which is the paper's own decision rule. It replays Table 1 within the tolerance stated before the run: macro F1 0.9273 against 0.927 and macro FPR 0.0332 against 0.033 (FPR in percent, as in the paper's appendix). The mean absolute per-class F1 difference from Appendix B is 0.00007 over 201 classes.
- Placebo control: the same shifts applied to randomly permuted classes, 5 seeds. Delta ran from -0.00272 to -0.00006. None of the 5 was positive, and 4 of the 5 intervals sat below zero (seed 3 spans zero).
- Half-strength correction, descriptive only: Delta +0.00149, interval [0.00125, 0.00174].
- Macro FPR over 201 classes went from 0.0332 (control) to 0.0320 (corrected), descriptive only.

## What failed

- The idea that the training prior causes the named confusions. The correction left most of them in place. yue_Hant recall went from 3 to 6 of 1012 lines. Mean recall over the 9 low-count confusion classes (8 Arabic dialects and yue_Hant) went from 0.2440 to 0.2565. False positives into arb_Arab plus zho_Hant fell from 3299 to 2540. Both measures moved the predicted way, but the mechanism check stays descriptive, because there is no improvement for it to explain.
- Most of the gain came from other classes. Of the summed per-class F1 change (0.531 over 201 classes), 0.515 came from the 190 classes outside the named groups, 0.012 from the 9 low-count classes and 0.004 from arb_Arab and zho_Hant. 80 classes rose, 56 fell and 65 did not change. This split was computed after the run from the per-class values in results/extension/metrics.json.
- Fewer false positives into arb_Arab came with fewer correct arb_Arab labels: arb_Arab recall fell from 599 to 467 of 1012 lines (descriptive, from the same per-class values).
- The first development run failed on two wrong language codes in an early parse of Appendix B (sat_Beng for Santali, swe_Latn for Slovak). The public table uses the arXiv LaTeX codes, sat_Olck and slk_Latn. The failed run is kept in results/dev/baseline-run1.
- A protocol label error, recorded in AMENDMENT-1.md: the secondary measure named "mean F1 over the other 192 classes" is a mean over 190 classes (control 0.9668, corrected 0.9695). It does not affect the primary endpoint, the decision rule or the mechanism check.

## Limits

- One test domain. FLORES-200 devtest has the same 1012 lines in every class, which is the uniform test prior the correction assumes. On a test set with a skewed class mix this correction is the wrong one, and it was not tried there.
- The training counts n_l come from the paper's Appendix B and the exponent 0.3 from its Section 3.3. Nothing was tuned, and the training data itself was not counted.
- The protocol was sealed on this laptop before any devtest line was predicted. That is a local freeze, not a public pre-registration.
- The clean rerun matched exactly, 0 differences over 17 fields, but on this laptop only.
- The validator did not recheck fastText itself. On 1 of 203,412 lines the stored top 20 log-probabilities cannot rule out a class outside them. Placebo decisions were checked through their metrics only, because the permutations are not stored.

## Unrun

- NLLB lid218e and CLD3 comparison rows; the lid218e license was not checked.
- The quantised model, a second test domain and a test-side preprocessing ablation.
- A novelty search over papers that cite this one.
- A rerun on a different CPU, the protocol's case of at most 0.01% of lines changing label.
