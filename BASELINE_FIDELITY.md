# Baseline fidelity: OpenLID on FLORES-200*

Reported, Ours and Tolerance were written on 2026-12-01 before any prediction was run. Verdict was added after the development run.

## Reported

- Table 1 (ACL 2023 short paper, DOI 10.18653/v1/2023.acl-short.75, page 4; same numbers in the arXiv 2305.13820v1 LaTeX): OpenLID macro F1 0.927 and macro FPR 0.033 on FLORES-200* devtest, 201 languages times 1012 sentences. 193-language column: F1 0.959, FPR 0.020.
- Appendix B (pages 10 to 14): per-language F1 and FPR for all 201 classes, copied into data/paper_appendix_b.tsv. The mean of the 201 rows is F1 0.9273 and FPR 0.0332, so FPR is in percent. Arabic dialect F1 runs from 0.0020 (acq_Arab) to 0.4894 (ary_Arab). yue_Hant F1 is 0.0059.
- Figure 1: of 1012 yue_Hant devtest lines, OpenLID labels 1004 as zho_Hant.
- Released artifacts: the model checkpoint (no per-line predictions, no evaluation logs). The released per-language table is the output this baseline checks against.

## Ours

- Model: Hugging Face laurievb/OpenLID revision be5bd6c7f8d7c89e17d6bf1b37fff377c3f5430e, model.bin, sha256 0e2bc6d0d3048b38c4e2e8aa77b4618108670eb91cb72544d3340f605964a78b. Whether this file is byte-identical to the 2022 data.statmt.org file behind the paper is not known.
- Runtime: fasttext-wheel 0.9.2 on CPython 3.11.15, macOS arm64, top-1 label from `model.predict(lines, k=-1)`.
- Test text: FLORES-200 lines as stored, split on newline only, no other preprocessing. The paper does not say whether test text was cleaned.
- Development slice: the FLORES-200 dev split (997 sentence ids times the same 201 languages, 200,397 lines), not devtest. Dev and devtest are disjoint sentence samples from the same Wikimedia sources, so the dev numbers estimate the Table 1 numbers rather than replay them. Devtest is kept unopened until the seal (results/exposure-ledger.md).
- Metric code: our own (src/lid_eval.py): per-class F1 and FPR in percent over the 201 classes, macro averages; the 193-language set computed two ways (on the full test set, and with the 8 Arabic dialect test sets removed).

## Tolerance

Development slice (checked now):

- Macro F1 over 201 classes within 0.010 of 0.927; macro FPR within 0.010 of 0.033 (percent). The 0.010 allows for the dev and devtest sentence samples and an unknown model-file difference; it is wider than the 0.006 gap between the full and quantised models that the repository README reports.
- Ordering: macro F1 on 201 classes below the 193-class value under both readings; every Arabic dialect F1 at most 0.60; yue_Hant F1 at most 0.10 with at least 90% of yue_Hant lines labelled zho_Hant; Spearman correlation of at least 0.70 between our per-class dev F1 and the paper's per-class devtest F1.

Devtest replay (inside the sealed run, control arm; unrun):

- Macro F1 and FPR over 201 classes within 0.002 of 0.927 and 0.033; mean absolute per-class F1 difference from Appendix B at most 0.005.

## Verdict

Development slice: within tolerance on every pre-stated check (actual local execution, run results/dev/baseline-run2, 200,397 lines, 39.9 s of prediction).

| Check | Tolerance | Ours (dev) | Paper (devtest) |
|---|---|---|---|
| Macro F1, 201 classes | within 0.010 of 0.927 | 0.9264 | 0.927 |
| Macro FPR, 201 classes (percent) | within 0.010 of 0.033 | 0.0336 | 0.033 |
| 201 below 193, both readings | true | 0.9264 below 0.9557 and 0.9578 | 0.927 below 0.959 |
| Highest Arabic dialect F1 | at most 0.60 | 0.4980 (ary_Arab) | 0.4894 (ary_Arab) |
| yue_Hant F1; share labelled zho_Hant | at most 0.10; at least 90% | 0.0040; 989 of 997 (99.2%) | 0.0059; 1004 of 1012 |
| Spearman, per-class F1 against Appendix B | at least 0.70 | 0.933 (mean absolute difference 0.0030) | |

- The 193-class set, computed both ways on dev: with the 8 dialect test sets kept, F1 0.9557 and FPR 0.0241 (Appendix B means: 0.9568, 0.0234); with them removed, F1 0.9578 and FPR 0.0191 (Table 1: 0.959, 0.020). This supports the stage 3 reading that Table 1's 193 column was recomputed without the dialect test sets; it is a dev-split observation, not a devtest replay.
- First attempt failed and is kept (results/dev/baseline-run1): the stage 3 parse of Appendix B from the ACL PDF had sat_Beng for Santali and swe_Latn for Slovak. The arXiv LaTeX (lines 435 and 439) gives sat_Olck and slk_Latn, which match the model labels and the FLORES file names; data/paper_appendix_b.tsv uses those codes.
- Devtest replay: unrun, part of the sealed run.

Devtest replay result, appended 2026-12-01 after the sealed run (actual local execution, control arm, 203,412 lines, results/extension/metrics.json):

- Macro F1 over 201 classes 0.9273 against 0.927 (difference 0.0003); macro FPR 0.0332 against 0.033 (difference 0.0002); mean absolute per-class F1 difference from Appendix B 0.00007. Within tolerance on all three checks.
- The 193-class set on devtest: with the 8 dialect test sets kept, F1 0.9568 and FPR 0.0234 (Appendix B means: 0.9568, 0.0234); with them removed, F1 0.9588 and FPR 0.0186 (Table 1: 0.959, 0.020).
