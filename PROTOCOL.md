# Protocol: does the training class prior cause OpenLID's confusions on FLORES-200*?

## Status at registration

UNRUN; locally frozen. results/freeze.json holds the sha256 of this file, the code, the tests, the inputs file and the lockfile, written 2026-12-01 by `python3 -m prt seal`. This is a local freeze, not a public pre-registration. Before the seal only the development slice was predicted (results/exposure-ledger.md).

## Question

The released OpenLID model was trained on data sampled with probability proportional to p_l^0.3, and its worst errors on FLORES-200* run from low-count classes into high-count neighbours (yue_Hant into zho_Hant; 8 Arabic dialects into arb_Arab). On a balanced test set, does dividing the model's posterior by that training prior change macro F1, and do the changes sit in those confusion groups?

## Hypothesis

If the learned class prior is a cause of these errors, the prior-corrected decision beats the raw argmax on macro F1 over 201 classes by at least 0.005, recall of the 9 low-count confusion classes rises, and false positives into arb_Arab and zho_Hant fall. If the errors come from features the model cannot separate, the two decisions tie within 0.005. Permuted-prior placebos should not reproduce a gain.

## Data

- FLORES-200 devtest from flores200_dataset.tar.gz (25,585,843 bytes, sha256 b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6, CC-BY-SA 4.0), restricted to the 201 OpenLID classes (aka_Latn, arb_Latn and min_Arab left out, as in the paper).
- Model: laurievb/OpenLID revision be5bd6c7f8d7c89e17d6bf1b37fff377c3f5430e, model.bin, sha256 0e2bc6d0d3048b38c4e2e8aa77b4618108670eb91cb72544d3340f605964a78b, GPL-3.0.
- Training line counts n_l: Appendix B of the paper, data/paper_appendix_b.tsv (codes as in the arXiv LaTeX).
- Lines are read as stored, split on newline only, with no other preprocessing.

## Evaluation cohort

- Rule: every devtest line of the 201 classes, 1012 sentence ids times 201 = 203,412 lines. Fixed now; no devtest line was read or predicted before the seal.
- Development slice, used before the seal: the FLORES-200 dev split (997 ids times 201, 200,397 lines), control arm only.
- Size: the precision floor alone needs about 530 to 610 ids under the conservative bound in the Analysis plan (scaled from the dev estimates at 500 and 997 ids). The stage card asks for the smallest cohort that clears the floor; all 1012 are used instead because the Table 1 replay needs every devtest line, a subset would change the control's macro F1 into a different quantity from Table 1, and the remaining 402 ids add about 40 s of CPU and no new exposure (the control's per-language devtest results are already published).

## Methods

- One prediction pass with fastText 0.9.2 returns the full posterior p(l|x) over the 201 classes for every line (scripts/predict.py).
- Corrected decision: argmax over l of log p(l|x) minus 0.3 log n_l. This is the Bayes decision for a uniform test prior when the training prior is q_l proportional to n_l^0.3; nothing is tuned.
- Fixed parameters: exponent 0.3 (paper Section 3.3), correction strength 1, bootstrap seed 20261201, 2000 resamples, placebo seeds 0 to 4.
- The runner is scripts/run_extension.py, started as `cd toolkit && python3 -m prt heavy -- <package>/environment/.venv/bin/python <package>/scripts/run_extension.py`. It checks the seal and the model hash first and refuses to write into an existing results/extension/.

## Control

The raw argmax of the same posterior on the same lines: the paper's own decision rule and the strongest control with the same information. The treatment adds only the published line counts. A second, placebo control applies the same set of shifts to randomly permuted classes (5 seeds), which tests whether any prior-sized perturbation helps.

## Primary endpoint

Delta = macro F1 over 201 classes (corrected) minus macro F1 (control), on the evaluation cohort. Numerical target: Delta at least 0.005 with the 95% interval above zero.

## Analysis plan

- Independent unit: the FLORES sentence id (1012). Clustering: the 201 translations of one id share content, so all lines of an id are resampled together.
- Method: paired cluster bootstrap over ids, 2000 resamples, seed 20261201, percentile 95% interval for Delta (src/lid_eval.py, scripts/run_extension.py).
- Minimum detectable effect and sample size: on the dev slice the one-arm bootstrap SE of macro F1 is 0.000498 at 997 ids (0.000654 at 500, 0.00151 at 100). A conservative bound on the paired SE is twice the one-arm SE, giving a 95% half-width of about 0.0019 at 1012 ids and a minimum detectable Delta of about 2.8 times 2 times 0.000494, or 0.0028, at 80% power. The 0.005 target is above it.
- Precision floor: 95% interval half-width at most 0.0025, else inconclusive.
- Discordant-pair floor: at least 50 lines where exactly one decision is correct, else inconclusive.
- Equivalence margin for a tie: plus or minus 0.005 (the README's full against quantised gap is 0.006).
- Decision rule (le.outcome): improvement if the interval is above 0 and Delta is at least 0.005; tie if the interval lies inside plus or minus 0.005; harm if the interval is below 0 and Delta is at most minus 0.005; otherwise inconclusive. Below the floors the result is inconclusive, never favourable.
- Mechanism check: mean recall over the 9 low-count confusion classes (8 Arabic dialects, yue_Hant) and the count of false positives into arb_Arab plus zho_Hant, control against corrected. The mechanism is supported only if the first rises and the second falls; an improvement without both is reported as not explained by the named confusions.

## Secondary measures

Descriptive only, no tests: Delta for half-strength correction (shift times 0.5); Delta for each of the 5 placebos; macro FPR for each arm; the 193-class set read both ways; mean F1 over the other 192 classes; per-class F1, recall and FPR; how deep in the control's ranking the corrected label sits.

## Costs

About 40 s of single-core prediction (dev: 39.9 s for 200,397 lines), about 3 s to hash the model, seconds for the bootstrap; under 50 MB of outputs; 1,259,542,631 bytes of downloads already in the shared cache, plus the unpacked FLORES files. No paid service, no network during the run.

## Rerun tolerance

fastText prediction is deterministic for the same binary and input, so a clean rerun on this laptop must give identical decisions, identical macro F1 and the same bootstrap interval (same seed). On a different CPU, at most 0.01% of lines may change label and macro F1 may move by at most 0.0005.

## Failure handling

- Seal mismatch, model hash mismatch or an existing results/extension/: the runner stops before predicting.
- Prediction exits non-zero: the receipt and results/extension-run.json (failure_kept true) are kept; a fix goes in AMENDMENT-1.md with a new run directory, and the first outputs stay.
- Devtest replay outside the BASELINE_FIDELITY.md tolerance: the primary result is still reported, next to the replay discrepancy.

## Validation scope

A separately implemented validator (later stage, a different agent, no producer imports) recomputes per-class F1, FPR, both macro values and Delta from predictions-devtest.npz (true labels, control and corrected decisions) and the paper's metric definition, and must reject planted corruptions (row order, label flips, cohort membership). The corrected decisions can be checked against the stored top-20 log-probabilities and data/paper_appendix_b.tsv. The validator does not recheck fastText itself.

## Unrun

The extension run, the devtest replay, validation and the clean rerun are unrun. Not planned here: NLLB lid218e and CLD3 rows, the quantised model, a second test domain, a test-side preprocessing ablation, and a novelty search over citing papers.
